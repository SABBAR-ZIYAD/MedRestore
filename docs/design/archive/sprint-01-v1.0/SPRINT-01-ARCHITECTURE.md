# MedRestore — Sprint 1: Microservices architecture

**Version:** 1.0 — consolidated architecture baseline  
**Scope:** local academic project, Docker Compose, synthetic or anonymized 2D medical images  
**Status:** T1.1–T1.13 explicitly validated; T1.14 completed in discussion, awaiting final explicit approval. No backend implementation or deployment is claimed.

> **Source and precedence:** This document consolidates the MedRestore project context and the decisions made in the Sprint 1 conversation. Later decisions to simplify the project for local execution supersede earlier production-oriented proposals. The academic assignment lists T1.1–T1.14 and the five deliverables below. Proposed defaults and unresolved implementation details are marked; do not mistake them for tested facts.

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

The intended system is a general-purpose experimental restoration application, not a diagnostic system or patient management platform. The objective is to demonstrate Spring Boot microservices and distributed systems concepts locally; production hosting and clinical compliance are out of scope.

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

`PENDING`: accepted, awaiting execution; `PROCESSING`: executing; `COMPLETED`: result registered and available at completion; `FAILED`: processing exhausted or non-retryable. A completed historical job may later reference a deleted/expired result; represent availability separately (implementation detail to specify in Sprint 2).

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

Performance objectives are provisional and unbenchmarked. Define hardware, concurrency, warm-up, queue wait and measurement boundaries during testing. Upload limits also need a decoded-pixel cap. Expiration of abandoned uploads, active jobs and multiple jobs sharing a temporary asset requires an exact lifecycle rule in Sprint 2. The prohibition on identifying data does not guarantee anonymity: do not use real patient data in the demonstration.

### Image processing and scope

PNG/JPEG inputs, 2D grayscale, maximum 10 MB, single source image per job, resize to 64 × 64, normalize to `[0,1]`, restore, postprocess and encode PNG (proposed default). Preserve the uploaded original separately; visual comparison should clearly show that the result is low-resolution. Temporary mode expires files; persistent mode retains a personal library and history, supports reuse and manual deletion. Automatic mode uses DnCNN as the configured default; manual mode selects DnCNN or LightUNet. No extra ML selection algorithm.

Excluded: DICOM, 3D scans, full-resolution restoration, batch jobs, patient records, diagnosis, clinical decision support, email notifications, job cancellation, dynamic model deployment, online training, advanced administrative dashboards. No clinical validation or medical-device claim.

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

**Deliverable D2.** API paths, event names and conceptual attributes are the accepted design baseline; detailed DTOs, class diagrams, error contracts and schema constraints belong to Sprint 2. External identifiers are not foreign keys across databases.

### MS-01 — Identity Service

- Owns user accounts, roles, status, sessions and refresh tokens; registers/authenticates/logs out users; manages profiles, roles and activation/suspension; issues and revokes sessions; logs security actions.
- Excludes images, jobs, models and file storage. No business-service dependency. Uses `identity_db`; potential AMQP identity events were discussed, but gateway session validation is the chosen immediate revocation mechanism.
- Conceptual entities: `User(id,email,passwordHash,fullName,status,createdAt)`, `Role(id,name)` (many-to-many), `Session`, `RefreshToken` (hashed opaque token, expiry, revocation/rotation state). Exact relations and fields to design later.
- Security: Argon2id, signed RS256 JWT, role checks, protected administrative endpoints. Reject invalid credentials; fail closed if unavailable. Can scale independently with shared owned database.

| Method | Proposed service endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Register |
| POST | `/auth/login` | Authenticate |
| POST | `/auth/logout` | Revoke session |
| POST | `/auth/refresh` | Rotate refresh token and issue access token |
| GET/PATCH | `/users/me` | Read/update profile |
| GET | `/admin/users` | List users |
| PATCH | `/admin/users/{id}/status` | Activate/suspend |
| PATCH | `/admin/users/{id}/roles` | Assign roles |
| Internal (T1.11) | Session-status endpoint (path TBD) | Gateway verifies active session/account |

Candidate events from T1.5: `UserRegistered`, `UserSuspended`, `UserReactivated`, `UserRolesChanged`. They are not needed by the current operational queue topology; no consumer contract is finalized. Do not add queues solely for them unless required later.

