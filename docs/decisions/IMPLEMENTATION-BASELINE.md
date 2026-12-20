# MedRestore — Implementation Baseline

**P00.08 supplement:** [Edge-case decisions](EDGE-CASE-REGISTER.md) and [SQL constraint contract](SQL-CONSTRAINT-CONTRACT.md) resolve ambiguous implementation details. EC-07/10/13 remain conditional; original approval/requirement text below is preserved.

**Revision:** 1.0 · **Status:** design frozen by V01–V12; V10 conditionally approved · **Date:** 2026-12-07

**Audience:** project team, technical reviewer, coding agent. Read this file together with `IMPLEMENTATION-PLAN.md` before making changes to the codebase.

## 0. Authority, provenance and limitations

This is the consolidated implementation specification, not an implementation report. All twelve checkpoints have been approved by the user; eleven are unconditional design approvals and V10 remains conditional on technical verification. No implementation, runtime tests, diagram regeneration, migrations or remote repository changes are claimed here.

Sources directly inspected: `MedRestore-Sprint-01.zip`; `MedRestore-Sprints-01-02.zip` (active paths under `MedRestore-Design/MedRestore-Sprint-01/` and `MedRestore-Design/MedRestore-Sprint-02/`); the assignment `Taches Projet MS.pdf` (29 tasks); and the explicit V01–V12 approval conversation. In the larger archive, the main Sprint 2 document, scope rationalization, internal architecture, REST/event/data/use-case catalogues and consistency/traceability reports were read. The advanced Sprint 2 folder is non-authoritative. The ZIPs are design artifacts, not the actual code repository.

Precedence:
1. Explicit V01–V12 approved decisions, including conditional status and limitations.
2. This consolidated specification, interpreting those decisions with the active catalogues.
3. Active simplified Sprint 2 catalogues for details not superseded.
4. Sprint 1 requirements and business rules. Preserve all 40 FR and 26 NFR; do not silently narrow scope.
5. Archived advanced design only as notation/reference, never as a technical contract.

If a conflict is not resolved here, record it in `docs/decisions/OPEN-ISSUES.md`; do not invent a new requirement or architecture. Sections labeled **implementation clarification** propose precise ways to enforce approved invariants and must be reviewed in Phase 00 before dependent code is committed. Source files remain unchanged. Earlier V10 dependency version claims are retained as candidates, not independently verified here. GitHub `https://github.com/yassineamjad/medRestore_sai-2.git` was inaccessible (404 at the latest attempted access in the conversation). Obtain authorized clone/ZIP before changing existing code or asserting ML compatibility.

## 1. Decision record

| ID | Status | Frozen decision | Residual work |
|---|---|---|---|
| V01 | Approved | Four business services; Java/Spring + Python/PyTorch; REST + RabbitMQ; three owned PostgreSQL DBs; local Docker Compose | Reconcile architecture diagrams and justification |
| V02 | Approved | SeaweedFS, private S3-compatible storage, Asset-exclusive access | Pin working release after smoke test |
| V03 | Approved | Simplified MVP and documented distributed consistency limitations | Preserve scope; document manual repair |
| V04 | Approved | JWT RS256, sessions, opaque refresh, Argon2id, RBAC/ownership, bootstrap, rate limits | Implement and test |
| V05 | Approved | Secure PNG/JPEG intake; grayscale model-sized pipeline; automatic DnCNN/manual two-model selection | Verify checkpoint preprocessing |
| V06 | Approved | Temporary/persistent retention, reservation lock, cleanup | Concurrency and deletion tests |
| V07 | Approved | Jobs, three attempts, outbox, fencing, bounded delivery, recovery | Broker/timeout/fault tests |
| V08 | Approved | Twelve business/outbox tables, independent DBs, Flyway and locks | Exact DDL/types/constraints and tests |
| V09 | Approved | 20 public + 8 internal endpoints, eight messages, OpenAPI/AsyncAPI | Machine-readable contracts and interoperability tests |
| V10 | Conditional | Candidate stack, dependency management, model manifest and CPU-first reuse | Audit source, resolve versions, verify artifacts and licenses |
| V11 | Approved | Monorepo, Compose, five networks, Eureka, Config Server, optional observability, minimal CI | Build and test infrastructure |
| V12 | Approved | Correct diagrams, 66-requirement traceability, layered testing and phased delivery | Generate and validate artifacts; execute tests |

## 2. Product scope and actors

Academic experimental denoising application, not a clinical diagnostic tool or medical device. Existing project reportedly contains DnCNN (residual noise prediction) and LightUNet (encoder-decoder with skip connections), trained/evaluated using 64×64 MedMNIST grayscale images; the source archive reports 16 passing tests at an earlier assessment, not independently rerun. No clinical effectiveness claims. Use synthetic/anonymized images without patient identifiers, including text burned into pixels; stripping metadata is not anonymization.

Actors: visitor (registration/login, no stored role), `ROLE_USER` (own workspace, upload, restore, preview/download/delete, history), `ROLE_ADMIN` (accounts/roles/status only; no privileged image access). Roles may coexist; administrator-only accounts can manage their own profile but cannot use restoration features unless also assigned ROLE_USER. Public registration grants ROLE_USER only.

Core flow: register/login → upload PNG/JPEG and choose storage mode → submit automatic/manual restoration → poll job → compare original and model-sized result → preview/download → persistent history or temporary expiration. Multiple jobs per original, immutable model version per job. Original is never overwritten by restored data.

Excluded: DICOM, 3D, full-resolution or batch restoration, patient records, diagnosis, training, dynamic model deployment, email notification, job cancellation, clinical compliance claims, cloud hosting, Kubernetes, MFA/social login, separate audit/notification services, production HA and exactly-once delivery.

## 3. System architecture and rationale (V01–V03)

```mermaid
flowchart LR
  B[Browser] --> F[React / Nginx]
  F --> G[API Gateway]
  G --> I[Identity]
  G --> A[Asset]
  G --> R[Restoration]
  I --> ID[(identity_db)]
  A --> AD[(asset_db)]
  R --> RD[(restoration_db)]
  A --> S[(SeaweedFS S3)]
  R <-->|Internal REST| A
  R <-->|Events and commands| Q[RabbitMQ]
  A <-->|Events| Q
  Q <-->|Commands and outcomes| W[Inference Python]
  W -->|Binary REST| A
  C[Config Server] -.-> G & I & A & R
  E[Eureka] -.-> G & I & A & R
```

