# P00.06 — UML sequence catalogue (revision 1.4)

**Status:** 12 canonical PlantUML sources prepared; local structural checks and source-derived SVG/PNG previews generated. Native PlantUML rendering and syntax validation remain pending (renderer unavailable). Previews are not native PlantUML outputs.

Authoritative references: [implementation baseline](../../decisions/IMPLEMENTATION-BASELINE.md), [REST catalogue](catalogues/REST-API-CATALOGUE.md), [event catalogue](catalogues/EVENT-CATALOGUE.md), [use cases](catalogues/USE-CASE-CATALOGUE.md), [BPMN catalogue](BPMN-CATALOGUE.md).

| ID / scenario | SPEC / BPMN | Canonical source | Local preview | Coverage |
|---|---|---|---|---|
| SD-01 — Registration and login | SPEC-01, SPEC-02; BPMN-01 | [PUML](sources/plantuml/SD-01-registration-and-login.puml) | [SVG](diagrams/sequences/SD-01-registration-and-login.svg) / [PNG](diagrams/sequences/SD-01-registration-and-login.png) | Registration, normalized email, password hash, session issuance, 429/409/401/403 |
| SD-02 — Refresh, logout and session validation | SPEC-02, SPEC-03, SPEC-05; BPMN-01 | [PUML](sources/plantuml/SD-02-refresh-logout-and-session-validation.puml) | [SVG](diagrams/sequences/SD-02-refresh-logout-and-session-validation.svg) / [PNG](diagrams/sequences/SD-02-refresh-logout-and-session-validation.png) | Session lock, atomic rotation, CSRF, logout/revocation, authoritative Gateway check, own profile |
| SD-03 — Image upload and validation | SPEC-04; BPMN-02 | [PUML](sources/plantuml/SD-03-image-upload-and-validation.puml) | [SVG](diagrams/sequences/SD-03-image-upload-and-validation.svg) / [PNG](diagrams/sequences/SD-03-image-upload-and-validation.png) | Multipart validation, S3 then metadata commit, accepted orphan window |
| SD-04 — Restoration job submission | SPEC-06; BPMN-03 | [PUML](sources/plantuml/SD-04-restoration-job-submission.puml) | [SVG](diagrams/sequences/SD-04-restoration-job-submission.svg) / [PNG](diagrams/sequences/SD-04-restoration-job-submission.png) | Model catalogue, reserve source, atomic job/attempt/outbox, 202, confirmed rollback only, outbox retry |
| SD-05 — Successful asynchronous inference | SPEC-06, SPEC-07; BPMN-03 | [PUML](sources/plantuml/SD-05-successful-asynchronous-inference.puml) | [SVG](diagrams/sequences/SD-05-successful-asynchronous-inference.svg) / [PNG](diagrams/sequences/SD-05-successful-asynchronous-inference.png) | Started confirm, source/result binary REST, CPU inference, success confirm/ACK, official completion, retention |
| SD-06 — Automatic retry and terminal failure | SPEC-08; BPMN-05 | [PUML](sources/plantuml/SD-06-automatic-retry-and-terminal-failure.puml) | [SVG](diagrams/sequences/SD-06-automatic-retry-and-terminal-failure.svg) / [PNG](diagrams/sequences/SD-06-automatic-retry-and-terminal-failure.png) | 60s deadline, 10s scan, 5s/15s delay, max 3, terminal event/release |
| SD-07 — Manual retry | SPEC-08; BPMN-05 | [PUML](sources/plantuml/SD-07-manual-retry.puml) | [SVG](diagrams/sequences/SD-07-manual-retry.svg) / [PNG](diagrams/sequences/SD-07-manual-retry.png) | New job and reservation, preserved pinned model and parent, fresh budget, 202 |
| SD-08 — Duplicate and stale outcomes | SPEC-06, SPEC-08; BPMN-03, BPMN-05 | [PUML](sources/plantuml/SD-08-duplicate-and-stale-outcomes.puml) | [SVG](diagrams/sequences/SD-08-duplicate-and-stale-outcomes.svg) / [PNG](diagrams/sequences/SD-08-duplicate-and-stale-outcomes.png) | Redelivery, per-attempt uniqueness, attempt fencing, stale/duplicate no-op, ACK or reject |
| SD-09 — Preview and download | SPEC-05, SPEC-07, SPEC-09, SPEC-10; BPMN-02, BPMN-04 | [PUML](sources/plantuml/SD-09-preview-and-download.puml) | [SVG](diagrams/sequences/SD-09-preview-and-download.svg) / [PNG](diagrams/sequences/SD-09-preview-and-download.png) | Owned job polling, persistent list, metadata, official result check, private bytes |
| SD-10 — Deletion and expiration | SPEC-11; BPMN-06 | [PUML](sources/plantuml/SD-10-deletion-and-expiration.puml) | [SVG](diagrams/sequences/SD-10-deletion-and-expiration.svg) / [PNG](diagrams/sequences/SD-10-deletion-and-expiration.png) | Owner/lock, durable deletion, 5 min cleanup, 24h rules, deletion events, availability flags |
| SD-11 — Account administration | SPEC-12, SPEC-13, SPEC-14; BPMN-07 | [PUML](sources/plantuml/SD-11-account-administration.puml) | [SVG](diagrams/sequences/SD-11-account-administration.svg) / [PNG](diagrams/sequences/SD-11-account-administration.png) | Admin authorization, serialization, last admin protection, role/status change, bootstrap |
| SD-12 — Dependency outage and recovery | SPEC-02, SPEC-06, SPEC-08; BPMN-01, BPMN-03, BPMN-05 | [PUML](sources/plantuml/SD-12-dependency-outage-and-recovery.puml) | [SVG](diagrams/sequences/SD-12-dependency-outage-and-recovery.svg) / [PNG](diagrams/sequences/SD-12-dependency-outage-and-recovery.png) | Fail closed, durable outbox, worker unavailable, redelivery/DLQ, readiness, manual repair |

