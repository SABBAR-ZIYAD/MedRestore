# MedRestore — Detailed Implementation Plan

**P00.08 supplement:** [Edge-case decisions](EDGE-CASE-REGISTER.md) and [SQL constraint contract](SQL-CONSTRAINT-CONTRACT.md) resolve ambiguous implementation details. EC-07/10/13 remain conditional; original approval/requirement text below is preserved.

**Revision:** 1.0 · **Date:** 2026-12-07 · **Status:** approved design; implementation not verified

Companion: [`IMPLEMENTATION-BASELINE.md`](IMPLEMENTATION-BASELINE.md). This plan is a proposed execution breakdown of approved V01–V12, not a claim that tasks have already been completed. Use as a coding-agent handoff and team backlog. IDs are stable; change status only when evidence exists.

## 1. Starting point and non-negotiables

- V01–V09, V11–V12 approved; V10 conditionally approved. Scope frozen. Existing academic design ZIPs are not source code. GitHub repository `https://github.com/yassineamjad/medRestore_sai-2.git` still not accessible from the latest attempted access; team needs authorized clone or source ZIP. Preserve existing Python ML, tests, weights and Git history. No guessed checkpoint files, dependency versions, fake results or clinical claims.
- Four business services, three independent PostgreSQL DBs, 12 business/outbox tables, 20 public + 8 internal REST endpoints, 8 AMQP messages, 3 attempts/job, private SeaweedFS, 11 steady-state core/full app containers (10 without frontend), 14 with optional observability. No extra services or tables without explicit review. Existing advanced design is reference only.
- Agent must inspect actual files before edits, reconcile contracts first, implement small coherent increments, run appropriate tests, report failures honestly, and keep changes reviewable. Source-of-truth order: approved decisions → baseline → active catalogues → Sprint 1 requirements; no unapproved redesign.
- A status of **TODO** means no verification evidence supplied; **BLOCKED** means an external prerequisite; **DESIGN APPROVED** does not mean built. No task is marked implemented here.

## 2. Execution order and parallelism

```mermaid
flowchart TD
  P0[00 Design consolidation] --> P1[01 Existing repo audit + V10]
  P1 --> P2[02 Foundation and infra]
  P2 --> P3[03 Identity]
  P2 --> P4[04 Asset]
  P4 --> P5[05 Restoration]
  P1 --> P6[06 Inference]
  P5 --> P6
  P3 --> P7[07 Gateway integration]
  P5 --> P7
  P6 --> P7
  P7 --> P8[08 Frontend]
  P8 --> P9[09 Verification + demo]
```

Identity and Asset can be developed in parallel after foundation and frozen contracts; Inference adapter/smoke tests can start as soon as actual models are recovered, integration after Restoration and Asset interfaces exist. Frontend contract-based development may start earlier with mocked APIs, but its acceptance gate requires real Gateway + services. No fixed schedule imposed; assignment's suggested six days concern design sprints, not this implementation backlog.

| Phase | Outcome | Prerequisites | Status |
|---|---|---|---|
| 00 | Corrected design and machine-readable contract baseline | V12 | TODO |
| 01 | Source audit and reproducible model/version manifest | authorized repo access, 00 design contract | BLOCKED on source access (audit and non-ML dependency research can begin independently) |
| 02 | Reproducible monorepo, local infrastructure | 00; 01 before modifying existing source | TODO |
| 03 | Identity secure sessions/admin | 02 | TODO |
| 04 | Asset storage/lifecycle | 02 | TODO |
| 05 | Restoration orchestration | 04 contracts + implementation | TODO |
| 06 | Real inference integration | 01, 04, 05 | TODO |
| 07 | Secure Gateway and complete API | 03–06 | TODO |
| 08 | Working React SPA | 07 (earlier mock work permitted) | TODO |
| 09 | Verified release/demo and academic handoff | all above | TODO |

## 3. Phase 00 — Consolidate design before development

Inputs: original `Taches Projet MS.pdf`, both design ZIPs, baseline, active catalogues. Keep original ZIPs and archived advanced folder intact. If repo unavailable, produce design changes in a local working copy and later commit with source history preserved.

| Task | Work and deliverables | Acceptance |
|---|---|---|
| P00.01 | Extract active design into working `docs/design/`; inventory source/editable artifacts and document provenance; save baseline + plan under docs/decisions | No competing authoritative advanced contract; original archived |
| P00.02 | Update Sprint 1 T1.14 justification and open decisions V01–V11; keep FR/NFR/BR IDs intact | All 14 Sprint 1 tasks and five official deliverables indexed |
| P00.03 | Update simplified Sprint 2 design, data dictionary and internal architecture from baseline; SPEC-06/08 compensation, leases, claims, fencing, stale artifacts; SPEC-04 orientation and metadata | No advanced claim/lease/extra-table terminology in active contracts |
| P00.04 | Review seven BPMN sources; add service responsibility lanes/participant boundaries and correct BPMN-05/06; align message vs sequence flows and expiry/deadline semantics | Editable .bpmn files load in bpmn.io; SVG render review; no invalid flows; all processes covered |
| P00.05 | Reconcile global + four service use cases, four class diagrams, three DB models, four internal architectures and communication matrix/diagram | All actors, entities, service ownership, calls, states match baseline; Inference stateless |
| P00.06 | Replace ordered interaction flowcharts with 12 formal UML sequence diagrams using PlantUML; retain source + SVG | Lifelines, activations, alt/opt/loop, synchronous returns, async messages, transaction/ACK boundaries accurately represented |
| P00.07 | Generate four OpenAPI files for 28 custom endpoints, 8 JSON schemas + AsyncAPI; canonical error codes, DTO types, optional/null, examples, media types, cookies/headers/status | Schema validation passes, count matches; Java/Python contracts unambiguous |
| P00.08 | Resolve baseline implementation clarifications (see §4), register decisions in ADRs/open issues | No hidden change to approved scope; unresolved runtime gates explicitly tracked |
| P00.09 | Review 66-row traceability matrix (§15); link actual diagram/API/test locations as generated; update consistency report | Every FR/NFR has individual verification target, owner, status; no claim of executed tests |