Logical overview, not formal UML/BPMN. Gateway also calls Identity for authoritative session checks. Inference has no public endpoint and no DB. Infrastructure is not counted as business services.

| Service | Owns | Does not own |
|---|---|---|
| Identity | Users, roles, sessions, refresh tokens, administration, signing | Images, jobs, AMQP business events |
| Asset | Original/result binary objects, metadata, ownership, reservations, expiration/deletion, asset outbox | Job state or ML execution |
| Restoration | Model catalogue, immutable version selection, jobs, attempts, history, retries, result authority, outbox | Image bytes, accounts |
| Inference | Model artifacts, preprocessing, model execution, postprocessing, AMQP outcomes | Persistent DB, public API, direct S3 access |

Why: four cohesive domains avoid both a coupled monolith and excessive service fragmentation. Java demonstrates course concepts, Python reuses existing ML. PostgreSQL provides transactions and constraints; separate DBs/users in one container provide logical isolation with an accepted shared failure domain. S3 keeps binary storage out of SQL. RabbitMQ suits work queues and asynchronous events; Kafka/gRPC unnecessary. Eureka and Config Server demonstrate discovery/configuration. Compose is simpler than Kubernetes for a local lab. Custom Identity demonstrates Spring Security without a full OAuth authorization server or Keycloak. CPU-first avoids GPU requirement.

Simplifications: one inference worker, one outbox publisher per owning service, one current attempt, fixed deadline, simple refresh rotation, basic indexes. No leases, separate execution UUID, claim API, inbox tables, durable submission intents, automated cross-service compensation, Redis/distributed locks, comprehensive orphan reconciliation or strict token-family replay detection. Duplicate computation and temporary orphan artifacts are accepted; duplicate *visible* results are not.

## 4. Technology baseline (V10 conditional)

| Area | Approved candidate / constraint |
|---|---|
| Java | 21 LTS, Eclipse Temurin; Maven Wrapper 3.9.x candidate |
| Spring | Boot 4.1.3, Cloud 2025.1.5, springdoc 3.2.1 candidates; confirm official compatibility and resolvability before pinning |
| Java dependency management | Parent POM with Boot/Cloud BOM; managed Hibernate, Security, Flyway, Resilience4j and Testcontainers; pin AWS SDK v2 BOM and other unmanaged versions |
| DB/broker | PostgreSQL 17 (17.12 candidate); RabbitMQ 4.3.6 candidate, quorum queues; verify exact tags/digests and broker behavior |
| Object storage | `chrislusf/seaweedfs` tested pin, S3 endpoint `http://seaweedfs:8333`; AWS SDK Java v2 |
| Python | Python 3.11 candidate; compatible CPU PyTorch, NumPy, Pillow, Pika, HTTPX, Pydantic, FastAPI/Uvicorn, prometheus-client, Pytest; exact lock conditional |
| Frontend | Node 24 LTS, React 19, TypeScript 5.9 candidate, Vite, TanStack Query 5, React Router 7, npm, Fetch, Vitest/RTL |
| Infra/metrics | Docker Compose V2; Nginx; Prometheus 3.x, Grafana compatible stable, Jaeger 2.x; pinned releases/digests |
| Tests | JUnit Jupiter (use version managed by validated Boot BOM), Mockito, MockMvc, WebTestClient, Testcontainers, Bruno CLI, Playwright, k6 |

Six Java apps: Identity, Asset, Restoration, Gateway, Discovery, Config. Business apps use Spring MVC, security/resource server, Bean Validation, JPA, PostgreSQL, Flyway (include required DB-specific module), Actuator, Eureka/Config clients and OpenAPI. Asset/Restoration use AMQP and CircuitBreaker; Asset uses S3; Identity uses Argon2id support (Bouncy Castle if required). Gateway uses its compatible Spring Cloud runtime and load-balancer; do not mix incompatible MVC/reactive stacks. No snapshots, no floating `latest`. Pin Maven wrapper, npm lock (`npm ci`), fully pinned Python requirements lock and image versions/digests. Preserve verified versions in a version manifest and record compatibility evidence. Do not bypass BOM compatibility checks to force a candidate version.

## 5. Security (V04)

- Normalize email (trim/lowercase, max 254, syntax); unique normalized DB value; full name trim/nonblank max 150. Password 12–128 Unicode code points, no trimming/composition rules; login accepts nonempty up to 128. Argon2id with calibrated settings and test cost override. Duplicate registration 409; no auto-login; generic login/refresh failure messages.
- Access token RS256, RSA 2048 bits, issuer `medrestore-identity`, audience `medrestore-api`, claims `iss,aud,sub,sid,roles,iat,exp,jti`, max 900s and capped by session expiry. Access token in browser memory only. Identity signs; Gateway and validating services use mounted public key. Validate signature, algorithm, issuer, audience, expiry and required claims.
- Session lifetime 7 days absolute. Random opaque refresh token; only hash stored, one current token per session, atomically rotate under lock. Old hashes rejected, no family replay tracking; ambiguous refresh requires fresh login. Do not blindly retry POSTs.
- `medrestore_refresh`: HttpOnly, Secure, SameSite=Lax, host-only, Path=/api/auth. `medrestore_csrf`: readable, Secure, SameSite=Lax, host-only, Path=/; signed double-submit bound to session; refresh/logout require header matching cookie plus exact trusted Origin. Login/register JSON and trusted Origin for browser routes; reject missing/untrusted Origin on browser auth routes. Rotate both cookies at refresh, clear with same scope, expire no later than session. Auth responses `Cache-Control: no-store`. HTTPS by default; explicit loopback HTTP exception for synthetic-data development only, with dev-only cookie adjustment. Same-origin UI and API; no wildcard credentialed CORS.
- Protected request: Gateway validates JWT → calls Identity session validation with scoped token and bearer JWT → verifies session, user active and roles matching current roles → forwards JWT → target validates and enforces role/owner. Identity unavailable: fail closed 503, not logout. Services not reachable from browser directly; internal endpoints authenticate scoped service credentials. Owner ID for public operations comes from authenticated principal, never client-supplied body. Missing or non-owned assets/jobs return 404; insufficient roles 403. Admin has no implicit access to images.
- Actual account status/role change atomically revokes all target sessions; no-op desired-state update returns 200 without revocation. Logout revokes its session. No self-suspension or self-role mutation; preserve at least one role per user and one active admin. Serialize admin operations with advisory lock and revalidate actor within transaction; bootstrap uses same serialization. Reactivation requires fresh login.
- First admin bootstrapped from `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME` only when no admin exists; do not overwrite or silently promote existing account; no default password; fail safely if required bootstrap input missing. Once initialized, restart must not reset credentials.
- Internal credentials: high-entropy separate `X-Service-Token`, constant-time validation, scoped endpoints per caller (Gateway session check; Restoration metadata/reserve/release; Inference content/results; Asset official-result authorization). Do not expose them to browser or in events. Separate DB/broker/S3 credentials; TLS outside local private lab.

