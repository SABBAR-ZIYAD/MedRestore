ALTER TABLE assets DROP CONSTRAINT assets_shape_check;
ALTER TABLE assets ADD CONSTRAINT assets_shape_check CHECK
    ((asset_type = 'ORIGINAL' AND source_asset_id IS NULL AND job_id IS NULL AND attempt_number IS NULL)
      OR (asset_type = 'RESTORED' AND source_asset_id IS NOT NULL AND job_id IS NOT NULL
          AND attempt_number BETWEEN 1 AND 3 AND content_type = 'image/png'
          AND source_asset_id <> id));