**Gate G00:** reviewable consistent design and validated contract artifacts, professor's 29 tasks accounted for. Any pending source-dependent value (checkpoint version/path, exact runtime pin) explicitly marked V10 conditional; do not fabricate values. Phase 00 is not performed by merely receiving these two Markdown files.

### Academic artifact inventory

Sprint 1: D1 global architecture; D2 four service descriptions; D3 synchronous/asynchronous communication matrix; D4 technologies and DB ownership; D5 T1.14 decision rationale. T1.1–T1.14 use original architecture headings.

| Sprint 2 tasks | Required artifacts |
|---|---|
| T2.1–T2.3 | Business process list, 7 editable BPMN and rendered diagrams, service interventions |
| T2.4–T2.6 | Global + four service use-case diagrams, 14 principal textual SPEC descriptions covering 23 global UCs |
| T2.7–T2.8 | 4 class diagrams, attributes, relationships/cardinalities |
| T2.9–T2.10 | 12 formal UML sequences + communication diagram/matrix |
| T2.11 | 3 DB models, 12 tables; explicitly no DB for Inference |
| T2.12 | REST catalogue/4 OpenAPI specs; no public inference route |
| T2.13 | 8 message schemas, catalogue and AsyncAPI; Identity has no messages |
| T2.14 | 4 internal architecture diagrams |
| T2.15 | Consistency report, decision ledger, requirement-level traceability and verification plan |

BPMN: BPMN-01 identity, 02 assets, 03 restoration, 04 results, 05 retry, 06 retention, 07 admin. UML sequence names: SD-01 registration/login; SD-02 refresh/logout/session; SD-03 upload; SD-04 submission; SD-05 success; SD-06 auto retry/failure; SD-07 manual retry; SD-08 duplicate/stale; SD-09 preview/download; SD-10 delete/expire; SD-11 admin; SD-12 dependency outage/recovery. Use participant boundaries and alternative paths; do not label a flowchart as formal UML.

## 4. Explicit edge-case closure register

These are implementation clarifications identified while consolidating the approved decisions, not silently approved scope changes. Record exact choice, owner, test, and status. Prefer enforcing the existing invariant using existing tables and messages. If impossible, flag the inconsistency for review rather than adding infrastructure.

| ID | Issue / decision needed | Proposed resolution or verification |
|---|---|---|
| EC-01 | EXIF orientation vs stripping metadata | Apply orientation once before stripping (or trusted retained orientation), verify decoded/stored dimensions and no double rotation; coordinate Java/Python pipeline |
| EC-02 | Deadline origin and delayed Started/outcomes | Specify authoritative clock and started timestamp semantics, exact deadline boundary and success-before-started behavior; injected clock tests, reject stale attempts, no leases |
| EC-03 | Unofficial per-attempt results | Never expose; define temporary expiry and manual orphan reconciliation without adding tombstones/tables; preserve official result until valid deletion |
| EC-04 | Asset event before job success commit | Prevent stale availability restoration; enforce authoritative Asset + Restoration check for public read; document any accepted race and operator procedure |
| EC-05 | Reserve succeeds but submit commit ambiguous | Never release solely on 404; inspect with submitters stopped, confirm transaction/no in-flight operation, repair manually; expose job ID if available |
| EC-06 | Concurrent S3/metadata creation, deletion and lock boundaries | Design short DB transactions with durable DELETING and idempotent object operation; ensure no remote I/O while row lock held, confirm object absence before final event; test races, document residual orphan window |
| EC-07 | Exact RabbitMQ delivery count | Pin version; test reject/nack/requeue, off-by-one, DLQ; three business attempts independent; confirm mandatory return behavior |
| EC-08 | Rate limits and trusted proxy | Bounded in-memory counters, correct failure vs request accounting, forwarded IP trust; tests, no Redis |
| EC-09 | Local TLS and cookie scoping | Same-origin HTTPS, generated local cert trusted by team; loopback HTTP explicit dev profile only, synthetic data; CSRF signature/session binding, path after Gateway prefix strip |
| EC-10 | Real model integration | Verify weights, source, licensing, residual output semantics, resize normalization, hashes, Python package compatibility; pin actual values |
| EC-11 | Pika heartbeat and CPU execution | Keep broker I/O responsive, manual ACK on owning channel thread, bound processing/deadline; avoid treating thread timeout as cancellation; test worker death and stale result |
| EC-12 | SQL and API edge behavior | Freeze nullable fields, exact lengths, retry/delete repeat semantics, error/reason codes, role seed and model selection constraints; test exact generated schemas |
| EC-13 | Version compatibility | Confirm official Boot/Cloud/springdoc and JUnit/Testcontainers compatibility; validate dependency trees; change candidate versions if needed within approved strategy, record reason |
| EC-14 | Internal routes during network/identity outage | Ensure no direct unauthenticated access via service network; distinguish liveness vs readiness; Gateway fail closed and Restoration accepts with outbox when broker down |

## 5. Phase 01 — Recover existing source and close V10

Do not create a new repository to replace existing history. Access prerequisite: teammate grants GitHub connector or Git clone access, or exports ZIP with source and checkpoint files. ZIP lacks Git history; use authorized clone to preserve history when available. Audit read-only first; no credentials/tokens in command output or commits.

