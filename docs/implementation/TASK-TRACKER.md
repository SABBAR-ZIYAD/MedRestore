# Current task tracker — backend greenfield

All 77 stable original task IDs retained. Statuses reflect the handoff, not application execution. `SUPERSEDED` = obsolete legacy task, `TRANSFERRED` = work retained under another ID, `EXTERNAL` = other owner (not passed), `CONDITIONAL` = local design prepared but formal gate open. `TODO — NEXT` = first task to execute. For implementation change statuses only on evidence and user review; use substep A–I from the execution guide. Full system gates remain in original plan and G00.

## Phase 00

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P00.01 | LOCAL COMPLETE | Design preparation completed locally; only outstanding validation as applicable. Extract active design into working `docs/design/`; inventory source/editable artifacts and document provenance; save baseline + plan under docs/decisions | [Historical report](../verification/P00.01-REPORT.md); No competing authoritative advanced contract; original archived |
| P00.02 | LOCAL COMPLETE | Design preparation completed locally; only outstanding validation as applicable. Update Sprint 1 T1.14 justification and open decisions V01–V11; keep FR/NFR/BR IDs intact | [Historical report](../verification/P00.02-REPORT.md); All 14 Sprint 1 tasks and five official deliverables indexed |
| P00.03 | LOCAL COMPLETE | Design preparation completed locally; only outstanding validation as applicable. Update simplified Sprint 2 design, data dictionary and internal architecture from baseline; SPEC-06/08 compensation, leases, claims, fencing, stale artifacts; SPEC-04 orientation and metadata | [Historical report](../verification/P00.03-REPORT.md); No advanced claim/lease/extra-table terminology in active contracts |
| P00.04 | CONDITIONAL | Design preparation completed locally; only outstanding validation as applicable. Review seven BPMN sources; add service responsibility lanes/participant boundaries and correct BPMN-05/06; align message vs sequence flows and expiry/deadline semantics | [Historical report](../verification/P00.04-REPORT.md); Editable .bpmn files load in bpmn.io; SVG render review; no invalid flows; all processes covered |
| P00.05 | LOCAL COMPLETE | Design preparation completed locally; only outstanding validation as applicable. Reconcile global + four service use cases, four class diagrams, three DB models, four internal architectures and communication matrix/diagram | [Historical report](../verification/P00.05-REPORT.md); All actors, entities, service ownership, calls, states match baseline; Inference stateless |
| P00.06 | CONDITIONAL | Design preparation completed locally; only outstanding validation as applicable. Replace ordered interaction flowcharts with 12 formal UML sequence diagrams using PlantUML; retain source + SVG | [Historical report](../verification/P00.06-REPORT.md); Lifelines, activations, alt/opt/loop, synchronous returns, async messages, transaction/ACK boundaries accurately represented |
| P00.07 | CONDITIONAL | Design preparation completed locally; only outstanding validation as applicable. Generate four OpenAPI files for 28 custom endpoints, 8 JSON schemas + AsyncAPI; canonical error codes, DTO types, optional/null, examples, media types, cookies/headers/status | [Historical report](../verification/P00.07-REPORT.md); Schema validation passes, count matches; Java/Python contracts unambiguous |
| P00.08 | CONDITIONAL | Design preparation completed locally; only outstanding validation as applicable. Resolve baseline implementation clarifications (see §4), register decisions in ADRs/open issues | [Historical report](../verification/P00.08-REPORT.md); No hidden change to approved scope; unresolved runtime gates explicitly tracked |
| P00.09 | LOCAL COMPLETE | Design preparation completed locally; only outstanding validation as applicable. Review 66-row traceability matrix (§15); link actual diagram/API/test locations as generated; update consistency report | [Historical report](../verification/P00.09-REPORT.md); Every FR/NFR has individual verification target, owner, status; no claim of executed tests |
## Phase 01

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P01.01 | SUPERSEDED | No legacy repo exists. Inspect actual new workspace in P02.01A; no legacy source audit. | No clone or history recovery. |
| P01.02 | SUPERSEDED | Old Python entrypoint/tests/checkpoints no longer exist. Coordinate new teammate artifacts via P06.01–02. | Actual external artifacts later; do not create DL code. |
| P01.03 | EXTERNAL | Teammate documents licenses/provenance and allowed distribution for fresh weights/demo data; backend consumes evidence at P06. | Real provenance/license, synthetic/anonymized fixtures; no claim yet. |
| P01.04 | SUPERSEDED | No original ML tests to rerun; teammate supplies new tests/dependency evidence. | No fictitious prior test baseline. |
| P01.05 | EXTERNAL | Teammate runs both real model CPU smoke tests, shares actual evidence for EC-10. | Two actual runs, shapes/finite values/checksums and measured timing. |
| P01.06 | TRANSFERRED | Verify Java pins in P02.01C, infrastructure in P02.03–09; teammate owns Python, frontend owner owns npm. | Version manifest, official compatibility sources, actual dependency/build/image evidence; V10 remains conditional. |
| P01.07 | EXTERNAL | Fresh verified model manifest from teammate; validate backend seed integration at P05.01/P06.01. | Actual names/version/hash/path/license; no placeholder release seed. |
| P01.08 | SUPERSEDED | No migration branch or legacy history. Fresh Git setup in P02.01B. | Workspace reviewed, no unrelated files overwritten. |
## Phase 02

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P02.01 | DONE — FOUNDATION SCAFFOLD ONLY | Fresh Maven monorepo with six Java application scaffolds, wrapper and documentation. All six passed full `clean verify`; effective POM and dependency trees inspected. [Build evidence](../verification/runtime/P02.01H-REACTOR.md), [setup README](../../README.md), [version manifest](../decisions/VERSION-MANIFEST.md). User continued to P02.02 after review; no business functionality claimed. | All six builds and applicable tests verified; actual Java pins; no DL/frontend scaffolding. |
| P02.02 | IN PROGRESS — SERVICE INJECTION VERIFIED; KEYS/TLS OPEN | Empty `.env.example`, preflight and [key/cert runbook](../runbooks/LOCAL-SECRETS-SETUP.md) remain. Compose now injects owning-service DB/broker/S3/token/admin/CSRF values and fails fast when required values are missing. Local `.env` Compose config passes; preflight still fails honestly because JWT/TLS files are absent. [Evidence](../verification/runtime/P02.02-LOCAL-CONFIG.md). | Secret scan clean; local config checks fail fast without required values |
| P02.03 | DONE — DISPOSABLE LAB EVIDENCE | PostgreSQL 17.12 image pinned by digest, three databases/owner roles initialized, PUBLIC connections revoked, private Compose network and persistent volume. [Fresh-volume, isolation and restart results](../verification/runtime/P02.03-POSTGRES.md). Application migrations/credential injection remain later tasks. | Fresh volume and restart smoke; DB privilege tests |
| P02.04 | IN PROGRESS — FRESH BROKER VERIFIED; OLD LAB MIGRATION OPEN | RabbitMQ 4.3.8 pinned, exact topology and scoped users. [Fresh lab smoke](../verification/runtime/P02.04-RABBITMQ.md) passed eight routes, AMQP confirms/mandatory returns/manual ACK, three rejects to DLQ, permission denials and restart persistence. Existing `medrestore-lab` queues retain stale limit 3; migrate them before application messaging. | Integration test routing for all 8 keys, unroutable confirm behavior, three failed deliveries → DLQ, restart persistence |
| P02.05 | DONE — DISPOSABLE S3 LAB | SeaweedFS 4.57 single container with private authenticated `medrestore-assets` bucket, dedicated volume and no host ports. [Authenticated CRUD, denied access and restart evidence](../verification/runtime/P02.05-SEAWEEDFS.md). Java AWS SDK integration remains with Asset implementation. | Valid credentials CRUD; invalid/anonymous denied; restart persistence; pin version |
| P02.06 | IN PROGRESS — LIVE CLOUD INTEGRATION VERIFIED | Native Config Server read `config-repo`; four Java clients fetched configuration and registered UP with Eureka. [Live evidence](../verification/runtime/P02.06-CLOUD.md). Missing Config Server caused fail-fast exit 1. Mandatory secret-key injection/fail-fast remains with P02.02; container-mounted config repo follows in P02.07. | Real config retrieval, service discovery health; no discovery-generated public routes |
| P02.07 | IN PROGRESS — PRIVATE COMPOSE + JAVA READINESS VERIFIED | Six Java images built from pinned Temurin, all nine backend containers started across five networks with zero published ports. Java Actuator readiness healthchecks pass after startup. Nginx foundation is retained, but the one-week MVP will use Caddy after the business services and Gateway. [Compose evidence](../verification/runtime/P02.07-COMPOSE.md). | Compose config and startup evidence, no internal ports exposed, security boundary and topology recorded; actual full stack counts deferred. |
| P02.08 | DONE — BACKEND FOUNDATION CI | Backend CI covers six-module Maven, custom design contract scripts, Compose config and six Java images. [Clean GitHub run passed](../verification/runtime/P02.08-CI.md) after executable-wrapper fix. Formal OpenAPI/AsyncAPI validation remains G00 work; no ML/frontend workflow. | Clean reproducible backend clone/build; real CI logs when configured, external CI separately owned. |
| P02.09 | TODO | Observability profile skeleton and config; Actuator/metrics/OTLP settings; no secrets/logs leakage | Profile can start without affecting core app; later traces tested in G09 |
## Phase 03

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P03.01 | IN PROGRESS — MVP SCHEMA APPLIED | Flyway V1 creates five Identity tables and seeds `ROLE_USER`/`ROLE_ADMIN`; [local PostgreSQL evidence](../verification/runtime/P03.01-IDENTITY-SCHEMA.md). JPA mappings/repositories and normalized email enforcement in application code remain. | Real PostgreSQL Flyway+Hibernate validation, duplicate constraints |
| P03.02 | DONE — IDENTITY MVP | Registration, login, refresh, logout, private session validation, JWT verification, profile endpoints and Problem Details are implemented. Admin management, bootstrap, rate limits and extensive hardening are deferred beyond MVP. [local Identity evidence](../verification/runtime/P03.02-IDENTITY-REGISTRATION.md) | MVP authentication flow verified |
| P03.03 | TODO | JwtSigner RS256, claims/issuer/audience/expiry; session creation, current refresh hash, atomic rotate, revoke | JWT valid/invalid tests, concurrent refresh only one winner, old token rejected |
| P03.04 | TODO | Cookie/Origin/CSRF signing, refresh and logout handlers; secure same-origin auth and dev-only exception | Browser cookie flags/scope/clear, CSRF tests, logout revokes session |
| P03.05 | TODO | Private session validator verifies active user/session/roles and scoped gateway credential | Invalid JWT/session/scope rejected; session timeout fail closed |
| P03.06 | TODO | GET/PATCH profile; admin list/status/roles, serialized last-active-admin protection and actor revalidation | Own profile, forbidden role changes, no-op no revocation, real change revokes all target sessions |
| P03.07 | TODO | Bootstrap first admin, no reset/no silent promotion, restart-safe; in-memory rate limits with bounded counters | Restart preserves admin; concurrent bootstrap safe; 429 + Retry-After, trusted IP tests |
| P03.08 | TODO | Unit, MVC, PostgreSQL integration, contract tests for 9 public + 1 internal; Actuator metrics/logging | All identity tests pass; auth security and no secrets leakage |
## Phase 04

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P04.01 | IN PROGRESS — runtime migration applied | Flyway Asset schema applied to PostgreSQL 17.12; Asset started and registered with Eureka. S3 upload/read smoke test remains. | Schema validated; no cross-DB FK; real S3 smoke test |
| P04.02 | TODO | Secure upload multipart cap, signature+decode, dimensions/pixels, single frame/color validation, orientation/metadata sanitization, immutable original storage | Valid PNG/JPEG, 400 corrupt, 413 size/dimensions, 415 unsupported; EXIF orientation and metadata test; no overwrite |
| P04.03 | IN PROGRESS — auth and listing checked | Asset verifies RS256 bearer signature/issuer/audience/expiry and ROLE_USER; synthetic Identity login listed assets with 200; forged bearer returned 401. Metadata nullable expiry fixed. Binary and official-result checks remain. | Cross-user 404, admin-only 403, temporary direct ID, unofficial result denied, REST timeout mapping |
| P04.04 | IN PROGRESS — reserve guard added | Reservation now locks and verifies available, unexpired original and owner before insert. Race/idempotency/scoped caller tests remain. | Multiple jobs reserve same original; deletion race and conflict 409; no unsafe release |
| P04.05 | TODO | Internal worker binary retrieval + result upload; active reservation, 64×64 PNG, source owner/mode inheritance, per-attempt immutable result | Duplicate register returns same ID/object; wrong source/job/attempt rejected |
| P04.06 | TODO | Deletion state machine, original→associated results, result-only deletion, durable DELETING + S3 absence confirmation + outbox | Failed deletion retries; no SQL cascade; source retained on result delete |
| P04.07 | TODO | Terminal event consumer and retention scheduler every 5min; terminalAt+24h, monotonic original retention, duplicate no-op, active reservation protects | Injected-clock tests, multiple reservations, delayed terminal events, effective expiry, persistent no expiry |
| P04.08 | TODO | Asset outbox publisher with routing confirmation, idempotent deletion/expiry events; scoped RabbitMQ permissions | Broker outage/restart, duplicate events, durable outbox; no leaks |
| P04.09 | TODO | Unit/MVC/Testcontainers and S3/AMQP integration; contract tests all 6 public +5 private | Tests pass; mock official authority only for isolated unit/component tests, real integration in G07/G09 |
## Phase 05

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P05.01 | TODO | Flyway 4 tables, JPA constraints/indexes. Release model seed only from verified teammate manifest; isolated test fixtures permitted. | Real PostgreSQL constraints, unique attempt/model, max3, actual verified default/model seed or explicitly deferred. |
| P05.02 | TODO | Model catalogue and automatic/manual resolution; immutable version per job | Canonical DNCNN/LIGHT_UNET, AUTOMATIC omits model, unavailable model rejected |
| P05.03 | TODO | Job submission orchestration: source verify, generated job ID, acquire reservation, transactional job/attempt/outbox, 202 + Location, safe confirmed rollback | Durable 202 while broker down; uncertain commit handling documented; no locks over HTTP |
| P05.04 | TODO | GET status, persistent history, JobResponse availability/retry eligibility | Owner isolation; temporary direct status; correct paging/status/flags |
| P05.05 | TODO | Outbox publisher with available_at, retry delays, stable IDs, confirm/return/backoff | No lost durable command under simulated broker outage; duplicates possible and tested |
| P05.06 | TODO | Outcome consumer handles started/success/failure, job lock and attempt fence, exact error classification, terminal outbox | Duplicate/stale events no-op, success-before-started tested, deadline rule enforced |
| P05.07 | TODO | Recovery scheduler 10s, close timed-out attempts at 60s, retries 5s/15s, max 3; manual retry new job | Permanent no retry, transient max3, old job unchanged, no timeout for PENDING queue wait |
| P05.08 | TODO | Official-result authorization endpoint, asset deletion/expiration consumers and immutable status | Only matching official result accessible; flags monotonic per ID; terminal status never regresses |
| P05.09 | TODO | Unit/MVC/real PostgreSQL+RabbitMQ and Asset contract/integration tests; simulate concurrent state updates | All 5 public +1 internal routes; timeout/duplicate/redelivery tests; operator runbook draft |
## Phase 06

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P06.01 | EXTERNAL | Teammate builds actual inference loader and provides fresh trusted manifest/weights/image. Backend reviews integration contract only. | Both real model versions load; hash/license/readiness evidence; no invented versions. |
| P06.02 | EXTERNAL | Teammate owns preprocess/postprocess and real inference tests; backend verifies Asset orientation and result format at contract boundary. | No double orientation, finite 64×64 PNG; real model tests external. |
| P06.03 | TODO | Backend integration: approved isolated test worker/fixture exercises schema-valid AMQP command/outcome and scoped Asset binary/result calls. Teammate owns production worker. | Interoperability and malformed/scoped request tests with real infra; mock explicitly labeled. |
| P06.04 | TODO | Backend exercise redelivery, stale/duplicate, result registration and outcome fencing using test worker; coordinate real worker confirms/ACK/heartbeat with teammate. | Real broker/backend reliability evidence; worker-specific EC-11 real verification external. |
| P06.05 | EXTERNAL | Teammate exposes private health/readiness/metrics; backend ensures no public worker routing and integration health checks. | Real worker readiness evidence; private health never publicly routed. |
| P06.06 | BLOCKED — EXTERNAL ARTIFACT | Run actual integration with teammate worker and both verified models when delivered; no DL source development. | Real end-to-end CPU runs, actual manifest aligns seed; G06-real cannot pass with mock. |
## Phase 07

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P07.01 | TODO | Explicit public routes and StripPrefix=1, Eureka load-balanced resolution, only approved 20 public endpoints | All public routes resolve, internal/Actuator/worker paths blocked, no auto-discovery routes |
| P07.02 | TODO | JWT validation, authoritative session check for protected routes, scoped service token and forwarded JWT; public/refresh exceptions | Expired/revoked token, stale roles, suspended account, Identity outage 503 fail closed |
| P07.03 | TODO | Same-origin TLS edge and proxy controls (coordinate external UI), multipart overhead, trusted IP/Origin, cookie behavior, headers and standardized errors. | Backend API through HTTPS, max upload and auth tests; actual browser UI acceptance external. |
| P07.04 | TODO | Circuit breakers and timeouts; no blind POST retry, preserve 503/504/Problem Details, trace propagation | Dependency outage tests, broker down accepted jobs, no unauthorized fallback |
| P07.05 | TODO | Java 27 REST operations, all 8 message contracts and external health boundary; Bruno E2E with real Java services and isolated mock, then actual teammate worker when delivered. | Backend integration tests; real two-model evidence still required for G07 full. |
## Phase 08

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P08.01 | EXTERNAL | Frontend team owns original P08.01; no React/Vite/Playwright UI implementation by backend agent. Preserve API contract and coordinate integration. | Original frontend acceptance remains external; no execution claim. |
| P08.02 | EXTERNAL | Frontend team owns original P08.02; no React/Vite/Playwright UI implementation by backend agent. Preserve API contract and coordinate integration. | Original frontend acceptance remains external; no execution claim. |
| P08.03 | EXTERNAL | Frontend team owns original P08.03; no React/Vite/Playwright UI implementation by backend agent. Preserve API contract and coordinate integration. | Original frontend acceptance remains external; no execution claim. |
| P08.04 | EXTERNAL | Frontend team owns original P08.04; no React/Vite/Playwright UI implementation by backend agent. Preserve API contract and coordinate integration. | Original frontend acceptance remains external; no execution claim. |
| P08.05 | EXTERNAL | Frontend team owns original P08.05; no React/Vite/Playwright UI implementation by backend agent. Preserve API contract and coordinate integration. | Original frontend acceptance remains external; no execution claim. |
| P08.06 | EXTERNAL | Frontend team owns original P08.06; no React/Vite/Playwright UI implementation by backend agent. Preserve API contract and coordinate integration. | Original frontend acceptance remains external; no execution claim. |
| P08.07 | EXTERNAL | Frontend team owns original P08.07; no React/Vite/Playwright UI implementation by backend agent. Preserve API contract and coordinate integration. | Original frontend acceptance remains external; no execution claim. |
## Phase 09

