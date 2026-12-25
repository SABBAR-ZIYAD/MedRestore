# Validation de Cohérence Code Source ↔ Documentation (T2.14)

Ce document vérifie l'alignement strict entre l'implémentation réelle du dépôt et l'ensemble des livrables Sprint 1 et Sprint 2 générés dans `docs/academic-deliverables/`.

## 1. Cohérence Bases de Données (Flyway SQL ↔ ERD `DB-01..03`)

| Service | Base PostgreSQL | Migrations vérifiées | Tables réelles | Statut ERD |
| :--- | :--- | :--- | :--- | :--- |
| `identity-service` | `identity_db` | `V1__identity_mvp_schema.sql` | `users`, `roles`, `user_roles`, `sessions`, `refresh_tokens` (5 tables) | Conforme (`DB-01`) |
| `asset-service` | `asset_db` | `V1` à `V4` | `assets`, `asset_reservations`, `outbox_messages` (3 tables ; `V4` retire la contrainte fixe `64×64` sur `RESTORED`) | Conforme (`DB-02`) |
| `restoration-service` | `restoration_db` | `V1`, `V2__multiple_available_models.sql` | `model_versions`, `restoration_jobs`, `processing_attempts`, `outbox_messages` (4 tables) | Conforme (`DB-03`) |
| `inference-service` | *(aucune)* | — | Service *stateless* (manifeste JSON + checkpoints `/models` en lecture seule) | N/A justifié |

## 2. Cohérence Contrôleurs / Sécurité ↔ OpenAPI & Catalogues REST

- **API Gateway (`PublicRoutes`, `GatewayAccessFilter`)** :
  - Conserve `/api` en amont vers les services (documenté dans `S1-01`, `IA-infrastructure` et `contracts/README.md`).
  - Allowlist exacte de 20 routes regex, dont 3 routes d'administration (`/api/admin/users/**`) préparées au Gateway mais **non implémentées** dans `identity-service`.
- **Identity Service** : `AuthController`, `ProfileController`, `InternalAuthController`, `ProblemDetailsHandler` (`ProblemDetails` sans `traceId`, `Origin` vérifié sur `/refresh` et `/logout`, cookie `refresh_token` sans attribut `SameSite` explicite).
- **Asset Service** : `AssetController` (`DELETE /api/assets/{id}` retourne `ResponseEntity<Void>` vide), `InternalAssetController`, `ResultController`, `OfficialResultAuthorization` (*fail-closed* HTTP `503` si indisponible).
- **Restoration Service** : `RestorationController` (`RestoreRequest` supporte `modelVersionId` et `model`), `ModelController`, `OfficialResultController`.
- **Inference Service** : `worker.py` expose exclusivement `GET /health` sur `:8000` en Compose actif ; `main.py` fournit une API FastAPI autonome documentée distinctement.

## 3. Cohérence Messagerie Asynchrone ↔ AsyncAPI & `S1-05`

- Les 8 types de messages de `medrestore-events.yaml` correspondent exactement aux bindings de `infrastructure/rabbitmq/definitions.json`, aux clauses `CHECK` des tables `outbox_messages`, et aux méthodes de `RestorationMessaging`, `AssetMessaging` et `worker.py`.
- Délais vérifiés dans le code : `RestorationMessaging` (`fixedDelay=1000`), `RecoveryWorker` (`fixedDelay=10000`, timeout `60s`), `AssetMessaging` (`fixedDelay=5000`), `DeletionWorker` (`30000` purge / `300000` expiration `24h`).

## 4. Cohérence Classes UML & Architecture Interne ↔ Source Java / Python

- Aucune entité JPA fictive ni module de domaine partagé : tous les services Java reposent sur `JdbcTemplate` et `record`s Java ; les diagrammes `CD-01..03` et `IA-01..03` reprennent les noms exacts de classes, champs, constructeurs et méthodes publiques.
- `CD-04` et `IA-04` reflètent fidèlement l'architecture Python (`Worker`, `ModelManifest`, `AssetClient`, `process_image` `spawn`, `Catalog`, `main.py`, `DnCNN`, `LightUNet`, `ResidualLightUNet`) sans y transposer artificiellement des couches Spring.