| Task | Work | Acceptance / evidence |
|---|---|---|
| P01.01 | Obtain source; identify default branch, remotes, commit SHA, clean/dirty state, untracked/ignored paths, Git LFS/checkpoint storage; inventory current project | Authorized source available; `docs/decisions/SOURCE-AUDIT.md` records actual SHA and file map |
| P01.02 | Locate DnCNN, LightUNet, restore() entrypoint, training/evaluation scripts, existing tests, requirements/lock, real checkpoints and dataset provenance | Actual symbols/paths recorded, not inferred from design |
| P01.03 | Check licenses/permission for code, weights and demo data; note model artifact distribution restrictions | Authorized artifacts only; no patient identifiers |
| P01.04 | Recreate existing Python env using source requirements; run original tests unmodified; capture failures and version details | Baseline output with actual pass/fail/skip; compare reported 16 earlier tests without claiming rerun if missing |
| P01.05 | Run one CPU inference per model with fixed synthetic fixture; check tensor shape, dtype, finite range, residual subtraction, preprocess/postprocess, expected output and elapsed time | Both real models load and infer; evidence saved, manifest paths/hash/version documented |
| P01.06 | Verify official Java/Spring/Cloud/springdoc compatibility and candidate Maven, AWS SDK, Node/React/Vite, Python libs, PostgreSQL/RabbitMQ/SeaweedFS versions; resolve exact compatible versions; pin all Docker tags/digests | Version manifest, reproducible build proof; no guessed releases; issue if change affects contract |
| P01.07 | Generate `model-manifest.yaml` with actual name/version/path/hash/default, tested model files read-only; align seed plan and worker registry | Version and hash uniquely identify checkpoints; no placeholder in release seed |
| P01.08 | Create migration branch and migration strategy; preserve history and existing ML test structure; plan checkpoint location and ignore rules | Reviewed source migration plan and recovery point |

**Gate G01:** actual repository audit, compatible locked dependency strategy, reproducible original ML tests and both real model smoke runs. If checkpoints unavailable, allow only isolated foundation/Identity/Asset work with explicit V10 unresolved status and synthetic stubs for contracts; no production/demo readiness or fake model seed. Confirm SeaweedFS/broker images in Phase 02; full V10 closure after both G01 and G02 runtime checks.

## 6. Phase 02 — Project foundation and Docker infrastructure

| Task | Work | Acceptance |
|---|---|---|
| P02.01 | On migration branch build target monorepo, retain ML and Git history; parent POM + Maven Wrapper, six Java modules, Python package, frontend scaffold; docs/contracts/tests folders | All modules compile/scaffold, existing ML tests unchanged or justified |
| P02.02 | Add `.gitignore`, `.env.example`, safe local key/cert generation/setup instructions; no hardcoded credentials; separate env injection by service | Secret scan clean; local config checks fail fast without required values |
| P02.03 | PostgreSQL container + init scripts: three databases and restricted users; persistent volume; verify each user cannot read/write others | Fresh volume and restart smoke; DB privilege tests |
| P02.04 | RabbitMQ vhost, scoped users, 2 exchanges, 3 quorum business queues + DLQ; exact bindings, durable/persistent messages, confirm/return, manual ACK, bounded rejects | Integration test routing for all 8 keys, unroutable confirm behavior, three failed deliveries → DLQ, restart persistence |
| P02.05 | SeaweedFS single container S3 config, private bucket/auth, dedicated volume, AWS SDK endpoint/path style as necessary | Valid credentials CRUD; invalid/anonymous denied; restart persistence; pin version |
| P02.06 | Eureka server and native Config Server with mounted config-repo; clients register/resolve, fetch settings, fail fast missing mandatory config | Real config retrieval, service discovery health; no discovery-generated public routes |
| P02.07 | Compose base and dev override; five networks, port bindings, healthchecks, named volumes, app-specific Dockerfiles; Nginx same-origin proxy + TLS | `docker compose config` validates; no public internal ports; logical readiness verified, no startup cycle |
| P02.08 | Minimal CI jobs Maven/Python/npm/contracts/Compose and image build; version manifest and README setup | Reproducible clone/build on second environment; failures surfaced, not suppressed |
| P02.09 | Observability profile skeleton and config; Actuator/metrics/OTLP settings; no secrets/logs leakage | Profile can start without affecting core app; later traces tested in G09 |

**Gate G02:** infrastructure smoke tests pass, three DBs isolated, private SeaweedFS and RabbitMQ limits tested with pinned releases; Java/Python/frontend scaffolds build; no exposed data services. All conditional dependency pins closed if G01 also passes. Compose skeleton can be smoke-tested with scaffold apps; no claim of full feature startup yet.

## 7. Phase 03 — Identity Service

| Task | Implementation | Acceptance |
|---|---|---|
| P03.01 | Flyway V1 five tables, V2 seed roles; JPA mappings and repositories; unique normalized email/refresh constraints | Real PostgreSQL Flyway+Hibernate validation, duplicate constraints |
| P03.02 | Auth DTOs/mappers/problem handler; registration and login validation, Argon2id and generic errors | Normalized registration, duplicate 409, invalid credential/role cases, no hash output |
| P03.03 | JwtSigner RS256, claims/issuer/audience/expiry; session creation, current refresh hash, atomic rotate, revoke | JWT valid/invalid tests, concurrent refresh only one winner, old token rejected |
| P03.04 | Cookie/Origin/CSRF signing, refresh and logout handlers; secure same-origin auth and dev-only exception | Browser cookie flags/scope/clear, CSRF tests, logout revokes session |
| P03.05 | Private session validator verifies active user/session/roles and scoped gateway credential | Invalid JWT/session/scope rejected; session timeout fail closed |
| P03.06 | GET/PATCH profile; admin list/status/roles, serialized last-active-admin protection and actor revalidation | Own profile, forbidden role changes, no-op no revocation, real change revokes all target sessions |
| P03.07 | Bootstrap first admin, no reset/no silent promotion, restart-safe; in-memory rate limits with bounded counters | Restart preserves admin; concurrent bootstrap safe; 429 + Retry-After, trusted IP tests |
| P03.08 | Unit, MVC, PostgreSQL integration, contract tests for 9 public + 1 internal; Actuator metrics/logging | All identity tests pass; auth security and no secrets leakage |

**Gate G03:** all ten Identity contracts validated, registration/login/refresh/logout and admin demonstrated; active sessions revoked as specified; real DB constraints and rate-limit/CSRF tests pass.

## 8. Phase 04 — Asset Service

