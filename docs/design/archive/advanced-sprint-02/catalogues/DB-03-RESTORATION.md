# DB-03 — Restoration relational schema
Proposed for validation. PostgreSQL 17; UUID; TIMESTAMPTZ; all fields NOT NULL unless marked ?. Sources: CD-03 and approved SD-04/06/07/08/10/13/14.
![ERD](../diagrams/data-models/DB-03-restoration.svg)

## model_versions
- PK id UUID
- model_name VARCHAR(32)
- version VARCHAR(64)
- available BOOLEAN
- default_model BOOLEAN
- UQ (model_name, version)

## submission_intents
- PK job_id UUID
- source_asset_id UUID
- status VARCHAR(16)
- created_at TIMESTAMPTZ
- deadline_at TIMESTAMPTZ

## restoration_jobs
- PK id UUID
- FK model_version_id UUID
- user_id UUID
- source_asset_id UUID
- result_asset_id UUID ?
- source_storage_mode VARCHAR(16)
- mode VARCHAR(16)
- status VARCHAR(16)
- attempt_count SMALLINT
- source_available BOOLEAN
- result_available BOOLEAN
- inference_duration_ms BIGINT ?
- created_at TIMESTAMPTZ
- completed_at TIMESTAMPTZ ?
- failure_reason VARCHAR(64) ?
- FK retry_of_job_id UUID ?

## processing_attempts
- PK id UUID
- FK job_id UUID
- attempt_number SMALLINT
- status VARCHAR(16)
- eligible_at TIMESTAMPTZ
- execution_id UUID ?
- started_at TIMESTAMPTZ ?
- lease_expires_at TIMESTAMPTZ ?
- finished_at TIMESTAMPTZ ?
- error_code VARCHAR(64) ?
- retryable BOOLEAN ?
- UQ (job_id, attempt_number)

## outbox_messages
- PK event_id UUID
- aggregate_id UUID
- routing_key VARCHAR(64)
- payload JSONB
- created_at TIMESTAMPTZ
- available_at TIMESTAMPTZ
- published_at TIMESTAMPTZ ?

## Constraints and transactions
- Local FKs RESTRICT; no cross-database FK. Intent-to-job is logical; intent exists before job. No self retry reference. Parent terminal and same source/user/model enforced by service.
- Model names DNCNN/LIGHT_UNET; unique name/version; partial unique index on default_model WHERE default_model; CHECK default implies available. Exactly one default enforced transactionally, version identity immutable.
- Job statuses PENDING/PROCESSING/COMPLETED/FAILED; modes AUTOMATIC/MANUAL; storage TEMPORARY/PERSISTENT. attempt_count 1–3; terminal iff completed_at present; COMPLETED requires result ID and nonnegative duration, no failure reason; FAILED requires failure reason, no result/duration; nonterminal no terminal fields. result_available implies COMPLETED; source availability independent. Terminal outcome immutable.
- Attempt statuses PENDING/PROCESSING/SUCCEEDED/FAILED; number 1–3; unique job/number; partial unique job WHERE status IN ('PENDING','PROCESSING'). Claim fields execution_id, started_at, lease_expires_at all present or all absent; PROCESSING/SUCCEEDED require them; terminal iff finished_at present; FAILED requires error_code and retryable; other statuses lack these. Timestamp order checks; lease strictly after start. Failed unclaimed attempts permitted only controlled reconciliation. Job lock then attempt lock; validate current attempt, execution and strict lease deadline. No renewal.
- Intent statuses PREPARING/COMMITTED/ABORTED; deadline after creation (60s policy); terminal intent immutable. Persist PREPARING before remote reservation; lock intent, check deadline, atomically insert job/attempt/outbox and set COMMITTED. Abort under same lock, release outside transaction. Never release on missing job alone; retain tombstones. No remote calls under DB locks.
- Retry atomically closes old attempt, allocates next and inserts delayed command (5s/15s); max 3. Terminal outcome and terminal outbox atomic. Outbox routing keys restoration.requested/completed/failed; available_at >= created_at; published_at only after confirmed routable publish. Stable event ID; at-least-once.
- Indexes: jobs(user_id,created_at DESC,id DESC) partial WHERE source_storage_mode='PERSISTENT'; jobs(source_asset_id); jobs(result_asset_id) partial nonnull; jobs(retry_of_job_id); jobs(model_version_id); attempts(lease_expires_at,id) partial PROCESSING; intents(deadline_at,job_id) partial PREPARING; outbox(available_at,created_at,event_id) partial unpublished. Unique constraints already indexed. Recovery scheduler 10s; intent reconciliation 5min.
- Availability event ordering: source deletion before acceptance projection may be stale; active reservation prevents deletion after acquisition. Result deletion event before completion cannot concern official result under visibility policy; obsolete events ignored. Asset authoritative; projections not access control.
- No inbox, retry queue table, binary storage or inference DB. No migrations executed. Proposed lengths/indexes/constraints require validation; reconcile CD-03 and earlier sequences T2.15.
