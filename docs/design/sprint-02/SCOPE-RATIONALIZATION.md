# Scope rationalization
Sprint 1 requirement wording and identifiers are preserved; architecture revision 1.1 reconciles approved decisions. This simplified MVP is approved by V03; V10 remains conditional. It supersedes the archived advanced technical design and does not claim implementation.

| Keep | Simplify | Defer |
|---|---|---|
| Four services, three DBs, gateway, Eureka, Config, RabbitMQ, S3 | One worker; one publisher per service; simple session rotation | Durable submission intents and automated cross-service compensation |
| JWT, active-session verification, RBAC, ownership | Active reservation rows only; fixed execution deadline and attempt number fencing | Tombstones, comprehensive orphan reconciliation, strict refresh replay family detection |
| Outbox, confirms, three attempts, official result check | Single current attempt per job; InferenceStarted marks processing once, fixed deadline and attempt-number fencing; no additional execution identifier or internal operation | Distributed worker leases and HA, exhaustive crash-window recovery |
| Temporary retention, persistent history | Basic indexes and one health endpoint | Advanced metrics, benchmark tuning |

Residual risks: crash between reservation and job commit can leave an orphan reservation; operator must inspect authoritative DB state with submitters stopped before releasing. No automated release based solely on 404. Crash after object write before metadata can leave orphan object; manual inspection in stopped lab. Duplicate computation may occur; immutable per-attempt result and conditional terminal transition prevent duplicate visible results. Delayed outcomes rejected once attempt closed. Queue wait is not processing time; stuck PENDING commands require operator inspection/republish of same attempt. No HA or exactly-once claim. Public POST ambiguous outcomes require user reconciliation, not automatic retry. These are explicit reductions from the previous design, not solved failure modes.

## Approved safeguards and limitations

Best-effort reservation release only after confirmed rollback with no in-flight acquire; never release based solely on 404 after ambiguous submission. Non-official results remain private; comprehensive stale-result cleanup is not guaranteed (EC-03). Exact deadline origin/late Started behavior remains EC-02; no processing time accrues while queued. One worker and one outbox publisher per service; publisher polling 1s, recovery scan 10s, retention scan 5min. No extra tables, services or messages are introduced. See [baseline](../../decisions/IMPLEMENTATION-BASELINE.md) and [EC register](../../decisions/IMPLEMENTATION-PLAN.md#4-explicit-edge-case-closure-register).


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. Residual orphan and unmatched early deletion event windows explicitly accepted; no added infrastructure or automatic compensation. Public bytes remain fail-closed.