| Task | Implementation | Acceptance |
|---|---|---|
| P04.01 | Flyway 3 tables, JPA entities, repositories, checks/indexes, S3 client, scoped auth | Schema validated; no cross-DB FK; real S3 smoke test |
| P04.02 | Secure upload multipart cap, signature+decode, dimensions/pixels, single frame/color validation, orientation/metadata sanitization, immutable original storage | Valid PNG/JPEG, 400 corrupt, 413 size/dimensions, 415 unsupported; EXIF orientation and metadata test; no overwrite |
| P04.03 | Asset DTO/list persistent originals/metadata/preview/download; owner + lifecycle checks; generated filename/no-store; official-result client | Cross-user 404, admin-only 403, temporary direct ID, unofficial result denied, REST timeout mapping |
| P04.04 | Internal source metadata and reservation acquire/release; lock original; idempotent acquire and ownership/source binding | Multiple jobs reserve same original; deletion race and conflict 409; no unsafe release |
| P04.05 | Internal worker binary retrieval + result upload; active reservation, 64×64 PNG, source owner/mode inheritance, per-attempt immutable result | Duplicate register returns same ID/object; wrong source/job/attempt rejected |
| P04.06 | Deletion state machine, original→associated results, result-only deletion, durable DELETING + S3 absence confirmation + outbox | Failed deletion retries; no SQL cascade; source retained on result delete |
| P04.07 | Terminal event consumer and retention scheduler every 5min; terminalAt+24h, monotonic original retention, duplicate no-op, active reservation protects | Injected-clock tests, multiple reservations, delayed terminal events, effective expiry, persistent no expiry |
| P04.08 | Asset outbox publisher with routing confirmation, idempotent deletion/expiry events; scoped RabbitMQ permissions | Broker outage/restart, duplicate events, durable outbox; no leaks |
| P04.09 | Unit/MVC/Testcontainers and S3/AMQP integration; contract tests all 6 public +5 private | Tests pass; mock official authority only for isolated unit/component tests, real integration in G07/G09 |

**Gate G04:** storage and lifecycle tests with real S3/DB, ownership and concurrent reserve/delete invariant enforced. Official-result and terminal events validated against schemas and later real Restoration integration.

## 9. Phase 05 — Restoration Service

| Task | Implementation | Acceptance |
|---|---|---|
| P05.01 | Flyway 4 tables, model version seed only from verified manifest, JPA mappings, constraints/indexes | Unique attempt/model, valid terminal checks, 1 default, three attempts max |
| P05.02 | Model catalogue and automatic/manual resolution; immutable version per job | Canonical DNCNN/LIGHT_UNET, AUTOMATIC omits model, unavailable model rejected |
| P05.03 | Job submission orchestration: source verify, generated job ID, acquire reservation, transactional job/attempt/outbox, 202 + Location, safe confirmed rollback | Durable 202 while broker down; uncertain commit handling documented; no locks over HTTP |
| P05.04 | GET status, persistent history, JobResponse availability/retry eligibility | Owner isolation; temporary direct status; correct paging/status/flags |
| P05.05 | Outbox publisher with available_at, retry delays, stable IDs, confirm/return/backoff | No lost durable command under simulated broker outage; duplicates possible and tested |
| P05.06 | Outcome consumer handles started/success/failure, job lock and attempt fence, exact error classification, terminal outbox | Duplicate/stale events no-op, success-before-started tested, deadline rule enforced |
| P05.07 | Recovery scheduler 10s, close timed-out attempts at 60s, retries 5s/15s, max 3; manual retry new job | Permanent no retry, transient max3, old job unchanged, no timeout for PENDING queue wait |
| P05.08 | Official-result authorization endpoint, asset deletion/expiration consumers and immutable status | Only matching official result accessible; flags monotonic per ID; terminal status never regresses |
| P05.09 | Unit/MVC/real PostgreSQL+RabbitMQ and Asset contract/integration tests; simulate concurrent state updates | All 5 public +1 internal routes; timeout/duplicate/redelivery tests; operator runbook draft |

**Gate G05:** job orchestration works with test worker messages and real Asset, PostgreSQL, RabbitMQ; approved business and delivery retry limits separately proven. Stub result tests are not real ML success evidence.

## 10. Phase 06 — Inference Service

| Task | Implementation | Acceptance |
|---|---|---|
| P06.01 | Integrate existing source under inference-service without reimplementing models; locked Python env, read-only manifest/weights, verify hashes; actual CPU model loader | Both actual model versions load, original tests preserved, fail readiness on missing/bad weights |
| P06.02 | Preprocess/postprocess adapter consistent with V05 and actual restore(), orientation once, RGBA/grayscale/resize/normalize, finite shape checks, grayscale PNG | Synthetic fixture tests, actual model smoke for each, original unchanged, no double normalization |
| P06.03 | Pydantic request/envelope validation; Pika consumer prefetch1; scoped HTTPX source/result requests, deadline-aware timeouts | Java/Python JSON schema interoperability, malformed command DLQ, scoped routes |
| P06.04 | Confirm started → compute → result register → confirm outcome → ACK; preserve attempt, error code, correlation/trace; bounded failure/requeue handling | Worker crash/restart redelivers same attempt; duplicate registration immutable; Pika heartbeat remains responsive |
| P06.05 | Private `/health` and metrics, process health separated from worker readiness; broker reconnection; no public inference endpoint | Health responds during broker outage, unready 503; actual model readiness |
| P06.06 | Pytest unit and integration with real Asset/Restoration/RabbitMQ; CPU timing; Dockerfile tested | Both models complete real jobs with valid 64×64 results and recorded duration |

**Gate G06:** successful actual DnCNN and LightUNet runs through RabbitMQ/REST pipeline, actual manifest matches seeded DB model versions. If source/weights unavailable, gate remains blocked; do not substitute mock outcomes for real demo.

## 11. Phase 07 — Gateway and cross-service security

| Task | Implementation | Acceptance |
|---|---|---|
| P07.01 | Explicit public routes and StripPrefix=1, Eureka load-balanced resolution, only approved 20 public endpoints | All public routes resolve, internal/Actuator/worker paths blocked, no auto-discovery routes |
| P07.02 | JWT validation, authoritative session check for protected routes, scoped service token and forwarded JWT; public/refresh exceptions | Expired/revoked token, stale roles, suspended account, Identity outage 503 fail closed |
| P07.03 | Nginx HTTPS same origin, request limits accounting for multipart overhead, trust proxy origin/IP, headers and standardized errors | Valid maximum upload passes, oversized rejected, HTTPS cookies/CSRF work, binary responses preserved |
| P07.04 | Circuit breakers and timeouts; no blind POST retry, preserve 503/504/Problem Details, trace propagation | Dependency outage tests, broker down accepted jobs, no unauthorized fallback |
| P07.05 | Cross-service contract tests for all 28 endpoints and 8 messages; E2E Bruno smoke with real services | Authorization/ownership + real successful/failed job flows through Gateway |

