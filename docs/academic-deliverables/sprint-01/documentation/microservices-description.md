# T1.5 & T1.10 — Fiches descriptives des microservices et services d'infrastructure

---

## 1. Identity Service (`identity-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `identity-service` (`ma.medrestore.identity.IdentityApplication`) |
| **Port / Réseaux** | `8081` · Réseaux Docker `service`, `database` |
| **Finalité** | Gérer les identités, l'authentification, l'émission/vérification des JWT `RS256`, les sessions actives et la rotation des jetons de rafraîchissement. |
| **Responsabilités métiers** | Inscription (`ROLE_USER` uniquement), connexion avec Argon2id, maintien de session 7 jours, rotation atomique du refresh token + CSRF HMAC-SHA256, révocation à la déconnexion, lecture/mise à jour du profil personnel, validation autoritaire de session pour la Gateway. *(Note : les routes `/api/admin/**` prévues par la Gateway ne sont pas encore implémentées dans ce service.)* |
| **Stack technologique** | Java 21, Spring Boot `4.1.3` (`spring-boot-starter-webmvc`, `spring-boot-starter-jdbc`, `spring-boot-starter-validation`, `spring-boot-starter-actuator`), `spring-security-crypto` (Argon2id), Flyway, PostgreSQL JDBC, Spring Cloud Config Client & Netflix Eureka Client. |
| **Persistance** | Base PostgreSQL `identity_db` (utilisateur `identity_user`). Tables : `users`, `roles`, `user_roles`, `sessions`, `refresh_tokens`. |
| **Interfaces exposées** | **Publiques (via Gateway)** : `POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/refresh`, `POST /api/auth/logout`, `GET /api/users/me`, `PATCH /api/users/me`.<br>**Privées** : `POST /internal/auth/session/validate`, `GET /actuator/health/**`. |
| **Interfaces consommées** | Config Server (`8888`), Eureka (`8761`), PostgreSQL (`5432`). |
| **Événements RabbitMQ** | Aucun (publie et consomme zéro message AMQP ; service purement synchrone). |
| **Sécurité** | Clé privée RSA montée en lecture seule (`/run/secrets/jwt-private.pem`) exclusive à ce service ; clé publique monté pour `JwtVerifier` ; `CSRF_SIGNING_SECRET` pour HMAC-SHA256 ; `GATEWAY_SERVICE_TOKEN` vérifié en temps constant sur `/internal/auth/session/validate` ; validation `TRUSTED_ORIGIN` sur `refresh`/`logout`. |
| **Gestion des erreurs** | `ProblemDetailsHandler` (`@RestControllerAdvice`) produisant du `application/problem+json` (RFC 9457) avec codes `VALIDATION_ERROR`, `INVALID_CREDENTIALS`, `FORBIDDEN`, `EMAIL_ALREADY_EXISTS`. |

---

## 2. Asset Service (`asset-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `asset-service` (`ma.medrestore.asset.AssetApplication`, `@EnableScheduling`) |
| **Port / Réseaux** | `8082` · Réseaux Docker `service`, `database`, `messaging`, `storage` |
| **Finalité** | Gérer de manière exclusive le cycle de vie, la sécurité, les métadonnées et le stockage objet privé des images originales et restaurées. |
| **Responsabilités métiers** | Téléversement multipart (PNG/JPEG ≤ 10 Mo, ≤ 4096×4096, ≤ 16 MP), validation par décodage réel `ImageIO`, transformation EXIF (orientations 1–8) et ré-encodage assaini sans métadonnées, stockage S3 privé, gestion de la rétention (`TEMPORARY` 24 h / `PERSISTENT`), réservations par job, enregistrement privé des résultats d'inférence, suppression asynchrone avec confirmation d'absence S3, publication outbox `asset.deleted` / `asset.expired`. |
| **Stack technologique** | Java 21, Spring Boot `4.1.3` (`webmvc`, `jdbc`, `flyway`, `actuator`), `io.minio:minio:8.5.17` (client S3), `com.rabbitmq:amqp-client`, `java.net.http.HttpClient`, Spring Cloud Config & Eureka Client. |
| **Persistance** | Base PostgreSQL `asset_db` (`asset_user`). Tables : `assets`, `asset_reservations`, `outbox_messages`. Stockage objet privé : bucket S3 `medrestore-assets` dans SeaweedFS (`http://seaweedfs:8333`). |
| **Interfaces exposées** | **Publiques (via Gateway)** : `POST /api/assets`, `GET /api/assets`, `GET /api/assets/{id}`, `GET /api/assets/{id}/preview`, `GET /api/assets/{id}/download`, `DELETE /api/assets/{id}`.<br>**Privées** : `GET /internal/assets/{id}`, `POST /internal/assets/{id}/reservations`, `DELETE /internal/assets/{id}/reservations/{jobId}`, `GET /internal/assets/{id}/content`, `POST /internal/assets/results`, `GET /actuator/health/**`. |
| **Interfaces consommées** | `GET /internal/restorations/{jobId}/result-authorization` sur `restoration-service:8083` (`ASSET_SERVICE_TOKEN`), SeaweedFS S3, PostgreSQL, RabbitMQ, Config Server, Eureka. |
| **Événements RabbitMQ** | **Publie** (`medrestore.exchange`) : `asset.deleted`, `asset.expired` via outbox (toutes les 5 s).<br>**Consomme** (`asset.events`) : `restoration.completed`, `restoration.failed` (toutes les 5 s) pour libérer les réservations et prolonger les expirations temporaires. |
| **Sécurité** | `GatewayTokenFilter` (`X-Service-Token` sur `/api/assets/**`), `JwtOwner` (vérification `RS256` + `ROLE_USER` + extraction `sub`), isolation SQL `owner_id`, tokens internes distincts (`RESTORATION_SERVICE_TOKEN`, `INFERENCE_SERVICE_TOKEN`), autorisation distante obligatoire avant lecture/téléchargement d'un `RESTORED` (fail-closed `503`). |
| **Gestion des erreurs** | `ResponseStatusException` (400, 401, 403, 404, 409, 413, 415, 503). Compensation S3 (`storage.delete(key)`) en cas d'échec d'insertion SQL après `PUT` ; travailleurs schedulés (`DeletionWorker` 30 s / 5 min) tolérants aux pannes S3/DB. |

