ALTER TABLE assets ADD COLUMN attempt_number INTEGER;
ALTER TABLE assets ADD CONSTRAINT assets_result_attempt_check
    CHECK ((asset_type = 'ORIGINAL' AND attempt_number IS NULL)
        OR (asset_type = 'RESTORED' AND attempt_number BETWEEN 1 AND 3));
CREATE UNIQUE INDEX assets_result_attempt_unique ON assets (job_id, attempt_number)
    WHERE asset_type = 'RESTORED';
