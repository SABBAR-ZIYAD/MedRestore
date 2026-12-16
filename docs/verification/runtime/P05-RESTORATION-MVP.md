# P05 Restoration MVP checkpoint — 2026-12-15

Disposable `medrestore-lab` only. Two `synthetic-mvp-fixture` model rows were inserted directly into `restoration_db` for backend contract tests. They are **not real models**, not application migrations, and not release evidence. No teammate Python inference or model quality was tested.

## Backend observations

- Flyway V1 applied the four Restoration tables to PostgreSQL 17. The Java container started healthy. Before lab fixture insertion, `/api/models` returned an empty list; a public route without the Gateway credential returned 403.
- Synthetic owned Asset original + AUTOMATIC submission returned 202 with job ID. PostgreSQL showed `PENDING`, one attempt and a pinned `synthetic-mvp-fixture` version. The `restoration.requested` outbox row was published and `inference.jobs` received the durable command.
- Synthetic `inference.started` made the job `PROCESSING`. A 64×64 grayscale PNG was registered through Asset with its scoped inference token. Synthetic `inference.succeeded` made the job `COMPLETED`; Restoration published `restoration.completed`, Asset consumed it and released the reservation. The owner then received 200 for job status, official result metadata and result download.
- A second synthetic user received 404 for that job and result download. Replayed success and late started messages left the completed job unchanged and created no second completion event.
- Three synthetic transient `ASSET_TIMEOUT` failures advanced attempt counts 1 → 2 → 3, then made the job `FAILED`. Manual retry returned 202 with a new job ID and `retryOfJobId`; the parent remained `FAILED`.
- Setting a disposable lab attempt's receipt timestamp to 61 seconds ago triggered the 10-second recovery poll: the attempt closed with `PROCESSING_TIMEOUT` and attempt 2 became pending. A stale success for attempt 1 left attempt 2 unchanged. A permanent `INVALID_IMAGE` failure made the job `FAILED` at attempt 2; manual retry returned 409.
- Deleting a completed job's original through Asset produced lifecycle events. Restoration kept the job `COMPLETED` and changed both source and result availability flags to false.
- Paged history returned two items with `page=0`, `size=2`, `totalElements=3`. AUTOMATIC submission with a supplied model returned 400.
- After a clean rebuild, the current Restoration image started healthy with Flyway V1. A fresh temporary AUTOMATIC job returned 202 and pinned the default DNCNN synthetic fixture. A synthetic permanent failure ended the job and Asset reservation count returned to zero. The temporary job was readable by ID (200) and absent from persistent history.
- Repository-wide `mvnw.cmd -B -ntp clean verify` exited 0 for all six Java applications and the parent. Both local contract validators and `docker compose --profile edge config --quiet` exited 0. Dedicated official OpenAPI/AsyncAPI conformance remains a separate gate.

## Limits

- All worker outcomes above were synthetic AMQP contract events. The real Python worker, verified model manifests and image inference remain teammate integration work.
- The lab fixture rows stay in the disposable database because existing synthetic jobs reference them. After testing, both fixture versions were set unavailable and the live `/api/models` response returned `{"items":[]}`. No fixture is seeded by Flyway or production configuration.
- Seven synthetic `restoration.requested` commands remain in the disposable `inference.jobs` queue because no worker was started. Use an isolated fresh lab or drain the test commands before attaching the teammate's real worker.
- This is MVP evidence, not full formal contract, concurrency, broker-outage or release acceptance. The earlier broker stop/restart test was rejected by automatic approval review without a detailed reason.
