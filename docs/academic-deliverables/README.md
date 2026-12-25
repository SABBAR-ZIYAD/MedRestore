# Documentation Académique MedRestore (Reconstruite de Zéro)

Ce répertoire regroupe l'ensemble des livrables d'architecture (**Sprint 1 : T1.1–T1.14**) et de conception détaillée (**Sprint 2 : T2.1–T2.15**) reconstruits de zéro à partir de la référence académique [Taches Projet MS.pdf](../design/assignment/Taches%20Projet%20MS.pdf) et de l'implémentation réelle du dépôt **MedRestore** sur la branche dédiée `task/rebuild-academic-deliverables`.

## Livrables principaux & Rapports PDF

- **[Rapport Complet MedRestore (PDF)](Rapport-Complet-MedRestore.pdf)** · [Markdown](Rapport-Complet-MedRestore.md) *(73 pages A4, 35 figures vectorielles SVG, 65 tableaux)*
- **[Rapport Sprint 1 — Architecture Microservices (PDF)](sprint-01/Rapport-Sprint-01.pdf)** · [Markdown](sprint-01/Rapport-Sprint-01.md) *(22 pages A4, 6 figures, 21 tableaux)*
- **[Rapport Sprint 2 — Conception Détaillée (PDF)](sprint-02/Rapport-Sprint-02.pdf)** · [Markdown](sprint-02/Rapport-Sprint-02.md) *(48 pages A4, 29 figures, 38 tableaux)*
- **[Audit Final & Bilan d'Exécution](FINAL-AUDIT.md)**

## Navigation par domaine

| Section | Contenu | Liens |
| :--- | :--- | :--- |
| Pilotage & Traçabilité | Matrice 29 exigences, inventaire des 35 diagrammes, suivi phases | [TRACEABILITY-MATRIX.md](TRACEABILITY-MATRIX.md) · [DIAGRAM-INVENTORY.md](DIAGRAM-INVENTORY.md) · [PROGRESS.md](PROGRESS.md) |
| **Sprint 1 — Architecture** | 9 documents d'architecture + 6 diagrammes (`S1-01` à `S1-06` en `.drawio`/PNG/SVG) | [sprint-01/documentation/](sprint-01/documentation/) · [sprint-01/diagrams/](sprint-01/diagrams/) |
| **Sprint 2 — Global & BPMN** | Cas d'utilisation global (`UC-00`), 6 séquences (`SD-01`–`SD-06`), dictionnaire de données, 6 processus BPMN 2.0 (`.bpmn` + `.drawio`) | [sprint-02/README.md](sprint-02/README.md) · [sprint-02/bpmn/](sprint-02/bpmn/) · [sprint-02/global/](sprint-02/global/) |
| **Sprint 2 — Services** | Fiches API, événements, ERD, architecture interne + diagrammes `UC/CD/DB/IA` | [identity-service](sprint-02/identity-service/) · [asset-service](sprint-02/asset-service/) · [restoration-service](sprint-02/restoration-service/) · [inference-service](sprint-02/inference-service/) · [infrastructure](sprint-02/infrastructure/) |
| **Contrats Formels** | Spécifications OpenAPI 3.1 (4 services) et AsyncAPI 3.0 (RabbitMQ 8 messages) | [contracts/README.md](contracts/README.md) · [openapi/](contracts/openapi/) · [asyncapi/](contracts/asyncapi/) |
| **Chaîne PDF** | Modèles Jinja2, styles A4 Portrait/Paysage, script Playwright & export CLI | [report-generation/](report-generation/) |
| **Validations** | Comptes-rendus XML, BPMN 2.0, YAML contrats, cohérence code et PyMuPDF/pypdf | [diagram-validation.md](validation/diagram-validation.md) · [bpmn-validation.md](validation/bpmn-validation.md) · [contract-validation.md](validation/contract-validation.md) · [consistency-validation.md](validation/consistency-validation.md) · [pdf-validation.md](validation/pdf-validation.md) |