### MS-02 — Asset Service

- Owns original/restored image metadata, object keys, ownership, storage modes, deletion and expiration. Validates uploads, provides previews/downloads, registers result files and cleans up expired objects. Owns `asset_db` and private S3-compatible image storage.
- Excludes model selection, inference and job orchestration. Uses object storage and RabbitMQ; does not access other databases. Secure ownership checks for user requests and scoped service credentials internally.
- Conceptual `ImageAsset(id,ownerId,type,storageMode,objectKey,contentType,size,width,height,status,createdAt,expiresAt,sourceAssetId)`. Types `ORIGINAL/RESTORED`, modes `TEMPORARY/PERSISTENT`, states `AVAILABLE/DELETING/DELETED`. Result registration must be idempotent by job identifier (additional field/constraint to design).
- Failure behavior: reject incomplete uploads, retry failed deletions, reconcile metadata/object discrepancies, avoid deletion during active inference. Multiple instances require coordination for cleanup; no production HA target.

| Method | Proposed service endpoint | Purpose |
|---|---|---|
| POST | `/assets` | Multipart upload with storage mode |
| GET | `/assets` | Persistent asset library |
| GET | `/assets/{id}` | Metadata |
| GET | `/assets/{id}/preview` | Preview |
| GET | `/assets/{id}/download` | Download |
| DELETE | `/assets/{id}` | Delete owned image/result |
| GET | `/internal/assets/{id}` | Validate existence, status and owner |
| GET | `/internal/assets/{id}/content` | Retrieve source binary |
| POST | `/internal/assets/results` | Idempotently register result |

Publishes `AssetDeleted`, `AssetExpired`; candidate `AssetUploaded` is not bound in the current T1.9 topology. Consumes `RestorationCompleted`, `RestorationFailed` for retention coordination.

### MS-03 — Restoration Service

- Owns restoration jobs, processing attempts, model catalogue metadata and source/result associations. Verifies source ownership/availability via Asset, resolves model/version, creates jobs, dispatches commands through outbox, consumes outcomes, tracks retries and history. Uses `restoration_db` and RabbitMQ.
- Excludes image binaries, neural-network computation and authentication management. Secure job ownership; internal calls carry authenticated context. Can operate independently of worker uptime, subject to other dependencies.
- Conceptual entities: `RestorationJob(id,userId,sourceAssetId,resultAssetId,modelVersionId,mode,status,attemptCount,inferenceDuration,createdAt,completedAt,failureReason)`, `ModelVersion(id,modelName,version,available,defaultModel)`, `ProcessingAttempt(id,jobId,attemptNumber,status,errorCode)`, `OutboxMessage`. Job → ModelVersion N:1; Job → Attempt 1:N. No cross-database FK.
- Automatic mode uses configured DnCNN default; manual mode accepts either model. Resolve and persist exact model version at job creation; retries use same version. No admin-facing model registry.
- Failure behavior: bounded retries, durable dispatch, ignore stale attempt outcomes, mark complete only after result asset registration; preserve job status, handle deleted assets.

| Method | Proposed service endpoint | Purpose |
|---|---|---|
| POST | `/restorations` | Submit job, return 202 + ID |
| GET | `/restorations` | Persistent restoration history |
| GET | `/restorations/{id}` | Job status, metadata, result reference |
| POST | `/restorations/{id}/retry` | Retry eligible job within agreed limits |
| GET | `/models` | Available models |

Example request: `{"sourceAssetId":"asset-001","mode":"MANUAL","model":"DnCNN"}`. Response HTTP 202: `{"jobId":"job-001","status":"PENDING"}`. Publish `RestorationRequested`, `RestorationCompleted`, `RestorationFailed`; consume `InferenceStarted`, `InferenceSucceeded`, `InferenceFailed`, `AssetDeleted`, `AssetExpired`.

### MS-04 — Inference Service

