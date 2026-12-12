# MedRestore — backend implementation handoff

**Revision:** backend scope supplement 1.1 · 2026-12-12 · **State:** one-week school-project MVP execution; G00 formally open. See the [MVP execution plan](MVP-EXECUTION-PLAN.md) for the active implementation order. This is the current execution authority, not a claim that the full design is implemented.

## Current MVP direction

The supervising user narrowed the immediate objective to a small, demonstrable school-project MVP deliverable within one week. The active coding order is Identity → Asset → Restoration → Gateway → teammate Python worker integration → Caddy → MVP verification. Complete each service's usable vertical slice before starting the next one. The larger design, contracts and security boundaries remain the reference; production-grade hardening and formal gate work are deferred unless required by the MVP happy path.

## 1. What changed after P00.09

The user explicitly abandoned the old codebase and clarified that the Deep Learning work is assigned to a teammate. This chat/agent implements the Java backend only; no React development. The complete system architecture still contains an external Python Inference Service and a separate frontend. The system requirements, APIs, data models, events and academic deliverables are NOT removed or renumbered. The team must integrate them later. The old source URL, Git history recovery, old tests, old weights and migration branch instructions are superseded. Do not revive them. Do not claim that fresh models have been trained or delivered.

| Area | Owner / disposition |
|---|---|
| Identity, Asset, Restoration | Backend agent + supervising user |
| Gateway, Eureka, Config Server | Backend agent |
| PostgreSQL, RabbitMQ, SeaweedFS, Compose, backend CI/observability | Backend agent |
| Python model architectures, training, datasets, metrics, checkpoints and dependencies | DL teammate |
| Python worker and health contract | Coordinate with teammate; backend verifies interoperability; do not implement teammate's real worker without explicit scope change |
| Mock worker | Backend test fixture/dev-only adapter, with no claim of restoration quality; only when its task is approved |
| React UI and browser journey | External frontend workstream; no UI scaffold or UI coding here |
| TLS entrypoint, Origin/CSRF contract, request limits, backend security | Backend responsibility, coordinate frontend origin |
| Full project release | Team acceptance, dependent on real model and frontend evidence |

## 2. Authority and how to read the previous documents

Read this supplement and the [execution guide](BACKEND-EXECUTION-GUIDE.md) first for execution/ownership. Original V01–V12 and the latest explicit user decisions govern; V10 conditional. For technical details read the consolidated [baseline](../decisions/IMPLEMENTATION-BASELINE.md), [edge-case register](../decisions/EDGE-CASE-REGISTER.md), [SQL constraint contract](../decisions/SQL-CONSTRAINT-CONTRACT.md), active simplified catalogues and machine-readable contracts. The P00.08 register resolves earlier ambiguities; EC-07/10/13 are still conditional. Any contradiction between normative technical documents is an open issue: do not invent requirements or silently choose a conflicting value. Use the original [plan](../decisions/IMPLEMENTATION-PLAN.md) for task details/tests not superseded by the current tracker. Do not follow its obsolete initial instruction to redo Phase 00 or recover legacy code. All 691 P00.09 files retained byte-for-byte. The two supplied rev1 Markdown files are historical inputs in [original-handoff](original-handoff/), not replacements for the later consolidated package. Advanced archived design is reference only.

