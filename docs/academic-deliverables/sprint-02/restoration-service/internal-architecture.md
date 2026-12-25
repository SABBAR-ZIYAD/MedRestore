# Architecture Interne — Restoration Service (`:8083`)

Diagramme associé : [IA-03-restoration.drawio](diagrams/drawio/IA-03-restoration.drawio) · [PNG](diagrams/png/IA-03-restoration.png) · [SVG](diagrams/svg/IA-03-restoration.svg).

## Couches et composants vérifiés

1. **Web & Sécurité (`ma.medrestore.restoration`)** :
   - `RestorationController` (`/api/restorations`) : soumission (`POST`), consultation (`GET`), pagination et relance manuelle (`/{jobId}/retry`).
   - `ModelController` (`/api/models`) : expose les versions actives de `model_versions`.
   - `OfficialResultController` (`/internal/restorations/{jobId}/result-authorization`) : valide la propriété officielle d'un résultat pour `asset-service`.
   - `GatewayTokenFilter` & `JwtOwner` : double contrôle `X-Service-Token` + RS256.
2. **Orchestration & Workers (`AssetClient`, `JobStateMachine`, `RecoveryWorker`, `RestorationMessaging`)** :
   - `AssetClient` : appels HTTP synchrones vers `/internal/assets/{id}` (métadonnées source), `/reservations` (`POST`) et `/reservations/{jobId}` (`DELETE` compensation).
   - `JobStateMachine` : cœur transactionnel (`JdbcTemplate` + `Clock`) assurant le verrouillage ligne `FOR UPDATE OF j`, le *fencing* par numéro de tentative, le backoff `5 s` (tentative 2) / `15 s` (tentative 3) et la clôture terminale.
   - `RecoveryWorker` : `@Scheduled(fixedDelay = 10000)` détectant les tentatives bloquées depuis plus de **60 s** (`PROCESSING_TIMEOUT`) pour déclencher `JobStateMachine.failed(..., true)`.
   - `RestorationMessaging` : boucle `@Scheduled(fixedDelay = 1000)` publiant l'outbox éligible et dépiler `restoration.events`.
3. **Persistance JDBC (`JobRepository`)** :
   - Gère les quatre tables de `restoration_db` (`model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages`) via SQL natif et records Java immuables (`Model`, `PendingEvent`, `Attempt`, `RetrySource`).