---

## 3. Restoration Service (`restoration-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `restoration-service` (`ma.medrestore.restoration.RestorationApplication`, `@EnableScheduling`) |
| **Port / Réseaux** | `8083` · Réseaux Docker `service`, `database`, `messaging` |
| **Finalité** | Orchestrer les demandes de restauration d'images, gérer le catalogue des versions de modèles, la machine à états des jobs, les tentatives et les reprises. |
| **Responsabilités métiers** | Exposition des modèles disponibles (`model_versions`), soumission de jobs (`AUTOMATIC` ou `MANUAL`), réservation préalable de la source via `AssetClient`, écriture transactionnelle (`restoration_jobs` + `processing_attempts` + `outbox_messages`), machine à états (`JobStateMachine`) avec verrouillage pessimiste `FOR UPDATE OF j`, gestion des 3 tentatives (délais 5 s / 15 s via `available_at`), surveillance des timeouts 60 s (`RecoveryWorker` toutes les 10 s), relance manuelle (`retryOfJobId`), autorisation officielle des résultats et suivi de disponibilité des actifs. |
| **Stack technologique** | Java 21, Spring Boot `4.1.3` (`webmvc`, `jdbc`, `flyway`, `actuator`), `com.rabbitmq:amqp-client`, `java.net.http.HttpClient`, Spring Cloud Config & Eureka Client. |
| **Persistance** | Base PostgreSQL `restoration_db` (`restoration_user`). Tables : `model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages`. |
| **Interfaces exposées** | **Publiques (via Gateway)** : `POST /api/restorations`, `GET /api/restorations`, `GET /api/restorations/{jobId}`, `POST /api/restorations/{jobId}/retry`, `GET /api/models`.<br>**Privées** : `GET /internal/restorations/{jobId}/result-authorization`, `GET /actuator/health/**`. |
| **Interfaces consommées** | `GET /internal/assets/{id}`, `POST /internal/assets/{id}/reservations`, `DELETE /internal/assets/{id}/reservations/{jobId}` sur `asset-service:8082` (`RESTORATION_SERVICE_TOKEN`), PostgreSQL, RabbitMQ, Config Server, Eureka. |
| **Événements RabbitMQ** | **Publie** (`medrestore.exchange`) : `restoration.requested`, `restoration.completed`, `restoration.failed` via outbox (toutes les 1 s).<br>**Consomme** (`restoration.events`) : `inference.started`, `inference.succeeded`, `inference.failed`, `asset.deleted`, `asset.expired` (toutes les 1 s). |
| **Sécurité** | `GatewayTokenFilter` (`X-Service-Token`), `JwtOwner` (`RS256` + `ROLE_USER`), filtrage `user_id`, token `ASSET_SERVICE_TOKEN` sur l'endpoint interne d'autorisation. |
| **Gestion des erreurs** | `ResponseStatusException` (400, 401, 403, 404, 409, 503). Si la création SQL échoue après réservation, renvoie `503` contenant `jobId=` pour permettre la réconciliation sans réessayer aveuglément. |

---

## 4. Inference Service (`inference-service`)