**Gate G07:** public entry secured; all approved API routes and private contracts tested. Both real models exercised through public restoration flow, not direct worker route.

## 12. Phase 08 — React frontend

| Task | Implementation | Acceptance |
|---|---|---|
| P08.01 | Vite/React/TS scaffold, React Router, TanStack Query, Fetch wrapper, npm lock, consistent responsive layout | typecheck/tests/build, no unapproved framework |
| P08.02 | Registration/login/logout/profile, in-memory bearer, one in-flight refresh, CSRF header, session handling and role-based routes | Cookie-based refresh, 503 not logout, no token storage or URL leakage |
| P08.03 | Upload with validation hints and storage mode, persistent workspace, original preview/delete | Correct multipart, errors surfaced, temporary direct ID, active reservation conflict visible |
| P08.04 | Model selection, job submit/status polling 2s/backoff, manual retry eligibility, failure/ambiguous submit handling | No duplicate auto-submit; accurate job state and attempt count |
| P08.05 | Result comparison/download and persistent history, 64×64 labeling, missing asset flags, cleanup of blob URLs | Original/result distinct, official only, expired/deleted clear, no clinical claims |
| P08.06 | Admin list, roles/status, last-active-admin and self-change errors | Admin-only actions; no privileged image view |
| P08.07 | RTL/Vitest tests, Playwright real Compose flows, production Nginx build, accessibility basics | Both model journeys + auth/admin/ownership E2E, usable keyboard and loading/error states |

**Gate G08:** full browser journey works on same-origin HTTPS with real services. No fake demo outputs or static mock history.

## 13. Phase 09 — Verification, resilience, performance and final demo

| Task | Work | Acceptance / evidence |
|---|---|---|
| P09.01 | Run all 28 high-level E2E scenarios (§14) and requirement-level checks (§15) | Actual pass/fail/skip and logs linked; no untested mandatory requirement marked done |
| P09.02 | Fault-inject worker stop/crash, broker outage, delayed/duplicate/malformed events, timeouts, DB/storage failure, Identity outage | Approved outcomes verified; safe manual recovery runbook exercised on disposable lab |
| P09.03 | Benchmark k6 metadata (10 concurrent), 100 submissions, 30 sequential CPU jobs per model after warm-up | Report p95 metadata≤500ms, submission≤1s, processing≤10s target; document actual results, unmet targets and conditions |
| P09.04 | Enable observability; metrics, Grafana demo dashboard, Jaeger traces HTTP+AMQP, structured logs, check secret/PII exclusion | Actual linked trace and metrics; no illustrative numbers as results |
| P09.05 | Clean clone build/Compose startup (11 core +14 optional), restart persistence, DB/network isolation, CI green, lockfile/digests and checkpoint hashes | Independent teammate setup proof; no `latest`/secrets; clean smoke report |
| P09.06 | Reconcile diagrams/catalogues with actual implementation, 66 individual requirements evidence, assignment deliverable checklist, unresolved caveats | No documented interface drift; 29 design tasks addressed with artifact index |
| P09.07 | Prepare demonstration script, synthetic fixtures and accounts, troubleshooting/manual reconciliation guide, README, release commit/tag only after team review | Reproducible demo and project handoff; no production/clinical claims |

**Gate G09:** Definition of Done below; actual results attached, remaining accepted limitations listed. If performance targets not met, record and remediate or obtain explicit scope acceptance; do not silently redefine target.

## 14. Testing and acceptance catalogue

Test levels: Java JUnit/Mockito unit, MVC/WebTestClient, real infra integration (Testcontainers or test Compose), Pytest, Vitest/RTL, OpenAPI/JSON Schema contract validation, Bruno CLI E2E, Playwright browser E2E, k6 benchmark. Each test links requirement(s), fixture, assertions and run evidence. Use injectable clocks for 24h/60s logic, barriers for concurrency, real broker/storage for critical reliability. Isolate disposable DBs/buckets/vhosts; never destructively reset shared data. Mark skipped/blocked explicitly.

| Suite | Test IDs and high-level scenarios (28) |
|---|---|
| E2E-01 Identity | E01.1 register/login; E01.2 refresh/logout; E01.3 revocation; E01.4 role/ownership |
| E2E-02 Asset | E02.1 valid upload; E02.2 invalid/oversized; E02.3 preview/download; E02.4 temporary/persistent |
| E2E-03 Restoration | E03.1 auto DnCNN; E03.2 manual LightUNet; E03.3 status polling; E03.4 compare/download |
| E2E-04 Reliability | E04.1 broker outage; E04.2 worker crash/redelivery; E04.3 retries exhausted; E04.4 duplicate/stale |
| E2E-05 Consistency | E05.1 concurrent reserve/delete; E05.2 terminal immutability; E05.3 unique attempt result; E05.4 retention/expiration |
| E2E-06 Admin | E06.1 list; E06.2 suspend/reactivate; E06.3 role update; E06.4 last admin |
| E2E-07 Infra | E07.1 complete Compose startup; E07.2 restart persistence; E07.3 DB isolation; E07.4 private routes |

Additional explicit test IDs (support individual traceability; not extra E2E suite count):

