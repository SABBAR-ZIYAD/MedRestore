\set ON_ERROR_STOP on
BEGIN;
LOCK TABLE model_versions IN EXCLUSIVE MODE;
CREATE TEMP TABLE requested_model_versions (
    model_name TEXT NOT NULL,
    version TEXT NOT NULL,
    default_model BOOLEAN NOT NULL,
    PRIMARY KEY (model_name, version)
) ON COMMIT DROP;
INSERT INTO requested_model_versions (model_name, version, default_model)
SELECT entry->>'model', entry->>'version', (entry->>'version' = :'default_version' AND entry->>'model' = 'DNCNN')
FROM jsonb_array_elements(:'models_json'::jsonb) AS entry;
DO $$
BEGIN
    IF (SELECT count(*) FROM requested_model_versions WHERE default_model) <> 1 THEN
        RAISE EXCEPTION 'Select exactly one DNCNN default from the manifest';
    END IF;
    IF EXISTS (SELECT 1 FROM requested_model_versions WHERE btrim(version) = '' OR length(version) > 128) THEN
        RAISE EXCEPTION 'Invalid model version';
    END IF;
    IF EXISTS (SELECT 1 FROM model_versions WHERE default_model AND (model_name, version) NOT IN
        (SELECT model_name, version FROM requested_model_versions WHERE default_model)) THEN
        RAISE EXCEPTION 'A different default exists; review the registry before changing it';
    END IF;
END $$;
INSERT INTO model_versions (id, model_name, version, available, default_model)
SELECT gen_random_uuid(), model_name, version, TRUE, default_model
FROM requested_model_versions
ON CONFLICT (model_name, version) DO UPDATE
SET available = TRUE, default_model = EXCLUDED.default_model;
COMMIT;