| Rate limit | Threshold |
|---|---|
| Login failures by normalized email | 5 / 15 minutes |
| Login requests by IP | 30 / minute |
| Register by IP | 5 / hour |
| Refresh by IP | 20 / minute |

Bounded in-memory counters with expiration; reset on restart accepted. 429 and `Retry-After`; do not trust arbitrary forwarded IP headers; trust only configured proxy. Never log credentials, raw refresh/access tokens, CSRF secrets or image bytes.

## 6. Asset ingestion, processing and storage (V02, V05, V06)

Asset exclusively owns S3. One private bucket or private namespace, generated immutable object keys, no public URLs or host S3 port. Java ImageIO (candidate) plus signatures and successful decoding. Validate actual PNG/JPEG, exactly one frame, 10,000,000 bytes max, width/height ≤4096, total pixels ≤16,000,000 using safe arithmetic before full decode; reject malformed/disguised/animated images. Allow grayscale/RGB/RGBA. Reject unsupported 415, corrupt 400, excessive bytes/dimensions 413. Limit multipart overhead at proxy/Gateway so valid 10 MB file can pass. Sanitize metadata without resizing original; stored original remains distinct from results (not necessarily byte-identical). Preview/download actual MIME and generated filename; no-store. Confirm private upload/read/delete and persistence in SeaweedFS smoke test.

Inference adapter: fetch reserved source over REST → correct orientation exactly once → composite transparency on black → grayscale → bilinear resize to checkpoint training dimensions → normalize [0,1] → select pinned model → CPU `eval()` and `torch.inference_mode()` → verify shape/finite values → clip/encode grayscale PNG. Do not silently change resize/normalization or residual-noise logic; compare with existing `restore()` after repository access. **Implementation clarification:** since metadata is stripped by Asset, apply EXIF orientation before stripping or preserve a trusted orientation value for the adapter; choose one in Phase 00/01 (no extra table required). Test rotated JPEG end-to-end and document actual stored dimensions. Avoid double preprocessing if existing model wrapper already handles it.

AUTOMATIC chooses configured available default DNCNN; MANUAL selects DNCNN/LIGHT_UNET. Model version pinned at submission; no runtime substitution on retry. Both models verified against manifest and database seed. Model manifest records API name, exact version, path, SHA-256, default; verify provenance/license, architecture and trusted weights, CPU load and smoke inference. Prefer trusted state dicts with `weights_only=True`, `map_location=cpu` where compatible; do not deserialize untrusted pickles. Mount weights read-only; worker unready if required weights unavailable. Record reported prior metrics separately from new benchmarks.

| Lifecycle | Rule |
|---|---|
| TEMPORARY original unused | expires_at = upload +24h |
| TEMPORARY original reserved | block deletion/expiry while any reservation exists |
| Terminal job (success/failure) | original expiry = max(existing, terminalAt+24h); release reservation atomically |
| Official temporary result | expires at job completion +24h (effective expiry from official completedAt even if terminal event delayed) |
| PERSISTENT original/result | expires_at NULL; retain until user deletion; no automatic expiration |
| Workspace/history | persistent originals / persistent jobs only; temporary IDs accessible to owner until asset expiry; job status independent of files |

Reserve source before durable job commit, keyed by job ID; acquire/delete serialized on original asset row, multiple reservations allowed. Same acquire with same job/source returns existing reservation, conflicting association 409. Active reservation required for worker content/result registration. Worker result inherits source owner/mode; unique `(job_id,attempt_number)`; existing result returned unchanged. Reservation release on terminal event uses source lock; duplicate event with no reservation no-op, no extension of deadline. Best-effort release after *confirmed* rollback only when no in-flight acquire; never release after ambiguous submission based solely on 404.

Asset status AVAILABLE → DELETING → DELETED. Only available and not effectively expired assets can be publicly read; restored access also checks official result authority via Restoration. Manual deletion with reservation 409; expiration skip; no SQL cascade. Deleting original schedules associated results for removal; deleting result preserves source. Mark DELETING durably, remove S3 object, confirm absence, then commit DELETED + lifecycle event in one DB transaction. Retain metadata and job terminal status; flags track missing bytes. Spring `@Scheduled` every 5 min handles expiration and retry of failed deletes. Job history persists independently of S3 availability. **Implementation clarification:** define expiry/reconciliation for non-official per-attempt result rows and objects (including stale attempts); do not expose them, do not claim comprehensive auto-cleanup. Operator repair accepted under V03.

## 7. Job state machine and reliability (V07)

Job statuses PENDING, PROCESSING, COMPLETED, FAILED. Attempts PENDING, PROCESSING, SUCCEEDED, FAILED. Submission verifies owner/source/storage/model, reserves with generated job ID, commits job + attempt 1 + request outbox in one DB transaction, returns 202 + Location without waiting for broker/inference. No automatic POST retry. Ambiguous commit may return 503 with job ID if known; client reconciles, not blindly resubmits. Remote calls never inside locked DB transaction.

