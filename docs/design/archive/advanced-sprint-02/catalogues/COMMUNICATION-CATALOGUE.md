# T2.10 — Communication catalogue
Status: proposed for validation. Baseline: Sprint 1 T1.8–T1.9 and approved SD-01–14.

## Synchronous interactions
| Caller | Provider | Operation | Failure behavior | Sequence |
|---|---|---|---|---|
| Frontend | Gateway | Public /api routes | HTTP errors | SD01–13 |
| Gateway | Identity | Authentication, profile, admin | 401/403/503 | SD01/02/12 |
| Gateway | Identity | Active session verification | Fail closed 503 | SD02/13 |
| Gateway | Asset | Upload, workspace, metadata, binary, deletion | 404/409/503 | SD03/09/10 |
| Gateway | Restoration | Submit, retry, status, history, models | 202 after commit; 503 if unavailable | SD04/07/09 |
| Restoration | Asset | Validate source and acquire reservation | Reject invalid; resolve uncertain commit | SD04/07/10 |
| Restoration | Asset | Compensating reservation release | Idempotent; only definitively aborted submission | SD04/10 |
| Inference | Restoration | Atomic attempt claim | Same executionId retry; defer unknown | SD08/14 |
| Inference | Asset | Read original binary | Classified failure | SD05/06 |
| Inference | Asset | Register result | Idempotent job/attempt; no overwrite | SD05/08 |
| Asset | Restoration | Official result authorization | Fail closed 503 | SD08/09 |
| Asset | Restoration | Resolve abandoned submission intent | Preserve on uncertainty; release only ABORTED | SD10 |
| Asset | Restoration | Reconcile provisional result | Delete only irreversibly obsolete | SD14 |
| Asset | Object storage | S3 put/get/delete | Retry cleanup; preserve metadata | SD03/05/10/11 |

## Asynchronous interactions
Exchange medrestore.exchange (topic), AMQP 0-9-1, durable queues, persistent JSON messages.
| Message | Routing key | Producer | Consumer queue | Effect |
|---|---|---|---|---|
| RestorationRequested | restoration.requested | Restoration | inference.jobs | Claim and execute |
| InferenceStarted | inference.started | Inference | restoration.events | Informational; no state regression |
| InferenceSucceeded | inference.succeeded | Inference | restoration.events | Fenced completion |
| InferenceFailed | inference.failed | Inference | restoration.events | Fenced retry or failure |
| RestorationCompleted | restoration.completed | Restoration | asset.events | Release reservation and update retention |
| RestorationFailed | restoration.failed | Restoration | asset.events | Release reservation and update retention |
| AssetDeleted | asset.deleted | Asset | restoration.events | Availability false |
| AssetExpired | asset.expired | Asset | restoration.events | Availability false |
DLQ medrestore.dlq via DLX; controlled inspection and replay, no blind replay. No Identity events or AssetUploaded binding.

## Cross-cutting policies
- Frontend Fetch, Java RestClient (gateway uses Spring Cloud Gateway), Python HTTPX. Proposed Java internal calls use Eureka-backed RestClient; Python uses Compose DNS. S3 via Asset only. Separate DB ownership; no cross-DB joins. Eureka and Config are control-plane dependencies, not business services.
- Internal REST private, scoped service credentials, no public routing; user ownership context validated. No user JWT or image bytes in AMQP. Exact auth scopes and endpoint paths T2.12.
- Avoid synchronous call cycles: no nested callback to caller while handling an internal request; no network calls while holding business DB locks. Revalidate local state in transactions after remote calls. Asset result authorization reads Restoration local state only. Claim and reconciliation endpoints use Restoration local DB only. Reservation endpoints use Asset local DB only.
- SubmissionIntent abort and commit serialize. Delayed reservation requests after abort may create an orphan reservation but cannot create a job; periodic reconciliation releases it. Never reactivate a released reservation for same jobId.
- Outbox for Restoration and Asset; confirms plus mandatory routing, mark published only after confirmation and routing success. Worker publishes confirmed outcome before ACK; duplicate events guarded by state and executionId. No fixed publication retry cap, 2–60s backoff. Business retries 5/15s, max three attempts; lease 60s, recovery every 10s. Cleanup every 5 min.
- Identity failure 503; RabbitMQ failure after durable acceptance does not change 202. No blind POST retries. Connection 2s, response 10s provisional; binary timeout tuning and exact 503/504 mapping T2.12.
- Event envelope, DLX name, delivery retry policy and schema details T2.13. No new service, queue or database.

## Open consistency work
T2.15 must update prior diagrams and data dictionary for executionId, SubmissionIntent and new REST links. Runtime tests and formal UML validation not performed. Diagram is a logical topology, not a deployment diagram.