| ID | Verification |
|---|---|
| T-ID-01 | Profile read/update validation and no-op; own profile only |
| T-ID-02 | Cookie flags/origin/CSRF, JWT claims, expired/invalid session, scoped internal credentials |
| T-ID-03 | Rate limit thresholds and Retry-After; bounded expiry; concurrent refresh/last admin |
| T-AS-01 | Metadata schema, original unchanged, sanitized metadata, EXIF, RGBA, MIME/pixel limits |
| T-AS-02 | Persistent-only workspace, direct temp ID, original/associated result deletion, result-only deletion |
| T-AS-03 | S3 failure and retry, confirm absence, delayed/duplicate terminal events and multiple reservations |
| T-RS-01 | Model enum/default/version pinned, manual retry new job with same source/version, repeat persistent source |
| T-RS-02 | Job state/duration/history/availability, failure reason, timeout boundaries and permanent failure no retry |
| T-RS-03 | Confirm/return outbox, malformed message DLQ, distinct broker vs business attempts |
| T-ML-01 | Real model load, checksum, normalized tensor 64×64, finite result, output PNG and duration |
| T-ML-02 | Stateless worker readiness/heartbeat and queue behavior; document future independent scaling limitation |
| T-SEC-01 | HTTPS same origin, no exposed internal/management routes, no secret leaks; synthetic data policy |
| T-SEC-02 | Identity unavailable fails closed; object/result ownership and official visibility |
| T-OBS-01 | Structured logs and combined view; correlation/trace headers; no secrets |
| T-OBS-02 | Health/metrics and actual Grafana/Jaeger trace |
| T-PERF-01 | Metadata p95 load benchmark (10 concurrent) |
| T-PERF-02 | Submission p95 (100 measured requests) |
| T-PERF-03 | Normal processing time, 30 sequential jobs per model after warm-up |
| T-DOC-01 | OpenAPI/AsyncAPI/schema lint; 28 endpoints/8 messages and schema interoperability |
| T-DOC-02 | Unit/integration CI evidence, requirement-to-test mapping |
| T-DEP-01 | Lockfiles/pinned images; individual service build/restart; clean Compose |
| T-ML-03 | Manifest/hash/license/version and job model traceability |

### Critical recovery test details

- Stop RabbitMQ after system healthy, submit with DB/Asset healthy: 202, PENDING, outbox durable; restart broker, one official completion. Verify no business attempt burned during publisher retries.
- Kill worker after receiving before ACK: broker redelivery same attempt. Repeat after result registration but before outcome confirm; immutable result registration, no duplicate visible result.
- Delay Started, deliver success first, then duplicate Started/outcome: valid current eligible success persists; late outcomes after retry rejected. Use controlled clock; verify exact 60s rule and scheduler.
- Simulate temporary S3 failure and concurrent reserve/delete; no deletion while reserved, DELETING retried, DELETED only after confirmed absence. Test terminal event duplicated does not prolong retention. Verify deletion flags do not alter completed status.
- Send invalid envelope/routing; DLQ with tested poison bounds; no automatic job FAILED solely because DLQ. Test operator inspection and same-attempt republish in disposable lab.
- Suspend/change role/logout then reuse old JWT: 401/403 as contract, Identity outage 503, do not log out on transient dependency failure. Cross-user asset/job IDs 404; admin-only can't fetch images.

## 15. Requirement-level traceability — original planned verification mapping

**P00.09 update:** use the [individual artifact-linked matrix](../design/sprint-02/traceability/REQUIREMENTS-TRACEABILITY.md) and [G00 acceptance](../verification/G00-ACCEPTANCE.md) as the current mapping/status. The original draft below is preserved as planning provenance.

All 66 requirements below are copied from the Sprint 1 source (descriptions paraphrased only where marked). Test mappings are proposed implementation tasks, not results. Source grouped traceability retained in the archive; P00.09 reconciled ID mappings to the exact generated artifacts in the current matrix. Evidence status for every row is **NOT RUN**; fill actual test path, CI run/log/commit and result when executed. Non-functional targets and accepted limitations remain visible.


### Functional requirements