```mermaid
stateDiagram-v2
  [*] --> PENDING
  PENDING --> PROCESSING: InferenceStarted
  PENDING --> COMPLETED: eligible success before started
  PENDING --> FAILED: permanent failure
  PROCESSING --> COMPLETED: eligible success
  PROCESSING --> FAILED: permanent or exhausted
  PROCESSING --> PENDING: transient retry
  PENDING --> PENDING: transient retry before started
  COMPLETED --> [*]
  FAILED --> [*]
```

- Maximum 3 business attempts total: first + two retries; delays 5s, then 15s, via restoration outbox `available_at`. Job and current attempt transitions under job row lock. Pending queue wait does not count against processing deadline. `InferenceStarted` sets PROCESSING and `started_at` once; valid success may arrive first. Define exact eligibility/deadline comparisons in Phase 00; reject outcomes after deadline/current attempt closed. Recovery scheduler every 10s closes PROCESSING attempts older than 60s and schedules next attempt or final failure. Inference uses bounded deadline-aware binary transfers and computation; no worker leases. Clarify clock/timestamp semantics and handling of a delayed Started event in contract tests; do not represent this as hard real-time enforcement.
- Transient: `ASSET_TIMEOUT`, `STORAGE_UNAVAILABLE`, `PROCESSING_TIMEOUT`. Permanent: `INVALID_IMAGE`, `UNSUPPORTED_MODEL`, `CHECKPOINT_NOT_FOUND`, `SOURCE_DELETED`, `INVALID_MODEL_OUTPUT`. Restoration checks classification; mismatched/unknown malformed payload handled explicitly, not blindly retried. Permanent failure or exhausted budget produces FAILED and terminal event; success requires official result ID/duration. Terminal job fields immutable except availability flags.
- Manual retry: owned FAILED job with retryable final attempt, available source and original pinned model; creates new job with same owner/source/version/mode, `retry_of_job_id`, fresh budget. Parent remains unchanged. Retry eligibility returned to client is advisory, recheck at submission.
- Outbox on Asset/Restoration: write business state and event atomically; one scheduled publisher per service, 1s configurable poll, eligible records only, capped backoff, preserve eventId; mark published only after positive confirm and no mandatory return. Crash after publish before marker may duplicate delivery. Do not hold business locks during broker I/O. Worker confirms Started before compute and outcome before ACK. Consumer ACK after successful committed transition. Stale/duplicate well-formed outcomes are acknowledged no-ops. Use job lock and attempt-number fence; one immutable result per attempt plus official result check prevents duplicate visibility, not duplicate execution.
- RabbitMQ: durable topic `medrestore.exchange`; three durable quorum queues `inference.jobs`, `restoration.events`, `asset.events`; durable `medrestore.dlx` with routing key `dead` → `medrestore.dlq`; persistent messages, mandatory routing, confirms, manual ACK, prefetch 1. One broker node. Broker deliveries distinct from business attempts. Configure/test poison-message bound of three total failed deliveries against pinned RabbitMQ version. For 4.3 candidate use `basic.reject(requeue=true)` for counted transient failure, reject without requeue for malformed messages; verify exact counting/off-by-one and client semantics. Do not assume basic.nack requeue counts. DLQ does not automatically fail job, no blind replay. Use scoped vhost users/permissions.
- Recovery: broker outage leaves PENDING in durable outbox; worker stopped leaves queued jobs; crash before ACK redelivers same attempt; duplicate/late outcome no-op; timeout advances attempt; stuck PENDING operator inspect/republish same eligible attempt; orphan reservation/object manual review with submitters stopped. Shared PostgreSQL failure affects all three DBs; Identity failure denies protected requests. At-least-once delivery subject to configured durability and tested failures, no HA or exactly-once guarantee.

**Implementation clarifications for Phase 00:** Asset result registration must not be treated as job completion; official check must validate job/result/owner and available state, and expired temporary results cannot be served. Define race policy when terminal job commit and Asset deletion event interleave (availability flags monotonic false for a deleted ID; prevent success resetting a known deletion; if unresolved, fail closed on public asset read and document accepted crash window). Define idempotent expiry/deletion reason codes and a safe retry scheduling approach without new tables. No automatic orphan cleanup beyond approved lifecycle. Review worker heartbeat/timeout behavior under CPU load (separate monitoring HTTP; keep Pika I/O responsive while inference runs; ACK on channel thread). These clarify implementation constraints rather than expand business scope.

## 8. Database contract (V08)

Three PostgreSQL 17 databases in one container, three distinct DB users, no cross-DB FK/joins. Each service owns its Flyway migrations; Hibernate `ddl-auto: validate`, `open-in-view: false`. Use UUID, TIMESTAMPTZ/Instant UTC, VARCHAR for text except TEXT hashes/object keys, BIGINT/Long sizes/durations, INTEGER dimensions/attempts, BOOLEAN flags, JSONB event envelope (JsonNode), enum VARCHAR+CHECK / `EnumType.STRING`. All unmarked columns required, `?` nullable; ext = external UUID. Exact DDL, column lengths and constraint naming to be generated and tested in plan; not yet executed.

| DB | Table | Columns |
|---|---|---|
| identity_db | users | id PK, email UQ, full_name, password_hash, status, created_at |
| | roles | id PK, name UQ |
| | user_roles | user_id PK/FK, role_id PK/FK (composite PK) |
| | sessions | id PK, user_id FK, expires_at, revoked_at? |
| | refresh_tokens | id PK, session_id FK UQ, token_hash UQ, expires_at |
| asset_db | image_assets | id PK, owner_id ext, source_asset_id FK?, type, storage_mode, object_key UQ, content_type, size, width, height, status, created_at, expires_at?, job_id ext?, attempt_number?, deletion_reason? |
| | asset_reservations | job_id PK ext, asset_id FK, created_at |
| | outbox_messages | event_id PK, routing_key, payload, created_at, published_at? |
| restoration_db | model_versions | id PK, model_name, version, available, default_model |
| | restoration_jobs | id PK, user_id ext, source_asset_id ext, result_asset_id ext?, model_version_id FK, source_storage_mode, mode, status, attempt_count, source_available, result_available, inference_duration_ms?, failure_reason?, created_at, completed_at?, retry_of_job_id FK? |
| | processing_attempts | id PK, job_id FK, attempt_number, status, eligible_at, started_at?, finished_at?, error_code?, retryable? |
| | outbox_messages | event_id PK, routing_key, payload, created_at, available_at, published_at? |