## Reading conventions

- Each lifeline denotes a participant or conceptual responsibility. User / React represents the browser, with same-origin Nginx proxy omitted. Scheduler/publisher is a component within its owning service, not an additional deployment. Gateway validates bearer JWT before authoritative session checks; destination services validate JWT and enforce the appropriate role and ownership. Unless expressly shown as public, calls require the scoped service token. Public `/api` is stripped at Gateway.
- Solid filled-arrow REST/internal calls; dashed return; open-headed asynchronous RabbitMQ messages, manual ACK/reject. RabbitMQ publication confirmation and consumer ACK are separate. `group TX` depicts a local PostgreSQL transaction, not a distributed transaction. I/O across services or to S3/broker is outside held DB locks. Processing and publisher activity may interleave; ordering on a single diagram depicts one representative scenario, not global scheduling.
- Conditions in `alt`, `opt`, and `loop` are explanatory guards. Combined path labels are shorthand for separate existing operations, not new endpoints. Where only a successful path is shown (e.g. SD-05), failure paths are in SD-06, SD-08 or SD-12. A confirmed outbox publication means positive confirm and no mandatory return; otherwise leave the row unpublished. ACK only after committed handling (or successful idempotent no-op).
- The 60-second deadline excludes PENDING queue wait; P00.08 selects receipt clock and strict boundary, provisional result retention, known false availability, safe compensation, short transactions, isolated CPU execution and trusted proxy/TLS rules. EC-07/10/13 remain conditional, runtime and native render pending.
- No new service, database, API, queue or message is defined. Official result visibility is checked by Asset and Restoration. No guaranteed automatic orphan cleanup or exactly-once execution. No runtime evidence.

## Replacement map

| Legacy flowchart | Active sequence(s) |
|---|---|
| SD-identity | SD-01, SD-02 |
| SD-upload | SD-03 |
| SD-restoration | SD-04, SD-05, SD-08, SD-12 |
| SD-retry | SD-06, SD-07, SD-08, SD-12 |
| SD-results | SD-09 |
| SD-retention | SD-10 |
| SD-admin | SD-11 |

All original flowcharts and DOT sources are preserved under [pre-sequence snapshot](../archive/p00.05-before-sequences/SNAPSHOT-README.md). [Local validation and remaining native-render gate](../../verification/P00.06-REPORT.md).


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. The EC decision register governs edge-case semantics and maps affected artifacts; three evidence gates remain conditional, runtime tests not run.