| ID | Requirement (Sprint 1) | Owner / design anchor | Proposed verification | Evidence |
|---|---|---|---|---|
| FR-01 | Register a user account. | Identity / SPEC-01 / BPMN-01 | E01.1 | NOT RUN |
| FR-02 | Authenticate users. | Identity / SPEC-02 / BPMN-01 | E01.1,T-ID-02 | NOT RUN |
| FR-03 | Log out securely. | Identity / SPEC-02 / BPMN-01 | E01.2 | NOT RUN |
| FR-04 | Consult and update personal profiles. | Identity / SPEC-03 / BPMN-01 | T-ID-01 | NOT RUN |
| FR-05 | Manage access according to assigned roles. | Identity/Gateway / BPMN-01,07 | E01.4,E06.3 | NOT RUN |
| FR-06 | Upload a medical image. | Asset / SPEC-04 / BPMN-02 | E02.1 | NOT RUN |
| FR-07 | Validate image format, size and content. | Asset / SPEC-04 / BPMN-02 | E02.2,T-AS-01 | NOT RUN |
| FR-08 | Select temporary or persistent storage. | Asset / SPEC-04 / BPMN-02 | E02.4 | NOT RUN |
| FR-09 | Store image metadata. | Asset / SPEC-04 / BPMN-02 | T-AS-01 | NOT RUN |
| FR-10 | Consult uploaded images in the personal workspace. | Asset / SPEC-05 / BPMN-02 | T-AS-02 | NOT RUN |
| FR-11 | Preview original images. | Asset / SPEC-05 / BPMN-02,04 | E02.3 | NOT RUN |
| FR-12 | Delete owned images and associated results. | Asset / SPEC-11 / BPMN-06 | T-AS-02,E05.1 | NOT RUN |
| FR-13 | Automatically delete expired temporary images. | Asset / SPEC-11 / BPMN-06 | E05.4 | NOT RUN |
| FR-14 | Create a restoration job. | Restoration / SPEC-06 / BPMN-03 | E03.1,E03.2 | NOT RUN |
| FR-15 | Select automatic or manual restoration. | Restoration / SPEC-06 / BPMN-03 | T-RS-01 | NOT RUN |
| FR-16 | Allow manual selection of DnCNN or LightUNet. | Restoration/Inference / SPEC-06 / BPMN-03 | E03.1,E03.2,T-RS-01 | NOT RUN |
| FR-17 | Automatically select a model in automatic mode. | Restoration / SPEC-06 / BPMN-03 | E03.1,T-RS-01 | NOT RUN |
| FR-18 | Process jobs asynchronously. | Restoration/Inference / SPEC-06 / BPMN-03 | E04.1,E03.1 | NOT RUN |
| FR-19 | Consult restoration-job status. | Restoration / SPEC-07 / BPMN-04 | E03.3 | NOT RUN |
| FR-20 | Retry eligible failed jobs. | Restoration / SPEC-08 / BPMN-05 | T-RS-01,E04.3 | NOT RUN |
| FR-21 | Record model and version for each job. | Restoration / SPEC-06 / BPMN-03 | T-ML-03 | NOT RUN |
| FR-22 | Decode and preprocess images. | Inference / SPEC-06 / BPMN-03 | T-ML-01 | NOT RUN |
| FR-23 | Resize images to 64 × 64 pixels. | Inference / SPEC-06 / BPMN-03 | T-ML-01 | NOT RUN |
| FR-24 | Normalize pixel values. | Inference / SPEC-06 / BPMN-03 | T-ML-01 | NOT RUN |
| FR-25 | Load the selected trained model. | Inference / SPEC-06 / BPMN-03 | T-ML-01,T-ML-03 | NOT RUN |
| FR-26 | Execute image denoising. | Inference / SPEC-06 / BPMN-03 | E03.1,E03.2 | NOT RUN |
| FR-27 | Postprocess and generate the restored image. | Inference/Asset / SPEC-06 / BPMN-03 | T-ML-01 | NOT RUN |
| FR-28 | Record inference duration. | Inference/Restoration / SPEC-06 / BPMN-03 | T-ML-01,T-RS-02 | NOT RUN |
| FR-29 | Report successful or failed processing. | Restoration / SPEC-06,08 / BPMN-03,05 | E03.3,E04.3,T-RS-02 | NOT RUN |
| FR-30 | Preview restored images. | Asset / SPEC-09 / BPMN-04 | E03.4 | NOT RUN |
| FR-31 | Compare original and restored images visually. | Frontend/Asset / SPEC-09 / BPMN-04 | E03.4 | NOT RUN |
| FR-32 | Download restored images. | Asset / SPEC-09 / BPMN-04 | E03.4 | NOT RUN |
| FR-33 | Consult persistent restoration history. | Restoration / SPEC-10 / BPMN-04 | T-RS-02 | NOT RUN |
| FR-34 | Consult restoration metadata. | Restoration / SPEC-10 / BPMN-04 | T-RS-02 | NOT RUN |
| FR-35 | Restore an existing persistent image again. | Restoration / SPEC-06 / BPMN-03 | T-RS-01 | NOT RUN |
| FR-36 | Delete restoration results. | Asset / SPEC-11 / BPMN-06 | T-AS-02 | NOT RUN |
| FR-37 | Consult registered user accounts. | Identity / SPEC-12 / BPMN-07 | E06.1 | NOT RUN |
| FR-38 | Manage user roles. | Identity / SPEC-13 / BPMN-07 | E06.3,E06.4 | NOT RUN |
| FR-39 | Activate user accounts. | Identity / SPEC-14 / BPMN-07 | E06.2 | NOT RUN |
| FR-40 | Suspend user accounts. | Identity / SPEC-14 / BPMN-07 | E06.2 | NOT RUN |

### Non-functional requirements

| ID | Requirement (Sprint 1) | Owner / design anchor | Proposed verification | Evidence |
|---|---|---|---|---|
| NFR-01 | JWT authentication. | Identity/Gateway | T-ID-02 | NOT RUN |
| NFR-02 | Role-based access control. | Identity/Gateway | E01.4,E06.3 | NOT RUN |
| NFR-03 | Resource ownership verification. | Asset/Restoration | T-SEC-02,E01.4 | NOT RUN |
| NFR-04 | HTTPS; local-only HTTP exception may be documented for synthetic data. | Nginx/Gateway | T-SEC-01 | NOT RUN |
| NFR-05 | Secure upload validation. | Asset | T-AS-01,E02.2 | NOT RUN |
| NFR-06 | Prohibit patient-identifying information. | All / fixtures and demo | T-SEC-01 | NOT RUN |
| NFR-07 | Automatic temporary-file deletion. | Asset | E05.4,T-AS-03 | NOT RUN |
| NFR-08 | Metadata API p95 ≤ 500 ms under defined test load. | API/Gateway | T-PERF-01 | NOT RUN |
| NFR-09 | Job submission p95 ≤ 1 s. | Restoration | T-PERF-02 | NOT RUN |
| NFR-10 | Processing duration ≤ 10 s under normal load. | Inference | T-PERF-03 | NOT RUN |
| NFR-11 | Maximum upload 10 MB. | Asset/Gateway | E02.2,T-AS-01 | NOT RUN |
| NFR-12 | Temporary retention 24 h after terminal job state (baseline interpretation). | Asset | E05.4,T-AS-03 | NOT RUN |
| NFR-13 | Independently scalable inference workers. | Inference / single-worker MVP; independent architecture only | T-ML-02,T-DEP-01 | NOT RUN |
| NFR-14 | Controlled automatic retries. | Restoration | E04.3,T-RS-02 | NOT RUN |
| NFR-15 | Idempotent processing. | Restoration/Asset | E04.4,E05.3 | NOT RUN |
| NFR-16 | Fault isolation. | All / accepted shared infra failure domain | E04.1,E04.2,T-SEC-02 | NOT RUN |
| NFR-17 | Persistent job status. | Restoration/PostgreSQL | E07.2,E05.2 | NOT RUN |
| NFR-18 | Independent data ownership. | Three DB owners | E07.3 | NOT RUN |
| NFR-19 | Independent service deployment. | All apps | T-DEP-01 | NOT RUN |
| NFR-20 | Structured logs and combined Docker Compose log view; revised from dedicated centralized logging in T1.12. | All apps | T-OBS-01 | NOT RUN |
| NFR-21 | Metrics and health checks. | All apps | T-OBS-02 | NOT RUN |
| NFR-22 | Distributed tracing. | All apps | T-OBS-02 | NOT RUN |
| NFR-23 | API documentation (OpenAPI). | All REST services | T-DOC-01 | NOT RUN |
| NFR-24 | Unit and integration tests. | All apps / CI | T-DOC-02 | NOT RUN |
| NFR-25 | Containerized execution. | Compose | E07.1,T-DEP-01 | NOT RUN |
| NFR-26 | Model-version traceability. | Inference/Restoration | T-ML-03 | NOT RUN |

