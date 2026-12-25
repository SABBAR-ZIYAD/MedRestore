# T1.12 — Stratégie de résilience, monitoring et traçabilité

## 1. Mécanismes de résilience réellement implémentés

L'analyse du code source montre que la résilience de MedRestore repose sur des mécanismes transactionnels et bornés **intégrés directement au code applicatif** (sans bibliothèque externe de *Circuit Breaker* telle que Resilience4j dans les `pom.xml`) :

### 1.1 Fiabilité asynchrone et tolérance aux pannes de dépendances

| Mécanisme | Implémentation vérifiée | Comportement en cas de panne |
| :--- | :--- | :--- |
| **Outbox transactionnel (Restoration & Asset)** | Tables `outbox_messages` + `RestorationMessaging.publish()` (poll `1 s`) & `AssetMessaging.publish()` (poll `5 s`) | Si RabbitMQ est arrêté ou injoignable, les jobs acceptés (`202`) ou suppressions confirmées restent persistés en base avec `published_at IS NULL` et sont publiés automatiquement dès le retour du courtier. La publication utilise `mandatory=true` et `waitForConfirmsOrDie(5000)`. |
| **Machine à états verrouillée & fence par tentative** | `JobStateMachine` (`SELECT ... FOR UPDATE OF j`) + index unique `attempt_current_unique` et `assets_result_attempt_unique` | Empêche toute corruption d'état lors d'événements dupliqués, tardifs ou hors d'ordre. Une issue qui ne correspond pas au `attempt_count` courant ou qui arrive sur un job terminal est ignorée proprement (ACK sans effet). |
| **Retries automatiques avec backoff** | `JobStateMachine.failLocked()` + `outbox_messages.available_at` | Maximum **3 tentatives métiers**. En cas d'erreur transitoire (`ASSET_TIMEOUT`, `STORAGE_UNAVAILABLE`, `PROCESSING_TIMEOUT`), la tentative suivante devient éligible après **5 s** (tentative 1 → 2) puis **15 s** (tentative 2 → 3). Les erreurs permanentes (`INVALID_IMAGE`, `CHECKPOINT_NOT_FOUND`, etc.) terminent immédiatement le job en `FAILED`. |
| **Détection de timeout serveur (60 s)** | `RecoveryWorker.recover()` (`@Scheduled(fixedDelay = 10000)`) | Scanne toutes les 10 s les tentatives en `PROCESSING` dont `started_at <= now - 60s` et les clôture en `PROCESSING_TIMEOUT` (transitoire). |
| **Isolation du calcul CPU & deadline worker (60 s)** | `worker.py` + `worker_processor.process_image()` | Le calcul PyTorch s'exécute dans un processus fils (`multiprocessing.get_context('spawn')`) surveillé par un budget monotone de **60 s**. En cas de dépassement ou de perte de connexion AMQP (`self.cancelled`), le processus fils est terminé (`terminate()` puis `kill()`), préservant la boucle I/O et le heartbeat Pika (`heartbeat=30`). |
| **Timeouts HTTP explicites** | `GatewayAccessFilter` (`WebClient` `3 s`), `AssetClient` / `OfficialResultAuthorization` (`HttpClient` connect `2 s`, read `10 s`), `httpx` worker (`connect=2s`, budget `≤ 30s`) | Évite tout blocage de threads ; les verrous SQL (`FOR UPDATE`) ne sont jamais maintenus pendant un appel réseau distant. |
| **Fail-closed sur sécurité et résultats** | `GatewayAccessFilter` (validation session Identity) & `OfficialResultAuthorization` (Asset → Restoration) | Une panne d'Identity provoque `503 DEPENDENCY_UNAVAILABLE` (sans déconnecter l'utilisateur côté frontend) ; une panne de Restoration bloque l'accès aux images `RESTORED` (`503`). |
| **Compensation & reprise S3** | `AssetController.upload`, `ResultController.result`, `DeletionWorker` (`30 s` / `5 min`) | Si l'insertion DB échoue après `PUT` S3, l'objet orphelin est supprimé immédiatement. Lors d'une suppression logique (`DELETING`), `DeletionWorker` réessaie la suppression S3 toutes les 30 s jusqu'à confirmation d'absence (`statObject` → 404). |

### 1.2 Domaines de panne partagés (Limites assumées)
- **Conteneur PostgreSQL unique** : Bien que les 3 bases (`identity_db`, `asset_db`, `restoration_db`) soient logiquement séparées avec des rôles dédiés, elles partagent le même conteneur `postgres:17.12` dans `compose.yaml`. Une panne de ce conteneur rend tous les services Java indisponibles.
- **Absence de `Resilience4j` et de réplication** : Aucun *Circuit Breaker* ni *Bulkhead* Resilience4j n'est configuré, et chaque service s'exécute en instance unique dans la topologie Docker Compose académique.

## 2. Stratégie de monitoring, logs et traçabilité

### 2.1 Capacités réellement implémentées

| Pilier | État réel dans le code | Détails vérifiés |
| :--- | :--- | :--- |
| **Sondes de santé (Health Checks)** | **Implémenté** | `config-repo/application.yml` active `management.endpoints.web.exposure.include: health` et `management.endpoint.health.probes.enabled: true` sur les 5 services Spring Boot (`/actuator/health/readiness`). Le worker Python expose `GET /health` sur le port `8000` (`{"status": "UP"|"DOWN", "workerReady": bool}`). Chaque service Compose possède un `healthcheck` et des conditions `depends_on: service_healthy`. |
| **Journalisation (Logs)** | **Implémenté (basique)** | SLF4J/Logback côté Java (`GatewayAccessFilter`, `AssetMessaging`, `RestorationMessaging`), `logging` Python (`worker.py`, `main.py`). Consultation centralisée via `docker compose logs`. Aucune donnée sensible (mots de passe, JWT, octets d'image) n'est journalisée. |
| **Corrélation & Traçabilité** | **Partiel** | Nginx génère `X-Request-Id` (`$request_id`) vers la Gateway. Tous les messages RabbitMQ transportent `eventId` et `correlationId` (UUID du job ou de l'actif). Le worker Python propage l'en-tête AMQP optionnel `traceparent` s'il est présent dans les propriétés du message entrant (`worker.py` ligne 69). |
| **Métriques & Dashboards** | **Absent** | **Aucun** endpoint `/actuator/prometheus`, **aucun** `micrometer-registry-prometheus`, et **aucun** conteneur Prometheus, Grafana ou Jaeger n'est présent dans `compose.yaml`. En revanche, `compose.demo.yaml` expose optionnellement en loopback les UI d'administration natives de Eureka (`8761`), RabbitMQ Management (`15672`) et SeaweedFS (`8888`, `9333`, `18080`). |
| **Traçabilité distribuée (OpenTelemetry)** | **Absent** | Aucun agent OpenTelemetry ni collecteur Jaeger n'est déployé ; `ProblemDetails.java` n'inclut pas le champ `traceId`. |

> [!WARNING]
> **Transparence académique (NFR-20 / NFR-21 / NFR-22)** : Les anciens documents de conception (`IMPLEMENTATION-BASELINE.md`) évoquaient un profil optionnel `observability` (Prometheus, Grafana, Jaeger). L'audit du dépôt prouve que cette pile n'a pas été implémentée dans `compose.yaml` ni dans les `pom.xml` ; l'observabilité actuelle repose sur les probes Actuator `/actuator/health`, `/health` du worker Python, les journaux Docker Compose, les tableaux de bord natifs (`compose.demo.yaml`) et la corrélation par `correlationId` / `X-Request-Id`.