Total: 5 + 3 + 4 = 12 business/outbox tables (Flyway history tables are infrastructure and excluded). Inference stateless.

Constraints: normalized email unique; only ACTIVE/SUSPENDED; only ROLE_USER/ROLE_ADMIN; one current refresh per session; last active admin and role invariant transactionally guarded. Asset type ORIGINAL/RESTORED; storage TEMPORARY/PERSISTENT; status AVAILABLE/DELETING/DELETED; original has no source/job/attempt, result requires all three and grayscale PNG within image limits; positive sizes/dimensions; result uniqueness per job/attempt; persistent expiry null; source owner/mode inherited; immutable keys; no cascade. Model `(model_name,version)` unique; one available default and one selectable version per family via configuration/seed; canonical name `DNCNN` or `LIGHT_UNET` (V09 resolves display-name vs API ambiguity). Job mode AUTOMATIC/MANUAL, states as §7; attempt 1–3, unique job/number, one current nonterminal attempt via job lock; completed requires result ID, duration nonnegative and terminal timestamp; FAILED requires reason and terminal timestamp. Retry parent same owner/source/version/mode. No cross-service JPA relationships. Availability flags separate from terminal status. Consider CHECK constraints for compatible state/null combinations and nonnegative sizes/durations; use explicit service rules for cross-row conditions.

Indexes: sessions(user_id); image_assets(owner_id,created_at), expires_at, consider source_asset_id for cascade lookup as implementation detail; asset_reservations(asset_id); restoration_jobs(user_id,created_at), source_asset_id, result_asset_id; processing_attempts(job_id) only if not already covered by unique composite index; unpublished outbox partial index, include available_at for Restoration. Avoid redundant indexes. Lock session for refresh; serialize admin changes; lock original for reserve/delete/release; lock job for transitions/retries. Establish consistent lock ordering and do not hold locks over network I/O.

Flyway files: Identity `V1__create_identity_schema.sql`, `V2__seed_roles.sql`; Asset `V1__create_asset_schema.sql`; Restoration `V1__create_restoration_schema.sql`, `V2__seed_model_versions.sql` after actual manifest verified (or explicitly stage seed until verification; no fictitious checkpoint versions). Never edit applied migrations; add forward migrations.

## 9. REST contracts (V09)

Public prefix `/api` stripped at Gateway; explicit allowlisted routes, no discovery auto-exposure. 20 public endpoints, 8 internal custom endpoints including worker health; Actuator/metrics excluded from count. JSON camelCase, UUID strings, UTC ISO-8601 timestamps, reject unknown request fields. Public endpoints use authenticated principal except public/refresh routes; asset/job routes require ROLE_USER and ownership. PageResponse `items,page,size,totalElements,totalPages`; zero-based, default 20 max100, stable `createdAt DESC,id DESC`. GET safe; desired-state PATCH repeatable; no blind POST retries. Authorization and dependency errors apply to all relevant routes.

### 9.1 Identity (9 public)

| Method and path | Input | Success | Other errors |
|---|---|---|---|
| POST /api/auth/register | email,password,fullName | 201 UserResponse | 400,409,429,503 |
| POST /api/auth/login | email,password | 200 TokenResponse + cookies | 400,401,403,429,503 |
| POST /api/auth/refresh | refresh cookie + CSRF, no body | 200 TokenResponse + rotated cookies | 401,403,429,503 |
| POST /api/auth/logout | bearer + CSRF, no body | 204 clear cookies | 401,403,503 |
| GET /api/users/me | bearer | 200 UserResponse | 401,503 |
| PATCH /api/users/me | fullName | 200 UserResponse | 400,401,503 |
| GET /api/admin/users | page,size | 200 PageResponse<UserResponse> | 400,401,403,503 |
| PATCH /api/admin/users/{id}/status | status ACTIVE/SUSPENDED | 200 UserResponse | 400,401,403,404,409,503 |
| PATCH /api/admin/users/{id}/roles | nonempty unique roles array | 200 UserResponse | 400,401,403,404,409,503 |

UserResponse: `id,email,fullName,status,roles,createdAt`. TokenResponse: `accessToken,tokenType=Bearer,expiresIn` seconds ≤900 and remaining session. Admin endpoints ROLE_ADMIN. No hashes, secrets, or refresh token in JSON.

### 9.2 Asset (6 public)

| Method and path | Input | Success | Other errors |
|---|---|---|---|
| POST /api/assets | multipart file,storageMode | 201 AssetResponse | 400,413,415,503 |
| GET /api/assets | page,size | 200 PageResponse<AssetResponse> | 400,503 |
| GET /api/assets/{id} | none | 200 AssetResponse | 404,503 |
| GET /api/assets/{id}/preview | none | 200 binary inline | 404,503 |
| GET /api/assets/{id}/download | none | 200 binary attachment | 404,503 |
| DELETE /api/assets/{id} | none | 202 DeletionResponse or 204 | 404,409,503 |

AssetResponse: `id,type,storageMode,contentType,size,width,height,status,sourceAssetId?,jobId?,createdAt,expiresAt?`. DeletionResponse `id,status=DELETING`. List persistent originals only. All metadata and binary access verify owner, lifecycle and official result (if restored). 202 when deleting asynchronously; 204 after deletion already confirmed where repeat operation is authorized; define repeat behavior in OpenAPI consistent with no ownership leak. Private caching disabled.

### 9.3 Restoration (5 public)

| Method and path | Input | Success | Other errors |
|---|---|---|---|
| POST /api/restorations | sourceAssetId,mode,model? | 202 JobAcceptedResponse + Location | 400,404,409,503 |
| GET /api/restorations | page,size | 200 PageResponse<JobResponse> | 400,503 |
| GET /api/restorations/{jobId} | none | 200 JobResponse | 404,503 |
| POST /api/restorations/{jobId}/retry | none | 202 JobAcceptedResponse + Location | 404,409,503 |
| GET /api/models | none | 200 ModelListResponse | 503 |