- Stateless Python/PyTorch worker with no business database. Consumes commands, retrieves input via Asset REST, decodes/validates, resizes, normalizes, loads versioned checkpoints, calls existing `restore()`, postprocesses, registers output via Asset, publishes outcome and inference duration.
- No public API. Internal health/metrics HTTP endpoints only. Dependencies: Asset, RabbitMQ, read-only mounted checkpoints; CPU-first. No direct access to PostgreSQL or S3. Does not manage user accounts, history, retention or training.
- Consumes `RestorationRequested`, publishes `InferenceStarted`, `InferenceSucceeded`, `InferenceFailed`. Manual acknowledgement only after outcome confirmed and result registered when successful. Redelivery may repeat computation but must not duplicate visible results. Multiple workers can consume the same queue; start with one.

![Inference pipeline](diagrams/06-inference-pipeline.svg)

### Conceptual data ownership

| Data | Exclusive owner |
|---|---|
| Accounts, roles, sessions, refresh tokens | Identity |
| Image metadata, object keys, original/restored files, retention | Asset |
| Jobs, status, attempts, result associations, model catalogue, dispatch outbox | Restoration |
| Model artifacts and inference execution | Inference |

### Repository organization (proposed target)

```text
medrestore/
├── services/
│   ├── identity-service/
│   ├── asset-service/
│   ├── restoration-service/
│   └── inference-service/   # reuse existing Python package
├── gateway/
├── infrastructure/        # discovery, config, observability, DB init
├── config-repo/
├── frontend/
├── docs/
└── compose.yaml
```

Do not reorganize existing code until implementation planning. This documentation ZIP is not the code repository.

## T1.6 — Technologies and frameworks

**Deliverable D4 (with T1.7).** The final scope is local Docker Compose. Exact version pins are implementation work; use mutually compatible Spring Boot/Spring Cloud releases (the initial 4.0.x/2025.1.x recommendation is not a requirement; use the course-compatible version). Java 21 and PostgreSQL 17 are the baseline. The latest version is not a project objective.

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
| Files | Local S3-compatible storage; AWS SDK for Java v2 | Private image objects, standard API |
| Gateway | Spring Cloud Gateway | Explicit routing and token validation |
| Discovery | Eureka, Spring Cloud LoadBalancer | Course infrastructure concepts |
| Config | Spring Cloud Config, native filesystem mode | Centralized non-secret configuration |
| Resilience | Resilience4j / Spring Cloud CircuitBreaker | Bounded failures |
| Observability | Actuator, Micrometer, Prometheus, Grafana, OpenTelemetry, Jaeger | Optional demo profile; Docker logs |
| Frontend | React, TypeScript, Vite; Fetch API; TanStack Query and React Router proposed | Client-only UI, job polling |
| Local environment | Docker Compose, volumes, private network, `.env` | Reproducible single-host demo |
| Development tools | Git/GitHub, Bruno or Postman, Markdown/Graphviz; k6 optional | Local collaboration and verification |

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
| Spring AMQP | Optional identity events | ✓ | ✓ | — |
| RestClient | — | — | ✓ | — |
| Python / PyTorch / Pillow / NumPy | — | — | — | ✓ |
| Pika / HTTPX | — | — | — | ✓ |
| Health / metrics / tracing | ✓ | ✓ | ✓ | ✓ |
| Docker | ✓ | ✓ | ✓ | ✓ |

Earlier proposals for Spring Authorization Server, Keycloak, Loki/Tempo, a fully automated CI/CD deployment, cloud infrastructure and production-grade configuration are not the final baseline. T1.11 selects direct JWT issuance; T1.12 selects Jaeger and Docker logs. SeaweedFS was recommended for the local S3 endpoint; MinIO was mentioned as a course-compatible alternative. **Exact object storage product was left open.** The S3 interface is the agreed boundary; choose and pin a tested local image before implementation. Check actual Python dependencies and model artifacts in the repository rather than blindly upgrading them.

## T1.7 — Database per service

![Database and file ownership](diagrams/07-data-storage.svg)

| Service | Logical database | Principal tables / storage |
|---|---|---|
| Identity | `identity_db` | users, roles, user_roles, sessions, refresh tokens |
| Asset | `asset_db` | image assets, storage metadata, retention and lifecycle state; private object storage for binaries |
| Restoration | `restoration_db` | restoration jobs, model versions, processing attempts, outbox messages |
| Inference | None | Read-only mounted versioned checkpoints; ephemeral execution memory |

