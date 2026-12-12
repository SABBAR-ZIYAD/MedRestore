# Backend execution guide — start coding

> **Active execution mode:** one-week school-project MVP. Follow [MVP-EXECUTION-PLAN.md](MVP-EXECUTION-PLAN.md). Implement one service at a time: Identity, Asset, Restoration, Gateway, Python worker integration, then Caddy and final MVP verification. The detailed original task IDs remain for traceability, but they are not permission to expand the MVP into a production system.

Read [AGENTS](../../AGENTS.md) and [current scope](BACKEND-HANDOFF.md). The [task tracker](TASK-TRACKER.md) adapts all 77 stable original IDs; detailed original acceptance criteria and 28 E2E scenarios remain in the [original plan](../decisions/IMPLEMENTATION-PLAN.md). This is not a new design phase. Execute one supervised increment at a time; no autonomous backlog run.

## 1. First milestone P02.01 — greenfield monorepo

Current status: **NOT STARTED in repository / no environment evidence**. Previous conversation provided shell commands only. The agent must inspect actual state rather than assume they were executed. User may have already created a directory/Git repository; do not reinitialize or overwrite it. Recommended Windows PowerShell/IntelliJ path, adapt to actual shell.

| Substep | Work | Acceptance / stop point |
|---|---|---|
| A — inspect | Read instructions/docs; list root, inspect Git branch/status only if repo; run tool version checks and Docker engine check | Report actual environment and existing files; do not edit, install or scaffold; ask approval for B |
| B — initialize | After approval, use intended workspace; initialize fresh Git only if absent; establish clean folder layout and ignore rules; keep imported docs | Git status reviewed; no unrelated files removed; ask approval for C |
| C — resolve versions | Check official Spring Boot/Cloud release compatibility and springdoc; Maven Central resolvability, Java 21, Maven 3.9.x candidate, pin exact versions; record VERSION-MANIFEST with source URLs and results | Verified compatible stable candidate pair, dependency rationale; no guessed pins; ask approval for D |
| D — Maven root | Parent POM packaging pom, Java release 21, compatible BOM management, plugin management, module paths; Maven wrapper pinned; no shared domain JAR | Inspect effective POM/wrapper version; when modules absent use parent-only invocation or generate coherent scaffold after approval; ask approval for E |
| E — business modules | One module at a time: identity-service, asset-service, restoration-service; main application class, minimal local build/test config; no features/migrations yet | Each compiles with smoke test appropriate for unconfigured infrastructure; no false health claims; review each |
| F — cloud infra | Discovery Server (Eureka), Config Server (native filesystem), basic main/config; do not claim real config/discovery integration yet | Both compile/test; actual integration P02.06; review each |
| G — Gateway | Compatible Spring Cloud Gateway runtime, minimal app, no dynamic/public routes yet | Compiles/test; no MVC/reactive mismatch; route/auth integration P07; review |
| H — reactor | Run wrapper clean verify on all six; effective BOM/dependency tree, inspect diff; record actual outcomes | All six module builds and applicable tests pass, or exact failures blocked; no blanket skips to turn green |
| I — evidence | Update log/tracker, version manifest, README setup, outstanding issues; review code and gate with user | P02.01 DONE only with actual evidence/user review. Stop before P02.02. |

Read-only A commands (PowerShell examples; capture outputs and exit codes, no secrets):

```powershell
Get-Location
Get-ChildItem -Force
java -version
javac -version
mvn -version
git --version
docker --version
docker compose version
docker info --format '{{.ServerVersion}}'
# Only if a Git repository exists:
git status --short --branch
git rev-parse --show-toplevel
```

If global Maven absent, plan wrapper bootstrap; don't declare blocker if a safe approved wrapper setup suffices. JDK and Maven toolchain must both use Java 21. Do not install software or change system PATH without approval. Check Docker daemon, not just client version. Never dump environment or Git remote URL containing credentials. On non-Windows adapt commands. After wrapper and modules are ready, from repository root run `./mvnw clean verify` (PowerShell ` .\mvnw.cmd clean verify` without leading space), `./mvnw -version`, and targeted `./mvnw -pl services/identity-service -am test`; actual arguments depend on the checked-in reactor. If a test requires uninitialized data services, report dependency and use correctly scoped smoke tests; do not disable a real integration test globally. Verify application startup only after infrastructure exists. Suggested package group `ma.medrestore` is a proposal; ask user to confirm before scaffolding. Do not generate Python or React projects. Maven dependencies follow baseline service responsibilities, add only as needed for this increment, verify BOM compatibility first.

Target layout (future files are not claimed created):

```text
medrestore/
  AGENTS.md
  pom.xml  mvnw  mvnw.cmd  .mvn/wrapper/
  services/identity-service/{pom.xml,src/main,src/test}
  services/asset-service/{pom.xml,src/main,src/test}
  services/restoration-service/{pom.xml,src/main,src/test}
  gateway/{pom.xml,src/main,src/test}
  infrastructure/discovery-server/{pom.xml,src/main,src/test}
  infrastructure/config-server/{pom.xml,src/main,src/test}
  infrastructure/{postgres,rabbitmq,seaweedfs,observability}/
  config-repo/
  tests/{e2e,fixtures,smoke}/
  docs/{implementation,design,decisions,contracts,verification,runbooks}/
  .github/workflows/
  .gitignore  .env.example  compose.yaml  compose.dev.yaml  README.md
```

