# UC-SERVICE-02 — Asset Service

Status: proposed for validation. References: validated BP-02–06 and T2.4.

![Diagram](../diagrams/use-cases/UC-02-assets.svg)

| Local ID | Use case | Global reference | Actor | Process |
|---|---|---|---|---|
| AS-01 | Upload image | UC-05 | User | BP-02 |
| AS-02 | Consult workspace | UC-06 | User | BP-02 |
| AS-03 | Preview original | UC-07, UC-15 | User | BP-02, BP-04 |
| AS-04 | Delete original and results | UC-08 | User | BP-06 |
| AS-05 | Preview restored image | UC-14, UC-15 | User | BP-04 |
| AS-06 | Download result | UC-16 | User | BP-04 |
| AS-07 | Delete result | UC-19 | User | BP-06 |
| AS-08 | Validate source | UC-09, UC-12, UC-13 | Restoration | BP-03, BP-05 |
| AS-09 | Acquire source reservation | UC-09, UC-12, UC-13 | Restoration | BP-03, BP-05, BP-06 |
| AS-10 | Release reservation and update retention | FR-13; terminal events | Restoration | BP-06 |
| AS-11 | Retrieve source content | UC-09, UC-12 | Inference | BP-03, BP-05 |
| AS-12 | Register restored image | UC-09, UC-12 | Inference | BP-03, BP-05 |

User means active ROLE_USER; admin-only has no asset access. Gateway mediates user requests; Identity verifies session. Restoration and Inference use scoped service credentials. Internal storage and scheduler are not actors.

Internal behavior: validate PNG/JPEG and size/dimensions; sanitize metadata; store private objects; preserve original pixels; temporary expiration after 24h according to BP-06; block deletion during reservations; cascade original deletion; retry DELETING objects; publish AssetDeleted/AssetExpired via local outbox. Terminal RestorationCompleted/RestorationFailed events release reservations idempotently and update retention. Register results by jobId + attemptNumber; only accepted current result visible. Preserve historical job state. Comparison is frontend composition of original and result previews, not an Asset use case.

No new functional requirements or services. Source validation and reservation are distinct logical capabilities, not necessarily separate REST calls; atomic availability check required at acquisition. Failed-submission compensation, stale output fencing, reservation reconciliation and exact endpoints remain open for T2.9–14. No artificial include/extend relations. Graphviz rendering is not formal UML validation.