One PostgreSQL 17 Docker container with a persistent volume. Create three separate databases and three restricted service accounts; revoke inappropriate default access. Each Java service runs its own Flyway migrations against its database. Do not create cross-database foreign keys or allow service-to-service SQL. Use opaque identifiers and REST/events. Original and restored objects are private and accessible only through the Asset Service. The worker never directly accesses PostgreSQL or object storage. Model checkpoints are mounted into the inference container. One physical server is a shared failure point accepted for local scope.

## T1.8 — Synchronous communication

**Deliverable D3 (combined with T1.9).** Use REST/HTTP and JSON for metadata, multipart for image uploads and binary responses for image downloads. No gRPC, no duplicate Java HTTP client frameworks. The frontend only accesses the gateway. The gateway forwards protected requests with JWT; authentication endpoints have explicit public/refresh exceptions. Internal endpoints are not routed externally.

![Synchronous calls](diagrams/08-sync-communication.svg)

| Source | Destination | Purpose / endpoint or route | Protocol | Failure behavior |
|---|---|---|---|---|
| Frontend | Gateway | `/api/**` | HTTP(S)/REST | Standard error response |
| Gateway | Identity | `/api/auth/**`, `/api/users/**`, `/api/admin/**` | REST | 401/403 or 503/504 |
| Gateway | Asset | `/api/assets/**` | REST, multipart/binary | 400/403/404/409 or 503/504 |
| Gateway | Restoration | `/api/restorations/**`, `/api/models/**` | REST | 400/403/404/409 or 503/504 |
| Restoration | Asset | GET `/internal/assets/{id}`; verify source/owner/status | REST | Reject job if invalid; 503/504 if unavailable |
| Inference | Asset | GET `/internal/assets/{id}/content` | REST/binary | Retry transient failures, fail permanent failures |
| Inference | Asset | POST `/internal/assets/results` | REST/multipart | Idempotent registration; retry transient failures |
| Gateway | Identity | Internal session-status check for protected requests (T1.11 addition) | REST | Fail closed if unavailable |
| Asset | Object storage | Store/read/delete objects | S3 API | Fail safely; retry cleanup |

Example Asset validation response: `{"assetId":"asset-001","ownerId":"user-001","storageMode":"PERSISTENT","status":"AVAILABLE"}`. Restoration compares owner to authenticated subject. The gateway returns HTTP 202 with job ID after durable job/outbox creation, not after inference. Client polls job status and downloads the result via Asset.

### Service addresses and clients

All Java business services can listen on container port 8080; Python health/metrics on 8000. Docker DNS: `identity-service:8080`, `asset-service:8080`, `restoration-service:8080`, `inference-service:8000`, `api-gateway:8080`. T1.10 retains Eureka for Java service discovery and gateway `lb://` routes; Python uses Docker DNS. Internal Java REST can use discovery-backed RestClient or fixed Compose hostname (choose one consistent approach in implementation). Frontend uses Fetch, Java uses RestClient, Python uses HTTPX.

Error baseline: 400 invalid request; 401 unauthenticated; 403 unauthorized; 404 missing; 409 unavailable asset/conflict; 503 dependency unavailable; 504 timeout. Proposed connection timeout 2 s, response timeout 10 s; tune for binary operations. No blind retry of non-idempotent POST. T1.11 adds session verification, so Identity outage blocks protected requests intentionally.

## T1.9 — Asynchronous communication

![RabbitMQ topology](diagrams/09-async-topology.svg)

Single local RabbitMQ container using AMQP 0-9-1 and JSON, Spring AMQP for Java, Pika for Python. One main topic exchange `medrestore.exchange`, three operational durable queues and one dead-letter queue via a dead-letter exchange. Persistent messages, manual acknowledgements, publisher confirms, application idempotency. At-least-once delivery, not exactly-once.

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

Identity and AssetUploaded candidate events from T1.5 have no finalized consumers or operational bindings. No image bytes or JWTs in messages. Include correlation ID and propagate trace context in headers. Event schema versioning is an implementation detail.

Example command:

```json
{
  "eventId": "evt-001",
  "jobId": "job-001",
  "sourceAssetId": "asset-001",
  "model": "DnCNN",
  "modelVersion": "1.0",
  "attempt": 1,
  "correlationId": "corr-001"
}
```

Example success event:

```json
{
  "eventId": "evt-002",
  "jobId": "job-001",
  "resultAssetId": "asset-002",
  "attempt": 1,
  "inferenceDurationMs": 125,
  "correlationId": "corr-001"
}
```

