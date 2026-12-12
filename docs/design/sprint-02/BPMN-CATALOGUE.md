# BPMN 2.0 business process catalogue — P00.04

**Status:** seven non-executable collaboration models revised and locally structurally verified. External bpmn.io import and OMG schema conformance not run. The editable `.bpmn` files are authoritative for these diagrams; [implementation baseline](../../decisions/IMPLEMENTATION-BASELINE.md) remains the contract.

| Process | Use cases | Responsibility and key behaviors | Editable | Rendered |
|---|---|---|---|---|
| Identity and authentication (BPMN-01) | SPEC-01–03 | Visitor/user, Gateway, Identity; protected route guard and active-session check; register/login/refresh/logout/profile; rate limits, CSRF/Origin, roles. | [BPMN](sources/bpmn/BPMN-01-identity.bpmn) | [SVG](diagrams/bpmn/BPMN-01-identity.svg) · [PNG](diagrams/bpmn/BPMN-01-identity.png) |
| Image acquisition and workspace (BPMN-02) | SPEC-04–05 | Asset ownership and image validation; metadata sanitization; temporary/persistent storage; private object storage; list and preview. | [BPMN](sources/bpmn/BPMN-02-assets.bpmn) | [SVG](diagrams/bpmn/BPMN-02-assets.svg) · [PNG](diagrams/bpmn/BPMN-02-assets.png) |
| Asynchronous restoration (BPMN-03) | SPEC-06–08 | Source lookup, reservation, durable job/outbox, worker Started/Outcome confirm before ACK, fencing and official result; handoff to BP-05/06. | [BPMN](sources/bpmn/BPMN-03-restoration.bpmn) | [SVG](diagrams/bpmn/BPMN-03-restoration.svg) · [PNG](diagrams/bpmn/BPMN-03-restoration.png) |
| Status, history and results (BPMN-04) | SPEC-05, 07, 09–10 | Persistent history, job status, model list, protected metadata/download and official-result authorization; polling and comparison. | [BPMN](sources/bpmn/BPMN-04-results.bpmn) | [SVG](diagrams/bpmn/BPMN-04-results.svg) · [PNG](diagrams/bpmn/BPMN-04-results.png) |
| Failure, deadline and retry (BPMN-05) | SPEC-08 | 10s recovery scan, 60s deadline, three total attempts, delayed outbox 5s/15s, terminal failure, manual retry as new job; no leases. | [BPMN](sources/bpmn/BPMN-05-retry.bpmn) | [SVG](diagrams/bpmn/BPMN-05-retry.svg) · [PNG](diagrams/bpmn/BPMN-05-retry.png) |
| Deletion, expiration and retention (BPMN-06) | SPEC-11 | Manual deletion, 5-minute cleanup, reservation lock, DELETING/DELETED, S3 absence confirmation, lifecycle outbox, terminalAt+24h and availability flags. | [BPMN](sources/bpmn/BPMN-06-retention.bpmn) | [SVG](diagrams/bpmn/BPMN-06-retention.svg) · [PNG](diagrams/bpmn/BPMN-06-retention.png) |
| Administrative account management (BPMN-07) | SPEC-12–14 | Admin authorization, list, serialized change, last active admin and role checks, no-op behavior, actual change revokes sessions. | [BPMN](sources/bpmn/BPMN-07-admin.bpmn) | [SVG](diagrams/bpmn/BPMN-07-admin.svg) · [PNG](diagrams/bpmn/BPMN-07-admin.png) |

## Modeling conventions

- A pool represents a participant; a lane identifies its owning service. Black-box actor/Gateway context in BP-02–07 avoids duplicating the detailed security flow in BP-01.
- Solid sequence flows remain within a process; dashed message flows cross participant boundaries. REST request/response is represented at an abstract service-task level, not an executable orchestration. RabbitMQ arrows show logical publisher-to-consumer delivery via the approved broker, not extra endpoints, queues or messages.
- Each message or timer start is an independent process trigger. Separate timer paths are views of one outbox publisher or cleanup scheduler, not duplicate schedulers. Conditional publishes select only the actual record routing key.
- Exclusive gateways and labelled branches represent business conditions in non-executable notation. Detailed payloads and transaction ordering remain in the catalogues and [P00.06 sequence diagrams](SEQUENCE-CATALOGUE.md).
- EC-01–14 addressed in P00.08; EC-07/10/13 conditional, runtime unverified.

[Local verification evidence](../../verification/P00.04-REPORT.md) · [Validation JSON](../../verification/P00.04-BPMN-VALIDATION.json) · [Generation and verification tools](sources/bpmn-tools/README.md).


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. The EC decision register governs edge-case semantics and maps affected artifacts; three evidence gates remain conditional, runtime tests not run.