| Previous instruction | Current interpretation |
|---|---|
| P00.01–09 TODO | Locally prepared (5 complete, 4 conditional). No redo; validate outstanding checks only. |
| P01.01–05 recover source, tests, weights | Legacy recovery superseded. New teammate artifacts required for real integration only. |
| P01.06 dependency compatibility | Retained: Java verification moved into P02.01, infrastructure pins into P02.03–09; DL/frontend versions external. |
| P01.07 real model manifest | Teammate supplies verified artifact identity, hash, license, version; backend consumes it at integration. |
| P01.08 migration branch | Fresh repo/integration branch strategy in P02.01; no legacy migration. |
| P02.01 scaffold all languages | Six Java applications only. No Python ML/frontend scaffold. |
| P02.07 frontend Nginx | Preserve secure proxy role. Standalone Nginx TLS edge for backend-only lab is a proposed packaging choice to approve at P02.07; coordinate eventual frontend proxy, no UI code. |
| P02.08 Maven/Python/npm CI | Backend Maven, contract checks, Compose, image builds; Python validator tooling is allowed, not DL dev. |
| P06 real inference implementation | External real implementation; backend mock/contract and actual cross-service integration only, explicit approval required. |
| P08 frontend | Out of scope for this agent; keep all tasks for team handoff. |
| G01 legacy audit | Superseded recovery prerequisite. Dependency and real-artifact gates remain. |
| G02/G07/G09 full stack | Separate backend acceptance from external integration/full release; no fake pass. |

## 3. Approved technical baseline at a glance

```mermaid
flowchart LR
  C[API client / external frontend] --> E[TLS edge]
  E --> G[API Gateway]
  G --> I[Identity]
  G --> A[Asset]
  G --> R[Restoration]
  G -. active session check .-> I
  I --> ID[(identity_db)]
  A --> AD[(asset_db)]
  R --> RD[(restoration_db)]
  A --> S[(Private SeaweedFS)]
  R <-->|Scoped REST| A
  R <-->|Commands / events| Q[RabbitMQ]
  A <-->|Events| Q
  Q <-->|Contract| W[External Inference worker]
  W -->|Scoped binary REST| A
  CF[Config Server] -. config .-> G & I & A & R
  DS[Eureka] -. discovery .-> G & I & A & R
```

- Six Java applications: Java 21, Maven wrapper, verified Spring Boot/Cloud BOM combination; independent deployable JARs. No shared domain/entity module. Original Boot 4.1.3 / Cloud 2025.1.5 / springdoc 3.2.1 are **candidates, not verified versions**. Verify official release train compatibility and resolve artifacts in the IDE environment. Record exact pins and reason for any deviation; never disable compatibility validation.
- Identity owns 5 tables (users, roles, user_roles, sessions, refresh_tokens); Asset owns 3 (image_assets, asset_reservations, outbox_messages); Restoration owns 4 (model_versions, restoration_jobs, processing_attempts, outbox_messages). Separate databases/users, no cross-DB FK or JPA relationship; Flyway; ddl-auto validate, UTC timestamps, UUIDs, constraints per EC-12. No Inference database.
- 20 public operations: Identity 9, Asset 6, Restoration 5. 8 private including teammate `/health`; Java owns 7 private. 28 total system operations remain contractual. Public prefix `/api` stripped by Gateway. Use OpenAPI files rather than inventing DTOs, HTTP statuses or scopes. JSON camelCase, Problem Details per RFC 9457; reject unknown request fields, safe paging.
- Security: Argon2id, normalized email, 12–128 code point passwords; RS256 access token ≤900s, seven-day absolute sessions, opaque hashed rotating refresh, cookie/Origin/HMAC CSRF rules, session revocation and active-role check; ROLE_USER and ROLE_ADMIN independent; no admin implicit image privilege. Gateway overwrites scoped token and forwarding headers, validates active session for protected routes; public login/register/refresh also require authenticated gateway transport at backend. Identity outage 503 fail closed. Rate limits exactly as baseline/EC-08; no Redis. No real credentials in logs/config/Git.
- Asset: actual single-frame PNG/JPEG, max 10,000,000 bytes, ≤4096 each side, ≤16,000,000 pixels, orientation before metadata removal once, preserve original resolution; immutable private objects; exclusive S3 access. Result 64×64 grayscale PNG; only current official job result publicly accessible; owner derived from auth. TEMPORARY expires 24h, PERSISTENT no expiry; reservation protects original, terminal release extends retention once; cleanup every 5min. AVAILABLE→DELETING→DELETED; confirm authenticated object absence before event. EC-03/04/05/06 define orphan/race/rollback policies; no remote I/O during DB locks.
- Restoration: PENDING/PROCESSING/COMPLETED/FAILED, maximum 3 attempts, delays 5s/15s, 60s processing deadline (not queue wait), recovery poll 10s; precise EC-02 receipt-clock boundary and fencing from current register; late/duplicate no-op, immutable terminal status. Submission commits job+attempt+outbox before 202; uncertain commit never blindly compensated/retried. Manual retry is new job with same pinned model/version. No fictitious production seeds. Test fixtures may seed clearly isolated synthetic versions; real manifest is external.
- RabbitMQ: durable topic `medrestore.exchange`, `inference.jobs`, `restoration.events`, `asset.events`, `medrestore.dlx` → `medrestore.dlq`, vhost `medrestore`; exact bindings in AsyncAPI. Durable persistent messages, mandatory confirms + no return before publish marker/ACK, manual ACK and prefetch 1, distinct business attempts and broker deliveries. EC-07 actual delivery count requires real broker tests, not assumed integer. No extra business queues. Outbox polls 1s, stable event IDs, at-least-once, no exactly-once guarantee.
- Model names DNCNN default for AUTOMATIC (omit model), LIGHT_UNET or DNCNN for MANUAL (required); pin verified version at submission. External worker receives restoration.requested, fetches reserved source via Asset, emits inference.started/succeeded/failed, registers immutable per-attempt result through Asset. Full event payload schemas and health contract already included. Asset consumes restoration.completed/failed; Restoration consumes asset.deleted/expired. No images/secrets in events. EC-11 worker I/O/CPU isolation is a teammate contract expectation, not work to execute here.

