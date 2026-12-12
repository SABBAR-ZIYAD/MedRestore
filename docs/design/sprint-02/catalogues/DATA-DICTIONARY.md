# Data dictionary and relational schemas
UUID identifiers; UTC TIMESTAMPTZ; ? nullable; ext external UUID, never cross-DB FK. PostgreSQL 17. Strings VARCHAR except hashes/object keys TEXT; size/duration BIGINT; dimensions/attempt INTEGER; flags BOOLEAN; payload JSONB. All unmarked fields required. **Revision 1.1 — V08 approved; exact DDL and runtime tests pending.** Table list unchanged; Flyway history tables excluded from count. The embedded data models were reconciled in P00.05 (logical ERDs; exact DDL pending).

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
Restoration: unique(model_name,version), one available default and one selectable version per family enforced by seed/config; canonical model_name DNCNN/LIGHT_UNET; verified version seed conditional on V10; unique(job_id,attempt_number), one current nonterminal attempt via job lock; attempts 1–3. Job PENDING/PROCESSING/COMPLETED/FAILED; attempt PENDING/PROCESSING/SUCCEEDED/FAILED. Terminal job immutable except availability flags. Success requires result ID and nonnegative duration; failure requires reason; terminal timestamp required. Retry parent same owner/source/model/mode. Indexes: sessions(user_id); image_assets(owner_id,created_at), expires_at (consider source_asset_id for associated-result lookup); asset_reservations(asset_id); restoration_jobs(user_id,created_at), source_asset_id, result_asset_id; processing_attempts(job_id) only if not covered by unique composite index; partial unpublished outbox index, including available_at for Restoration. Avoid redundant indexes. No DDL execution.
Inference: stateless, no DB.

## Approved persistence implementation

Three PostgreSQL 17 databases in one container, three distinct DB users, no cross-DB FK/joins. Each service owns its Flyway migrations; Hibernate `ddl-auto: validate`, `open-in-view: false`. Use UUID, TIMESTAMPTZ/Instant UTC, VARCHAR for text except TEXT hashes/object keys, BIGINT/Long sizes/durations, INTEGER dimensions/attempts, BOOLEAN flags, JSONB event envelope (JsonNode), enum VARCHAR+CHECK / `EnumType.STRING`. All unmarked columns required, `?` nullable; ext = external UUID. Exact DDL, column lengths and constraint naming to be generated and tested in plan; not yet executed.

- Use `EnumType.STRING`, VARCHAR+CHECK rather than ordinal enums. Job mode AUTOMATIC/MANUAL. Identity email max 254 and full_name max 150; exact lengths/null combinations in SQL-CONSTRAINT-CONTRACT.md (EC-12).
- Asset lock on original for reserve/delete/release; session lock for refresh; serialize admin operations with advisory lock and actor revalidation; job row lock for attempt transitions and retry. No cross-service JPA relationships or remote I/O under locks.
- `attempt_count` and `attempt_number` bounded 1–3; `eligible_at` gates retries, `started_at` set once at accepted Started receipt (early outcome fallback), 60s processing deadline derived from it using Restoration receipt time and strict boundary (EC-02). Terminal jobs immutable except availability flags; EC-04 advisory flags and authoritative Asset reads.
- `DELETING` committed before S3 delete; confirm absence, then atomic DELETED + outbox. Retain metadata. EC-03 temporary provisional expiry and manual persistent orphan reconciliation; no automatic orphan cleanup guarantee.
- Outbox payload JSONB contains versioned envelope; preserve event_id on retransmission; `published_at` only after routable confirm. Asset outbox no available_at; Restoration available_at schedules retries.
- Flyway: Identity `V1__create_identity_schema.sql`, `V2__seed_roles.sql`; Asset `V1__create_asset_schema.sql`; Restoration `V1__create_restoration_schema.sql`, `V2__seed_model_versions.sql` only after actual model manifest verified. Hibernate `ddl-auto: validate`, `open-in-view: false`. Separate credentials and migrations.

**Count:** 5 Identity + 3 Asset + 4 Restoration = 12 tables. Inference stateless. No DDL generated or executed.


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. Exact lengths and state/null checks, provisional expiry, canonical reasons and partial uniqueness are specified in the SQL constraint contract. Keep all 12 tables and 78 columns; no migration execution.