IDs and timing are illustrative. Failure events need error code and retryability; started events need job ID and attempt; asset events need asset ID. Final event catalogue belongs in Sprint 2.

### Reliable workflow

1. Validate source via REST. Persist job + outbox entry in one transaction; return HTTP 202.
2. Scheduled outbox publisher sends command with confirm and tracks published state. Detect unroutable messages as well as broker failures (implementation detail).
3. Worker consumes with prefetch 1, reports started, fetches image, restores, registers result via Asset with an idempotent job identifier, publishes confirmed outcome, then acknowledges command.
4. Restoration validates outcome against current job/attempt, deduplicates events and persists status. Publish terminal event reliably for Asset retention handling.
5. Asset consumes terminal event and schedules temporary expiration. Asset deletion/expiry events notify Restoration.

Up to three business attempts, including the first; retry transient network/service/timeouts, not invalid image, unsupported model or deleted source. Redelivery is distinct from incrementing the business attempt counter. Repeated delivery may repeat computation but must not duplicate visible result assets. Recovery of stuck jobs and race conditions detailed in T1.12 and Sprint 2. RabbitMQ image `rabbitmq:4-management` proposed (pin exact tag later); AMQP 5672, management dashboard localhost:15672, Docker volume; one initial worker.

## T1.10 — Infrastructure services

The original academic task explicitly calls for API Gateway, Service Discovery and Config Server. Retain all three locally, even though Docker DNS and local files could otherwise suffice.

![Local infrastructure](diagrams/10-infrastructure.svg)

| Infrastructure | Purpose | Local configuration |
|---|---|---|
| Spring Cloud Gateway | Explicit route mapping, CORS, JWT validation, session check | Host localhost:8080; `lb://identity-service`, `lb://asset-service`, `lb://restoration-service` |
| Eureka Server | Register/discover Java service instances | Container `discovery-server`; optional localhost:8761 dashboard |
| Spring Cloud Config | Central non-secret YAML configuration | Native filesystem mode; mounted `config-repo/` |
| Docker Compose | Local lifecycle and network | Private service network; no cloud or Kubernetes |
| PostgreSQL | Three owned databases | Persistent volume; internal port 5432 |
| RabbitMQ | Job/message transport | Persistent volume; internal 5672; optional localhost dashboard |
| Object storage | Original/restored image binaries | Private S3 endpoint, persistent volume |

Config files: `application.yml`, `identity-service.yml`, `asset-service.yml`, `restoration-service.yml`, `api-gateway.yml`. Store URLs, timeouts and service settings in Config Server; passwords in environment variables, signing keys in mounted files, Python configuration in env. Do not commit actual secrets; provide `.env.example`. Gateway uses explicit route allowlist, not indiscriminate discovery exposure. Python does not need Eureka or Config Server integration.

Start data infrastructure, Config/Eureka, business services, gateway, frontend; configure actual health-based dependencies without unnecessary startup coupling. Proposed `docker compose up -d --build`. The Config/Eureka endpoints must be known at bootstrap via local configuration. No production high-availability or cloud provisioning.

## T1.11 — Security strategy

![Security and trust boundaries](diagrams/11-security.svg)

Spring Security + Identity-issued signed JWT, not a full OAuth2 authorization server or Keycloak. Standard Spring JWT encoder/decoder support; avoid inventing cryptographic primitives. The authorization roles and ownership matrix from T1.2 apply everywhere.

| Control | Selected baseline |
|---|---|
| Passwords | Argon2id hashes (use framework-supported implementation) |
| Access tokens | RS256 JWT, proposed 15 min TTL; verify signature, issuer, audience and expiry |
| Signing keys | Private RSA key mounted only into Identity; public key mounted into validating services |
| Refresh tokens | Opaque random tokens, hash in identity DB, proposed 7-day TTL, rotate on refresh |
| Sessions | Identity owns session state; revoke on logout/suspension |
| Immediate revocation | Gateway checks active session/account for protected requests; fail closed on Identity failure |
| Browser | Access token in memory; refresh cookie HttpOnly with appropriate Secure/SameSite/CSRF controls |
| Authorization | RBAC + service-level owner checks; authenticated user ID from security context, not body |
| Internal REST | Dedicated scoped service credential; Restoration passes verified user context; worker limited to retrieval/result registration |
| Broker/database/storage | Separate credentials, least privilege, private network |
| Network | Only application gateway/frontend bound to host by default; dashboards localhost only |
| Transport | HTTPS requirement; documented loopback HTTP exception only for local synthetic data |
| Audit | Structured security logs without tokens, passwords or image contents |