JobAcceptedResponse: `jobId,status=PENDING,attemptCount=1,retryOfJobId?`. JobResponse: `jobId,sourceAssetId,resultAssetId?,sourceStorageMode,mode,model{name,version},status,attemptCount,sourceAvailable,resultAvailable,inferenceDurationMs?,failureReason?,retryEligible,retryOfJobId?,createdAt,completedAt?`. ModelListResponse `items[{id,name,version,defaultModel}]`. AUTOMATIC omits model; MANUAL requires canonical model name. List only persistent history, direct status by owned job ID. Poll 2s until terminal, backoff on transient failures; no POST resubmission. Availability/retry flags advisory; actual actions revalidate. 202 follows durable commit; location uses public job URL.

### 9.4 Private endpoints (8)

| Method and path | Caller / Input | Success | Other errors |
|---|---|---|---|
| POST /internal/auth/session/validate | Gateway; bearer + scoped service token | 200 SessionValidationResponse | 401,403,503 |
| GET /internal/assets/{id} | Restoration; ownerId query | 200 SourceResponse | 404,409,503 |
| POST /internal/assets/{id}/reservations | Restoration; jobId,ownerId | 201/200 ReservationResponse | 404,409,503 |
| DELETE /internal/assets/{id}/reservations/{jobId} | Restoration; no body | 204 | 409,503 |
| GET /internal/assets/{id}/content | Inference; jobId query | 200 binary | 404,409,503 |
| POST /internal/assets/results | Inference; multipart file,sourceAssetId,jobId,attemptNumber | 201/200 ResultResponse | 400,404,409,413,415,503 |
| GET /internal/restorations/{jobId}/result-authorization | Asset; ownerId,resultAssetId query | 200 OfficialResultResponse | 404,503 |
| GET /health | Internal worker probe | 200/503 HealthResponse | 503 |

All internal business calls require scoped service credential; invalid 401/wrong scope 403. SessionValidationResponse `userId,sessionId,roles,expiresAt`. SourceResponse AssetResponse + ownerId. ReservationResponse `jobId,assetId,createdAt,storageMode`. ResultResponse `resultAssetId,sourceAssetId,jobId,attemptNumber`. OfficialResultResponse `jobId,resultAssetId,completedAt,sourceStorageMode`. HealthResponse `status=UP/DOWN,workerReady` (private HTTP health, process responds when broker down, 503 when worker unready). Health/metrics must never be publicly routed. Internal operations enforce job/source binding and reservation; same per-attempt result no overwrite. No Identity AMQP events.

### 9.5 Common errors and documentation

RFC 9457 style `application/problem+json`: `type=about:blank,title,status,detail,instance,code,traceId`, optional `errors:[{field,message}]`. No raw rejected secrets or stack traces. 400 validation, 401 authentication (`WWW-Authenticate: Bearer` on protected bearer routes), 403 role/scope/CSRF, 404 missing/not owned/not available, 409 state conflict, 413 size/dimensions, 415 format, 429 throttling + Retry-After, 503 dependency failure including authoritative session timeout, 504 other upstream timeout. Gateway preserves errors and maps transport failures consistently. Identity catalogue codes: VALIDATION_ERROR, EMAIL_ALREADY_EXISTS, INVALID_CREDENTIALS, INVALID_SESSION, INVALID_REFRESH_TOKEN, CSRF_INVALID, FORBIDDEN, USER_NOT_FOUND, LAST_ACTIVE_ADMIN, DEPENDENCY_UNAVAILABLE. Add canonical rate-limit, asset, job and upstream error codes in Phase 00; don't create incompatible ad-hoc codes. Example asset conflict `ASSET_IN_USE`.

Internal connection 2s, normal read 10s, binary transfer deadline 30s (within remaining processing deadline). Selective Resilience4j circuit breakers on Java dependencies; no fallback to authorization success. Do not retry public mutations or ambiguous reserve/result calls indiscriminately; idempotent internal repeat must preserve identity and outcome.

Create `docs/contracts/openapi/{identity-service,asset-service,restoration-service,inference-service}.yaml`, `docs/contracts/asyncapi/medrestore-events.yaml`, JSON schemas under `docs/contracts/schemas/`. Document security, cookies, validation, nullable/optional fields, paging, all statuses, content types and headers. Validate in CI; contract tests enforce Java/Python compatibility.

## 10. RabbitMQ contracts (V09)

Envelope: `eventId` UUID (stable on retransmission), `schemaVersion=1`, `occurredAt` UTC timestamp, `correlationId` UUID, `payload` object. Optional `traceparent` header; preserve correlation across job and events. No images/JWTs/secrets in messages. All IDs UUID; attempt 1–3; duration nonnegative integer ms; retryable boolean; timestamps UTC; model canonical DNCNN/LIGHT_UNET; version nonblank. `RestorationRequested` is a command, the remaining seven are events.

| Name / routing key | Producer → consumer | Payload (required) |
|---|---|---|
| RestorationRequested / restoration.requested | Restoration → Inference | jobId,sourceAssetId,model,modelVersion,attemptNumber |
| InferenceStarted / inference.started | Inference → Restoration | jobId,attemptNumber |
| InferenceSucceeded / inference.succeeded | Inference → Restoration | jobId,attemptNumber,resultAssetId,inferenceDurationMs |
| InferenceFailed / inference.failed | Inference → Restoration | jobId,attemptNumber,errorCode,retryable |
| RestorationCompleted / restoration.completed | Restoration → Asset | jobId,sourceAssetId,resultAssetId,terminalAt |
| RestorationFailed / restoration.failed | Restoration → Asset | jobId,sourceAssetId,errorCode,terminalAt |
| AssetDeleted / asset.deleted | Asset → Restoration | assetId,reason,deletedAt |
| AssetExpired / asset.expired | Asset → Restoration | assetId,reason,deletedAt |

| Queue | Bindings |
|---|---|
| inference.jobs | restoration.requested |
| restoration.events | inference.*; asset.deleted; asset.expired |
| asset.events | restoration.completed; restoration.failed |
| medrestore.dlq | dead on medrestore.dlx |

