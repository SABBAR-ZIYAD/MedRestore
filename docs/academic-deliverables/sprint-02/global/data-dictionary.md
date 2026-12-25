# T2.8 & T2.11 — Modèles de données et Dictionnaire des données

## 1. Architecture de persistance vérifiée

L'application repose sur **3 bases logiques PostgreSQL 17.12** dans un unique conteneur (`postgres`), totalisant **12 tables métiers/outbox** et **82 colonnes** (hors tables techniques `flyway_schema_history`). Le service d'inférence Python (`inference-service`) est **stateless** et ne possède aucune base de données.

| Base logique | Propriétaire SQL | Service propriétaire | Tables | Migrations Flyway |
| :--- | :--- | :--- | :---: | :--- |
| `identity_db` | `identity_user` | `identity-service` | 5 | `V1__identity_mvp_schema.sql` |
| `asset_db` | `asset_user` | `asset-service` | 3 | `V1` à `V4` |
| `restoration_db` | `restoration_user` | `restoration-service` | 4 | `V1`, `V2` |
| *Aucune* | *N/A* | `inference-service` | 0 | *N/A (système de fichiers `:ro`)* |

---

## 2. Base `identity_db` (`identity-service`)

### Table `users`
| Colonne | Type SQL | Contraintes / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant unique utilisateur |
| `email` | `VARCHAR(254)` | `NOT NULL`, `UNIQUE`, non-vide (`btrim`) | Adresse email normalisée en minuscules |
| `full_name` | `VARCHAR(150)` | `NOT NULL`, non-vide (`btrim`) | Nom complet affiché |
| `password_hash` | `TEXT` | `NOT NULL`, non-vide | Empreinte Argon2id |
| `status` | `VARCHAR(16)` | `NOT NULL`, `DEFAULT 'ACTIVE'`, `IN ('ACTIVE','SUSPENDED')` | Statut du compte |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de création UTC |

### Table `roles`
| Colonne | Type SQL | Contraintes / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant unique du rôle |
| `name` | `VARCHAR(32)` | `NOT NULL`, `UNIQUE`, `IN ('ROLE_USER','ROLE_ADMIN')` | Nom canonique du rôle (pré-peuplé en V1) |

### Table `user_roles` (association N:M)
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `user_id` | `UUID` | `PK`, `FK → users(id)` | Référence utilisateur |
| `role_id` | `UUID` | `PK`, `FK → roles(id)` | Référence rôle |

### Table `sessions`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant de session (`sid` dans JWT) |
| `user_id` | `UUID` | `NOT NULL`, `FK → users(id)` | Propriétaire de la session |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Échéance absolue (7 jours) |
| `revoked_at` | `TIMESTAMPTZ` | `NULL` | Horodatage de révocation (logout) |
- **Index** : `sessions_user_idx (user_id)`, `sessions_active_idx (user_id, revoked_at, expires_at)`.

### Table `refresh_tokens`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant interne |
| `session_id` | `UUID` | `NOT NULL`, `UNIQUE`, `FK → sessions(id)` | Session associée (relation 1:1) |
| `token_hash` | `TEXT` | `NOT NULL`, `UNIQUE`, non-vide | Empreinte SHA-256 du refresh token |
| `expires_at` | `TIMESTAMPTZ` | `NOT NULL` | Expiration du jeton |

---

## 3. Base `asset_db` (`asset-service`)

> [!NOTE]
> Dans le code réel (`V1__asset_mvp_schema.sql`), la table se nomme **`assets`** (et non `image_assets` comme dans les anciens documents de conception).

