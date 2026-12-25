# Modèle de Données (ERD) — Restoration Service (`restoration_db`)

Diagramme associé : [DB-03-restoration.drawio](diagrams/drawio/DB-03-restoration.drawio) · [PNG](diagrams/png/DB-03-restoration.png) · [SVG](diagrams/svg/DB-03-restoration.svg).
Sources vérifiées : `services/restoration-service/src/main/resources/db/migration/V1__restoration_mvp_schema.sql` et `V2__multiple_available_models.sql`.

## Tables et contraintes vérifiées

1. **`model_versions`** :
   - `id` (`UUID`, `PK`), `model_name` (`DNCNN | LIGHT_UNET`), `version` (`VARCHAR(128)`), `available` (`BOOLEAN`), `default_model` (`BOOLEAN`).
   - Contraintes : `UNIQUE (model_name, version)`, `CHECK (NOT default_model OR available)`, index unique partiel `model_default_unique` garantissant un seul modèle par défaut.
   - Évolution **`V2__multiple_available_models.sql`** : suppression de l'index `model_available_name_unique` afin d'autoriser plusieurs versions disponibles simultanément pour une même famille (`DNCNN` ou `LIGHT_UNET`).
2. **`restoration_jobs`** :
   - `id` (`UUID`, `PK`), `user_id` (`UUID`), `source_asset_id` (`UUID`), `result_asset_id` (`UUID`), `model_version_id` (`FK → model_versions(id)`), `source_storage_mode` (`TEMPORARY | PERSISTENT`), `mode` (`AUTOMATIC | MANUAL`), `status` (`PENDING | PROCESSING | COMPLETED | FAILED`), `attempt_count` (`1..3`), `source_available`, `result_available`, `inference_duration_ms`, `failure_reason`, `created_at`, `completed_at`, `retry_of_job_id` (auto-référence).
   - Contrainte structurelle `job_state_shape` imposant la cohérence exacte entre `status` et les champs optionnels (`result_asset_id`, `inference_duration_ms`, `failure_reason`, `completed_at`).
3. **`processing_attempts`** :
   - `id` (`UUID`, `PK`), `job_id` (`FK → restoration_jobs(id)`), `attempt_number` (`1..3`, `UNIQUE(job_id, attempt_number)`), `status` (`PENDING | PROCESSING | SUCCEEDED | FAILED`), `eligible_at`, `started_at`, `finished_at`, `error_code`, `retryable`.
   - Index unique partiel `attempt_current_unique (job_id) WHERE status IN ('PENDING','PROCESSING')` assurant qu'une seule tentative active existe par job.
4. **`outbox_messages`** :
   - `event_id` (`UUID`, `PK`), `routing_key` (`restoration.requested | restoration.completed | restoration.failed`), `payload` (`JSONB`), `created_at`, `available_at` (support du backoff différé +5 s / +15 s), `published_at`.
