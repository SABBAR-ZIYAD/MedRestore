# MedRestore — Sprint 1: Microservices architecture

**Version:** 1.1 — validated architecture baseline (P00.02, 2026-12-07)  
**Scope:** local academic project, Docker Compose, synthetic or anonymized 2D medical images  
**Status:** T1.1–T1.14 validated at design level; V10 remains conditional on technical verification. P00.02 updates architecture documentation only. No backend implementation or deployment is claimed.

> **Source and precedence:** The [approved implementation baseline](../../decisions/IMPLEMENTATION-BASELINE.md) and explicit V01–V12 decisions govern this revision. The original Sprint 1 requirements (40 FR, 26 NFR, 13 BR) and AD identifiers remain unchanged. The [original Sprint 1 snapshot](../archive/sprint-01-v1.0/SPRINT-01-ARCHITECTURE.md) is retained for provenance, not for implementation. Active Sprint 2 and its diagrams still require P00.03–P00.09 reconciliation. Version candidates, actual checkpoint details, precise edge-case policies and runtime behavior remain unverified; see the [open-issue register](../../decisions/OPEN-ISSUES.md).

## Navigation

| Task | Section |
|---|---|
| T1.1 | [Requirements](#t11--functional-and-non-functional-requirements) |
| T1.2 | [Actors](#t12--system-actors) |
| T1.3 | [Domains](#t13--business-domains) |
| T1.4 | [Microservices](#t14--microservices-decomposition) |
| T1.5 | [Service sheets](#t15--service-responsibility-sheets) |
| T1.6 | [Technologies](#t16--technologies-and-frameworks) |
| T1.7 | [Databases](#t17--database-per-service) |
| T1.8 | [REST](#t18--synchronous-communication) |
| T1.9 | [RabbitMQ](#t19--asynchronous-communication) |
| T1.10 | [Infrastructure](#t110--infrastructure-services) |
| T1.11 | [Security](#t111--security-strategy) |
| T1.12 | [Resilience and observability](#t112--resilience-monitoring-and-tracing) |
| T1.13 | [Global architecture](#t113--global-architecture-diagram) |
| T1.14 | [Justification](#t114--architectural-and-technological-justification) |
| Handoff | [Sprint 2 and open decisions](#sprint-2-handoff-and-open-decisions) |

## Project context and current state

MedRestore restores noisy medical images using existing Python/PyTorch models: DnCNN (residual noise prediction) and LightUNet (encoder-decoder with skip connections). The ML repository contains training, evaluation, checkpoint loading and single-image inference via `restore()`. According to the supplied project context, 16 automated tests passed at the time of that assessment; this was not independently rerun. The existing function accepts NumPy grayscale images (`uint8` or normalized floats) with dimensions divisible by four. Training uses 64 × 64 MedMNIST images (PneumoniaMNIST and BreastMNIST) with synthetic Gaussian noise; evaluation includes PSNR, SSIM, MSE and inference time. At sigma 0.15 the reported PSNR is 27.67/27.80 dB on PneumoniaMNIST and 25.55/25.59 dB on BreastMNIST (DnCNN/LightUNet). DnCNN reportedly generalizes better across the two datasets. None of this establishes clinical effectiveness. The existing repository has no complete Spring Boot application infrastructure, authentication, storage or frontend according to the supplied context.

The reported repository facts and previous test/PSNR figures above are historical source context, not newly verified evidence (V10). The intended system is a general-purpose experimental restoration application, not a diagnostic system or patient management platform. The objective is to demonstrate Spring Boot microservices and distributed systems concepts locally; production hosting and clinical compliance are out of scope.

## T1.1 — Functional and non-functional requirements

### Validated product decisions

| ID | Decision | Selection |
|---|---|---|
| AD-01 | Audience | General users; no profession-specific workflows |
| AD-02 | Restoration | Automatic and manual model selection |
| AD-03 | Storage | Temporary and persistent personal workspace |
| AD-04 | Resolution | Fixed 64 × 64 grayscale processing |
| AD-05 | Execution | Asynchronous jobs |
| AD-06 | Administration | Basic user and role management only |
| AD-07 | Quality attributes | NFR baseline below, revised for local scope by T1.12 |

![Product workflow](diagrams/01-functional-workflow.svg)

### Functional requirements (MVP)

| ID | Requirement |
|---|---|
| FR-01 | Register a user account. |
| FR-02 | Authenticate users. |
| FR-03 | Log out securely. |
| FR-04 | Consult and update personal profiles. |
| FR-05 | Manage access according to assigned roles. |
| FR-06 | Upload a medical image. |
| FR-07 | Validate image format, size and content. |
| FR-08 | Select temporary or persistent storage. |
| FR-09 | Store image metadata. |
| FR-10 | Consult uploaded images in the personal workspace. |
| FR-11 | Preview original images. |
| FR-12 | Delete owned images and associated results. |
| FR-13 | Automatically delete expired temporary images. |
| FR-14 | Create a restoration job. |
| FR-15 | Select automatic or manual restoration. |
| FR-16 | Allow manual selection of DnCNN or LightUNet. |
| FR-17 | Automatically select a model in automatic mode. |
| FR-18 | Process jobs asynchronously. |
| FR-19 | Consult restoration-job status. |
| FR-20 | Retry eligible failed jobs. |
| FR-21 | Record model and version for each job. |
| FR-22 | Decode and preprocess images. |
| FR-23 | Resize images to 64 × 64 pixels. |
| FR-24 | Normalize pixel values. |
| FR-25 | Load the selected trained model. |
| FR-26 | Execute image denoising. |
| FR-27 | Postprocess and generate the restored image. |
| FR-28 | Record inference duration. |
| FR-29 | Report successful or failed processing. |
| FR-30 | Preview restored images. |
| FR-31 | Compare original and restored images visually. |
| FR-32 | Download restored images. |
| FR-33 | Consult persistent restoration history. |
| FR-34 | Consult restoration metadata. |
| FR-35 | Restore an existing persistent image again. |
| FR-36 | Delete restoration results. |
| FR-37 | Consult registered user accounts. |
| FR-38 | Manage user roles. |
| FR-39 | Activate user accounts. |
| FR-40 | Suspend user accounts. |

### Business rules

| ID | Rule |
|---|---|
| BR-01 | Restoration requires authentication, including temporary mode. |
| BR-02 | Users can access only their own images and results. |
| BR-03 | Every restoration job references one source image. |
| BR-04 | Each job uses one immutable model version, including retries. |
| BR-05 | An image may have multiple restoration jobs. |
| BR-06 | Temporary images and results expire automatically. |
| BR-07 | Persistent images remain until deleted, subject to retention policy. |
| BR-08 | Inference processes a 64 × 64 grayscale image. |
| BR-09 | Suspended accounts cannot submit new jobs. |
| BR-10 | A failed job cannot expose a successful result. |
| BR-11 | Duplicate job messages must not create duplicate results. |
| BR-12 | Patient-identifying information is prohibited in the MVP. |
| BR-13 | Restoration must not overwrite the original image. |

![Job lifecycle](diagrams/02-job-lifecycle.svg)

`PENDING`: accepted, awaiting execution; `PROCESSING`: executing; `COMPLETED`: result registered and available at completion; `FAILED`: processing exhausted or non-retryable. A completed historical job may later reference a deleted/expired result; separate `source_available` and `result_available` flags from immutable terminal status (V06–V08).

### Non-functional requirements

| ID | Requirement / target |
|---|---|
| NFR-01 | JWT authentication. |
| NFR-02 | Role-based access control. |
| NFR-03 | Resource ownership verification. |
| NFR-04 | HTTPS; local-only HTTP exception may be documented for synthetic data. |
| NFR-05 | Secure upload validation. |
| NFR-06 | Prohibit patient-identifying information. |
| NFR-07 | Automatic temporary-file deletion. |
| NFR-08 | Metadata API p95 ≤ 500 ms under defined test load. |
| NFR-09 | Job submission p95 ≤ 1 s. |
| NFR-10 | Processing duration ≤ 10 s under normal load. |
| NFR-11 | Maximum upload 10 MB. |
| NFR-12 | Temporary retention 24 h after terminal job state (baseline interpretation). |
| NFR-13 | Independently scalable inference workers. |
| NFR-14 | Controlled automatic retries. |
| NFR-15 | Idempotent processing. |
| NFR-16 | Fault isolation. |
| NFR-17 | Persistent job status. |
| NFR-18 | Independent data ownership. |
| NFR-19 | Independent service deployment. |
| NFR-20 | Structured logs and combined Docker Compose log view; revised from dedicated centralized logging in T1.12. |
| NFR-21 | Metrics and health checks. |
| NFR-22 | Distributed tracing. |
| NFR-23 | API documentation (OpenAPI). |
| NFR-24 | Unit and integration tests. |
| NFR-25 | Containerized execution. |
| NFR-26 | Model-version traceability. |

Performance objectives remain unbenchmarked. V12 approves 10 concurrent metadata users, 100 measured submissions and 30 sequential restorations per model after warm-up; record hardware, dataset, queue wait separately, errors and measurement boundaries. V05 sets a 10,000,000-byte upload limit, width/height ≤4096 and ≤16,000,000 pixels. V06 sets temporary unused expiry at upload +24h, reservation protection during active jobs, and terminal-time retention (see T1.5). Do not use patient-identifying data, including text burned into pixels; metadata stripping is not anonymization. The NFR-13 scalability target is architectural, not a claim of tested multi-worker operation.

### Image processing and scope

PNG/JPEG inputs, 2D grayscale, maximum 10 MB, single source image per job, resize to 64 × 64, normalize to `[0,1]`, restore, postprocess and encode grayscale PNG (V05 approved). Preserve the uploaded original separately; visual comparison should clearly show that the result is low-resolution. Temporary mode expires files; persistent mode retains a personal library and history, supports reuse and manual deletion. Automatic mode uses DnCNN as the configured default; manual mode selects DnCNN or LightUNet. No extra ML selection algorithm.

Excluded: DICOM, 3D scans, full-resolution restoration, batch jobs, patient records, diagnosis, clinical decision support, email notifications, job cancellation, dynamic model deployment, online training, advanced administrative dashboards. No clinical validation or medical-device claim.

**V03/V05/V06 scope closure:** Accept one-frame PNG/JPEG, grayscale/RGB/RGBA; reject corrupt/animated/disguised input and excessive dimensions before full decode. Asset sanitizes metadata and preserves original resolution; orientation is applied exactly once (exact metadata/orientation strategy remains an implementation clarification). Inference composites transparency over black, converts to grayscale, resizes bilinearly to 64×64 and validates finite output/shape before clipping and encoding. DNCNN and LIGHT_UNET are canonical API identifiers; DnCNN and LightUNet remain display names. CPU-first, one worker; checkpoint compatibility conditional. No production HA or exactly-once delivery; manual orphan and stuck-PENDING repair accepted. Persistent workspace/history list only persistent originals/jobs. Temporary assets are addressable by owner until expiry; job status persists.

## T1.2 — System actors

![Actors](diagrams/03-actors.svg)

| Actor | Description |
|---|---|
| ACT-01 User | Registered account with `ROLE_USER`; restoration and own resource management. |
| ACT-02 Administrator | Account with `ROLE_ADMIN`; account and role administration only. |
| ACT-03 Visitor | Unauthenticated person; registration and login. Not a stored role. |

Public self-registration grants `ROLE_USER`. Administrative roles cannot be acquired through registration. Roles are independent and can coexist; administrators do not inherit image access. No doctor, researcher or ML operator roles. The frontend, worker, broker, scheduler and databases are internal components, not external human actors.

| Operation | Visitor | User | Admin-only |
|---|:---:|:---:|:---:|
| Register/login | Yes | — | — |
| Logout/update own profile | — | Yes | Yes |
| Upload/select retention mode | — | Yes | — |
| Submit/retry/track restoration | — | Yes | — |
| Preview/download/delete own assets | — | Yes | — |
| View own history/model catalogue | — | Yes | — |
| List accounts/assign roles | — | — | Yes |
| Activate/suspend accounts | — | — | Yes |
| Access another user's assets | No | No | No |

## T1.3 — Business domains

![Domain decomposition](diagrams/04-domains.svg)

| Domain | Type | Responsibilities / ownership |
|---|---|---|
| DOM-01 Identity & Access | Generic | Users, roles, authentication, account state, sessions, basic admin (FR-01–05, 37–40) |
| DOM-02 Image Asset Management | Supporting | File validation, original/restored assets, ownership, metadata, preview/download, retention/deletion (FR-06–13, 30, 32, 36) |
| DOM-03 Restoration Management | Core | Jobs, attempts, model catalogue/selection, result associations, history, retries (FR-14–21, 31, 33–35) |
| DOM-04 ML Inference | Core processing capability | Checkpoints, preprocessing, inference, postprocessing and outcomes (FR-22–29) |

Administration is part of Identity. Results management spans Asset (files) and Restoration (job associations); model catalogue is part of Restoration, while model artifacts belong to Inference. Auditing is cross-cutting; monitoring is infrastructure. No separate notification, audit, patient, model-training or registry service.

## T1.4 — Microservices decomposition

![Microservices and data ownership](diagrams/05-service-decomposition.svg)

Three Java/Spring Boot business microservices plus one Python/PyTorch worker. All independently runnable. A dedicated Identity Service is retained; Keycloak and full OAuth2 authorization server are excluded by the later T1.11 decision.

| Service | Runtime | State | Rationale |
|---|---|---|---|
| MS-01 Identity | Java | Stateful | Independent account and security lifecycle |
| MS-02 Asset | Java | Stateful | File lifecycle and ownership independent of inference |
| MS-03 Restoration | Java | Stateful | Core business orchestration and job history |
| MS-04 Inference | Python | Stateless | Existing ML runtime, independent computational scaling |

A monolithic Java application plus Python worker would be simpler but less aligned with the assignment. Combining Asset and Restoration would reduce network interactions but couple file and job lifecycles. More than four business services would add unnecessary complexity. Infrastructure components are not counted as business services.

## T1.5 — Service responsibility sheets

**Deliverable D2.** Service-local API paths below reflect V09; external requests use `/api` and Gateway strips that prefix. Detailed DTOs, class diagrams, error contracts and schema constraints belong to the reconciled Sprint 2 and machine-readable contracts. External identifiers are not foreign keys across databases.

### MS-01 — Identity Service

- Owns user accounts, roles, status, sessions and refresh tokens; registers/authenticates/logs out users; manages profiles, roles and activation/suspension; issues and revokes sessions; logs security actions.
- Excludes images, jobs, models and file storage. No business-service dependency. Uses `identity_db`; no operational AMQP identity events; Gateway session validation is the chosen immediate revocation mechanism.
- Conceptual entities: `User(id,email,passwordHash,fullName,status,createdAt)`, `Role(id,name)` (many-to-many), `Session`, `RefreshToken` (hashed opaque token, expiry, revocation/rotation state). V08 fixes five tables; exact DDL and mappings remain implementation work.
- Security: Argon2id, signed RS256 JWT, role checks, protected administrative endpoints. Reject invalid credentials; fail closed if unavailable. Can scale independently with shared owned database.

| Method | Approved service-local endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Register |
| POST | `/auth/login` | Authenticate |
| POST | `/auth/logout` | Revoke session |
| POST | `/auth/refresh` | Rotate refresh token and issue access token |
| GET/PATCH | `/users/me` | Read/update profile |
| GET | `/admin/users` | List users |
| PATCH | `/admin/users/{id}/status` | Activate/suspend |
| PATCH | `/admin/users/{id}/roles` | Assign roles |
| POST | `/internal/auth/session/validate` | Private: Gateway verifies session/account/current roles |

Identity publishes no business AMQP messages (V09). V04 session revocation, role management, admin bootstrap and throttling are specified in T1.11.

### MS-02 — Asset Service

- Owns original/restored image metadata, object keys, ownership, storage modes, deletion and expiration. Validates uploads, provides previews/downloads, registers result files and cleans up expired objects. Owns `asset_db` and private SeaweedFS S3-compatible image storage.
- Excludes model selection, inference and job orchestration. Uses object storage and RabbitMQ; does not access other databases. Secure ownership checks for user requests and scoped service credentials internally.
- Conceptual `ImageAsset(id,ownerId,type,storageMode,objectKey,contentType,size,width,height,status,createdAt,expiresAt,sourceAssetId)`. Types `ORIGINAL/RESTORED`, modes `TEMPORARY/PERSISTENT`, states `AVAILABLE/DELETING/DELETED`. Result registration is idempotent per `(job_id, attempt_number)`; only the official result is visible. Asset also owns `asset_reservations` and `outbox_messages` (V08).
- Failure behavior: reject incomplete uploads, retry failed deletions, avoid deletion during active reservations; orphan metadata/object discrepancies require manual reconciliation. One cleanup scheduler; no production HA target.

| Method | Approved service-local endpoint | Purpose |
|---|---|---|
| POST | `/assets` | Multipart upload with storage mode |
| GET | `/assets` | Persistent asset library |
| GET | `/assets/{id}` | Metadata |
| GET | `/assets/{id}/preview` | Preview |
| GET | `/assets/{id}/download` | Download |
| DELETE | `/assets/{id}` | Delete owned image/result |
| GET | `/internal/assets/{id}` | Validate existence, status and owner |
| POST | `/internal/assets/{id}/reservations` | Private: acquire reservation by job ID |
| DELETE | `/internal/assets/{id}/reservations/{jobId}` | Private: best-effort explicit release after confirmed rollback; terminal event is normal release path |
| GET | `/internal/assets/{id}/content` | Retrieve source binary |
| POST | `/internal/assets/results` | Idempotently register result |

Publishes `AssetDeleted`, `AssetExpired` through its transactional outbox; consumes `RestorationCompleted`, `RestorationFailed`. No `AssetUploaded` contract.

**V06 lifecycle:** TEMPORARY originals expire after upload +24h if unused. Reserve source before job commit; original row lock serializes acquire/delete/release. Multiple jobs may reserve one original. While reserved, deletion returns 409 and cleanup skips it. Terminal event atomically releases reservation and extends original expiry to max(existing, terminalAt+24h); duplicate events do not extend it again. Official temporary results expire at completion+24h; persistent originals/results have NULL expiry. Inherit owner/storage mode. Asset status AVAILABLE → DELETING → DELETED; mark DELETING durably, remove S3 bytes, confirm absence, then mark DELETED and write event atomically. Cleanup every five minutes retries failed deletes. Deleting original schedules associated results; deleting result preserves original. Retain metadata and historical job state. Read restored assets only after official-result authorization. Non-official attempt cleanup and crash-window repair remain explicit implementation clarifications.

### MS-03 — Restoration Service

- Owns restoration jobs, processing attempts, model catalogue metadata and source/result associations. Verifies source ownership/availability via Asset, resolves model/version, creates jobs, dispatches commands through outbox, consumes outcomes, tracks retries and history. Uses `restoration_db` and RabbitMQ.
- Excludes image binaries, neural-network computation and authentication management. Secure job ownership; internal calls carry authenticated context. Can operate independently of worker uptime, subject to other dependencies.
- Conceptual entities: `RestorationJob(id,userId,sourceAssetId,resultAssetId,modelVersionId,mode,status,attemptCount,inferenceDuration,createdAt,completedAt,failureReason)`, `ModelVersion(id,modelName,version,available,defaultModel)`, `ProcessingAttempt(id,jobId,attemptNumber,status,errorCode)`, `OutboxMessage`. Job → ModelVersion N:1; Job → Attempt 1:N. No cross-database FK.
- Automatic mode uses configured DnCNN default; manual mode accepts either model. Resolve and persist exact model version at job creation; retries use same version. No admin-facing model registry.
- Failure behavior: bounded retries, durable dispatch, ignore stale attempt outcomes, mark complete only after result asset registration; preserve job status, handle deleted assets.

| Method | Approved service-local endpoint | Purpose |
|---|---|---|
| POST | `/restorations` | Submit job, return 202 + ID |
| GET | `/restorations` | Persistent restoration history |
| GET | `/restorations/{jobId}` | Job status, metadata, result reference |
| POST | `/restorations/{jobId}/retry` | Create new eligible job with fresh attempt budget |
| GET | `/models` | Available models |
| GET | `/internal/restorations/{jobId}/result-authorization` | Private: Asset checks official result, owner and completion |

Example request: `{"sourceAssetId":"<uuid>","mode":"MANUAL","model":"DNCNN"}`. Response HTTP 202 + Location: `{"jobId":"<uuid>","status":"PENDING","attemptCount":1}` (UUIDs are placeholders). AUTOMATIC omits model. Poll every 2 seconds until terminal; no blind mutation retry. Publish `RestorationRequested`, `RestorationCompleted`, `RestorationFailed`; consume `InferenceStarted`, `InferenceSucceeded`, `InferenceFailed`, `AssetDeleted`, `AssetExpired`.

### MS-04 — Inference Service

- Stateless Python/PyTorch worker with no business database. Consumes commands, retrieves input via Asset REST, decodes/validates, resizes, normalizes, loads versioned checkpoints, calls existing `restore()`, postprocesses, registers output via Asset, publishes outcome and inference duration.
- No public API. Internal health/metrics HTTP endpoints only. Dependencies: Asset, RabbitMQ, read-only mounted checkpoints; CPU-first. No direct access to PostgreSQL or S3. Does not manage user accounts, history, retention or training.
- Consumes `RestorationRequested`, publishes `InferenceStarted`, `InferenceSucceeded`, `InferenceFailed`. Manual acknowledgement only after outcome confirmed and result registered when successful. Redelivery may repeat computation but must not duplicate visible results. The queue permits independent scaling in principle; one worker only for the MVP. Confirm Started before processing and outcome before ACK; preserve attempt number on redelivery. Exact `/health` private endpoint; health/metrics are not public.

![Inference pipeline](diagrams/06-inference-pipeline.svg)

### Conceptual data ownership

| Data | Exclusive owner |
|---|---|
| Accounts, roles, sessions, refresh tokens | Identity |
| Image metadata, object keys, original/restored files, retention, reservations, lifecycle outbox | Asset |
| Jobs, status, attempts, result associations, model catalogue, dispatch outbox | Restoration |
| Model artifacts and inference execution | Inference |

### Repository organization (approved target, V11)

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

Preserve existing Git history; do not restructure unknown source until P01 audit. This ZIP is documentation only.

## T1.6 — Technologies and frameworks

**Deliverable D4 (with T1.7).** The final scope is local Docker Compose. V10 conditionally approves the technology candidates below; exact pins and compatibility remain implementation work. Use compatible Boot/Cloud releases; do not treat candidate numbers as verified. Java 21 and PostgreSQL 17 are the baseline. The latest version is not a project objective.

| Layer | Selected / proposed baseline | Reason |
|---|---|---|
| Java services | Java 21, Spring Boot, Maven | Course and team alignment |
| REST | Spring MVC, Jakarta Validation, RestClient | Simple HTTP contracts |
| Persistence | Spring Data JPA, Hibernate, Flyway | Relational persistence and service-owned migrations |
| Security | Spring Security, Resource Server JWT support, Identity-issued RS256 | Local dedicated identity; no full OAuth2 server |
| Messaging | Spring AMQP, RabbitMQ | Work queues and events |
| Testing | Spring Boot-managed JUnit Jupiter, Mockito, Testcontainers | Unit and integration tests |
| API documentation | Springdoc OpenAPI / Swagger UI | Inspect and test REST contracts |
| Python | Existing compatible Python version (3.11 candidate), PyTorch, NumPy, Pillow | Reuse existing ML package and checkpoints |
| Python integration | Pika, HTTPX, Pydantic, FastAPI/Uvicorn for health/metrics | AMQP, REST, validation, internal endpoints |
| Python tests/metrics | Pytest, prometheus-client | Automated tests and scrapeable metrics |
| Database | PostgreSQL 17 | One instance, independent databases |
| Files | SeaweedFS, AWS SDK for Java v2 | Private image objects, standard API |
| Gateway | Spring Cloud Gateway | Explicit routing and token validation |
| Discovery | Eureka, Spring Cloud LoadBalancer | Course infrastructure concepts |
| Config | Spring Cloud Config, native filesystem mode | Centralized non-secret configuration |
| Resilience | Resilience4j / Spring Cloud CircuitBreaker | Bounded failures |
| Observability | Actuator, Micrometer, Prometheus, Grafana, OpenTelemetry, Jaeger | Optional demo profile; Docker logs |
| Frontend | React, TypeScript, Vite; Fetch API; TanStack Query and React Router | Client-only UI, job polling |
| Local environment | Docker Compose V2, five segmented networks, volumes, `.env` | Reproducible single-host demo |
| Development tools | Git/GitHub, Bruno CLI, Markdown/Graphviz, PlantUML, bpmn.io, k6 | Local collaboration and verification |

### Final technology-to-service matrix

| Technology | Identity | Asset | Restoration | Inference |
|---|:---:|:---:|:---:|:---:|
| Java / Spring Boot / Maven | ✓ | ✓ | ✓ | — |
| Spring MVC / Security | ✓ | ✓ | ✓ | — |
| JPA / Hibernate / Flyway | ✓ | ✓ | ✓ | — |
| PostgreSQL | ✓ | ✓ | ✓ | — |
| JWT signing private key | ✓ | — | — | — |
| JWT validation public key | ✓ | ✓ | ✓ | — |
| S3 SDK | — | ✓ | — | — |
| Spring AMQP | — | ✓ | ✓ | — |
| RestClient | — | ✓ | ✓ | — |
| Python / PyTorch / Pillow / NumPy | — | — | — | ✓ |
| Pika / HTTPX | — | — | — | ✓ |
| Health / metrics / tracing | ✓ | ✓ | ✓ | ✓ |
| Docker | ✓ | ✓ | ✓ | ✓ |

Earlier proposals for Spring Authorization Server, Keycloak, Loki/Tempo, production CI/CD, cloud infrastructure and production-grade configuration are excluded. V02 selects SeaweedFS; exact tested image pin remains pending. V10 requires audit of source, checkpoints and Python compatibility before locking dependencies.

### Conditional version matrix (V10)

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

## T1.7 — Database per service

![Database and file ownership](diagrams/07-data-storage.svg)

| Service | Logical database | Principal tables / storage |
|---|---|---|
| Identity | `identity_db` | `users`, `roles`, `user_roles`, `sessions`, `refresh_tokens` |
| Asset | `asset_db` | `image_assets`, `asset_reservations`, `outbox_messages`; SeaweedFS for binaries |
| Restoration | `restoration_db` | `restoration_jobs`, `model_versions`, `processing_attempts`, `outbox_messages` |
| Inference | None | Read-only mounted versioned checkpoints; ephemeral execution memory |

One PostgreSQL 17 Docker container with a persistent volume. Create three separate databases and three restricted service accounts; revoke inappropriate default access. Each Java service runs its own Flyway migrations against its database. Do not create cross-database foreign keys or allow service-to-service SQL. Use opaque identifiers and REST/events. Original and restored objects are private and accessible only through the Asset Service. The worker never directly accesses PostgreSQL or object storage. Model checkpoints are mounted into the inference container. One physical server is a shared failure point accepted for local scope.

**V08 database closure:** 5 + 3 + 4 = 12 business/outbox tables, excluding Flyway metadata. Dedicated database roles, UUID identifiers, UTC TIMESTAMPTZ, enum strings with CHECK constraints, independent migrations, Hibernate `ddl-auto: validate`, `open-in-view: false`. Unique normalized emails, one current refresh per session, one result per job/attempt, at most three attempts, immutable terminal state and external IDs without cross-DB FKs. Lock session for token rotation, serialize admin changes, lock source row for reservation/deletion, lock job row for transitions. No network I/O while holding DB locks. Detailed columns, indexes and migration names are in [baseline §8](../../decisions/IMPLEMENTATION-BASELINE.md#8-database-contract-v08); exact DDL remains pending.

## T1.8 — Synchronous communication

**Deliverable D3 (combined with T1.9).** Use REST/HTTP and JSON for metadata, multipart for image uploads and binary responses for image downloads. No gRPC, no duplicate Java HTTP client frameworks. The browser uses the same-origin React/Nginx frontend, which proxies `/api` to Gateway. The gateway forwards protected requests with JWT; authentication endpoints have explicit public/refresh exceptions. Internal endpoints are not routed externally.

![Synchronous calls](diagrams/08-sync-communication.svg)

| Source | Destination | Purpose / endpoint or route | Protocol | Failure behavior |
|---|---|---|---|---|
| Browser | Frontend/Nginx | HTTPS 8443 (loopback demo); `/api` proxy | HTTPS | Standard error response |
| Frontend/Nginx | Gateway | `/api/**` | Private HTTP/REST | Standard error response |
| Gateway | Identity | `/api/auth/**`, `/api/users/**`, `/api/admin/**` | REST | 401/403 or 503/504 |
| Gateway | Asset | `/api/assets/**` | REST, multipart/binary | 400/403/404/409 or 503/504 |
| Gateway | Restoration | `/api/restorations/**`, `/api/models/**` | REST | 400/403/404/409 or 503/504 |
| Restoration | Asset | GET `/internal/assets/{id}`; verify source/owner/status | REST | Reject job if invalid; 503/504 if unavailable |
| Restoration | Asset | POST `/internal/assets/{id}/reservations`; DELETE `/internal/assets/{id}/reservations/{jobId}` | REST | 409 conflict; best-effort release only when safe |
| Asset | Restoration | GET `/internal/restorations/{jobId}/result-authorization` | REST | Fail closed if result not official or authority unavailable |
| Inference | Asset | GET `/internal/assets/{id}/content` | REST/binary | Retry transient failures, fail permanent failures |
| Inference | Asset | POST `/internal/assets/results` | REST/multipart | Idempotent registration; retry transient failures |
| Gateway | Identity | POST `/internal/auth/session/validate` for protected requests | REST | Fail closed if unavailable |
| Asset | SeaweedFS | Store/read/delete objects | S3 API | Fail safely; retry cleanup |

Example Asset validation response: `{"assetId":"asset-001","ownerId":"user-001","storageMode":"PERSISTENT","status":"AVAILABLE"}`. Restoration compares owner to authenticated subject. Restoration reserves source and commits job, attempt and outbox atomically before returning HTTP 202 + Location through Gateway, not after inference. Client polls job status and downloads the result via Asset.

### Service addresses and clients

Java business services and Gateway use internal port 8080; worker health 8000. V11 selects Eureka for Gateway routes and Java-to-Java business REST (load-balanced RestClient); Python uses Docker DNS/HTTPX, infrastructure DNS. Explicit Gateway public route allowlist with StripPrefix=1; no public discovery locator or internal/management routes. V09 retains 20 public (Identity 9, Asset 6, Restoration 5) and 8 private custom endpoints (1 session validation, 5 Asset, 1 result authorization, 1 worker health). Frontend uses Fetch, JSON camelCase, UUID, UTC timestamps, pagination default 20/max 100 and stable order. No blind POST retry.

Error baseline: RFC 9457 `application/problem+json` with code and traceId; 400 invalid, 401 unauthenticated, 403 role/scope/CSRF, 404 missing/non-owned/unavailable, 409 conflict, 413 file/dimensions, 415 format, 429 throttling + Retry-After, 503 dependency unavailable including Identity validation timeout, 504 other upstream timeout. Connect timeout 2s, normal response 10s, binary deadline 30s within remaining processing budget. Detailed input/output/error contracts in [baseline §9](../../decisions/IMPLEMENTATION-BASELINE.md#9-rest-contracts-v09); formal OpenAPI files pending P00.07.

## T1.9 — Asynchronous communication

![RabbitMQ topology](diagrams/09-async-topology.svg)

Single local RabbitMQ container using AMQP 0-9-1 and JSON, Spring AMQP for Java, Pika for Python. One main topic exchange `medrestore.exchange`, three operational durable quorum queues and one dead-letter queue via `medrestore.dlx` with routing key `dead`. Persistent messages, manual acknowledgements, publisher confirms, application idempotency. At-least-once delivery, not exactly-once.

| Queue | Consumer | Routing keys |
|---|---|---|
| `inference.jobs` | Inference | `restoration.requested` |
| `restoration.events` | Restoration | `inference.*`, `asset.deleted`, `asset.expired` |
| `asset.events` | Asset | `restoration.completed`, `restoration.failed` |
| `medrestore.dlq` | Manual inspection | Rejected/unprocessable messages via DLX |

| Message | Type | Producer | Consumer | Routing key | Failure handling |
|---|---|---|---|---|---|
| RestorationRequested | Command | Restoration | Inference | `restoration.requested` | Confirm dispatch, redelivery/idempotency, DLQ for poison message |
| InferenceStarted | Event | Inference | Restoration | `inference.started` | Ignore duplicates/obsolete attempts |
| InferenceSucceeded | Event | Inference | Restoration | `inference.succeeded` | Confirm, deduplicate, complete only with registered result |
| InferenceFailed | Event | Inference | Restoration | `inference.failed` | Retry if transient and within limit; otherwise fail |
| RestorationCompleted | Event | Restoration | Asset | `restoration.completed` | Idempotent retention update |
| RestorationFailed | Event | Restoration | Asset | `restoration.failed` | Idempotent retention update after terminal failure |
| AssetDeleted | Event | Asset | Restoration | `asset.deleted` | Mark resource unavailable; coordinate active jobs |
| AssetExpired | Event | Asset | Restoration | `asset.expired` | Same lifecycle handling |

Exactly eight messages (one command and seven events); no Identity or AssetUploaded bindings. No binary images, JWTs or secrets. Schema version 1: envelope `eventId` UUID, `schemaVersion`, `occurredAt` UTC, `correlationId` UUID and `payload`; trace context in headers. See [baseline §10](../../decisions/IMPLEMENTATION-BASELINE.md#10-rabbitmq-contracts-v09) for all required payload fields.

Example command (placeholders, not real checkpoint versions):

```json
{
  "eventId": "<uuid>",
  "schemaVersion": 1,
  "occurredAt": "<UTC timestamp>",
  "correlationId": "<uuid>",
  "payload": {
    "jobId": "<uuid>",
    "sourceAssetId": "<uuid>",
    "model": "DNCNN",
    "modelVersion": "<verified-version>",
    "attemptNumber": 1
  }
}
```

Success payload: `jobId`, `attemptNumber`, `resultAssetId`, `inferenceDurationMs`; failure payload: `jobId`, `attemptNumber`, `errorCode`, `retryable`. No fictitious model seed/version. AsyncAPI and JSON Schemas pending P00.07.

### Reliable workflow (V07, V09)

1. Verify owner/source/model via REST and acquire reservation with generated job ID. Persist job + attempt 1 + outbox in one DB transaction; return 202 + Location.
2. Scheduled outbox publishers (one per Asset and Restoration, configurable 1s interval) publish persistent message with mandatory routing and confirms; mark published only after routable positive confirmation. Broker failure leaves durable PENDING; no business attempt consumed by dispatch failure.
3. Worker consumes prefetch 1, confirms `InferenceStarted`, retrieves reserved image, processes, registers result idempotently per job/attempt, confirms outcome then ACKs. Consumers ACK committed transitions; stale/duplicate events are acknowledged no-ops.
4. Restoration locks job and verifies attempt number, state and deadline. Success may precede Started if otherwise eligible. Official result authorization required; no duplicate visible results. Terminal state immutable except availability flags. Terminal event written reliably to outbox.
5. Asset consumes terminal event, releases reservation and applies expiry atomically. Asset deletion/expiry events notify Restoration. No claim API, processing leases or distributed locks.

Maximum three business attempts including first; transient retry delays 5s then 15s, fixed 60s processing deadline from Started, recovery scheduler every 10s (queue waiting excluded). Manual retry creates a new job with same owner/source/version/mode, fresh budget and retry parent reference. No broker redelivery counted as a new business attempt. Quorum queues, one broker node; candidate RabbitMQ 4.3.6 uses `basic.reject(requeue=true)` for counted failures and reject without requeue for malformed messages; verify exact delivery-count behavior for three total failed deliveries during V10 testing. DLQ requires manual inspection, does not automatically terminate jobs. AMQP 5672, optional loopback management 15672, persistent volume; one worker. More recovery details in T1.12.

## T1.10 — Infrastructure services

The course explicitly requires Gateway, Discovery and Config Server. Retain all three locally. V11 specifies the topology below; exact images and Compose health checks remain to be tested.

![Local infrastructure](diagrams/10-infrastructure.svg)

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

Config policy files: `application.yml`, `identity-service.yml`, `asset-service.yml`, `restoration-service.yml`, `api-gateway.yml`. Mandatory configuration missing → fail startup. Inject credentials only into their consumers; `.env.example` contains names, not values; signing and model files mounted read-only. Config Server never serves secrets. PostgreSQL initializes three databases/restricted users, Flyway creates schema; Identity seeds roles/admin; RabbitMQ initializes vhost/users/permissions/exchanges/queues; SeaweedFS initializes private bucket; Restoration seeds verified versions and Inference verifies/checks weights. Persistent `postgres-data`, `rabbitmq-data`, `seaweedfs-data` (+ optional metrics volumes). Health checks distinguish process liveness and dependency readiness; startup data/Cloud → business → Gateway/frontend, without hard-coupling Restoration to RabbitMQ/worker after configuration. `docker compose up -d --build`; development override and optional observability profile per [baseline §12](../../decisions/IMPLEMENTATION-BASELINE.md#12-deployment--repository-v11). No cloud/Kubernetes or production HA. CI uses Maven/Pytest/npm build/tests, contract validation, Compose checks and builds; no automated production deployment.

## T1.11 — Security strategy

![Security and trust boundaries](diagrams/11-security.svg)

Spring Security and direct Identity JWT issuance; no full OAuth2 server or Keycloak. The T1.2 roles/ownership matrix applies. V04 approved the following:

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

Upload security per T1.1/T1.5: actual signature and decoded content validation, byte/dimension/pixel limits, generated object keys, sanitize metadata, no direct S3 access, verify owner on every read. Patient-identifying data prohibited; no clinical compliance claims. Gateway remains private behind same-origin Nginx in standard demo.

## T1.12 — Resilience, monitoring and tracing

### Resilience baseline

| Mechanism | Implementation baseline |
|---|---|
| Timeouts | RestClient and HTTPX; 2 s connect/10 s response; 30 s binary deadline within attempt budget |
| Business retries | Restoration coordinates up to 3 attempts; delays 5 s then 15 s |
| Circuit breaker | Resilience4j on selected Java dependency calls |
| DLQ | RabbitMQ isolates rejected/poison messages |
| Idempotency | Unique result per job/attempt, current attempt fencing, conditional transitions |
| Transactional outbox | Job + attempt + pending command atomically; Asset lifecycle and terminal events via outbox; 1s publishers |
| Stuck jobs | 10s scheduler; 60s deadline after Started; stuck PENDING manual |
| Health checks | Actuator and Python internal endpoints |

| Scenario | Expected behavior |
|---|---|
| Worker stopped | Accepted jobs remain queued; resume on restart |
| Worker crashes mid-job | Unacknowledged messages redeliver; existing result reused when appropriate |
| Asset unavailable | Bounded transient retry; fail gracefully if exhausted |
| RabbitMQ unavailable | Pending commands remain in outbox until broker recovers |
| Invalid image/model | Immediate terminal failure, no pointless retry |
| Duplicate/stale event | No duplicate result or state regression; ignore obsolete attempts |
| PostgreSQL stops | Dependent operations fail gracefully; shared physical failure accepted |
| Identity stops | Protected requests fail closed |

**V03/V06/V07/V08 resilience closure:** reservations and original row lock protect deletion; job locks and current attempt-number fencing reject stale outcomes; maximum 3 total business attempts with retry delays 5s/15s. Retry only transient `ASSET_TIMEOUT`, `STORAGE_UNAVAILABLE`, `PROCESSING_TIMEOUT`; permanent `INVALID_IMAGE`, `UNSUPPORTED_MODEL`, `CHECKPOINT_NOT_FOUND`, `SOURCE_DELETED`, `INVALID_MODEL_OUTPUT`. Manual retry creates new job only if final failure retryable and source/version available. Orphan objects/reservations and stuck PENDING jobs require operator review; no automatic comprehensive compensation or reconciliation. Duplicate computation may occur; only official result visible. DLQ is not a job-status update. Accepted failure windows and remaining exact race, timestamp, broker-delivery and worker-heartbeat policies are tracked in [implementation plan §4](../../decisions/IMPLEMENTATION-PLAN.md#4-explicit-edge-case-closure-register). Runtime thresholds and targets are untested.

### Observability

![Observability architecture](diagrams/12-observability.svg)

| Component | Function |
|---|---|
| Actuator + Micrometer | Java health and metrics |
| Python prometheus-client | Worker health and inference metrics |
| Prometheus | Scrape application metrics; optionally broker metrics |
| Grafana | Single demo dashboard (health, counts, failures, inference duration, queue depth if instrumented) |
| OpenTelemetry | Trace instrumentation and HTTP/AMQP propagation |
| Jaeger | Distributed trace backend and visualization |
| Docker Compose logs | Combined structured logs; replaces earlier dedicated aggregation requirement |

Correlation ID across requests/jobs plus standard trace context in REST and message headers. Trace should link gateway request, asset validation, job publish, worker consumption, source retrieval, inference, result registration, event publication and job completion. Metrics, dashboards and trace data in earlier discussion were illustrative, not measured.

Optional Compose profile `observability` includes Prometheus, Grafana and Jaeger; normal development does not require them. Proposed commands:

```bash
docker compose up -d --build
docker compose --profile observability up -d --build
docker compose logs -f restoration-service
```

Academic demo scenarios: normal restoration; worker outage and recovery; inspect RabbitMQ queues; view Grafana metrics; trace a restoration in Jaeger; view registered Eureka services. No production SLAs or HA claims.

## T1.13 — Global architecture diagram

**Deliverable D1.** The updated architecture diagram is included as SVG, editable DOT source and PNG fallback; high-level logical view, not evidence of deployed infrastructure.

![Global MedRestore microservices architecture](diagrams/13-global-architecture.svg)

[Open SVG](diagrams/13-global-architecture.svg) · [PNG fallback](diagrams/13-global-architecture.png) · [Editable source](sources/13-global-architecture.dot)

Solid lines represent synchronous HTTP/SQL/storage; dashed orange lines represent AMQP; dotted lines represent infrastructure. Shared discovery/configuration/telemetry connections are summarized in the diagram legend. The actual runtime security policies are defined in T1.11; visual grouping is not proof of enforcement.

### Container inventory

| Group | Services | Count |
|---|---|---:|
| Business | identity-service, asset-service, restoration-service, inference-service | 4 |
| Spring Cloud | api-gateway, discovery-server, config-server | 3 |
| Data and messaging | postgres, rabbitmq, seaweedfs | 3 |
| Optional observability | prometheus, grafana, jaeger | 3 |
| Frontend | frontend (React/Nginx; Vite outside Compose for dev) | 1 |

10 core backend containers; 11 with frontend; 14 with frontend and optional observability (13 backend + observability without frontend). No additional OpenTelemetry collector assumed for this local design; send supported telemetry directly to Jaeger or document any additional component if required. The count assumes the approved single-container SeaweedFS and excludes transient initialization jobs.

### End-to-end sequence

![End-to-end flow](diagrams/14-end-to-end.svg)

Authenticate → upload/validate → reserve source and create job with exact model version → persist job/attempt/outbox → return 202 → RabbitMQ command → worker retrieves asset → inference → result registration → RabbitMQ outcome → restoration status update → terminal event to Asset → client polls status and retrieves result. Original asset is never overwritten.

## T1.14 — Architectural and technological justification

**Deliverable D5.** This section records the final reasoning and alternatives. V01 explicitly approved T1.14; V02–V11 refine the architecture below, with V10 conditional. No unresolved architecture approval remains.

| Decision | Rationale | Alternative / accepted trade-off |
|---|---|---|
| Microservices | Course requires distributed architecture; independent responsibility and Java/Python separation | Monolith simpler; network failures and distributed consistency increase complexity |
| Four business services | Identity, files, orchestration and computation have distinct ownership | Combine Asset/Restoration for fewer calls or add fine-grained services; neither is preferred |
| Java 21 + Spring Boot | Course and team alignment, mature persistence/security/messaging ecosystem | Quarkus/Micronaut unnecessary for the assignment |
| Python + PyTorch | Reuse existing trained models and `restore()` | Java rewrite or framework migration provides little benefit |
| React/TypeScript/Vite | Lightweight client-only upload, polling and comparison | Angular viable; SSR/Next.js not required |
| PostgreSQL | Relational entities, constraints, transactions and outbox | MySQL viable; MongoDB has no compelling use case here |
| One instance / three databases | Logical data ownership, separate credentials, low local resource use | Multiple DB containers improve physical isolation but add overhead; shared failure accepted |
| S3-compatible object storage | Separate binary lifecycle from relational metadata, private access | Filesystem simpler; BLOB storage possible but couples metadata/files; SeaweedFS selected by V02; tested exact image pin pending |
| Mounted checkpoints | Simple versioned model files, stateless inference | Dedicated model registry/store excessive for two models |
| REST | Immediate metadata/access validation and binary transfer, familiar tooling | gRPC adds contracts/tooling without measured need |
| RabbitMQ | Task queues, worker acknowledgements and retry support | Kafka better for long-lived streams/replay; unnecessary here |
| Async execution | Demonstrates messaging, failure recovery and independent workers | Synchronous likely viable for small images; async adds eventual consistency |
| Gateway | One public entry point, explicit routing/security | Direct service exposure increases client coupling |
| Eureka and Config Server | Explicit course topics, dynamic registration and shared config | Docker DNS/files alone simpler; retain both for evaluation |
| Native Config Server | No extra remote Git configuration repository | Less realistic for production but adequate locally |
| Spring Security + JWT | Dedicated Identity service, explicit RBAC and ownership | Keycloak or full OAuth2 server could reduce custom auth risk but change scope; custom session logic needs tests |
| RS256 and Argon2id | Signing/verification separation and password hashing | No homegrown crypto; additional key/session setup |
| Gateway session validation | Immediate account/session revocation without distributed cache | Adds synchronous Identity dependency; fail closed |
| Outbox, bounded retries, DLQ, idempotency | Demonstrate reliability without extra service | Not exactly-once; requires reconciliation and careful state transitions |
| Prometheus/Grafana/Jaeger | Demonstrate metrics and tracing | Optional profile limits resource use; Docker logs replace separate log aggregation |
| Docker Compose | Reproducible local single-host environment | Kubernetes, cloud deployment, HA clusters unnecessary |
| Automatic + manual restoration | Simpler default and explicit model choice | No learned automatic selector; DnCNN default not guaranteed optimal |
| Fixed 64 × 64 grayscale | Matches training conditions | Loss of image detail; no full-resolution/clinical claims |
| CPU-first, stateless worker | Small models, no mandatory GPU, independent scaling | Actual throughput must be measured |
| Temporary + persistent modes | Users choose short-term processing or reusable workspace | More lifecycle complexity, deletion and expiry coordination |
| Basic admin | User and role management only | Dynamic model training/deployment and admin dashboards out of scope |

Explicit exclusions: Kubernetes, cloud infrastructure, Kafka, Redis, MongoDB, Elasticsearch/ELK/Loki, service mesh, mTLS, separate audit/model-registry services, distributed database/broker clusters, Terraform, automated production deployment, real-patient workflows. Minimal GitHub Actions CI approved by V11; no production deployment pipeline.

### Validated refinements and accepted trade-offs

| Decision | Why / trade-off |
|---|---|
| V02 SeaweedFS | S3-compatible boundary unchanged; avoid unnecessary storage service coupling; exact image compatibility remains to test |
| V03 simplified MVP | Single worker/publisher per owner, no leases, no inbox tables, no comprehensive repair; acceptable for academic scope, not production guarantees |
| V04 security | Immediate revocation through authoritative session validation; added dependency accepted; local in-memory rate limiting resets on restart |
| V05/V06 image/retention | Fixed preprocessing matches reported training conditions; explicit reservations protect source, manual reconciliation accepted |
| V07 reliability | At-least-once with outbox, deadlines and fencing; duplicates may compute, not become official twice |
| V08 data | 12 tables, Flyway and explicit locks preserve invariants without shared database access |
| V09 contracts | Explicit 28 REST endpoints and eight messages, standard errors and schema validation reduce Java/Python coupling |
| V10 candidates | Managed versions and locked dependencies favor reproducibility; pin only after verification |
| V11 infrastructure | Five networks, same-origin Nginx, Eureka, Config and minimal CI support reproducible local demo; no extra production infrastructure |
| V12 verification | Formal diagram corrections, 66-requirement traceability and measurable tests; design approval is not evidence of implementation |

## Sprint 2 handoff and open decisions

Architecture decisions V01–V09 and V11–V12 are approved; V10 is conditional. The following is a design-to-implementation handoff, not a list of reopened choices.

| Decision / verification | Status and follow-up |
|---|---|
| Object storage | V02 SeaweedFS approved; exact image pin and S3 smoke test pending |
| Dependency versions | V10 candidates; validate BOMs, images, exact locks before use |
| Checkpoint mapping | Source access still blocked at last recorded attempt; verify concrete paths, model IDs, hashes, provenance and licensing; run both CPU models |
| API/DTO/error contracts | V09 approved; reconcile Sprint 2 catalogues P00.03, generate/validate OpenAPI/AsyncAPI/JSON schemas P00.07 |
| Identity | V04 approved; exact implementation and security tests pending |
| Image validation | V05 approved; resolve single EXIF orientation correction with metadata removal; verify model wrapper |
| Retention | V06 approved; reservation/deletion/expiry races and non-official result cleanup clarifications pending |
| Distributed consistency | V07–V08 approved; exact ambiguous submission, stale outcome, official visibility, event ordering and lock policies pending P00.08 |
| Retry and recovery | V07 approved; verify deadline/clock semantics, Pika heartbeat, RabbitMQ delivery limits and DLQ operator workflow |
| Testing | V12 approved; 66 requirement-level links P00.09, integration/E2E/performance tests later |
| Config and networking | V11 approved; exact configuration paths, image tags, credentials, Compose smoke tests pending |
| Documentation consistency | P00.03–P00.09 reconcile simplified Sprint 2, BPMN/UML/ERD, 12 formal sequences, machine-readable contracts and traceability |

See [baseline](../../decisions/IMPLEMENTATION-BASELINE.md), [plan](../../decisions/IMPLEMENTATION-PLAN.md), [open issues](../../decisions/OPEN-ISSUES.md) and [P00.02 verification](../../verification/P00.02-REPORT.md). No application source or runtime changes in this task.

### Official Sprint 1 deliverable checklist

| Deliverable | Location |
|---|---|
| D1 — Global microservices architecture | T1.13; SVG/PNG/DOT |
| D2 — Service description sheets | T1.5 (four services) |
| D3 — Interservice communication matrix | T1.8 and T1.9 (REST and events), T1.11 security addition |
| D4 — Technology/database table | T1.6 and T1.7 |
| D5 — Architectural justification | T1.14 |

### How to use this reference with a coding agent

Provide this entire folder as context. Treat validated scope and service ownership as constraints. Do not reopen approved choices; track V10 verification and explicit implementation clarifications in the plan. Do not create extra services, rewrite ML models, introduce cloud tooling or add clinical claims. Check existing source and model artifacts before integrating. Produce Sprint 2 design contracts before writing implementation code. The diagrams are conceptual; the Markdown is the authoritative decision record when details are omitted from a diagram.
