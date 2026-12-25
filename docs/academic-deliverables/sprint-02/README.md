# Sprint 2 — Conception détaillée (T2.1–T2.15)

Ce répertoire contient l'ensemble des livrables de conception détaillée reconstruits à partir du code source vérifié de **MedRestore**.

## Organisation

| Dossier | Périmètre | Diagrammes | Documentation |
| :--- | :--- | :--- | :--- |
| [global/](global/) | Vue transversale (Cas d'utilisation globaux, séquences, dictionnaire) | `UC-00-global`, `SD-01` à `SD-06` | [use-cases-catalogue.md](global/use-cases-catalogue.md), [sequence-catalogue.md](global/sequence-catalogue.md), [data-dictionary.md](global/data-dictionary.md) |
| [bpmn/](bpmn/) | Processus métier BPMN 2.0 exécutables & schémas | `BPMN-01` à `BPMN-06` (`.bpmn` + `.drawio` + PNG/SVG) | [bpmn/README.md](bpmn/README.md) |
| [identity-service/](identity-service/) | Microservice Identité & Accès (`:8081`) | `UC-01`, `CD-01`, `DB-01`, `IA-01` | [data-model.md](identity-service/data-model.md), [rest-api-catalogue.md](identity-service/rest-api-catalogue.md), [event-catalogue.md](identity-service/event-catalogue.md), [internal-architecture.md](identity-service/internal-architecture.md) |
| [asset-service/](asset-service/) | Microservice Actifs Visuels & S3 (`:8082`) | `UC-02`, `CD-02`, `DB-02`, `IA-02` | [data-model.md](asset-service/data-model.md), [rest-api-catalogue.md](asset-service/rest-api-catalogue.md), [event-catalogue.md](asset-service/event-catalogue.md), [internal-architecture.md](asset-service/internal-architecture.md) |
| [restoration-service/](restoration-service/) | Orchestrateur de Restauration (`:8083`) | `UC-03`, `CD-03`, `DB-03`, `IA-03` | [data-model.md](restoration-service/data-model.md), [rest-api-catalogue.md](restoration-service/rest-api-catalogue.md), [event-catalogue.md](restoration-service/event-catalogue.md), [internal-architecture.md](restoration-service/internal-architecture.md) |
| [inference-service/](inference-service/) | Worker IA & API Standalone PyTorch (`:8000`) | `UC-04`, `CD-04`, `IA-04` (`DB-04` N/A) | [data-model.md](inference-service/data-model.md), [rest-api-catalogue.md](inference-service/rest-api-catalogue.md), [event-catalogue.md](inference-service/event-catalogue.md), [internal-architecture.md](inference-service/internal-architecture.md) |
| [infrastructure/](infrastructure/) | Edge Nginx, Gateway WebFlux, Eureka, Config | `IA-infrastructure` | [internal-architecture.md](infrastructure/internal-architecture.md) |
| [Rapport Sprint 2](Rapport-Sprint-02.md) | Rapport académique consolidé du Sprint 2 | — | [Rapport-Sprint-02.pdf](Rapport-Sprint-02.pdf) |

## Cas non applicables justifiés (exigence T2.15)

- **Identity Service — Catalogue d'événements AMQP** : service purement synchrone REST/JDBC (`no RabbitMQ producer/consumer`).
- **Inference Worker — Modèle de données (ERD)** : composant *stateless* sans base PostgreSQL ni SQLite ; vérifie un manifeste statique en lecture seule (`ModelManifest`).
- **API Gateway, Discovery Server, Config Server** : composants d'infrastructure technique sans logique métier propre (modélisés via [infrastructure/internal-architecture.md](infrastructure/internal-architecture.md) et `IA-infrastructure`, sans BDD ni catalogue d'événements).