## 16. Team work allocation (suggested, not assigned)

No team roster or capacity supplied. Assign owners by workstream, not by invented names. Shared architecture/contract decisions reviewed together; every cross-service interface has producer and consumer reviewer.

| Workstream | Primary phases | Dependencies / review |
|---|---|---|
| Platform/design | 00, 01, 02, 07, 09 | All service owners review contracts/security; coordinate version pins |
| Identity | 03 | Platform config, Gateway session validation |
| Asset | 04 | Restoration/Inference reviewers for internal APIs and lifecycle events |
| Restoration | 05 | Asset/Inference contract and retry/recovery review |
| ML | 01, 06 | Actual source/checkpoints; Asset and Restoration integration |
| Frontend / QA | 08, 09 | Public contracts and real system; independent acceptance reviewer |

Use short-lived feature branches (e.g. `feature/identity-sessions`) off agreed integration branch, PRs with task IDs, tests and artifact changes. Avoid direct mass rewrites or pushing unreviewed changes. Commits should be small and logically scoped. Update task status and actual evidence after each gate; don't mark tests passed if not executed. No forced push, destructive reset or secret commits.

## 17. Evidence and reporting protocol for coding agent

Before working: read baseline, plan, current source and contract files; confirm branch, working tree and dependencies; state planned task IDs. During work: implement only dependency-ready tasks, add tests, maintain changelog/ADRs, run targeted tests then relevant full suite. When blocked, record actual error, attempted remedies and smallest next action, not a fabricated success. Do not ask user to revalidate already-approved choices; escalate only contradictions that alter approved scope or security/data integrity.

Suggested records (created during implementation, not included yet):

```text
docs/decisions/IMPLEMENTATION-BASELINE.md
docs/decisions/IMPLEMENTATION-PLAN.md
docs/decisions/SOURCE-AUDIT.md
docs/decisions/VERSION-MANIFEST.md
docs/decisions/OPEN-ISSUES.md
docs/decisions/adr/
docs/design/...
docs/contracts/{openapi,asyncapi,schemas}/
docs/verification/{test-report,performance-report,traceability,release-checklist}.md
docs/runbooks/{local-setup,recovery,demo}.md
```

For each task report:

```text
Task ID / status: TODO | IN PROGRESS | BLOCKED | DONE
Commit or local diff:
Files changed:
Contract / requirement IDs:
Tests run (commands + result + evidence path):
Assumptions / limitations / blockers:
Next dependency-ready task:
```

Use exact tool versions and reproducible commands. Test logs may contain environment details but must not contain secrets or image bytes. Store performance environment, timestamps and fixture IDs; no extrapolation to clinical/production environments.

## 18. Operator recovery runbook requirements

Create and exercise runbook on disposable synthetic lab: inspect job current attempt, outbox confirmed status, queue/DLQ and reservation before any intervention. Stop submitters before orphan reservation release; verify authoritative DB and no in-flight acquire/commit. Republish same eligible attempt and preserve event identity where applicable; never blindly replay DLQ or create a new attempt from broker redelivery. Do not remove files solely because no DB result appears in an uncertain transaction. Inspect orphan S3 objects against authoritative metadata with relevant writers stopped. Back up disposable state or document reset; no automated comprehensive reconciliation promised. Record intervention and result. Show recovery limitations, including stuck PENDING requiring manual inspection and non-HA shared DB/broker.

## 19. Release checklist and demonstration script

Definition of Done for each feature: implemented FR/NFR, approved invariant, validation/errors/security/ownership, correct REST/AMQP schema, migrations when needed, relevant unit/integration tests passed, documentation synchronized, CI green, no secrets committed.

Project acceptance: G00–G09 pass (or explicitly reviewed exceptions); V10 actual pins and checkpoints verified; both model runs genuine; 66 traceability rows have execution evidence; 29 academic tasks and deliverables present; 28 endpoint and eight message contracts validated; no unreviewed deviations; runtime performance report states actual results; no production/clinical claims.

Demo sequence (use synthetic fixtures and disposable local accounts):

1. Start Compose; show healthy applications, three DB owners, Eureka and private SeaweedFS/broker; show version manifest.
2. Register/login user; upload persistent image; automatic DnCNN restoration; show 202, polling, 64×64 result, preview/download/history and immutable source.
3. Reuse source manually with LightUNet; show actual model version and result; verify ownership with second user.
4. Upload temporary image; show storage mode and retention; use controlled test clock or prepared fixture for expiration demonstration (no pretend 24h elapsed).
5. Stop worker, submit another job, show PENDING and queue/outbox; restart worker and verify completion. If demonstrating broker failure, use disposable lab; show durable PENDING and recovery.
6. Demonstrate bounded transient retry and stale/duplicate outcome test evidence, not fake live failures; show DLQ and explain operator repair limitation.
7. Admin suspend/reactivate and role change; show old session denied, admin-only no image privilege.
8. Show Grafana actual metrics, Jaeger trace, CI/test/benchmark report and corrected BPMN/UML/traceability. State residual risks and non-clinical scope.

## 20. First executable task for the team

Begin P00.01–P00.03: consolidate the active design artifacts under a working docs directory, compare source catalogues to baseline, record discrepancies, and prepare formal contract/diagram corrections. In parallel, have repository owner provide authorized source access including checkpoint artifacts (P01.01); do not wait to work on design. Do not initialize a replacement repo or blindly implement ML against guessed dependencies. Once G00 and the source prerequisite are satisfied, follow phases in order.

**Current status:** no implementation tasks or tests completed by this document generation. The two Markdown files are the frozen design handoff and actionable plan; they do not constitute corrected diagrams, generated OpenAPI/AsyncAPI, SQL migrations or code. All gates must be evidenced during execution.
