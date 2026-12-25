# Modèle de Données (ERD) — Asset Service (`asset_db`)

Diagramme associé : [DB-02-asset.drawio](diagrams/drawio/DB-02-asset.drawio) · [PNG](diagrams/png/DB-02-asset.png) · [SVG](diagrams/svg/DB-02-asset.svg).
Sources vérifiées : `services/asset-service/src/main/resources/db/migration/V1` à `V4`.

## Tables et évolution des migrations

1. **`assets`** *(table nommée `assets`, et non `image_assets`)* :
   - `id` (`UUID`, `PK`), `owner_id` (`UUID`, `NOT NULL`), `asset_type` (`ORIGINAL | RESTORED`), `storage_mode` (`TEMPORARY | PERSISTENT`), `content_type` (`image/png | image/jpeg`), `byte_size` (`BIGINT`, `1..10485760`), `width` (`INTEGER > 0`), `height` (`INTEGER > 0`), `storage_key` (`TEXT`, `UNIQUE`), `status` (`AVAILABLE | DELETING | DELETED`).
   - Filiation résultat : `source_asset_id` (`UUID` auto-référençant `assets(id)`), `job_id` (`UUID`), `attempt_number` (`INTEGER 1..3`), `deletion_reason` (`USER_DELETED | EXPIRED`), `created_at`, `expires_at`.
   - Migrations vérifiées :
     - `V1__asset_mvp_schema.sql` : structure initiale (`ORIGINAL` / `RESTORED`, contrainte d'unicité partielle `(job_id, attempt_number)`).
     - `V2` / `V3` : ajustements contraintes d'intégrité et indexation des actifs temporaires.
     - `V4` : suppression de la contrainte fixe `64×64` sur les résultats `RESTORED`, autorisant toute résolution paire/valide émise par les checkpoints (`image_size` dynamique du manifeste).
2. **`asset_reservations`** :
   - Clé primaire composite `(asset_id, job_id)` (`FK → assets(id)`), `owner_id` (`UUID`, `NOT NULL`), `created_at` (`TIMESTAMPTZ`).
   - Empêche la suppression ou l'expiration d'une image `ORIGINAL` tant qu'au moins un job est actif.
3. **`outbox_messages`** :
   - `event_id` (`UUID`, `PK`), `routing_key` (`asset.deleted | asset.expired`), `payload` (`JSONB`), `created_at`, `available_at`, `published_at`.
   - Index partiel `asset_outbox_pending_idx` sur `(available_at, event_id) WHERE published_at IS NULL`.