| Attribut | Valeur vérifiée |
| :--- | :--- |
| **Nom** | `inference-service` (`services/inference-service`, worker `inference_service.app.worker` + API FastAPI `inference_service.app.main`) |
| **Port / Réseaux** | `8000` (HTTP `/health` dans Compose ; API REST FastAPI autonome optionnelle) · Réseaux Docker `service`, `messaging` |
| **Finalité** | Exécuter les modèles de débruitage PyTorch (`DnCNN`, `LightUNet`) de façon asynchrone, isolée et vérifiée par empreinte SHA-256. |
| **Responsabilités métiers** | Validation stricte du manifeste JSON et des checkpoints `.pt` (`ModelManifest` + SHA-256), consommation QoS=1 de `inference.jobs`, publication immédiate de `inference.started`, téléchargement du source réservé depuis Asset, exécution PyTorch sur CPU dans un processus fils `spawn` borné à 60 s, encodage PNG niveaux de gris, enregistrement privé du résultat auprès d'Asset, publication avec confirmation de `inference.succeeded` ou `inference.failed`. |
| **Stack technologique** | Python 3.11+ (Docker), PyTorch `>=2.0` (CPU), Pillow, NumPy, PyYAML, `pika >=1.3`, `httpx >=0.27`, FastAPI/Uvicorn (pour le mode REST autonome `/restore`, `/models`, `/health/live`, `/health/ready`). |
| **Persistance** | **Aucune base de données** (*stateless*). Monte en lecture seule `/models` (`MEDRESTORE_MODEL_ROOT`) et `/config/manifest.json` (`MEDRESTORE_MODEL_MANIFEST`). |
| **Interfaces exposées** | **Mode worker (Compose)** : `GET /health` (`200 UP` / `503 DOWN` selon `worker.ready`) sur le port `8000` via `ThreadingHTTPServer`.<br>**Mode API autonome** : `GET /health/live`, `GET /health/ready`, `GET /models`, `POST /restore`. |
| **Interfaces consommées** | `GET /internal/assets/{id}/content`, `POST /internal/assets/results` sur `asset-service:8082` (`INFERENCE_SERVICE_TOKEN`). |
| **Événements RabbitMQ** | **Consomme** (`inference.jobs`) : `restoration.requested`.<br>**Publie** (`medrestore.exchange`, `mandatory=True`, publisher confirms) : `inference.started`, `inference.succeeded`, `inference.failed`. |
| **Sécurité** | Aucune exposition publique ; réseau interne uniquement ; checksum SHA-256 + `weights_only=True` sur les poids PyTorch ; token `INFERENCE_SERVICE_TOKEN` vers Asset ; utilisateur RabbitMQ `inference_user` restreint à `inference.jobs` et aux clés `inference.*`. |
| **Gestion des erreurs** | Classification explicite via `JobFailure(code, retryable)` : transitoires (`ASSET_TIMEOUT`, `STORAGE_UNAVAILABLE`, `PROCESSING_TIMEOUT`), permanentes (`CHECKPOINT_NOT_FOUND`, `SOURCE_DELETED`, `INVALID_IMAGE`, `INVALID_MODEL_OUTPUT`). Rejet sans requeue pour payload invalide ; rejet avec requeue si la confirmation de publication de résultat échoue. |

---

## 5. Services d'infrastructure et Edge (T1.10)

| Service | Port | Rôle et détails d'implémentation vérifiés |
| :--- | :--- | :--- |
| **Frontend / Edge Nginx (`nginx`)** | `443` (hôte `127.0.0.1:8443`) | Sert les 6 pages HTML statiques (`/login`, `/register`, `/workspace`, `/profile`, `/restorations/new`, `/restorations/{uuid}`), les modules JS/CSS/SVG, applique les en-têtes CSP / `X-Frame-Options: DENY` / `nosniff`, limite le corps à `11m`, et proxifie `/api/` vers `http://gateway:8080` avec `X-Request-Id` et `Origin`. |
| **API Gateway (`api-gateway`)** | `8080` | Spring Cloud Gateway (WebFlux + Netty). `PublicRoutes` déclare 3 routes load-balancées via Eureka (`lb://identity-service`, `lb://asset-service`, `lb://restoration-service`) **en préservant le préfixe `/api`**. `GatewayAccessFilter` applique une liste blanche stricte méthode/URI (les 20 opérations publiques), bloque toute route `/internal/**` ou inconnue (`404`), vérifie le JWT `RS256` localement (`TokenVerifier`), interroge `identity-service` (`WebClient`, timeout 3 s) pour valider la session active et les rôles courants, vérifie le rôle (`ROLE_ADMIN` / `ROLE_USER`), et injecte `X-Service-Token`. |
| **Discovery Server (`discovery-server`)** | `8761` | Spring Cloud Netflix Eureka Server (`register-with-eureka: false`, `fetch-registry: false`). Annuaire central pour la résolution dynamique `lb://...` entre la Gateway et les 3 services Java. Exposé optionnellement sur `127.0.0.1:8761` via `compose.demo.yaml`. |
| **Config Server (`config-server`)** | `8888` | Spring Cloud Config Server en profil `native` (`search-locations: file:/config-repo`). Distribue au démarrage les fichiers `application.yml`, `api-gateway.yml`, `identity-service.yml`, `asset-service.yml` et `restoration-service.yml`. Les secrets réels sont injectés par variables d'environnement Compose et montages `/run/secrets/`. |