### Table `assets`
| Colonne | Type SQL | Contraintes / Défaut | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK`, `DEFAULT gen_random_uuid()` | Identifiant unique de l'actif |
| `owner_id` | `UUID` | `NOT NULL` *(UUID externe Identity)* | Propriétaire |
| `asset_type` | `VARCHAR(16)` | `NOT NULL`, `DEFAULT 'ORIGINAL'`, `IN ('ORIGINAL','RESTORED')` | Nature de l'image |
| `storage_mode` | `VARCHAR(16)` | `NOT NULL`, `IN ('TEMPORARY','PERSISTENT')` | Mode de rétention |
| `content_type` | `VARCHAR(32)` | `NOT NULL`, `IN ('image/png','image/jpeg')` | Type MIME réel (`image/png` obligatoire si `RESTORED`) |
| `byte_size` | `BIGINT` | `NOT NULL`, `BETWEEN 1 AND 10000000` | Taille assainie en octets |
| `width` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 4096` | Largeur en pixels (`width * height <= 16000000`) |
| `height` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 4096` | Hauteur en pixels |
| `storage_key` | `TEXT` | `NOT NULL`, `UNIQUE` | Clé objet S3 immuable dans SeaweedFS |
| `status` | `VARCHAR(16)` | `NOT NULL`, `DEFAULT 'AVAILABLE'`, `IN ('AVAILABLE','DELETING','DELETED')` | État du cycle de vie |
| `source_asset_id` | `UUID` | `NULL`, `FK → assets(id)` | Image source si `RESTORED` (`<> id`) |
| `job_id` | `UUID` | `NULL` *(UUID externe Restoration)* | Job producteur si `RESTORED` |
| `attempt_number` | `INTEGER` | `NULL`, `BETWEEN 1 AND 3` si `RESTORED` | Numéro de tentative (ajouté en `V2`) |
| `deletion_reason` | `VARCHAR(32)` | `NULL` si `AVAILABLE`, sinon `IN ('USER_REQUESTED','SOURCE_DELETED','RETENTION_EXPIRED')` | Motif de suppression (ajouté en `V3`) |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de création UTC |
| `expires_at` | `TIMESTAMPTZ` | `NULL` si `PERSISTENT`, `NOT NULL` si `TEMPORARY` | Échéance d'expiration |
- **Contraintes & Index clés** : `assets_shape_check` (modifié en `V4` pour autoriser toute dimension modèle sur `RESTORED`), `assets_owner_idx (owner_id, created_at DESC, id DESC)`, `assets_expiry_idx (status, expires_at)`, `assets_result_attempt_unique (job_id, attempt_number) WHERE asset_type = 'RESTORED'`.

### Table `asset_reservations`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `asset_id` | `UUID` | `PK (composite)`, `FK → assets(id)` | Image originale réservée |
| `job_id` | `UUID` | `PK (composite)` *(UUID externe Restoration)* | Job détenteur du verrou logique |
| `owner_id` | `UUID` | `NOT NULL` | Propriétaire vérifié |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de réservation |

### Table `outbox_messages` (`asset_db`)
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `event_id` | `UUID` | `PK` | Identifiant d'événement |
| `routing_key` | `VARCHAR(64)` | `NOT NULL`, `IN ('asset.deleted','asset.expired')` | Clé RabbitMQ |
| `payload` | `JSONB` | `NOT NULL`, `jsonb_typeof(payload) = 'object'` | Enveloppe JSON complète |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Horodatage d'écriture |
| `published_at` | `TIMESTAMPTZ` | `NULL`, `>= created_at` | Horodatage après confirmation broker |
- **Index** : `outbox_pending_idx (created_at, event_id) WHERE published_at IS NULL`.

---

## 4. Base `restoration_db` (`restoration-service`)

### Table `model_versions`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identifiant du modèle enregistré |
| `model_name` | `VARCHAR(32)` | `NOT NULL`, `IN ('DNCNN','LIGHT_UNET')` | Famille d'architecture |
| `version` | `VARCHAR(128)` | `NOT NULL`, non-vide | Version exacte appairée au manifeste worker |
| `available` | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Sélectionnable par l'API |
| `default_model` | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Modèle par défaut (`AUTOMATIC`, `NOT default_model OR available`) |
- **Contrainte** : `UNIQUE (model_name, version)`, index unique partiel `model_default_unique (default_model) WHERE default_model`. *(Note `V2` : suppression de `model_available_name_unique` pour autoriser plusieurs versions disponibles par famille.)*

### Table `restoration_jobs`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identifiant du job |
| `user_id` | `UUID` | `NOT NULL` *(externe Identity)* | Propriétaire |
| `source_asset_id` | `UUID` | `NOT NULL` *(externe Asset)* | Image source originale |
| `result_asset_id` | `UUID` | `NULL` *(externe Asset)* | Résultat officiel si `COMPLETED` |
| `model_version_id` | `UUID` | `NOT NULL`, `FK → model_versions(id)` | Version de modèle figée |
| `source_storage_mode` | `VARCHAR(16)` | `NOT NULL`, `IN ('TEMPORARY','PERSISTENT')` | Mode de stockage de la source |
| `mode` | `VARCHAR(16)` | `NOT NULL`, `IN ('AUTOMATIC','MANUAL')` | Mode de sélection |
| `status` | `VARCHAR(16)` | `NOT NULL`, `IN ('PENDING','PROCESSING','COMPLETED','FAILED')` | État du job |
| `attempt_count` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 3` | Numéro de tentative active/finale |
| `source_available` | `BOOLEAN` | `NOT NULL`, `DEFAULT TRUE` | Drapeau consultatif de disponibilité source |
| `result_available` | `BOOLEAN` | `NOT NULL`, `DEFAULT FALSE` | Drapeau consultatif de disponibilité résultat |
| `inference_duration_ms` | `BIGINT` | `NULL`, `>= 0` | Durée d'inférence mesurée (ms) |
| `failure_reason` | `VARCHAR(64)` | `NULL` | Code d'erreur terminal si `FAILED` |
| `created_at` | `TIMESTAMPTZ` | `NOT NULL`, `DEFAULT CURRENT_TIMESTAMP` | Date de création |
| `completed_at` | `TIMESTAMPTZ` | `NULL`, `>= created_at` | Date terminale |
| `retry_of_job_id` | `UUID` | `NULL`, `FK → restoration_jobs(id)`, `<> id` | Référence au job parent si retry manuel |
- **Contrainte & Index** : `job_state_shape` garantit la cohérence stricte entre `status` et la nullabilité des colonnes ; `jobs_user_history_idx (user_id, created_at DESC, id DESC)`, `jobs_source_idx (source_asset_id)`.

