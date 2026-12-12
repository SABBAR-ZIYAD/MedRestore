# Scope rationalization
Sprint 1 is preserved verbatim. This revision supersedes advanced Sprint 2 technical contracts; it is a proposed MVP baseline, not a claim of implementation or individual approval.

| Keep | Simplify | Defer |
|---|---|---|
| Four services, three DBs, gateway, Eureka, Config, RabbitMQ, S3 | One worker; one publisher per service; simple session rotation | Durable submission intents and automated cross-service compensation |
| JWT, active-session verification, RBAC, ownership | Active reservation rows only; fixed execution deadline and attempt number fencing | Tombstones, comprehensive orphan reconciliation, strict refresh replay family detection |
| Outbox, confirms, three attempts, official result check | Single current attempt per job, no separate execution UUID/claim API; started event marks processing | Distributed worker leases and HA, exhaustive crash-window recovery |
| Temporary retention, persistent history | Basic indexes and one health endpoint | Advanced metrics, benchmark tuning |

Residual risks: crash between reservation and job commit can leave an orphan reservation; operator must inspect authoritative DB state with submitters stopped before releasing. No automated release based solely on 404. Crash after object write before metadata can leave orphan object; manual inspection in stopped lab. Duplicate computation may occur; immutable per-attempt result and conditional terminal transition prevent duplicate visible results. Delayed outcomes rejected once attempt closed. Queue wait is not processing time; stuck PENDING commands require operator inspection/republish of same attempt. No HA or exactly-once claim. Public POST ambiguous outcomes require user reconciliation, not automatic retry. These are explicit reductions from the previous design, not solved failure modes.
