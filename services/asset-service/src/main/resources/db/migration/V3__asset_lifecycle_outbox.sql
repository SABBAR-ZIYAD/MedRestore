ALTER TABLE assets ADD COLUMN deletion_reason VARCHAR(32);
UPDATE assets SET deletion_reason = CASE
    WHEN asset_type = 'RESTORED' THEN 'SOURCE_DELETED' ELSE 'USER_REQUESTED' END
WHERE status IN ('DELETING', 'DELETED');
ALTER TABLE assets ADD CONSTRAINT assets_reason_check CHECK
    ((status = 'AVAILABLE' AND deletion_reason IS NULL)
      OR (status IN ('DELETING', 'DELETED') AND deletion_reason IN
          ('USER_REQUESTED', 'SOURCE_DELETED', 'RETENTION_EXPIRED')));
ALTER TABLE assets ADD CONSTRAINT assets_pixels_check CHECK
    (width::bigint * height <= 16000000);
ALTER TABLE assets ADD CONSTRAINT assets_shape_check CHECK
    ((asset_type = 'ORIGINAL' AND source_asset_id IS NULL AND job_id IS NULL AND attempt_number IS NULL)
      OR (asset_type = 'RESTORED' AND source_asset_id IS NOT NULL AND job_id IS NOT NULL
          AND attempt_number BETWEEN 1 AND 3 AND content_type = 'image/png'
          AND width = 64 AND height = 64 AND source_asset_id <> id));
ALTER TABLE assets ADD CONSTRAINT assets_expiry_check CHECK
    ((storage_mode = 'PERSISTENT' AND expires_at IS NULL)
      OR (storage_mode = 'TEMPORARY' AND expires_at IS NOT NULL));

CREATE TABLE outbox_messages (
    event_id UUID PRIMARY KEY,
    routing_key VARCHAR(64) NOT NULL CHECK (routing_key IN ('asset.deleted', 'asset.expired')),
    payload JSONB NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    published_at TIMESTAMPTZ,
    CONSTRAINT outbox_publish_order CHECK (published_at IS NULL OR published_at >= created_at)
);
CREATE INDEX outbox_pending_idx ON outbox_messages (created_at, event_id)
    WHERE published_at IS NULL;