### Table `processing_attempts`
| Colonne | Type SQL | Contraintes | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PK` | Identifiant de tentative |
| `job_id` | `UUID` | `NOT NULL`, `FK → restoration_jobs(id)` | Job parent |
| `attempt_number` | `INTEGER` | `NOT NULL`, `BETWEEN 1 AND 3` | Rang (1, 2 ou 3) |
| `status` | `VARCHAR(16)` | `NOT NULL`, `IN ('PENDING','PROCESSING','SUCCEEDED','FAILED')` | État de la tentative |
| `eligible_at` | `TIMESTAMPTZ` | `NOT NULL` | Date d'éligibilité (immédiate ou +5s/+15s) |
| `started_at` | `TIMESTAMPTZ` | `NULL`, `>= eligible_at` | Début effectif du traitement |
| `finished_at` | `TIMESTAMPTZ` | `NULL`, `>= started_at` | Fin de tentative |
| `error_code` | `VARCHAR(64)` | `NULL` | Code erreur si `FAILED` |
| `retryable` | `BOOLEAN` | `NULL` | Caractère transitoire si `FAILED` |
- **Index** : `attempt_number_unique (job_id, attempt_number)`, `attempt_current_unique (job_id) WHERE status IN ('PENDING','PROCESSING')`.

### Table `outbox_messages` (`restoration_db`)
Identique à celle d'`asset_db`, avec `routing_key IN ('restoration.requested','restoration.completed','restoration.failed')`, une colonne supplémentaire `available_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP` (utilisée pour le backoff 5 s / 15 s) et l'index `restoration_outbox_pending_idx (available_at, event_id) WHERE published_at IS NULL`.
