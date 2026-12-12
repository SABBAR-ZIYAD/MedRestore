# Academic task and deliverable coverage — G00

Source: [Taches Projet MS.pdf](../design/assignment/Taches%20Projet%20MS.pdf) (Sprint 1 pp. 1–2; Sprint 2 p. 3). This is a local evidence index, not professor grading or formal acceptance. All 29 tasks have design artifacts; conditions are called out.

| Task | Original assignment wording | Evidence | Status / remaining gate |
|---|---|---|---|
| T1.1 | Identifier les besoins fonctionnels et non fonctionnels du projet. | [T1.1 / FR-NFR-BR](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [66-row matrix](../design/sprint-02/traceability/REQUIREMENTS-TRACEABILITY.md) | Present; locally reviewed |
| T1.2 | Identifier les acteurs du système. | [T1.2 actors](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Actor diagram](../design/sprint-01/diagrams/03-actors.svg) | Present; locally reviewed |
| T1.3 | Identifier les domaines métiers et les responsabilités. | [T1.3 domains](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Domain diagram](../design/sprint-01/diagrams/04-domains.svg) | Present; locally reviewed |
| T1.4 | Décomposer le système en microservices indépendants. | [T1.4 service decomposition](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Service boundaries](../design/sprint-01/diagrams/05-service-decomposition.svg) | Present; locally reviewed |
| T1.5 | Définir les responsabilités de chaque microservice. | [T1.5 four service sheets](../design/sprint-01/SPRINT-01-ARCHITECTURE.md) | Present; locally reviewed |
| T1.6 | Identifier les technologies et frameworks utilisés par chaque microservice. | [T1.6 technology matrix](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [V10 baseline](../decisions/IMPLEMENTATION-BASELINE.md) | Conditional — V10 versions/checkpoints not verified |
| T1.7 | Choisir la base de données de chaque microservice. | [T1.7 data ownership](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Data storage](../design/sprint-01/diagrams/07-data-storage.svg) | Present; locally reviewed |
| T1.8 | Définir les communications synchrones : REST, OpenFeign, WebClient ou gRPC. | [T1.8 synchronous matrix](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [REST matrix](../design/sprint-02/DIAGRAM-CATALOGUE.md) | Present; locally reviewed |
| T1.9 | Définir les communications asynchrones : RabbitMQ ou Kafka. | [T1.9 asynchronous matrix](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Event catalogue](../design/sprint-02/catalogues/EVENT-CATALOGUE.md) | Present; locally reviewed |
| T1.10 | Définir les services d'infrastructure : API Gateway, Service Discovery et Config Server. | [T1.10 infrastructure](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Infrastructure diagram](../design/sprint-01/diagrams/10-infrastructure.svg) | Present; locally reviewed |
| T1.11 | Définir la stratégie de sécurité : Spring Security, JWT ou OAuth2. | [T1.11 security](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Security diagram](../design/sprint-01/diagrams/11-security.svg) | Present; locally reviewed |
| T1.12 | Définir la stratégie de résilience, de monitoring et de traçabilité. | [T1.12 resilience/monitoring](../design/sprint-01/SPRINT-01-ARCHITECTURE.md); [Observability](../design/sprint-01/diagrams/12-observability.svg) | Present; locally reviewed |
| T1.13 | Réaliser le diagramme d'architecture microservices détaillé. | [Global architecture](../design/sprint-01/diagrams/13-global-architecture.svg); [Editable source](../design/sprint-01/sources/13-global-architecture.dot) | Present; locally reviewed |
| T1.14 | Justifier les choix architecturaux et technologiques. | [T1.14 justification](../design/sprint-01/SPRINT-01-ARCHITECTURE.md) | Present; locally reviewed |
| T2.1 | Identifier les processus métiers principaux. | [Seven business processes](../design/sprint-02/BPMN-CATALOGUE.md) | Present; locally reviewed |
| T2.2 | Modéliser les processus métiers en BPMN 2.0. | [Seven editable BPMN models/exports](../design/sprint-02/BPMN-CATALOGUE.md) | Conditional — OMG XSD and bpmn.io import pending |
| T2.3 | Identifier les interventions de chaque microservice dans les processus BPMN (https://bpmn.io/). | [Service pools, lanes and messages](../design/sprint-02/BPMN-CATALOGUE.md) | Conditional — bpmn.io import pending |
| T2.4 | Réaliser le diagramme global de cas d'utilisation (UC). | [Global UC: 23](../design/sprint-02/diagrams/use-cases/UC-00-global.svg) | Present; locally reviewed |
| T2.5 | Réaliser un diagramme de cas d'utilisation pour chaque microservice. | [Four service UC diagrams: 40 cases](../design/sprint-02/DIAGRAM-CATALOGUE.md) | Present; locally reviewed |
| T2.6 | Décrire textuellement les principaux cas d'utilisation. | [14 textual SPECs](../design/sprint-02/catalogues/USE-CASE-CATALOGUE.md) | Present; locally reviewed |
| T2.7 | Réaliser un diagramme de classes pour chaque microservice. | [Four class diagrams](../design/sprint-02/DIAGRAM-CATALOGUE.md) | Present; locally reviewed |
| T2.8 | Définir les entités, attributs, associations et cardinalités. | [12 tables/78 fields](../design/sprint-02/catalogues/DATA-DICTIONARY.md); [Cardinalities](../design/sprint-02/DIAGRAM-CATALOGUE.md); [Constraint contract](../decisions/SQL-CONSTRAINT-CONTRACT.md) | Present; locally reviewed |
| T2.9 | Réaliser les diagrammes de séquence des scénarios principaux. | [12 PlantUML sources + previews](../design/sprint-02/SEQUENCE-CATALOGUE.md) | Conditional — Native PlantUML syntax/render pending |
| T2.10 | Modéliser les interactions synchrones et asynchrones entre microservices. | [REST and AMQP matrices](../design/sprint-02/DIAGRAM-CATALOGUE.md); [Sequence catalogue](../design/sprint-02/SEQUENCE-CATALOGUE.md) | Present; locally reviewed |
| T2.11 | Concevoir le schéma de données de chaque microservice. | [Three logical data models; stateless Inference](../design/sprint-02/catalogues/DATA-DICTIONARY.md); [DDL design](../decisions/SQL-CONSTRAINT-CONTRACT.md) | Present; locally reviewed |
| T2.12 | Définir les contrats d'API REST : endpoints, méthodes HTTP, DTO et codes de réponse. | [28 operations](../design/sprint-02/catalogues/REST-API-CATALOGUE.md); [Four OpenAPI candidates](../contracts/openapi/README.md) | Conditional — Dedicated OpenAPI validation pending |
| T2.13 | Définir les événements métiers, messages, topics et queues. | [Eight messages; topology](../design/sprint-02/catalogues/EVENT-CATALOGUE.md); [AsyncAPI candidate](../contracts/asyncapi/medrestore-events.yaml) | Conditional — Dedicated AsyncAPI validation pending; EC-07 runtime |
| T2.14 | Définir l'architecture interne de chaque microservice : Controller, Service, Repository, Entity, DTO et Mapper. | [Four component architectures](../design/sprint-02/INTERNAL-ARCHITECTURE.md); [Editable IA diagrams](../design/sprint-02/DIAGRAM-CATALOGUE.md) | Present; locally reviewed |
| T2.15 | Vérifier la cohérence entre les différents diagrammes et l'architecture globale. | [66 individual rows](../design/sprint-02/traceability/REQUIREMENTS-TRACEABILITY.md); [Consistency review](../design/sprint-02/traceability/CONSISTENCY-CHECK.md); [Status](PROGRESS.md) | Conditional — G00 open until external checks and review |

## Official Sprint 1 deliverables (all five present)

| Deliverable (assignment p. 2) | Artifact / condition |
|---|---|
| Diagramme d’architecture microservices globale | [SVG](../design/sprint-01/diagrams/13-global-architecture.svg) / [DOT](../design/sprint-01/sources/13-global-architecture.dot) |
| Fiche descriptive de chaque microservice | [T1.5: 4 service sheets](../design/sprint-01/SPRINT-01-ARCHITECTURE.md) |
| Matrice des communications interservices | [T1.8–T1.9](../design/sprint-01/SPRINT-01-ARCHITECTURE.md) / [detailed matrix](../design/sprint-02/DIAGRAM-CATALOGUE.md) |
| Tableau des technologies et des bases de données | [T1.6–T1.7](../design/sprint-01/SPRINT-01-ARCHITECTURE.md) — V10 conditional |
| Rapport de justification des choix architecturaux | [T1.14](../design/sprint-01/SPRINT-01-ARCHITECTURE.md) |

## Official Sprint 2 deliverables (assignment p. 3)

Each of the four microservices has a UC, class and internal architecture diagram; sequence scenarios span services rather than duplicate identical flows. Inference explicitly owns no persistent database and Identity publishes/consumes no business event. These are deliberate not-applicable entries, not missing artifacts.

| Deliverable | Identity | Asset | Restoration | Inference |
|---|---|---|---|---|
| Use case | [UC-01-identity](../design/sprint-02/diagrams/use-cases/UC-01-identity.svg) | [UC-02-assets](../design/sprint-02/diagrams/use-cases/UC-02-assets.svg) | [UC-03-restoration](../design/sprint-02/diagrams/use-cases/UC-03-restoration.svg) | [UC-04-inference](../design/sprint-02/diagrams/use-cases/UC-04-inference.svg) |
| Class | [CD-identity](../design/sprint-02/diagrams/classes/CD-identity.svg) | [CD-asset](../design/sprint-02/diagrams/classes/CD-asset.svg) | [CD-restoration](../design/sprint-02/diagrams/classes/CD-restoration.svg) | [CD-inference](../design/sprint-02/diagrams/classes/CD-inference.svg) |
| Internal architecture | [IA-identity](../design/sprint-02/diagrams/internal-architecture/IA-identity.svg) | [IA-asset](../design/sprint-02/diagrams/internal-architecture/IA-asset.svg) | [IA-restoration](../design/sprint-02/diagrams/internal-architecture/IA-restoration.svg) | [IA-inference](../design/sprint-02/diagrams/internal-architecture/IA-inference.svg) |
| Sequence scenarios (native verification pending) | SD-01/02/11/12 | SD-03/04/05/08/09/10 | SD-04–10/12 | SD-05/06/08/12 |
| Data model | [DB-identity](../design/sprint-02/diagrams/data-models/DB-identity.svg) | [DB-asset](../design/sprint-02/diagrams/data-models/DB-asset.svg) | [DB-restoration](../design/sprint-02/diagrams/data-models/DB-restoration.svg) | N/A: stateless; data ownership specified |
| REST catalogue (formal conformance pending) | [10 operations](../contracts/openapi/identity-service.yaml) | [11 operations](../contracts/openapi/asset-service.yaml) | [6 operations](../contracts/openapi/restoration-service.yaml) | [1 private health operation](../contracts/openapi/inference-service.yaml) |
| Business event catalogue (formal conformance pending) | N/A: no business events | Asset lifecycle + terminal consumers | Command/terminal publishers + outcome/lifecycle consumers | Command consumer + outcome publishers |

Project-wide: [seven BPMN processes](../design/sprint-02/BPMN-CATALOGUE.md) and [global UC diagram](../design/sprint-02/diagrams/use-cases/UC-00-global.svg). See [sequence catalogue](../design/sprint-02/SEQUENCE-CATALOGUE.md) and [event catalogue](../design/sprint-02/catalogues/EVENT-CATALOGUE.md) for service-specific participation.

Coverage: **29/29 tasks indexed, 22 locally reviewed without listed task-specific external gate and 7 conditional.** No academic task is represented as professor-approved. G00 remains open.