| Task | Current status | Work / scope | Acceptance / evidence |
|---|---|---|---|
| P09.01 | TODO | Run backend-applicable original 28 E2E scenarios and all requirement targets; mark real model/browser parts external or blocked until evidence. | Actual pass/fail/skip/blocked and logs; preserve 66 rows. |
| P09.02 | TODO | Fault-inject worker stop/crash, broker outage, delayed/duplicate/malformed events, timeouts, DB/storage failure, Identity outage | Approved outcomes verified; safe manual recovery runbook exercised on disposable lab |
| P09.03 | TODO | Measure metadata and submission targets under original workloads; actual per-model CPU processing benchmark coordinated with teammate. | Actual backend k6 report; real model performance blocked until real runs. |
| P09.04 | TODO | Enable observability; metrics, Grafana demo dashboard, Jaeger traces HTTP+AMQP, structured logs, check secret/PII exclusion | Actual linked trace and metrics; no illustrative numbers as results |
| P09.05 | TODO | Clean clone/backend Compose startup, restart persistence, DB/network isolation, CI, pins; document actual topology and external artifacts. | Backend reproducibility verified; full-stack counts/checkpoints separately verified. |
| P09.06 | TODO | Reconcile diagrams/catalogues with actual implementation, 66 individual requirements evidence, assignment deliverable checklist, unresolved caveats | No documented interface drift; 29 design tasks addressed with artifact index |
| P09.07 | TODO | Backend API demo/runbooks and evidence; coordinate full UI and real models with team. Tag only after user review. | Honest backend demo; full project release not accepted without external evidence. |
