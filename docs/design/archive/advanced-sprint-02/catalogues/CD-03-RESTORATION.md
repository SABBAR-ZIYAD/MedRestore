# CD-03 — Restoration Service

Status: proposed for validation. Sources: Sprint 1 architecture, BP-03–06, UC-SERVICE-03, SPEC-06–11.

![Class diagram](../diagrams/classes/CD-03-restoration.svg)

Four persistent entities and five enumerations (including local StorageMode snapshot). Attributes and conceptual operations appear in DOT. UUID and UTC Instant follow CD-01/02.

## Associations and invariants
- Every accepted job pins exactly one ModelVersion; a version may serve zero or more jobs. Unique modelName/version; availability may change but checkpoint identity must not. Exactly one available automatic default under normal configuration.
- Each job owns 1–3 ProcessingAttempt records, created with corresponding command outbox entry. Unique (jobId, attemptNumber); attemptCount counts allocated business attempts, not broker deliveries. First attempt allocated at acceptance, not charged again on dispatch or redelivery. Lease begins at claim, not queue entry. Proposed lease 60s; exact fencing/claim protocol open.
- Automatic retry only on eligible transient failure, same job/version, delays 5s then 15s. Failed attempt stays terminal; next attempt PENDING. Manual retry creates new job with same pinned version, new reservation and fresh budget; optional retryOfJobId records lineage (local self-reference, zero or one parent, zero or more children). Ordinary re-restoration does not set retryOfJobId.
- Job COMPLETED/FAILED terminal; only current valid attempt may complete it. Valid success can precede start event. Duplicate/late events cannot regress state. Success requires registered resultAssetId. FAILED exposes no official result. completedAt is terminal timestamp for either terminal status. Duration measures successful model inference in milliseconds.
- sourceStorageMode is a local immutable snapshot for persistent-history filtering; sourceAvailable/resultAvailable are proposed projections, not authoritative access checks. Result availability false until official result associated; deletion/expiration never changes terminal job status. Event ordering and reconciliation of projections remain open. Asset remains authoritative for access.
- Job and initial attempt/outbox, retry attempt/outbox, and terminal job/outbox changes commit atomically within restoration_db. Outbox aggregateId logical reference, not mandatory FK; availableAt supports delayed dispatch; publishedAt set only after confirmed routable publication. No cross-database FK for userId/sourceAssetId/resultAssetId.
- Proposed attempt statuses PENDING, PROCESSING, SUCCEEDED, FAILED; timeout represented as FAILED with error code. No RETRYING job status. No separate inbox entity finalized; durable deduplication/fencing design deferred to T2.9–13.

## Traceability
| Use cases | Classes |
|---|---|
| RS-01, RS-04, RS-05 | RestorationJob, ProcessingAttempt, ModelVersion, OutboxMessage |
| RS-02, RS-08 | ModelVersion |
| RS-03, RS-06, RS-07 | RestorationJob, ProcessingAttempt, ModelVersion |
| RS-09 | RestorationJob, ProcessingAttempt |
| RS-10, RS-11 | RestorationJob, ProcessingAttempt, OutboxMessage |
| RS-12 | RestorationJob |

Exact relational constraints, event contracts, reservation compensation, stale-result visibility, lease fencing and inbox/deduplication remain open. Graphviz rendered PNG and SVG; no formal UML editor validation. No implementation or new service/event.
