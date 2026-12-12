# CD-02 — Asset Service

Status: proposed for validation. References: Sprint 1 architecture, BP-02–06, UC-SERVICE-02, SPEC-04–11.

![Class diagram](../diagrams/classes/CD-02-assets.svg)

Three persistent entities: ImageAsset, AssetReservation, OutboxMessage. Three enumerations: AssetType, StorageMode, AssetStatus. Attributes and operations are in the editable DOT diagram. UUID and UTC Instant follow CD-01. Operations are conceptual, not implementation signatures.

## Associations and invariants
- ImageAsset self-association: each original has zero or more results; each result has exactly one original; original has no source. Local sourceAssetId represents the association. No result-to-result chains. Owner and storage mode inherited from original. Original never overwritten.
- Each reservation references exactly one original (assetId); original has zero or more reservations. Unique jobId, active when releasedAt is null. Acquisition and deletion eligibility serialize on original row. terminalAt records actual job terminal timestamp, not event arrival; null for compensated failed submission. Duplicate terminal events cannot extend retention.
- Outbox aggregateId references asset logically, not a mandatory FK; lifecycle event inserted atomically with final DELETED transition after object removal. Publication confirmation precedes marking published.
- ownerId and jobId are opaque external IDs, no cross-database FK. Result-only jobId and attemptNumber required for restored assets, unique pair; absent on originals. Idempotency alone does not authorize stale result visibility; fencing remains open.
- AVAILABLE -> DELETING -> DELETED; deletionReason preserves manual/expiration cause across retries. Active reservation blocks original deletion. Cascade is logical lifecycle orchestration, not SQL cascade. Individual result deletion preserves source. No binary in database.
- Temporary abandoned original expires upload+24h; active reservations block expiration; after all jobs terminate, latest terminal timestamp+24h; result expires own job terminal+24h, or earlier original deletion. Persistent expiresAt null. Retain metadata. Compensation without accepted job does not count as terminal job.
- Proposed fields terminalAt, deletionReason and outbox envelope support approved behavior; exact types, constraints, indexes and event payloads deferred. Result visibility/fencing, retention during result registration and failed-submission reconciliation remain open.

## Traceability
| Use cases | Classes |
|---|---|
| AS-01–03, AS-05–06 | ImageAsset |
| AS-04, AS-07 | ImageAsset, AssetReservation (original deletion), OutboxMessage |
| AS-08–09 | ImageAsset, AssetReservation |
| AS-10 | AssetReservation, ImageAsset |
| AS-11–12 | ImageAsset; reservation/attempt validation protocol to be specified |

Graphviz rendered SVG and PNG; no formal UML editor validation. No new business services or events.
