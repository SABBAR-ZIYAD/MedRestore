\set ON_ERROR_STOP on
BEGIN;
LOCK TABLE model_versions IN EXCLUSIVE MODE;
CREATE TEMP TABLE requested_model_versions (
    model_name TEXT PRIMARY KEY,
    version TEXT NOT NULL,
    default_model BOOLEAN NOT NULL
) ON COMMIT DROP;
INSERT INTO requested_model_versions VALUES
    ('DNCNN', :'dncnn_version', TRUE),
    ('LIGHT_UNET', :'lightunet_version', FALSE);
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM requested_model_versions WHERE btrim(version) = '' OR length(version) > 128) THEN
        RAISE EXCEPTION 'A valid version is required for each model';
    END IF;
    IF EXISTS (
        SELECT 1 FROM model_versions existing
        JOIN requested_model_versions requested ON requested.model_name = existing.model_name
        WHERE existing.available AND existing.version <> requested.version
    ) OR EXISTS (
        SELECT 1 FROM model_versions existing
        JOIN requested_model_versions requested ON requested.model_name = existing.model_name
        WHERE existing.default_model AND (existing.version <> requested.version OR NOT requested.default_model)
    ) THEN
        RAISE EXCEPTION 'A different active model or default exists; review the registry before changing it';
    END IF;
END $$;
INSERT INTO model_versions (id, model_name, version, available, default_model)
SELECT gen_random_uuid(), model_name, version, TRUE, default_model
FROM requested_model_versions
ON CONFLICT (model_name, version) DO UPDATE
SET available = TRUE, default_model = EXCLUDED.default_model;
COMMIT;
