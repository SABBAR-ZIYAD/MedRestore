# T2.14 — Internal architecture (revision 1.1)

Approved V01–V12; V10 conditional. Component names below are design names, not existing Java classes. The four internal architecture diagrams were reconciled in P00.05; see [diagram catalogue](DIAGRAM-CATALOGUE.md).

Java: controller → application service → repository → entity; DTO + mapper at boundary, Bean Validation, exception handler, Spring Security, configuration. Transactions in application service, no remote I/O under locks. Package names decided in scaffold; no shared domain/entity JAR across services.

| Service | Main components (source internal architecture) |
|---|---|
| Identity | AuthController, UserController, AdminController, SessionValidator, AuthService, UserService, AdminService, UserRepository, SessionRepository, RefreshTokenRepository, RoleRepository, JwtSigner |
| Asset | AssetController, InternalAssetController, AssetService, ReservationService, RetentionScheduler, AssetRepository, ReservationRepository, OutboxRepository, StorageClient, RestorationClient, TerminalEventConsumer, OutboxPublisher |
| Restoration | RestorationController, ModelController, InternalRestorationController, JobService, RetryService, ModelService, RecoveryScheduler, JobRepository, AttemptRepository, ModelRepository, OutboxRepository, AssetClient, OutcomeConsumer, AssetEventConsumer, OutboxPublisher |
| Inference | consumer, processor, preprocessing, model_registry, postprocessing, asset_client, outcome_publisher, health, config; Pydantic, HTTPX, Pika, PyTorch; separate HTTP monitoring from worker; no JPA/repository |

Frontend: React SPA using Router, TanStack Query, native Fetch. Auth state in memory; cookies managed by browser; guarded routes and roles (server remains authoritative); one in-flight refresh per browser context, no blind refresh retry. Workspace, upload, model selection, job status, original/result comparison, persistent history, profile/admin. Clearly label result 64×64. Binary URLs fetched with bearer authorization (e.g. blob URLs, revoke when unused); no token in query string/localStorage. Display dependency outage without forced logout on 503. Use safe user-facing error messages; don't auto-submit mutations twice.

## Component responsibilities and transaction boundaries

| Service | Application and boundary responsibilities | Persistence / external adapters |
|---|---|---|
| Identity | AuthController: registration/login/refresh/logout; UserController: own profile; AdminController: list/status/roles; SessionValidator: authoritative session check; AuthService: normalized email, Argon2id, JWT, rotation; AdminService: last-admin and no-self-change safeguards; bootstrap only when no administrator exists; bounded in-memory throttling. | User/Role/Session/RefreshToken repositories; session lock on rotation, serialized admin operations with actor revalidation; actual status/role change revokes sessions atomically. JwtSigner holds private key; other services validate public key. No AMQP business events. |
| Asset | AssetController: upload/list/metadata/preview/download/delete; InternalAssetController: source/reservation/content/result; AssetService: format/limits/sanitization/ownership, official result check; ReservationService: source lock, idempotent reserve/release; RetentionScheduler: every 5 min, retries DELETING. | Asset/Reservation/Outbox repositories; StorageClient (AWS SDK v2, SeaweedFS only here), RestorationClient (official-result check); TerminalEventConsumer atomically releases reservation and updates expiry; OutboxPublisher 1s poll, confirmed routable publication. S3 I/O outside row locks; retain deletion metadata. |
| Restoration | RestorationController: submit/status/history/retry; ModelController: available pinned models; InternalRestorationController: official-result authorization; JobService: reserve before durable job/attempt/outbox commit; RetryService: three attempts, backoffs 5s/15s; RecoveryScheduler every 10s, fixed 60s processing deadline; ModelService: canonical names/version. | Job/Attempt/Model/Outbox repositories; AssetClient with Eureka-backed RestClient; OutcomeConsumer applies attempt fence, conditional transition under job lock; AssetEventConsumer updates availability, not terminal status; OutboxPublisher 1s poll, available_at scheduling. No broker I/O while holding business locks. |
| Inference | consumer validates message envelope and command; processor coordinates Started confirmation, source retrieval, preprocessing, CPU model execution and result registration; model_registry validates manifest/checkpoint hashes; postprocessing validates shape/finite output and PNG; outcome_publisher confirms outcome before ACK; health/config separated from processing. | Python HTTPX via Docker DNS, Pika, Pydantic, PyTorch, Pillow, NumPy; one worker, prefetch 1; keep broker I/O responsive and ACK on channel thread (EC-11); no database, no direct S3, no public REST. |

## Cross-cutting adapters

- Java services: controller → application service → repository/entity; DTO/mapper and Bean Validation at boundaries; RFC 9457-style Problem Details; scoped internal tokens, JWT validation where applicable, RBAC and resource ownership. Never share JPA entities across services.
- Gateway: explicit public route allowlist, `/api` stripping, active-session check, fail closed 503 on Identity outage. Other upstream timeouts 504. No direct browser access to business services or internal endpoints.
- Java-to-Java business REST uses Eureka/load-balanced RestClient; Python and infrastructure use Docker DNS. Connection 2s, standard read 10s, binary deadline 30s bounded by remaining attempt budget; selective circuit breakers without authorization-success fallback.
- Config Server native read-only config; secrets/environment/mounted keys injected directly, private key only Identity. Same-origin React/Nginx HTTPS; explicit local loopback synthetic-data exception. Optional Prometheus/Grafana/Jaeger; structured logs, correlation and trace propagation; no secrets/image bytes in logs.
- Restoration accepts jobs durably during broker outage; liveness distinct from readiness. Inference private health endpoint responsive independently of computation; unready if required models/broker unavailable.

## Verification boundaries

No code, SQL migrations, generated contracts or runtime verification are part of this document revision; diagram reconciliation is recorded in P00.05. Exact model files, versions and dependency pins are conditional V10. EC-01–EC-14 remain tracked in the [implementation plan](../../decisions/IMPLEMENTATION-PLAN.md#4-explicit-edge-case-closure-register). See [baseline](../../decisions/IMPLEMENTATION-BASELINE.md) for detailed contracts and [diagrams](SPRINT-02-DESIGN.md) for working references.


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. Asset owns EXIF and private S3; short transactions outside remote calls. Restoration receipt clock, monotonic known deletion flags, provisional expiry; worker I/O owner thread and isolated child execution; backend Gateway credential and JWT, liveness/readiness split.
