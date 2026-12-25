# T2.1, T2.2 & T2.3 — Processus métiers principaux et modélisation BPMN 2.0

## 1. Identification des processus métiers principaux (T2.1)

L'audit du code source MedRestore permet d'identifier **six processus métiers principaux réellement implémentés** impliquant des échanges inter-services synchrones et asynchrones :

| ID | Processus métier | Services participants | Déclencheur | Artefacts |
| :--- | :--- | :--- | :--- | :--- |
| **BPMN-01** | Authentification, validation de session Gateway, rotation refresh/CSRF et déconnexion | Frontend/Nginx, API Gateway, Identity Service (`identity_db`) | Soumission formulaire `/login`, `/refresh`, `/logout` ou appel protégé `/api/**` | [BPMN-01.bpmn](models/BPMN-01-authentification-session.bpmn) · [Draw.io](diagrams/drawio/BPMN-01-authentification-session.drawio) |
| **BPMN-02** | Ingestion, validation ImageIO/EXIF et stockage objet privé | Frontend/Nginx, API Gateway, Asset Service (`asset_db`), SeaweedFS S3 | `POST /api/assets` (multipart PNG/JPEG + `storageMode`) | [BPMN-02.bpmn](models/BPMN-02-ingestion-stockage-asset.bpmn) · [Draw.io](diagrams/drawio/BPMN-02-ingestion-stockage-asset.drawio) |
| **BPMN-03** | Soumission de restauration, outbox transactionnel et inférence asynchrone | Restoration Service (`restoration_db`), Asset Service, RabbitMQ, Inference Worker | `POST /api/restorations` (mode `AUTOMATIC` ou `MANUAL`) | [BPMN-03.bpmn](models/BPMN-03-soumission-inference.bpmn) · [Draw.io](diagrams/drawio/BPMN-03-soumission-inference.drawio) |
| **BPMN-04** | Suivi de progression, autorisation officielle et restitution d'image | Frontend, API Gateway, Restoration Service, Asset Service, SeaweedFS | Polling `GET /api/restorations/{jobId}` (2 s) puis `/preview` ou `/download` | [BPMN-04.bpmn](models/BPMN-04-consultation-telechargement.bpmn) · [Draw.io](diagrams/drawio/BPMN-04-consultation-telechargement.drawio) |
| **BPMN-05** | Gestion des échecs, timeout 60 s, retry automatique (5 s / 15 s) et retry manuel | Inference Worker, Restoration Service (`RecoveryWorker`), Asset Service, RabbitMQ | Échec worker, dépassement 60 s ou `POST /api/restorations/{jobId}/retry` | [BPMN-05.bpmn](models/BPMN-05-reprise-erreurs-retry.bpmn) · [Draw.io](diagrams/drawio/BPMN-05-reprise-erreurs-retry.drawio) |
| **BPMN-06** | Suppression manuelle d'actifs et expiration automatique temporaire (24 h) | Asset Service (`DeletionWorker`), SeaweedFS S3, RabbitMQ, Restoration Service | `DELETE /api/assets/{id}` ou horloge `@Scheduled(fixedDelay = 300000)` | [BPMN-06.bpmn](models/BPMN-06-suppression-expiration.bpmn) · [Draw.io](diagrams/drawio/BPMN-06-suppression-expiration.drawio) |

> [!NOTE]
> **Périmètre Administration (ex-BPMN-07 dans l'historique)** : Les routes `/api/admin/**` sont autorisées par `GatewayAccessFilter` pour `ROLE_ADMIN`, mais aucun contrôleur ni service d'administration n'étant implémenté dans `identity-service`, ce processus est classé **non implémenté** et n'est pas modélisé comme comportement exécutable.

## 2. Intervention de chaque microservice dans les processus BPMN (T2.3)

| Microservice / Composant | Rôle exact dans les pools BPMN |
| :--- | :--- |
| **Frontend & Nginx** | Initie les appels same-origin HTTPS, gère le JWT en mémoire vive, les cookies `medrestore_refresh`/`csrf`, le polling 2 s et les `Blob` URL. |
| **API Gateway** | Filtre l'allowlist des 20 routes, vérifie la signature `RS256`, appelle `POST /internal/auth/session/validate` (3 s) et injecte `X-Service-Token`. |
| **Identity Service** | Émet et vérifie les sessions (`identity_db`), hache via Argon2id, effectue la rotation atomique SHA-256 + CSRF HMAC-SHA256. |
| **Asset Service** | Valide les images (`ImageIO`, EXIF), gère les écritures/suppressions SeaweedFS S3, arbitre les réservations par `jobId`, interroge l'autorisation officielle et émet `asset.deleted`/`asset.expired`. |
| **Restoration Service** | Gère le catalogue `model_versions`, orchestre les transitions `PENDING`→`PROCESSING`→`COMPLETED`/`FAILED`, publie `restoration.*` via outbox (1 s), surveille les timeouts 60 s (10 s) et autorise les résultats officiels. |
| **Inference Service** | Consomme `inference.jobs` (QoS=1), émet `inference.started`, télécharge la source réservée, exécute PyTorch dans un processus `spawn` borné à 60 s, enregistre le PNG gris et publie `inference.succeeded`/`inference.failed`. |
