# P04 Asset MVP runtime checkpoint — 2026-12-15

Disposable `medrestore-lab` Compose stack, synthetic images and synthetic Identity user only. No Python worker or real model was involved.

## Observed

- Flyway V2 result-attempt and V3 lifecycle/outbox migrations applied; Asset container became healthy.
- A valid synthetic 2×2 PNG uploaded with `PERSISTENT` mode (201). A private SeaweedFS download returned 200 and had the same SHA-256 as the uploaded bytes before the image-normalization change.
- Internal source reservation returned 201. Deleting the reserved original returned 409. Releasing returned 204, then delete returned 202; repeat delete after the worker cycle returned 204. Original and associated result reads returned 404.
- A 64×64 grayscale PNG result registered for a reserved source (201); same job and attempt replayed with the same result ID (200).
- After adding the source metadata endpoint and official-result guard: source metadata with Restoration token returned 200; wrong token returned 403; new result registration succeeded; public read of that result returned 503 because Restoration's authorization endpoint is not implemented/running. This is intentional fail-closed behavior, not an end-to-end success claim.
- With the Gateway transport credential required, a direct public request without it returned 403. Synthetic normalized upload returned 201, original download returned 200, and result registration returned 201. A registered but unofficial result metadata read and download each returned 503.
- Paged listing returned `page=0`, `size=2`, two items and `totalElements=3`. Reservation returned 201 on first call and 200 on replay.
- After adding S3 absence confirmation, a fresh delete returned 202, then 204 after the worker cycle; the deleted asset read returned 404.
- `mvnw.cmd -B -ntp -pl services/asset-service -am verify` exited 0 with four tests passing, including three focused image tests.
- With RabbitMQ running, a synthetic deletion produced a durable `asset.deleted` outbox row, `published_at` became non-null, and `restoration.events` had one ready message. RabbitMQ scoped Asset permissions showed write to `medrestore.exchange` and read from `asset.events`.
- A synthetic `restoration.failed` AMQP event was publisher-confirmed. The Asset consumer removed the matching reservation (count 1 → 0) and extended the temporary asset expiry beyond its original 24-hour deadline.
- Final `verify` after the messaging changes exited 0 with five tests passing, including a local official-result authority test. The current Asset image was rebuilt and restarted.

## Open

- Restoration must implement `/internal/restorations/{jobId}/result-authorization` before an official result can be downloaded. Its current Java application has no business endpoints.
- The broker stop/restart outage test was rejected by automatic approval review without a detailed reason. Outbox recovery after an actual broker outage remains unverified.
- Result-only deletion is implemented but cannot be exercised until Restoration supplies official result authorization. The five-minute temporary expiry scan is implemented but has not been clock-tested. Comprehensive concurrency/error tests remain open.
- Gateway/session validation and teammate worker integration remain separate workstreams.
