# T2.8 — Logical data dictionary
Proposed for validation. Derived from CD-01–04. Required unless [0..1]. UUID identifiers; Instant UTC; int 32-bit; long 64-bit. Logical model, not SQL DDL.

## CD-01-identity

### User
| Attribute | Logical type |
|---|---|
| id | UUID |
| email | String |
| passwordHash | String |
| fullName | String |
| status | AccountStatus |
| createdAt | Instant |
Primary identifier: id.

### Role
| Attribute | Logical type |
|---|---|
| id | UUID |
| name | RoleName |
Primary identifier: id.

### Session
| Attribute | Logical type |
|---|---|
| id | UUID |
| createdAt | Instant |
| revokedAt | Instant [0..1] |
| userId | UUID (local FK) |
| expiresAt | Instant (proposed) |
Primary identifier: id.

### RefreshToken
| Attribute | Logical type |
|---|---|
| id | UUID |
| tokenHash | String |
| issuedAt | Instant |
| expiresAt | Instant |
| consumedAt | Instant [0..1] |
| revokedAt | Instant [0..1] |
| sessionId | UUID (local FK) |
Primary identifier: id.

**AccountStatus:** ACTIVE, SUSPENDED

**RoleName:** ROLE_USER, ROLE_ADMIN

## CD-02-assets

### ImageAsset
| Attribute | Logical type |
|---|---|
| id | UUID |
| ownerId | UUID |
| type | AssetType |
| storageMode | StorageMode |
| objectKey | String |
| contentType | String |
| size | long |
| width | int |
| height | int |
| status | AssetStatus |
| createdAt | Instant |
| expiresAt | Instant [0..1] |
| jobId | UUID [0..1] |
| attemptNumber | int [0..1] |
| deletionReason | String [0..1] |
| sourceAssetId | UUID [0..1] (local FK) |
Primary identifier: id.

### AssetReservation
| Attribute | Logical type |
|---|---|
| id | UUID |
| jobId | UUID |
| createdAt | Instant |
| releasedAt | Instant [0..1] |
| terminalAt | Instant [0..1] |
| assetId | UUID (local FK) |
Primary identifier: id.

### OutboxMessage
| Attribute | Logical type |
|---|---|
| eventId | UUID |
| aggregateId | UUID |
| routingKey | String |
| payload | JSON |
| createdAt | Instant |
| publishedAt | Instant [0..1] |
Primary identifier: eventId.

**AssetType:** ORIGINAL, RESTORED

**StorageMode:** TEMPORARY, PERSISTENT

**AssetStatus:** AVAILABLE, DELETING, DELETED

## CD-03-restoration

### RestorationJob
| Attribute | Logical type |
|---|---|
| id | UUID |
| userId | UUID |
| sourceAssetId | UUID |
| resultAssetId | UUID [0..1] |
| sourceStorageMode | StorageMode |
| mode | RestorationMode |
| status | JobStatus |
| attemptCount | int |
| sourceAvailable | boolean |
| resultAvailable | boolean |
| inferenceDurationMs | long [0..1] |
| createdAt | Instant |
| completedAt | Instant [0..1] |
| failureReason | String [0..1] |
| retryOfJobId | UUID [0..1] |
| modelVersionId | UUID (local FK) |
Primary identifier: id.

### ProcessingAttempt
| Attribute | Logical type |
|---|---|
| id | UUID |
| attemptNumber | int |
| status | AttemptStatus |
| eligibleAt | Instant |
| startedAt | Instant [0..1] |
| leaseExpiresAt | Instant [0..1] |
| finishedAt | Instant [0..1] |
| errorCode | String [0..1] |
| retryable | boolean [0..1] |
| jobId | UUID (local FK) |
Primary identifier: id.

### ModelVersion
| Attribute | Logical type |
|---|---|
| id | UUID |
| modelName | ModelName |
| version | String |
| available | boolean |
| defaultModel | boolean |
Primary identifier: id.