## 4. Actual design status and outstanding gates

P00.09 is latest consolidated design: 40 FR + 26 NFR, 29 academic tasks, 12 tables / 78 fields, 28 REST ops, 8 messages, 7 BPMN, 12 canonical PUML sources, 17 reconciled DOT diagrams, 14 Sprint 1 DOT diagrams. Local validation recorded 212 positive schema examples, 45 negative and 22 edge checks; not runtime application tests. Preserve original wording and IDs. All 66 execution statuses NOT RUN. G00 is open: native BPMN import/OMG XSD, native PlantUML, dedicated OpenAPI/AsyncAPI validators, team review of selected EC decisions, EC-07 broker delivery count, EC-10 fresh model evidence, EC-13 compatibility. Follow [G00 evidence](../verification/G00-ACCEPTANCE.md) and [external runbook](../runbooks/G00-EXTERNAL-VALIDATION.md); ignore obsolete legacy-clone instructions there. Foundation/read-only and isolated backend work can advance under user supervision, not blocked by missing weights. Validate the relevant contracts/versions before dependent implementation; record explicit user approval for any narrowly scoped exception, never waive security/runtime correctness or claim a release pass. No model seed or production job success until verified artifacts are provided.

## 5. Teammate integration handoff

Send teammate the [Inference OpenAPI](../contracts/openapi/inference-service.yaml), [Asset OpenAPI](../contracts/openapi/asset-service.yaml), [AsyncAPI](../contracts/asyncapi/medrestore-events.yaml), [schemas](../contracts/schemas/README.md), baseline §§6–7/9–10, EC-01/02/07/10/11/12/14. Request actual model artifact IDs, canonical name/version, read-only manifest paths and SHA-256, provenance/license, preprocessing/residual semantics, CPU smoke evidence, dependency lock, worker readiness/heartbeat evidence, image tag/digest or agreed integration packaging, scoped credential configuration **names** (not secret values). Agree contract version; any change requires review of schemas, tests and traceability. Test worker must not access S3 or DB directly; use same HTTP/AMQP boundaries. Never use a mock in release profile. Missing external evidence blocks G06-real and full G07/G09, not core Java work. Frontend team receives 20 public API contracts, cookie/origin/error/role semantics, polling and availability behavior. No frontend implementation in this repository handoff.
