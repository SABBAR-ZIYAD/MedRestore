CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE model_versions (
  id UUID PRIMARY KEY,
  model_name VARCHAR(32) NOT NULL CHECK (model_name IN ('DNCNN','LIGHT_UNET')),
  version VARCHAR(128) NOT NULL CHECK (btrim(version) <> ''),
  available BOOLEAN NOT NULL DEFAULT FALSE,
  default_model BOOLEAN NOT NULL DEFAULT FALSE,
  CONSTRAINT model_default_available CHECK (NOT default_model OR available),
  CONSTRAINT model_name_version_unique UNIQUE (model_name,version)
);
CREATE UNIQUE INDEX model_available_name_unique ON model_versions(model_name) WHERE available;
CREATE UNIQUE INDEX model_default_unique ON model_versions(default_model) WHERE default_model;

CREATE TABLE restoration_jobs (
  id UUID PRIMARY KEY,
  user_id UUID NOT NULL,
  source_asset_id UUID NOT NULL,
  result_asset_id UUID,
  model_version_id UUID NOT NULL REFERENCES model_versions(id),
  source_storage_mode VARCHAR(16) NOT NULL CHECK (source_storage_mode IN ('TEMPORARY','PERSISTENT')),
  mode VARCHAR(16) NOT NULL CHECK (mode IN ('AUTOMATIC','MANUAL')),
  status VARCHAR(16) NOT NULL CHECK (status IN ('PENDING','PROCESSING','COMPLETED','FAILED')),
  attempt_count INTEGER NOT NULL CHECK (attempt_count BETWEEN 1 AND 3),
  source_available BOOLEAN NOT NULL DEFAULT TRUE,
  result_available BOOLEAN NOT NULL DEFAULT FALSE,
  inference_duration_ms BIGINT CHECK (inference_duration_ms >= 0),
  failure_reason VARCHAR(64),
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at TIMESTAMPTZ,
  retry_of_job_id UUID REFERENCES restoration_jobs(id),
  CONSTRAINT job_retry_not_self CHECK (retry_of_job_id IS NULL OR retry_of_job_id <> id),
  CONSTRAINT job_state_shape CHECK (
    (status IN ('PENDING','PROCESSING') AND result_asset_id IS NULL AND inference_duration_ms IS NULL
      AND failure_reason IS NULL AND completed_at IS NULL AND NOT result_available)
    OR (status='COMPLETED' AND result_asset_id IS NOT NULL AND inference_duration_ms IS NOT NULL
      AND failure_reason IS NULL AND completed_at IS NOT NULL)
    OR (status='FAILED' AND result_asset_id IS NULL AND inference_duration_ms IS NULL
      AND failure_reason IS NOT NULL AND completed_at IS NOT NULL AND NOT result_available)),
  CONSTRAINT job_completion_order CHECK (completed_at IS NULL OR completed_at >= created_at)
);
CREATE INDEX jobs_user_history_idx ON restoration_jobs(user_id,created_at DESC,id DESC);
CREATE INDEX jobs_source_idx ON restoration_jobs(source_asset_id);

CREATE TABLE processing_attempts (
  id UUID PRIMARY KEY,
  job_id UUID NOT NULL REFERENCES restoration_jobs(id),
  attempt_number INTEGER NOT NULL CHECK (attempt_number BETWEEN 1 AND 3),
  status VARCHAR(16) NOT NULL CHECK (status IN ('PENDING','PROCESSING','SUCCEEDED','FAILED')),
  eligible_at TIMESTAMPTZ NOT NULL,
  started_at TIMESTAMPTZ,
  finished_at TIMESTAMPTZ,
  error_code VARCHAR(64),
  retryable BOOLEAN,
  CONSTRAINT attempt_number_unique UNIQUE(job_id,attempt_number),
  CONSTRAINT attempt_time_order CHECK ((started_at IS NULL OR started_at>=eligible_at)
    AND (finished_at IS NULL OR finished_at>=started_at)),
  CONSTRAINT attempt_state_shape CHECK (
    (status='PENDING' AND started_at IS NULL AND finished_at IS NULL AND error_code IS NULL AND retryable IS NULL)
    OR (status='PROCESSING' AND started_at IS NOT NULL AND finished_at IS NULL AND error_code IS NULL AND retryable IS NULL)
    OR (status='SUCCEEDED' AND started_at IS NOT NULL AND finished_at IS NOT NULL AND error_code IS NULL AND retryable IS NULL)
    OR (status='FAILED' AND started_at IS NOT NULL AND finished_at IS NOT NULL AND error_code IS NOT NULL AND retryable IS NOT NULL))
);
CREATE UNIQUE INDEX attempt_current_unique ON processing_attempts(job_id)
  WHERE status IN ('PENDING','PROCESSING');

CREATE TABLE outbox_messages (
  event_id UUID PRIMARY KEY,
  routing_key VARCHAR(64) NOT NULL CHECK (routing_key IN
    ('restoration.requested','restoration.completed','restoration.failed')),
  payload JSONB NOT NULL CHECK (jsonb_typeof(payload)='object'),
  created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  available_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
  published_at TIMESTAMPTZ,
  CONSTRAINT outbox_time_order CHECK (available_at>=created_at AND
    (published_at IS NULL OR published_at>=available_at))
);
CREATE INDEX restoration_outbox_pending_idx ON outbox_messages(available_at,event_id)
  WHERE published_at IS NULL;
