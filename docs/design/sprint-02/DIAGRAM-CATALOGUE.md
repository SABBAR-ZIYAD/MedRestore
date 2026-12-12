# P00.05 — Reconciled UML, data models and component diagrams

Revision 1.3 (design only). Source of truth: [baseline](../../decisions/IMPLEMENTATION-BASELINE.md), [data dictionary](catalogues/DATA-DICTIONARY.md), [use cases](catalogues/USE-CASE-CATALOGUE.md), [REST](catalogues/REST-API-CATALOGUE.md) and [events](catalogues/EVENT-CATALOGUE.md). Graphviz DOT is retained as the editable format for existing artifacts. These are UML-style conceptual class/use-case diagrams, not executable models or UML XMI exports; no UML metamodel validator was run. PNGs supplement SVGs. Service-specific classes, methods and supporting actions are conceptual labels, not additional APIs, tables or scope.

| Diagram | Editable source | SVG | PNG | Reconciliation |
|---|---|---|---|---|
| UC-00-global | [DOT](sources/uml/UC-00-global.dot) | [SVG](diagrams/use-cases/UC-00-global.svg) | [PNG](diagrams/use-cases/UC-00-global.png) | 23 original UC IDs; explicit system boundary; independent roles; no admin image access |
| UC-01-identity | [DOT](sources/uml/UC-01-identity.dot) | [SVG](diagrams/use-cases/UC-01-identity.svg) | [PNG](diagrams/use-cases/UC-01-identity.png) | 10 original service UC IDs preserved; scope-aligned supporting actions |
| UC-02-assets | [DOT](sources/uml/UC-02-assets.dot) | [SVG](diagrams/use-cases/UC-02-assets.svg) | [PNG](diagrams/use-cases/UC-02-assets.png) | 12 original service UC IDs preserved; scope-aligned supporting actions |
| UC-03-restoration | [DOT](sources/uml/UC-03-restoration.dot) | [SVG](diagrams/use-cases/UC-03-restoration.svg) | [PNG](diagrams/use-cases/UC-03-restoration.png) | 12 original service UC IDs preserved; scope-aligned supporting actions |
| UC-04-inference | [DOT](sources/uml/UC-04-inference.dot) | [SVG](diagrams/use-cases/UC-04-inference.svg) | [PNG](diagrams/use-cases/UC-04-inference.png) | 6 original service UC IDs preserved; scope-aligned supporting actions |
| DB-identity | [DOT](sources/graphviz/DB-identity.dot) | [SVG](diagrams/data-models/DB-identity.svg) | [PNG](diagrams/data-models/DB-identity.png) | 5 entities/tables; all dictionary attributes; local FK cardinalities; no cross-DB associations; approved constraints annotated |
| CD-identity | [DOT](sources/graphviz/CD-identity.dot) | [SVG](diagrams/classes/CD-identity.svg) | [PNG](diagrams/classes/CD-identity.png) | 5 entities/tables; all dictionary attributes; local FK cardinalities; no cross-DB associations; approved constraints annotated |
| DB-asset | [DOT](sources/graphviz/DB-asset.dot) | [SVG](diagrams/data-models/DB-asset.svg) | [PNG](diagrams/data-models/DB-asset.png) | 3 entities/tables; all dictionary attributes; local FK cardinalities; no cross-DB associations; approved constraints annotated |
| CD-asset | [DOT](sources/graphviz/CD-asset.dot) | [SVG](diagrams/classes/CD-asset.svg) | [PNG](diagrams/classes/CD-asset.png) | 3 entities/tables; all dictionary attributes; local FK cardinalities; no cross-DB associations; approved constraints annotated |
| DB-restoration | [DOT](sources/graphviz/DB-restoration.dot) | [SVG](diagrams/data-models/DB-restoration.svg) | [PNG](diagrams/data-models/DB-restoration.png) | 4 entities/tables; all dictionary attributes; local FK cardinalities; no cross-DB associations; approved constraints annotated |
| CD-restoration | [DOT](sources/graphviz/CD-restoration.dot) | [SVG](diagrams/classes/CD-restoration.svg) | [PNG](diagrams/classes/CD-restoration.png) | 4 entities/tables; all dictionary attributes; local FK cardinalities; no cross-DB associations; approved constraints annotated |
| CD-inference | [DOT](sources/graphviz/CD-inference.dot) | [SVG](diagrams/classes/CD-inference.svg) | [PNG](diagrams/classes/CD-inference.png) | stateless model; two existing model families; typed command fields |
| IA-identity | [DOT](sources/graphviz/IA-identity.dot) | [SVG](diagrams/internal-architecture/IA-identity.svg) | [PNG](diagrams/internal-architecture/IA-identity.png) | service-specific components; transaction/adapter ownership; cross-service boundaries |
| IA-asset | [DOT](sources/graphviz/IA-asset.dot) | [SVG](diagrams/internal-architecture/IA-asset.svg) | [PNG](diagrams/internal-architecture/IA-asset.png) | service-specific components; transaction/adapter ownership; cross-service boundaries |
| IA-restoration | [DOT](sources/graphviz/IA-restoration.dot) | [SVG](diagrams/internal-architecture/IA-restoration.svg) | [PNG](diagrams/internal-architecture/IA-restoration.png) | service-specific components; transaction/adapter ownership; cross-service boundaries |
| IA-inference | [DOT](sources/graphviz/IA-inference.dot) | [SVG](diagrams/internal-architecture/IA-inference.svg) | [PNG](diagrams/internal-architecture/IA-inference.png) | service-specific components; transaction/adapter ownership; cross-service boundaries |
| communication | [DOT](sources/graphviz/communication.dot) | [SVG](diagrams/communication/communication.svg) | [PNG](diagrams/communication/communication.png) | 8 approved routing keys; all 8 private endpoint purposes; 20 public routes by service; exclusive S3 access |