### OutboxMessage
| Attribute | Logical type |
|---|---|
| eventId | UUID |
| aggregateId | UUID |
| routingKey | String |
| payload | JSON |
| createdAt | Instant |
| availableAt | Instant |
| publishedAt | Instant [0..1] |
Primary identifier: eventId.

**JobStatus:** PENDING, PROCESSING, COMPLETED, FAILED

**AttemptStatus:** PENDING, PROCESSING, SUCCEEDED, FAILED

**RestorationMode:** AUTOMATIC, MANUAL

**ModelName:** DNCNN, LIGHT_UNET

**StorageMode:** TEMPORARY, PERSISTENT

## Source rules: CD-01-IDENTITY
Proposed domain model for T2.7; based on Sprint 1 MS-01, BP-01, BP-07, SPEC-01–03 and SPEC-12–14, ID-01–10.

[Class diagram](../diagrams/classes/CD-01-identity.svg)

## Classes
User owns account identity, password hash, profile and status. Role is a shared reference entity. Session represents a login and revocation boundary. RefreshToken represents an opaque credential stored only as a hash; consumed tokens are retained for replay detection. AccountStatus and RoleName are enumerations. UUID and Instant are proposed types. Only fullName is proposed as editable profile data; email changes are not modeled pending confirmation.

## Associations
User–Role many-to-many (0..* on both ends; registration assigns ROLE_USER; whether zero roles is allowed remains open). User–Session: each session belongs to exactly one user, user has zero or more sessions. Session–RefreshToken: each token belongs to one session, session has zero or more token records; successful login creates an initial token atomically. At most one usable refresh token per session at a time. No cross-service associations or database foreign keys. User_roles is a join table, not a domain entity.

## Invariants and application behavior
Unique normalized email; unique role name; unique token hash. Argon2id password hashing; RS256 access JWT not persisted. Login and refresh require ACTIVE account. Refresh consumes old token and issues new token atomically; retain consumed records at least through their validity window. Logout revokes session and its refresh credentials; actual status/role changes revoke all target sessions in same transaction. No-op changes do not revoke. No self-suspension or self-role change; preserve at least one active admin with serialized checks. Gateway verifies session ownership and account status, and rejects revoked sessions. Access JWT expiration and refresh expiry enforced; session validity also requires a nonexpired session lifetime policy, to be finalized with token contracts. No public role assignment or admin registration. Bootstrap is application behavior. Never expose password hashes or token hashes in API responses. Security logging is not a new persistent audit entity.

## Traceability
ID-01 User/Role; ID-02 User/Session/RefreshToken; ID-03 Session/RefreshToken/User; ID-04 Session/RefreshToken; ID-05 User; ID-06 User/Role; ID-07 User/Role/Session; ID-08–09 User/Session; ID-10 User/Session. FR-01–05, FR-37–40; NFR-01–03.

## Open decisions
Exact session lifetime, refresh replay response, token hash algorithm, email normalization, zero-role policy, profile fields, transaction locking and database constraints remain to be finalized in T2.8–12. Methods are conceptual domain operations, not Java signatures. Controllers, services, repositories, DTOs and security adapters deferred to T2.14. Graphviz rendering is not formal UML validation.


## Source rules: CD-02-ASSETS

Status: proposed for validation. References: Sprint 1 architecture, BP-02–06, UC-SERVICE-02, SPEC-04–11.

[Class diagram](../diagrams/classes/CD-02-assets.svg)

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


## Source rules: CD-03-RESTORATION

Status: proposed for validation. Sources: Sprint 1 architecture, BP-03–06, UC-SERVICE-03, SPEC-06–11.

[Class diagram](../diagrams/classes/CD-03-restoration.svg)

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


## Source rules: CD-04-INFERENCE
Status: proposed for validation. References: BP-03, BP-05, UC-SERVICE-04, SPEC-06/08, FR-21–29.

[Class diagram](../diagrams/classes/CD-04-inference.svg)

