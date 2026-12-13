CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id UUID NOT NULL,
    asset_type VARCHAR(16) NOT NULL DEFAULT 'ORIGINAL',
    storage_mode VARCHAR(16) NOT NULL,
    content_type VARCHAR(32) NOT NULL,
    byte_size BIGINT NOT NULL,
    width INTEGER NOT NULL,
    height INTEGER NOT NULL,
    storage_key TEXT NOT NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'AVAILABLE',
    source_asset_id UUID,
    job_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMPTZ,
    CONSTRAINT assets_type_check CHECK (asset_type IN ('ORIGINAL','RESTORED')),
    CONSTRAINT assets_storage_check CHECK (storage_mode IN ('TEMPORARY','PERSISTENT')),
    CONSTRAINT assets_content_check CHECK (content_type IN ('image/png','image/jpeg')),
    CONSTRAINT assets_status_check CHECK (status IN ('AVAILABLE','DELETING','DELETED')),
    CONSTRAINT assets_size_check CHECK (byte_size BETWEEN 1 AND 10000000),
    CONSTRAINT assets_dimensions_check CHECK (width BETWEEN 1 AND 4096 AND height BETWEEN 1 AND 4096),
    CONSTRAINT assets_storage_key_unique UNIQUE (storage_key),
    CONSTRAINT assets_source_fk FOREIGN KEY (source_asset_id) REFERENCES assets(id)
);
CREATE INDEX assets_owner_idx ON assets(owner_id, created_at DESC, id DESC);
CREATE INDEX assets_expiry_idx ON assets(status, expires_at);

CREATE TABLE asset_reservations (
    asset_id UUID NOT NULL REFERENCES assets(id),
    job_id UUID NOT NULL,
    owner_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (asset_id, job_id)
);
