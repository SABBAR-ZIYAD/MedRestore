# T1.8 & T1.9 — Matrice des communications synchrones et asynchrones

## 1. Communications synchrones (T1.8)

Contrairement à une architecture utilisant OpenFeign ou gRPC, l'implémentation réelle de **MedRestore** s'appuie exclusivement sur **HTTP/1.1 REST** et des clients standard légers :
- **Frontend → Nginx** : `fetch` natif (same-origin HTTPS, `credentials: 'same-origin'`).
- **Nginx → API Gateway** : `proxy_pass http://gateway:8080` sur `/api/`.
- **API Gateway → Identity / Asset / Restoration** : routage Spring Cloud Gateway WebFlux (`lb://identity-service`, `lb://asset-service`, `lb://restoration-service`) via **Eureka + Spring Cloud LoadBalancer**, en **conservant le préfixe `/api`** (aucun `StripPrefix`), plus `WebClient` (timeout 3 s) pour valider la session auprès d'`identity-service`.
- **Restoration Service → Asset Service** : `java.net.http.HttpClient` (`AssetClient.java`, timeout connexion 2 s, requête 10 s) ciblant `http://asset-service:8082` par DNS Docker interne.
- **Asset Service → Restoration Service** : `java.net.http.HttpClient` (`OfficialResultAuthorization.java`, timeout connexion 2 s, requête 10 s) ciblant `http://restoration-service:8083`.
- **Inference Service → Asset Service** : `httpx.Client` (`worker_processor.AssetClient`, streaming avec budget restant borné à 30 s et `connect=2s`) ciblant `http://asset-service:8082`.
- **Asset Service → SeaweedFS** : SDK S3 `io.minio:minio:8.5.17` (`StorageClient.java`) sur `http://seaweedfs:8333`.

### 1.1 Matrice détaillée des communications synchrones