Terminal Asset handlers lock source and release only existing reservations; update retention atomically; duplicates no-op. Deletion/expiration events update matching job availability flags, never terminal status. Use `terminalAt` instead of consumption time for retention. Routing/ACK/confirm rules in §7. Example envelope:

```json
{
  "eventId": "11111111-1111-4111-8111-111111111111",
  "schemaVersion": 1,
  "occurredAt": "2026-12-07T10:00:00Z",
  "correlationId": "22222222-2222-4222-8222-222222222222",
  "payload": {
    "jobId": "33333333-3333-4333-8333-333333333333",
    "attemptNumber": 1,
    "errorCode": "ASSET_TIMEOUT",
    "retryable": true
  }
}
```

Routing key `inference.failed` supplied as AMQP metadata, not another payload field. Example values not actual project records.

## 11. Internal application architecture

Java: controller → application service → repository → entity; DTO + mapper at boundary, Bean Validation, exception handler, Spring Security, configuration. Transactions in application service, no remote I/O under locks. Package names decided in scaffold; no shared domain/entity JAR across services.

| Service | Main components (source internal architecture) |
|---|---|
| Identity | AuthController, UserController, AdminController, SessionValidator, AuthService, UserService, AdminService, UserRepository, SessionRepository, RefreshTokenRepository, RoleRepository, JwtSigner |
| Asset | AssetController, InternalAssetController, AssetService, ReservationService, RetentionScheduler, AssetRepository, ReservationRepository, OutboxRepository, StorageClient, RestorationClient, TerminalEventConsumer, OutboxPublisher |
| Restoration | RestorationController, ModelController, InternalRestorationController, JobService, RetryService, ModelService, RecoveryScheduler, JobRepository, AttemptRepository, ModelRepository, OutboxRepository, AssetClient, OutcomeConsumer, AssetEventConsumer, OutboxPublisher |
| Inference | consumer, processor, preprocessing, model_registry, postprocessing, asset_client, outcome_publisher, health, config; Pydantic, HTTPX, Pika, PyTorch; separate HTTP monitoring from worker; no JPA/repository |

Frontend: React SPA using Router, TanStack Query, native Fetch. Auth state in memory; cookies managed by browser; guarded routes and roles (server remains authoritative); one in-flight refresh per browser context, no blind refresh retry. Workspace, upload, model selection, job status, original/result comparison, persistent history, profile/admin. Display result dimensions from Asset metadata. Binary URLs fetched with bearer authorization (e.g. blob URLs, revoke when unused); no token in query string/localStorage. Display dependency outage without forced logout on 503. Use safe user-facing error messages; don't auto-submit mutations twice.

## 12. Deployment & repository (V11)

```text
medrestore/
  services/{identity-service,asset-service,restoration-service,inference-service}/
  gateway/
  infrastructure/{discovery-server,config-server,postgres,rabbitmq,seaweedfs,observability}/
  config-repo/{application.yml,identity-service.yml,asset-service.yml,restoration-service.yml,api-gateway.yml}
  frontend/
  docs/{design,contracts,decisions}/
  tests/{e2e,fixtures,smoke}/
  .github/workflows/
  pom.xml  mvnw  mvnw.cmd  .mvn/
  compose.yaml  compose.dev.yaml  .env.example  .gitignore  README.md
```

Preserve existing Git history and Python code, models, tests. Do not reorganize unknown repository blindly; use migration branch after audit, inventory untracked/ignored/LFS assets. Keep archived design separately marked non-authoritative. One root Maven parent; independent Dockerfiles, no shared DB tables, no common domain jar. Docker Compose standard + development overrides.

| Container | Internal port | Host exposure |
|---|---|---|
| frontend (Nginx static + API proxy) | 80/443 | 8443 HTTPS, local demo; explicit dev loopback HTTP only |
| api-gateway | 8080 | none default |
| identity-service | 8080 | none |
| asset-service | 8080 | none |
| restoration-service | 8080 | none |
| inference-service | 8000 | none |
| discovery-server | 8761 | optional 127.0.0.1:8761 |
| config-server | 8888 | none |
| postgres | 5432 | none |
| rabbitmq | 5672,15672 | optional loopback management 15672 |
| seaweedfs | 8333 | none |
| prometheus | 9090 | optional loopback 9090 |
| grafana | 3000 | optional loopback 3000 |
| jaeger | 16686,4318 | optional loopback 16686 (OTLP internal) |

10 core backend containers, 11 full application, 14 with optional `observability` profile. Any initialization jobs should be transient and not count as steady-state containers. Five networks: edge (frontend/Gateway), service (Gateway, Identity, Asset, Restoration, Inference, Eureka, Config), database (three DB owners/PostgreSQL), messaging (Asset, Restoration, Inference/RabbitMQ), storage (Asset/SeaweedFS). Observability joins necessary networks only. Network isolation supplements scoped credentials. Default host binding should be loopback for local demo; no direct public business/management endpoints.

Gateway explicit `lb://identity-service`, `lb://asset-service`, `lb://restoration-service` allowlisted public paths; StripPrefix=1. Java-to-Java calls use Eureka/load-balanced RestClient, Python-to-Asset uses Docker DNS/HTTPX, infrastructure uses DNS. Config Server native filesystem mode with read-only `config-repo`; no remote Git config/Vault/dynamic refresh. Local bootstrap config knows Eureka/Config DNS. Shared policy settings via Config Server; Python via env/model manifest. Fail fast on missing mandatory configuration; distinguish liveness from readiness. Config server never distributes private signing key or plaintext passwords. Gateway/Nginx same origin; dev Vite proxy possible via explicitly loopback exposed Gateway.

