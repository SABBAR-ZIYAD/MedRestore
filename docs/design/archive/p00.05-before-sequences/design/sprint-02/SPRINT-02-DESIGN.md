# Sprint 2 — Simplified MVP design

**Revision 1.1 — P00.03 | Approved design decisions, not implemented.** V01–V12 approved; V10 conditional. Sprint 1 v1.1 is the requirements baseline; [implementation baseline](../../decisions/IMPLEMENTATION-BASELINE.md) governs technical decisions. [Scope rationalization](SCOPE-RATIONALIZATION.md) defines accepted MVP limitations. Original simplified design is preserved in [archive](../archive/sprint-02-simplified-v1.0/SPRINT-02-DESIGN.md).

## Design invariants

| Area | Approved contract |
|---|---|
| V01–V03 | Four business services (Identity, Asset, Restoration, Inference); three PostgreSQL 17 databases; private SeaweedFS storage; academic MVP, synthetic/anonymized images, no clinical or production HA claims. |
| V04 | JWT RS256, 15-minute maximum access lifetime, absolute seven-day sessions, Argon2id, rotating opaque hashed refresh token, active-session check at Gateway, independent service JWT/role/ownership checks, scoped internal tokens, bounded rate limits and first-admin bootstrap. |
| V05 | One PNG/JPEG, 10,000,000 bytes, 4096 each dimension and 16M pixels maximum; sanitize original without resizing; orientation exactly once (EC-01 open); inference 64×64 grayscale, bilinear resize, normalized [0,1], finite output PNG; automatic DNCNN, manual DNCNN/LIGHT_UNET. |
| V06 | Temporary unused original expires upload+24h; active reservations block deletion; terminal event extends original to max(existing, terminalAt+24h), official result expires terminalAt+24h; persistent expiry null. Asset exclusively controls S3. |
| V07 | PENDING/PROCESSING/COMPLETED/FAILED; three total attempts, 5s/15s retry delays, 60s processing deadline, 10s recovery scan, attempt-number fencing; durable outbox, confirmed routable publish, manual ACK; no exactly-once guarantee. |
| V08 | 12 business/outbox tables (5 Identity, 3 Asset, 4 Restoration); no cross-DB foreign keys; Flyway owns schema, Hibernate validates; stateless Inference. |
| V09 | 20 public + 8 private custom REST endpoints, eight RabbitMQ messages; canonical DTO/error conventions; machine-readable contracts deferred to P00.07. |
| V10 | Java 21, Spring Boot/Cloud candidate versions and existing PyTorch models; exact dependencies, model hashes, license and CPU smoke tests remain conditional. |
| V11 | Monorepo, Docker Compose, 10 backend / 11 full / 14 optional-observability containers, five networks, Eureka and native Config Server, same-origin React/Nginx HTTPS, minimal CI. |
| V12 | Seven BPMN processes; five use-case, four class, three data-model, four internal architecture diagrams; 12 formal sequences planned; 66 requirement-level verification targets; no tests executed. |

**Artifact status:** textual catalogues updated in P00.03. All seven BPMN models and visual exports revised in P00.04 (BPMN revision 1.2); local checks pass, external editor import pending. See [BPMN catalogue](BPMN-CATALOGUE.md). P00.05 reconciled the 17 use-case/class/DB/internal-architecture/communication diagrams and matrix (revision 1.3); see [diagram catalogue](DIAGRAM-CATALOGUE.md). The seven legacy interaction diagrams remain working inputs pending P00.06; do not implement older annotations over the textual contract. P00.07 creates validated machine-readable contracts, P00.08 resolves EC-01–14, and P00.09 finalizes traceability. G00 remains open.

## Deliverables
| Task | Location |
|---|---|
| T2.1–T2.6 | [Use cases](catalogues/USE-CASE-CATALOGUE.md), BPMN and use-case diagrams |
| T2.7–T2.8 | Class diagrams and [data dictionary](catalogues/DATA-DICTIONARY.md) |
| T2.9 | Seven existing interaction diagrams; replace with 12 formal UML sequences in P00.06 |
| T2.10 | Communication diagram |
| T2.11 | Data models |
| T2.12 | [REST catalogue](catalogues/REST-API-CATALOGUE.md) |
| T2.13 | [Events](catalogues/EVENT-CATALOGUE.md) |
| T2.14 | [Internal architecture](INTERNAL-ARCHITECTURE.md) |
| T2.15 | [Traceability](traceability/REQUIREMENTS-TRACEABILITY.md) and [review](traceability/CONSISTENCY-CHECK.md) |

## Diagrams — reconciled P00.05; sequence diagrams pending P00.06
![communication](diagrams/communication/communication.svg)

![DB-identity](diagrams/data-models/DB-identity.svg)

![DB-asset](diagrams/data-models/DB-asset.svg)

![DB-restoration](diagrams/data-models/DB-restoration.svg)

![CD-identity](diagrams/classes/CD-identity.svg)

![CD-asset](diagrams/classes/CD-asset.svg)

![CD-restoration](diagrams/classes/CD-restoration.svg)

![CD-inference](diagrams/classes/CD-inference.svg)

![IA-identity](diagrams/internal-architecture/IA-identity.svg)

![IA-asset](diagrams/internal-architecture/IA-asset.svg)

![IA-restoration](diagrams/internal-architecture/IA-restoration.svg)

![IA-inference](diagrams/internal-architecture/IA-inference.svg)

## Legacy interaction diagrams — replace in P00.06
![SD-identity](diagrams/sequences/SD-identity.svg)

![SD-upload](diagrams/sequences/SD-upload.svg)

![SD-restoration](diagrams/sequences/SD-restoration.svg)

![SD-retry](diagrams/sequences/SD-retry.svg)

![SD-results](diagrams/sequences/SD-results.svg)

![SD-retention](diagrams/sequences/SD-retention.svg)

![SD-admin](diagrams/sequences/SD-admin.svg)

## Business process diagrams — revised in P00.04 (local checks passed; editor import pending)
![BPMN-01-identity](diagrams/bpmn/BPMN-01-identity.svg)

![BPMN-02-assets](diagrams/bpmn/BPMN-02-assets.svg)

![BPMN-03-restoration](diagrams/bpmn/BPMN-03-restoration.svg)

![BPMN-04-results](diagrams/bpmn/BPMN-04-results.svg)

![BPMN-05-retry](diagrams/bpmn/BPMN-05-retry.svg)

![BPMN-06-retention](diagrams/bpmn/BPMN-06-retention.svg)

![BPMN-07-admin](diagrams/bpmn/BPMN-07-admin.svg)

## Use-case diagrams — reconciled P00.05

![UC-00-global](diagrams/use-cases/UC-00-global.svg)

![UC-01-identity](diagrams/use-cases/UC-01-identity.svg)

![UC-02-assets](diagrams/use-cases/UC-02-assets.svg)

![UC-03-restoration](diagrams/use-cases/UC-03-restoration.svg)

![UC-04-inference](diagrams/use-cases/UC-04-inference.svg)
