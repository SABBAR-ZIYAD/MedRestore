# Data dictionary and relational schemas
UUID identifiers; UTC TIMESTAMPTZ; ? nullable; ext external UUID, never cross-DB FK. PostgreSQL 17. Strings VARCHAR except hashes/object keys TEXT; size/duration BIGINT; dimensions/attempt INTEGER; flags BOOLEAN; payload JSONB. All unmarked fields required.

## identity_db

- **users**: id PK | email UQ | full_name | password_hash | status | created_at.

- **roles**: id PK | name UQ.

- **user_roles**: user_id PK/FK | role_id PK/FK.

- **sessions**: id PK | user_id FK | expires_at | revoked_at?.

- **refresh_tokens**: id PK | session_id FK UQ | token_hash UQ | expires_at.

![DB-identity](../diagrams/data-models/DB-identity.svg)


## asset_db

- **image_assets**: id PK | owner_id ext | source_asset_id FK? | type | storage_mode | object_key UQ | content_type | size | width | height | status | created_at | expires_at? | job_id ext? | attempt_number? | deletion_reason?.

- **asset_reservations**: job_id PK ext | asset_id FK | created_at.

- **outbox_messages**: event_id PK | routing_key | payload | created_at | published_at?.

![DB-asset](../diagrams/data-models/DB-asset.svg)


## restoration_db

- **model_versions**: id PK | model_name | version | available | default_model.

- **restoration_jobs**: id PK | user_id ext | source_asset_id ext | result_asset_id ext? | model_version_id FK | source_storage_mode | mode | status | attempt_count | source_available | result_available | inference_duration_ms? | failure_reason? | created_at | completed_at? | retry_of_job_id FK?.

- **processing_attempts**: id PK | job_id FK | attempt_number | status | eligible_at | started_at? | finished_at? | error_code? | retryable?.

- **outbox_messages**: event_id PK | routing_key | payload | created_at | available_at | published_at?.

![DB-restoration](../diagrams/data-models/DB-restoration.svg)

## Constraints and indexes
Identity: normalized unique email; roles ROLE_USER/ROLE_ADMIN; status ACTIVE/SUSPENDED; one current refresh hash per session, rotate atomically; absolute 7 days. Serialize admin changes; no self-suspension/role changes, at least one active admin and one role per user. Revoke sessions on real changes.
Asset: type ORIGINAL/RESTORED; storage TEMPORARY/PERSISTENT; lifecycle AVAILABLE/DELETING/DELETED. Original has no source/job/attempt; result requires all three, unique(job_id,attempt_number), immutable key, source owner/mode inherited. Positive dimensions/size; result 64x64 PNG. Persistent expiry null. Reservation acquisition and deletion serialize on source row; release removes row. Terminal event only changes retention when reservation exists; duplicate event no-op. Original deadline max(existing deadline, terminalAt+24h); result deadline terminalAt+24h. Active reservation blocks original expiry/delete. Result access requires official job match; temporary result effective expiry from completion timestamp. Deletion confirms object absence before DELETED + outbox. No SQL cascade.
Restoration: unique(model_name,version), one available default and one selectable version per family enforced by seed/config; unique(job_id,attempt_number), one current nonterminal attempt via job lock; attempts 1–3. Job PENDING/PROCESSING/COMPLETED/FAILED; attempt PENDING/PROCESSING/SUCCEEDED/FAILED. Terminal job immutable except availability flags. Success requires result ID and nonnegative duration; failure requires reason; terminal timestamp required. Retry parent same owner/source/model/mode. Index owner+created_at, source_asset_id, result_asset_id, attempt job_id, asset owner+created_at, expires_at, reservation asset_id, session user_id, unpublished outbox published_at. No DDL execution.
Inference: stateless, no DB.