### Authentication flow

Visitor registers with ROLE_USER, logs in with email/password; Identity verifies hash and active status, creates session and returns access token plus refresh cookie. Gateway validates token and checks session status; protected service validates JWT and enforces role/ownership. On refresh, rotate stored refresh token; on logout/suspension revoke sessions. Role changes must invalidate stale elevated sessions or be evaluated in the session check (mechanism not yet specified). Internal routes bypass public gateway by design, so enforce service authentication there and do not allow user requests to bypass session validation. Account bootstrap/admin assignment, refresh replay handling, cookie and CORS configuration are implementation details.

### Upload and privacy controls

Validate actual PNG/JPEG contents, file size (10 MB), decoded dimensions/pixel count and grayscale compatibility; reject malformed images; use generated UUID names and private object keys. Strip unnecessary embedded metadata, preserve original pixel data where relevant, and verify ownership on all downloads. Retention applies to original and restored objects. Do not assume metadata stripping removes identifying text in pixels. Use anonymous/synthetic data only; no clinical compliance claims. No unrestricted administrator access to users' images.

## T1.12 — Resilience, monitoring and tracing

### Resilience baseline

| Mechanism | Implementation baseline |
|---|---|
| Timeouts | RestClient and HTTPX; proposed 2 s connect/10 s response |
| Business retries | Restoration coordinates up to 3 attempts; delays 5 s then 15 s |
| Circuit breaker | Resilience4j on selected Java dependency calls |
| DLQ | RabbitMQ isolates rejected/poison messages |
| Idempotency | Unique job/result constraints and event deduplication |
| Transactional outbox | Job + pending command transaction, scheduled publisher; reliable terminal events |
| Stuck jobs | Scheduled recovery task with attempt/deadline checks |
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

**Concurrency and recovery details still open:** how to reserve/lock an asset while a job is active, coordinate delete/expiry against in-flight results, recover orphaned objects, set lease/deadline and avoid late attempts overwriting newer ones, and prevent redelivery loops. Do not treat DLQ as automatically updating job status; recovery/reconciliation must account for rejected commands. Three attempts is the business limit; exact manual retry semantics must be aligned with it. Thresholds and targets are untested.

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

**Deliverable D1.** The approved diagram is included as an SVG, editable DOT source and PNG fallback.

![Global MedRestore microservices architecture](diagrams/13-global-architecture.svg)

[Open SVG](diagrams/13-global-architecture.svg) · [PNG fallback](diagrams/13-global-architecture.png) · [Editable source](sources/13-global-architecture.dot)

Solid lines represent synchronous HTTP/SQL/storage; dashed orange lines represent AMQP; dotted lines represent infrastructure. Shared discovery/configuration/telemetry connections are summarized in the diagram legend. The actual runtime security policies are defined in T1.11; visual grouping is not proof of enforcement.

### Container inventory

| Group | Services | Count |
|---|---|---:|
| Business | identity-service, asset-service, restoration-service, inference-service | 4 |
| Spring Cloud | api-gateway, discovery-server, config-server | 3 |
| Data and messaging | postgres, rabbitmq, object-storage | 3 |
| Optional observability | prometheus, grafana, jaeger | 3 |
| Optional frontend container | frontend (Vite can run outside Compose) | 1 |

10 core backend containers; 13 with observability; 14 with containerized frontend. No additional OpenTelemetry collector assumed for this local design; send supported telemetry directly to Jaeger or document any additional component if required. The count assumes a single-container S3-compatible storage choice.

### End-to-end sequence

![End-to-end flow](diagrams/14-end-to-end.svg)

Authenticate → upload/validate → create job with exact model version → persist job/outbox → return 202 → RabbitMQ command → worker retrieves asset → inference → result registration → RabbitMQ outcome → restoration status update → terminal event to Asset → client polls status and retrieves result. Original asset is never overwritten.