External Inference and frontend can later be integrated via team-approved packaging; no empty misleading production modules. Test-only worker may live under `tests/fixtures/` or test source after review, not in default release compose. Optional standalone Nginx TLS edge location to approve at P02.07; keep five network roles and secure ingress. Do not claim old 10/11/14 container counts for backend-only variant; record actual topology/profile after packaging.

## 2. Execution after P02.01

| Phase | Sequence / exit criteria |
|---|---|
| MVP order | Finish Identity vertical slice → Asset vertical slice → Restoration vertical slice → Gateway routes/security → teammate Python worker integration → Caddy HTTPS edge → happy-path and focused failure verification. Infrastructure P02.03–08 already prepared; remaining foundation fixes are handled only when they unblock the MVP. |
| 03 Identity | .01 schema/role seed, .02 registration/login DTOs, .03 JWT/session/refresh, .04 CSRF/cookies/logout, .05 internal session check, .06 profile/admin, .07 bootstrap/rate limits, .08 tests. G03 ten Java contracts, real DB constraints, revocation and security evidence. |
| 04 Asset | .01 schema/S3, .02 secure upload and EXIF, .03 metadata/read/list and authority, .04 reserve/release, .05 worker binary/result routes, .06 delete lifecycle, .07 retention/terminal consumer, .08 outbox, .09 tests. G04 real DB/S3 ownership, concurrency and retention checks. |
| 05 Restoration | .01 schema (verified model seed only), .02 model catalogue, .03 submit/outbox/reserve, .04 status/history, .05 outbox publisher, .06 outcomes/fencing, .07 timeout/retries, .08 official authorization/deletion events, .09 tests. G05 real DB/RabbitMQ/Asset plus isolated mock outcomes; no real model claim. |
| 06 Integration | Preserve original task IDs as interface review/test evidence; external real ML remains teammate-owned. Use approved test fixture for mock messages, health, failures and valid 64×64 result registration; real teammate artifacts needed for G06-real. |
| 07 Gateway | .01 allowlisted routes, .02 JWT/session/scoped credentials, .03 TLS/proxy, .04 timeouts/circuit breakers/error and trace, .05 contract and integration tests. G07-backend verifies Java routes and mock worker boundary; real two-model flow still conditional. |
| 08 Frontend | External; no implementation. Share stable contracts and document browser acceptance requirements without marking them passed. |
| 09 Verification | Run backend applicable E2E/fault/performance/observability/reproducibility checks; reconcile actual docs, evidence, demo script. G09-backend is distinct from full G09; retain 66 rows with per-test evidence, external requirements NOT RUN/BLOCKED until actual proof. |

The detailed work/acceptance criteria for each ID are in [tracker](TASK-TRACKER.md) and original plan sections 6–13. Before each task read the referenced baseline/EC/SQL and relevant contracts. Execute formal diagram and spec checks in parallel only if separately approved. If their results contradict the active contract, stop affected code and reconcile; do not stall unrelated foundation work merely because a renderer is missing. If user approves a temporary exception, log owner/rationale/affected task/closure condition. Do not mark formal G00 passed just because code compiles.

## 3. Testing, security and documentation workflow

Unit JUnit/Mockito; MVC/WebTestClient; real Postgres/RabbitMQ/SeaweedFS using Testcontainers or disposable Compose; contract schema checks; Bruno CLI E2E; k6 performance (metadata p95 ≤500ms, submission p95 ≤1s, normal processing ≤10s measured with real models; 10 concurrent metadata users, 100 submissions, 30 sequential jobs/model after warmup). Inject clocks for 24h/60s; use barriers for concurrency. Mock results are not real ML benchmarks. Validate Java APIs against all 27 Java routes and integration against the external health/worker contract, never erase the 28th endpoint from the system contract. Follow original 28 E2E scenarios; browser/DL-only portions external or blocked. All 66 requirements remain in matrix and can only be marked verified on actual evidence. No production/clinical claims.

Before committing each task, review changed files, security boundaries, test logs, docs and acceptance. Update `docs/implementation/TASK-TRACKER.md` status, append implementation log entry, update `docs/verification/REQUIREMENT-TRACEABILITY.tsv` and the Markdown matrix where actual evidence warrants, add ADR/open issue as necessary; retain historical reports unchanged. Use `docs/decisions/VERSION-MANIFEST.md` for verified version pins, not candidate claims. Use `docs/verification/runtime/` for new redacted test logs/reports (do not replace P00 reports). Add actual setup and recovery instructions under `docs/runbooks/`. Create these files as needed in approved tasks. User authorizes commits separately; no force push or destructive reset. No `docker compose down -v` without explicit disposal approval.

## 4. Completion report template

```text
Task / substep:
Status: TODO | IN_PROGRESS | BLOCKED | DONE | EXTERNAL | SUPERSEDED
Goal and accepted scope:
Files changed (with paths):
Implementation/decision summary:
Contract/requirement/test IDs:
Commands run + exact results/exit codes:
Evidence paths and environment/version:
Known failures, blockers or assumptions:
What was NOT verified:
Next single substep proposed (not started):
Awaiting user approval.
```

DONE means scoped acceptance satisfied and user reviewed; partial progress stays IN_PROGRESS/BLOCKED. External work isn't complete just because delegated. Don't change project-wide test status until actual evidence. No requirement is runtime-verified at package creation.