## Notation and constraints

- Use case: ellipse = use case, boxed stereotype = actor, boundary = service/system; solid association; dashed include/extend points to included/base use case. ROLE_USER and ROLE_ADMIN are independent assignments. Supporting unnumbered actions clarify existing responsibilities (not new business requirements). Time trigger is a conceptual scheduling actor, not another deployed service.
- Class: entity stereotypes, typed attributes and conceptual operation compartments; multiplicities at association ends; dashed dependency and hollow triangle realization for inference model adapters. Entity diagrams focus on persisted domain classes; controller/service/repository boundaries are in IA diagrams.
- Data model: PK, FK, UQ, ext and ? preserve the dictionary; relationship multiplicities reflect approved business invariants (e.g. 1–3 attempts); some invariants require transaction logic, not FK alone. Precise null/check constraints selected in EC-12; actual DDL and runtime enforcement remain pending.
- Internal architecture: arrows mean dependency or logical interaction, not temporal ordering; external systems are labeled; transaction boundaries and constraints are annotated. Use BPMN/sequence models for temporal behavior.
- Communication: solid REST/S3, dashed AMQP. The diagram summarizes the exact matrix below; no additional queues or business messages.

## Interservice communication matrix

### Public and internal REST

| Caller | Receiver | Contract | Transport / authorization |
|---|---|---|---|
| Browser via React/Nginx | Gateway | 20 public endpoints | Same-origin HTTPS / bearer where required |
| Gateway | Identity | 9 public routes | Eureka; public auth or bearer |
| Gateway | Asset | 6 public routes | Eureka; JWT + ROLE_USER + ownership |
| Gateway | Restoration | 5 public routes | Eureka; JWT + ROLE_USER + ownership |
| Gateway | Identity | POST /internal/auth/session/validate | Eureka REST; bearer + scoped token |
| Restoration | Asset | GET /internal/assets/{id} | Eureka REST; scoped token + ownerId |
| Restoration | Asset | POST /internal/assets/{id}/reservations | Eureka REST; scoped token + jobId/ownerId |
| Restoration | Asset | DELETE /internal/assets/{id}/reservations/{jobId} | Eureka REST; scoped token; confirmed rollback release, terminal release via event |
| Inference | Asset | GET /internal/assets/{id}/content | Docker DNS; scoped token + jobId |
| Inference | Asset | POST /internal/assets/results | Docker DNS; scoped token; multipart per-attempt registration |
| Asset | Restoration | GET /internal/restorations/{jobId}/result-authorization | Eureka REST; scoped token + ownerId/resultAssetId |
| Internal health probe | Inference | GET /health | Private HTTP; readiness |
| Asset | SeaweedFS | S3 object operations | Private network; AWS SDK v2; separate credentials |

### RabbitMQ

| Producer | Routing key | Queue | Consumer |
|---|---|---|---|
| Restoration | restoration.requested | inference.jobs | Inference |
| Inference | inference.started | restoration.events | Restoration |
| Inference | inference.succeeded | restoration.events | Restoration |
| Inference | inference.failed | restoration.events | Restoration |
| Restoration | restoration.completed | asset.events | Asset |
| Restoration | restoration.failed | asset.events | Asset |
| Asset | asset.deleted | restoration.events | Restoration |
| Asset | asset.expired | restoration.events | Restoration |

Durable topic medrestore.exchange; quorum business queues, dead-letter exchange medrestore.dlx → medrestore.dlq. Publisher confirms + mandatory routing, manual ACK, prefetch 1, one worker. No image bytes/secrets in messages. Broker delivery-limit verification remains V10/EC-07.

## Remaining gates

P00.04 external BPMN editor import and OMG XSD not verified; P00.06 native PlantUML check (sources and previews prepared; [sequence catalogue](SEQUENCE-CATALOGUE.md)), P00.07 contracts, P00.08 edge cases, P00.09 traceability and V10 verification remain pending. See [P00.05 report](../../verification/P00.05-REPORT.md).


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. The EC decision register governs edge-case semantics and maps affected artifacts; three evidence gates remain conditional, runtime tests not run.