Secrets: `.env.example` with names and no real values; generate `.env` locally, gitignore and restrict permissions. Required variables include `POSTGRES_ADMIN_PASSWORD`, `IDENTITY_DB_PASSWORD`, `ASSET_DB_PASSWORD`, `RESTORATION_DB_PASSWORD`, `RABBITMQ_ADMIN_PASSWORD`, `RABBITMQ_ASSET_PASSWORD`, `RABBITMQ_RESTORATION_PASSWORD`, `RABBITMQ_INFERENCE_PASSWORD`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `GATEWAY_SERVICE_TOKEN`, `RESTORATION_SERVICE_TOKEN`, `ASSET_SERVICE_TOKEN`, `INFERENCE_SERVICE_TOKEN`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME`; define additional CSRF signing secret and usernames/TLS paths explicitly at scaffold as needed (not new services). Mount private RSA key Identity only, public key validators, model manifest/weights read-only. Inject credentials only into required services; never commit secrets or log them. Initial bootstrap may need credentials removed from running environment after first creation, document process.

Initialization: PostgreSQL first volume creates three DBs and least-privilege roles; Flyway owns schema updates. Seed Identity roles, bootstrap admin; broker vhost/users/permissions/topology; SeaweedFS authenticated private bucket using pinned release mechanism; seed real model versions; verify hashes/load models. Init idempotent across restart; changing DB init script does not affect existing volumes automatically. Persistent named volumes `postgres-data,rabbitmq-data,seaweedfs-data` (+ `grafana-data,prometheus-data` optional). No `down -v` except deliberate reset of disposable lab.

Startup: data infra + Cloud infra → business apps → gateway/frontend, but do not gate Restoration readiness on broker/worker availability after valid initial configuration. Check `pg_isready`, broker health, authenticated S3 readiness, Actuator, Config retrieval, worker `/health`, frontend HTTP. Distinguish readiness/dependency status and process liveness. Restoration can accept jobs while RabbitMQ unavailable; outbox reconnects. Fail closed for authentication dependency failures.

Commands:

```sh
docker compose up -d --build
docker compose -f compose.yaml -f compose.dev.yaml up -d --build
docker compose --profile observability up -d --build
docker compose ps
docker compose logs -f restoration-service
docker compose stop inference-service
docker compose start inference-service
docker compose down
```

## 13. Observability, CI and quality gates (V11–V12)

Actuator/Micrometer, Python prometheus-client, OpenTelemetry across HTTP/AMQP, correlation IDs and traceparent, Prometheus/Grafana/Jaeger profile. Metrics: app health, job counts/status/failures, inference duration, queue depth and DLQ if instrumented. Trace through gateway, source checks, outbox publish, worker, result registration, outcome and completion. Use structured Compose logs, no centralized log stack/OTel collector required; direct compatible OTLP export to Jaeger after pin verification. No misleading example dashboard values as measured results. No sensitive data or high-cardinality user/image IDs as metric labels.

CI: Maven compile/test, Python locked install + Pytest, npm ci/typecheck/tests/build, OpenAPI/AsyncAPI/schema validation, Compose config and image build. Real PostgreSQL/RabbitMQ/SeaweedFS integration tests (Testcontainers or dedicated test Compose), contract tests and full E2E. No production CI/CD deploy. Use actual model artifacts only when authorized/available; distinguish stub tests from real model smoke tests; do not pass integration gate with mocks alone.

Performance targets from Sprint 1: metadata API p95 ≤500 ms; job submission p95 ≤1s; normal processing ≤10s; 60s processing deadline is a recovery policy, not performance target. V12 workload: 10 concurrent metadata users, 100 measured submissions, 30 sequential restorations per model after warm-up. Document environment, fixture/dataset, timing definitions, queue time separately, errors, p95 and achieved results. Do not claim targets met until measured.

## 14. Academic deliverable closure (V12)

Assignment requires Sprint 1 T1.1–T1.14 and Sprint 2 T2.1–T2.15. Preserve all original functional requirements and business rules. Update active design documents, not merely this baseline. Seven BPMN sources and SVG exports, five use-case diagrams (global + four services), four class diagrams, three data models, four internal architecture diagrams, communication matrix/diagram. Inference data model explicitly stateless; its REST catalogue only health. Identity event catalogue explicitly none. Formal UML sequence diagrams replace seven flow diagrams with 12 scenarios: registration/login; refresh/logout/session; upload; submission; success; automatic retry/failure; manual retry; duplicate/stale outcomes; preview/download; deletion/expiration; admin; dependency outage/recovery. Use editable PlantUML and rendered SVG. Existing BPMN sources must be validated with bpmn.io, ensure participant/service responsibilities, correct sequence/message flows and gateways, reconcile BPMN-05/06 lanes and lease language. No diagram created or formally validated by this consolidation.

Correct SPEC-06 compensation language, SPEC-08 claim/lease, fencing and cleanup language; align all BPMN/UC diagrams, classes, DDL/API/events, model naming, rate limits and retry behavior. Keep archived advanced design out of active code instructions. Requirement-level FR/NFR matrix (66 individual entries) with test IDs, artifacts and actual execution evidence, not grouped design coverage. See implementation plan for draft mapping and exact deliverable gates.

Definition of Done: requirement implemented; architectural invariant respected; validation, errors, security/ownership; unit/integration tests; REST/message schema compliance; migrations where applicable; docs/diagrams updated; CI passes; no secrets. Project Done additionally requires actual two-model CPU runs, all mandatory integration/E2E suites, measured performance report, clean clone Compose startup, demonstrable fault scenarios, 66-row traceability and explicit remaining limitations.

## 15. Outstanding verification / no false claims

V10 stays conditional until source/checkpoints/licensing/runtime/dependencies verified. No GitHub mutation or source inspection of the inaccessible repository has occurred here. Exact model paths, versions, licenses, hashes, test results, dependency pins, broker delivery count behavior, SeaweedFS config and Compose viability remain unknown until verified. No migrations, contract artifacts, diagram corrections or tests were executed as part of creating this baseline. Unresolved edge cases flagged as implementation clarifications must be recorded and reviewed before dependent implementation. This specification closes design *decisions*, not the professor's actual artifact review or runtime acceptance. Follow `IMPLEMENTATION-PLAN.md` in order.

## 16. P00.09 local artifact acceptance

The [G00 acceptance report](../verification/G00-ACCEPTANCE.md), [individual matrix](../design/sprint-02/traceability/REQUIREMENTS-TRACEABILITY.md) and [academic coverage index](../verification/ACADEMIC-TASK-COVERAGE.md) are the current design verification status. P00.01–P00.09 locally prepared; external gates remain open. Earlier statements about artifacts not yet created describe the original baseline creation, not current package inventory. No runtime requirement has been verified.