The 12 classes/interfaces in the editable DOT model are proposed logical Python abstractions, not existing repository classes. No persistent entities or database. Tensor denotes the conceptual normalized model input/output; actual NumPy/PyTorch adapter contract requires repository verification.

## Responsibilities and relationships
InferenceProcessor depends on ImagePreprocessor, ImagePostprocessor, ModelRegistry, AssetClient and OutcomePublisher. It consumes ProcessingCommand and produces ProcessingOutcome. Each command contains exactly one immutable ModelReference. ModelRegistry resolves that reference to a RestorationModel implementation; DnCNNAdapter and LightUNetAdapter realize the interface. Registry may cache loaded checkpoints in memory; no durable worker state. AssetClient and OutcomePublisher are ports; HTTPX/Pika adapters and consumer acknowledgement belong to T2.14. OutcomePublisher must confirm publication before consumer acknowledgement. DTO fields are conceptual, not final wire contracts (T2.13).

## Execution and invariants
Validate command; publish start; retrieve source through scoped Asset REST; apply orientation once, composite alpha over black, grayscale, bilinear resize 64×64, normalize [0,1]; resolve exact read-only checkpoint, run evaluation/inference mode on CPU by default; measure model execution duration in milliseconds; reject invalid shape/nonfinite output, clip, quantize and encode grayscale PNG. Register result idempotently by jobId and attemptNumber before success publication. Failure outcome contains safe error code and retryability, not a successful result ID. Success outcome contains result ID and duration, not error fields. Malformed commands follow DLQ policy. Confirm outcome before ack; redelivery is the same business attempt. Restoration owns retry scheduling and job state; Asset owns binaries and metadata. No direct object storage, database or public business REST access.

## Traceability
| Use case | Classes |
|---|---|
| IN-01 | InferenceProcessor, ImagePreprocessor, ImagePostprocessor, ModelRegistry, RestorationModel, adapters, ProcessingCommand, ModelReference |
| IN-02 | AssetClient |
| IN-03 | AssetClient, ImagePostprocessor |
| IN-04 | OutcomePublisher, ProcessingCommand |
| IN-05/06 | ProcessingOutcome, OutcomePublisher |

## Open decisions
Checkpoint mapping and preprocessing compatibility, exact message envelope, fencing, error taxonomy, adapter signatures and timeout behavior remain unverified or deferred. No implementation or runtime tests. Graphviz source is editable and renders SVG/PNG; no formal UML editor validation.


## Consolidated associations and proposed refinements
| Owner | Relationship | Multiplicity |
|---|---|---|
| Identity | User–Role | 0..* users per role; proposed 1..* roles per user |
| Identity | User–Session | 1 to 0..* |
| Identity | Session–RefreshToken | 1 to 0..*; initial token at login |
| Asset | Original–Result | 1 to 0..*; original has no source |
| Asset | Original–Reservation | 1 to 0..* |
| Restoration | ModelVersion–Job | 1 to 0..* |
| Restoration | Job–Attempt | 1 to 1..3 |
| Restoration | Manual retry lineage | 0..1 parent, 0..* children |
Outbox aggregateId is a logical reference, not mandatory FK. User_roles join table is not a domain entity.
- Proposed: at least one role per account; admin-only accounts valid. Absolute Session.expiresAt; lifetime and replay policy T2.12. FullName only editable provisionally.
- Unique normalized email, role name, token hash, reservation jobId, restored asset (jobId, attemptNumber), model (modelName, version), attempt (jobId, attemptNumber). At most one usable token per session; at least one active admin; exactly one available automatic default in normal configuration. Transactional enforcement pending.
- External references: Asset.ownerId and Restoration.userId to Identity; Asset.jobId and reservation.jobId to Restoration; Restoration.sourceAssetId/resultAssetId to Asset. No cross-database FK or joins.
- Inference has no persistent entities. Exact message wire types T2.13.
- Inbox, fencing, result visibility and reservation reconciliation remain open until T2.9–10. Physical SQL types, checks and indexes T2.11. No implementation or runtime validation.