## T1.14 — Architectural and technological justification

**Deliverable D5.** This section records the final reasoning and alternatives. It was presented in the conversation, but not separately explicitly validated before this documentation request.

| Decision | Rationale | Alternative / accepted trade-off |
|---|---|---|
| Microservices | Course requires distributed architecture; independent responsibility and Java/Python separation | Monolith simpler; network failures and distributed consistency increase complexity |
| Four business services | Identity, files, orchestration and computation have distinct ownership | Combine Asset/Restoration for fewer calls or add fine-grained services; neither is preferred |
| Java 21 + Spring Boot | Course and team alignment, mature persistence/security/messaging ecosystem | Quarkus/Micronaut unnecessary for the assignment |
| Python + PyTorch | Reuse existing trained models and `restore()` | Java rewrite or framework migration provides little benefit |
| React/TypeScript/Vite | Lightweight client-only upload, polling and comparison | Angular viable; SSR/Next.js not required |
| PostgreSQL | Relational entities, constraints, transactions and outbox | MySQL viable; MongoDB has no compelling use case here |
| One instance / three databases | Logical data ownership, separate credentials, low local resource use | Multiple DB containers improve physical isolation but add overhead; shared failure accepted |
| S3-compatible object storage | Separate binary lifecycle from relational metadata, private access | Filesystem simpler; BLOB storage possible but couples metadata/files; vendor not yet finalized |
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

Explicit exclusions: Kubernetes, cloud infrastructure, Kafka, Redis, MongoDB, Elasticsearch/ELK/Loki, service mesh, mTLS, separate audit/model-registry services, distributed database/broker clusters, Terraform, automated production deployment, real-patient workflows. A local GitHub CI check may be added if useful; it is not required infrastructure.

## Sprint 2 handoff and open decisions

The architecture is a baseline, not executable implementation. Sprint 2 should elaborate use cases, BPMN, class and sequence diagrams, owned data models, API contracts and event catalogue. Use the academic assignment for the exact Sprint 2 task list; do not infer its grading criteria from this file.

| Open decision / verification | Why it remains open |
|---|---|
| Object storage product and version | SeaweedFS recommended, MinIO alternative; select a working single-container S3 implementation |
| Dependency versions | Pin compatible Spring Boot/Cloud, Python/PyTorch, SDK and images after checking actual repository |
| Checkpoint mapping | Map concrete trained artifacts and model-version IDs; confirm availability/licensing/compatibility |
| API/DTO/error contracts | Proposed routes only; specify validation, paging, status semantics and binary formats |
| Identity | Admin bootstrap, role-change revocation, token/session schema, internal credential scopes, cookie/CORS/CSRF and local TLS |
| Image validation | Exact decoded-pixel cap, grayscale conversion versus rejection, PNG output, preservation of original, removal of metadata |
| Retention | Abandoned uploads, temporary assets with multiple jobs, active-job leases and expiration, deletion of associated metadata/history |
| Distributed consistency | Atomic/compensating result registration, idempotency keys, event deduplication, outbox routing confirms and Asset event reliability |
| Retry and recovery | Attempt fencing, stale event handling, stuck-job deadline, DLQ reconciliation, manual retry semantics |
| Testing | Define benchmark workload, check performance targets, fault injection and authorization tests |
| Config and networking | Exact service ports, route prefix stripping, discovery-backed RestClient versus DNS, health checks, secret injection |

### Official Sprint 1 deliverable checklist

| Deliverable | Location |
|---|---|
| D1 — Global microservices architecture | T1.13; SVG/PNG/DOT |
| D2 — Service description sheets | T1.5 (four services) |
| D3 — Interservice communication matrix | T1.8 and T1.9 (REST and events), T1.11 security addition |
| D4 — Technology/database table | T1.6 and T1.7 |
| D5 — Architectural justification | T1.14 |

### How to use this reference with a coding agent

Provide this entire folder as context. Treat validated scope and service ownership as constraints; identify any proposed defaults requiring confirmation before implementation. Do not create extra services, rewrite ML models, introduce cloud tooling or add clinical claims. Check existing source and model artifacts before integrating. Produce Sprint 2 design contracts before writing implementation code. The diagrams are conceptual; the Markdown is the authoritative decision record when details are omitted from a diagram.