| Source | Destination | Protocole / Client | Interface / Route | Finalité | Authentification | Gestion des erreurs & Timeouts |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Navigateur** | **Nginx (Frontend)** | HTTPS (TLS 1.2/1.3), `fetch` | `/login`, `/workspace`, `/api/**` | Chargement UI statique et appels API same-origin | Cookies `medrestore_refresh`/`csrf` + JWT en mémoire | `ApiError` JS ; refus de re-soumission automatique sur 503/réseau (`restoration-new.js`) |
| **Nginx** | **API Gateway** | HTTP (`proxy_pass`) | `/api/**` (`http://gateway:8080`) | Relais inverse avec `X-Request-Id`, `X-Forwarded-For`, `Origin` | Transmission transparente des en-têtes | `client_max_body_size 11m`, `proxy_buffering off` |
| **API Gateway** | **Identity Service** | HTTP (`WebClient`) | `POST /internal/auth/session/validate` | Vérification autoritaire de session active et des rôles | `Authorization: Bearer <JWT>` + `X-Service-Token: <GATEWAY_SERVICE_TOKEN>` | Timeout `3 s` ; `401` si session invalide ; fail-closed `503 DEPENDENCY_UNAVAILABLE` si Identity indisponible |
| **API Gateway** | **Identity / Asset / Restoration** | HTTP (`lb://` Eureka) | `/api/auth/**`, `/api/users/**`, `/api/assets/**`, `/api/restorations/**`, `/api/models` | Acheminement des 20 opérations publiques autorisées (note : `/api/admin/**` autorisé par filtre mais 404 sans contrôleur) | JWT vérifié + `X-Service-Token` réécrit (`GATEWAY_SERVICE_TOKEN`) | Liste blanche stricte → `404` si route inconnue/privée ; `401`/`403` avant forwarding |
| **Restoration Service** | **Asset Service** | HTTP (`HttpClient`) | `GET /internal/assets/{id}?ownerId=...` | Vérifier existence, propriété et mode de stockage de la source | `X-Service-Token: <RESTORATION_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `404` → `404`, autre/`IOException` → `503` |
| **Restoration Service** | **Asset Service** | HTTP (`HttpClient`) | `POST /internal/assets/{id}/reservations?ownerId=...&jobId=...` | Réserver l'image source avant de committer le job | `X-Service-Token: <RESTORATION_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `201`/`200` idempotent, `409` → conflit, sinon `503` |
| **Restoration Service** | **Asset Service** | HTTP (`HttpClient`) | `DELETE /internal/assets/{id}/reservations/{jobId}` | Libérer une réservation (helper présent dans `AssetClient.release`) | `X-Service-Token: <RESTORATION_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `204` attendu |
| **Asset Service** | **Restoration Service** | HTTP (`HttpClient`) | `GET /internal/restorations/{jobId}/result-authorization?ownerId=...&resultAssetId=...` | Confirmer qu'un actif `RESTORED` est le résultat officiel d'un job `COMPLETED` | `X-Service-Token: <ASSET_SERVICE_TOKEN>` | Connexion `2 s`, lecture `10 s` ; `404` → `404`, panne/incohérence → fail-closed `503` |
| **Inference Worker** | **Asset Service** | HTTP (`httpx.Client` stream) | `GET /internal/assets/{id}/content?jobId=...` | Télécharger les octets d'une source activement réservée | `X-Service-Token: <INFERENCE_SERVICE_TOKEN>` | Streaming plafonné à `10 Mo`, budget `min(30s, remaining)`, `connect=2s` ; `404/409` → `SOURCE_DELETED`, timeout → `ASSET_TIMEOUT` |
| **Inference Worker** | **Asset Service** | HTTP (`httpx.Client` multipart) | `POST /internal/assets/results` | Enregistrer le PNG restauré pour `(jobId, attemptNumber)` | `X-Service-Token: <INFERENCE_SERVICE_TOKEN>` | Budget `min(30s, remaining)` ; `404/409` → `SOURCE_DELETED`, erreur → `STORAGE_UNAVAILABLE` |
| **Asset Service** | **SeaweedFS S3** | HTTP S3 (`MinioClient`) | `putObject`, `getObject`, `removeObject`, `statObject` (`medrestore-assets`) | Stockage, lecture et confirmation d'absence des binaires | `S3_ACCESS_KEY` / `S3_SECRET_KEY` | Compensation `storage.delete` si INSERT DB échoue ; reprise `DeletionWorker` toutes les 30 s si S3 indisponible |
| **Services Java** | **Config Server / Eureka** | HTTP REST | `config-server:8888`, `discovery-server:8761/eureka/` | Récupération YAML au démarrage & heartbeat Eureka | Réseau Docker interne `service` | Démarrage bloqué/conditionné par `depends_on: service_healthy` |
| **Docker / Orchestrateur** | **Tous les services** | HTTP GET | `/actuator/health/readiness` (Java), `/health` (Python `8000`) | Sondes de disponibilité des conteneurs | Réseau interne uniquement | `200 UP` / `503 DOWN` |

---

## 2. Communications asynchrones — RabbitMQ (T1.9)

### 2.1 Topologie AMQP déclarée (`infrastructure/rabbitmq/definitions.json`)

- **Virtual Host** : `medrestore` (port AMQP `5672` sur réseau `messaging` interne uniquement ; interface de gestion `15672` désactivée par défaut et exposée en loopback uniquement avec `compose.demo.yaml`).
- **Exchanges** :
  - `medrestore.exchange` : type **`topic`**, `durable: true`, `auto_delete: false`.
  - `medrestore.dlx` : type **`direct`**, `durable: true`, `auto_delete: false` (Dead-Letter Exchange).
- **Files d'attente (Queues)** : toutes déclarées `durable: true`, **`x-queue-type: quorum`**. Les 3 files métiers portent `x-dead-letter-exchange: medrestore.dlx`, `x-dead-letter-routing-key: dead` et `x-delivery-limit: 2`.
  - `inference.jobs` ← liée à `restoration.requested`
  - `restoration.events` ← liée à `inference.started`, `inference.succeeded`, `inference.failed`, `asset.deleted`, `asset.expired`
  - `asset.events` ← liée à `restoration.completed`, `restoration.failed`
  - `medrestore.dlq` ← liée à `medrestore.dlx` avec la clé `dead` (sans rejeu automatique).

### 2.2 Matrice des 8 messages AMQP (1 commande + 7 événements)

Tous les messages partagent l'enveloppe JSON canonique : `{ eventId (UUID), schemaVersion (1), occurredAt (ISO-8601 UTC Z), correlationId (UUID), payload (objet) }` avec persistance `deliveryMode=2` et `contentType=application/json`.

| Clé de routage | Nature | Producteur | File cible | Consommateur | Champs du `payload` | Cadence / Mécanisme réel |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `restoration.requested` | Commande | **Restoration** | `inference.jobs` | **Inference** | `jobId`, `sourceAssetId`, `model`, `modelVersion`, `attemptNumber` | Outbox `restoration_db` (`available_at`), poll `1 s` (`RestorationMessaging.publish`), consumer Pika `basic_consume` `qos=1` |
| `inference.started` | Événement | **Inference** | `restoration.events` | **Restoration** | `jobId`, `attemptNumber` | Publication synchrone confirmée avant calcul dans `Worker.on_delivery` ; poll `1 s` `basicGet` (`RestorationMessaging.consume`) |
| `inference.succeeded` | Événement | **Inference** | `restoration.events` | **Restoration** | `jobId`, `attemptNumber`, `resultAssetId`, `inferenceDurationMs` | Publication confirmée sur thread I/O avant `basic_ack` ; poll `1 s` |
| `inference.failed` | Événement | **Inference** | `restoration.events` | **Restoration** | `jobId`, `attemptNumber`, `errorCode`, `retryable` | Publication confirmée sur thread I/O avant `basic_ack` ; déclenche retry 5 s/15 s ou échec terminal |
| `restoration.completed` | Événement | **Restoration** | `asset.events` | **Asset** | `jobId`, `sourceAssetId`, `resultAssetId`, `terminalAt` | Outbox `restoration_db` (poll `1 s`) ; consommateur `AssetMessaging.consumeTerminal` (`basicGet` toutes les `5 s`) |
| `restoration.failed` | Événement | **Restoration** | `asset.events` | **Asset** | `jobId`, `sourceAssetId`, `errorCode`, `terminalAt` | Outbox `restoration_db` (poll `1 s`) ; libère réservation et ajuste rétention `TEMPORARY` à `terminalAt + 24h` |
| `asset.deleted` | Événement | **Asset** | `restoration.events` | **Restoration** | `assetId`, `reason` (`USER_REQUESTED` \| `SOURCE_DELETED`), `deletedAt` | Outbox `asset_db` écrit après confirmation d'absence S3 ; poll `5 s` (`AssetMessaging.publish`) |
| `asset.expired` | Événement | **Asset** | `restoration.events` | **Restoration** | `assetId`, `reason` (`RETENTION_EXPIRED`), `deletedAt` | Outbox `asset_db` après suppression S3 d'un actif expiré ; poll `5 s` |

### 2.3 Garanties d'acheminement, acquittement et DLQ

1. **Outbox transactionnel (Asset & Restoration)** : la mutation métier SQL et l'insertion dans `outbox_messages` sont effectuées dans la même transaction locale. Les éditeurs schedulés publient avec `mandatory=true` et `channel.confirmSelect()` (`waitForConfirmsOrDie(5000)`), et ne renseignent `published_at` que si le message est confirmé et non retourné.
2. **Acquittement manuel et DLQ** :
   - Messages **malformés** ou de schéma/route inconnus : `basicReject(tag, false)` → routage vers `medrestore.dlx` / `medrestore.dlq` après dépassement éventuel ou rejet direct sans requeue.
   - Erreurs **transitoires** côté consommateur (ex. DB indisponible) : `basicReject(tag, true)` (requeue). Avec `x-delivery-limit: 2` sur les files quorum RabbitMQ, un message rejeté avec requeue de façon répétée finit en DLQ (`medrestore.dlq`). *(Note EC-07 : la limite exacte `2` vs `3` tentatives de livraison sur RabbitMQ 4.3.8 reste un point d'attention documenté.)*
3. **Droits AMQP cloisonnés (`Initialize-RabbitMq.ps1`)** : chaque service dispose d'un utilisateur dédié (`asset_user`, `restoration_user`, `inference_user`) avec `Configure: ^$`, écriture restreinte à `medrestore.exchange` et permissions par expression régulière sur ses seules clés de routage.
