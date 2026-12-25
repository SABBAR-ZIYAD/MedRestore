# Audit Final — Reconstruction des Livrables Académiques MedRestore

- **Branche Git active** : `task/rebuild-academic-deliverables`
- **Révision analysée (`origin/main`)** : `b1bc179b6c50b82846113148b92724841b85ae97` (`Merge pull request #4 from SABBAR-ZIYAD/perf/discovery-cds`)
- **Date d'audit** : `2026-12-25`

## 1. Synthèse d'avancement académique

| Périmètre | Complété | Pourcentage | Statut global |
| :--- | :---: | :---: | :--- |
| **Sprint 1 — Architecture Microservices (`T1.1`–`T1.14`)** | `14 / 14` | `100 %` | Complet & validé |
| **Sprint 2 — Conception Détaillée (`T2.1`–`T2.15`)** | `15 / 15` | `100 %` | Complet & validé |
| **Total Exigences Académiques (`T1.1`–`T2.15`)** | **`29 / 29`** | **`100 %`** | **Complet & validé** |
| **Livrables obligatoires Sprint 1 (5/5)** | `5 / 5` | `100 %` | Complet |
| **Livrables obligatoires Sprint 2 par service** | `Tous applicables + N/A justifiés` | `100 %` | Complet |

## 2. Inventaire des livrables générés et validés

### Diagrammes (`35 / 35` validés — `.drawio` via Draw.io MCP + `.png` 2× + `.svg` via Draw.io Desktop CLI 33.0.9)
- **Sprint 1 (`6`)** : `S1-01-architecture-globale`, `S1-02-acteurs-domaines`, `S1-03-infrastructure-deploiement`, `S1-04-communications-synchrones`, `S1-05-communications-asynchrones`, `S1-06-securite-resilience`.
- **Sprint 2 — Global & Infrastructure (`8`)** : `UC-00-global`, `SD-01` à `SD-06`, `IA-infrastructure`.
- **Sprint 2 — BPMN 2.0 (`6` + `6` modèles `.bpmn`)** : `BPMN-01` à `BPMN-06`.
- **Sprint 2 — Microservices (`15`)** :
  - `identity-service` : `UC-01`, `CD-01`, `DB-01`, `IA-01`.
  - `asset-service` : `UC-02`, `CD-02`, `DB-02`, `IA-02`.
  - `restoration-service` : `UC-03`, `CD-03`, `DB-03`, `IA-03`.
  - `inference-service` : `UC-04`, `CD-04`, `IA-04`.

### Documentation & Contrats Formels
- **Sprint 1 (`9` documents)** : `requirements.md`, `actors.md`, `business-domains.md`, `microservices-description.md`, `technologies-databases.md`, `communication-matrix.md`, `security.md`, `resilience-monitoring.md`, `architecture-justification.md`.
- **Sprint 2 (`20` documents)** : `README.md`, `bpmn/README.md`, `global/use-cases-catalogue.md`, `global/sequence-catalogue.md`, `global/data-dictionary.md`, `infrastructure/internal-architecture.md`, plus `data-model.md`, `rest-api-catalogue.md`, `event-catalogue.md` et `internal-architecture.md` pour chacun des 4 services métiers.
- **Contrats (`6` fichiers)** : `contracts/README.md`, `contracts/openapi/{identity,asset,restoration,inference}-service.yaml` (OpenAPI 3.1.0), `contracts/asyncapi/medrestore-events.yaml` (AsyncAPI 3.0.0).

### Rapports Académiques (`3` Markdown + `3` PDF A4 validés)
- `sprint-01/Rapport-Sprint-01.{md,pdf}` : **22 pages** (`16P / 6L`), 6 figures SVG vectorielles, 21 tableaux, `0` page blanche, `0` débordement horizontal, `932 384` octets.
- `sprint-02/Rapport-Sprint-02.{md,pdf}` : **48 pages** (`22P / 26L`), 29 figures SVG vectorielles, 38 tableaux, `0` page blanche, `0` débordement horizontal, `1 561 302` octets.
- `Rapport-Complet-MedRestore.{md,pdf}` : **73 pages** (`41P / 32L`), 35 figures SVG vectorielles, 65 tableaux, `0` page blanche, `0` débordement horizontal, `2 462 031` octets.

## 3. Résultats des validations exécutées

- [diagram-validation.md](validation/diagram-validation.md) : `35/35` fichiers `.drawio` XML valides, `35/35` PNG vérifiés via Pillow, `35/35` SVG valides, tous inspectés visuellement.
- [bpmn-validation.md](validation/bpmn-validation.md) : `6/6` modèles `.bpmn` validés (OMG BPMN 2.0 XML + BPMNDI `BPMNShape`/`BPMNEdge` compatibles `bpmn.io` + correspondance `.drawio`).
- [contract-validation.md](validation/contract-validation.md) : `5/5` spécifications YAML OpenAPI 3.1 / AsyncAPI 3.0 validées via `PyYAML` et croisées avec `definitions.json` (8/8 routing keys) et les contrôleurs Java/Python.
- [consistency-validation.md](validation/consistency-validation.md) : cohérence vérifiée 1:1 avec Flyway (`V1`–`V4` SQL), `JdbcTemplate`/`record` Java, `worker.py`/`main.py`/`medrestore/models/*.py`.
- [pdf-validation.md](validation/pdf-validation.md) : `3/3` PDF validés par `PyMuPDF` + `pypdf`, `0` page blanche, `0` débordement horizontal, et pages échantillons inspectées visuellement.

## 4. Distinction honnête de l'état réel du système

- **Implémenté dans le dépôt (analysé statiquement)** : authentification Argon2id + JWT RS256 + refresh token SHA-256 + double-submit CSRF HMAC ; upload PNG/JPEG avec nettoyage EXIF 1–8 + SeaweedFS S3 privé + compensation S3 ; machine à états `Restoration Service` avec verrou `FOR UPDATE OF j`, backoff `5 s / 15 s`, `RecoveryWorker` (`60 s`), `DeletionWorker` (`30 s` / `5 min` TTL `+24 h`) ; worker Python Pika + `ModelManifest` SHA-256 + sous-processus `spawn` (`DnCNN`, `LightUNet`, `ResidualLightUNet`). *Note : aucune exécution runtime Docker/Maven/k6 n'a été lancée lors de cette reconstruction documentaire.*
- **Écarts documentaires historiquement corrigés** : conservation du préfixe `/api` au Gateway (sans `StripPrefix`), corps vide sur `DELETE /api/assets/{id}`, support de `modelVersionId` sur `POST /api/restorations`, structure `ProblemDetails` sans `traceId`, table `assets` (non `image_assets`) et migration `V4` autorisant des résolutions dynamiques.
- **Planifié / Manquant dans le code** : endpoints d'administration `/api/admin/**` (allowlistés au Gateway mais absents de `identity-service`), attribut `SameSite` explicite sur le cookie `refresh_token`, rate limiting HTTP `429`, pile Prometheus / Grafana / Jaeger / Micrometer Tracing, et poids ML `.pt` réels (montage externe `/models`).
- **Non applicable justifié (`T2.15`)** : pas d'événements AMQP pour `identity-service` ; pas de base de données pour `inference-service` (worker *stateless*) ni pour les briques d'infrastructure (`api-gateway`, `discovery-server`, `config-server`).

## 5. État Git et fichiers modifiés

- **État Git** : uniquement des fichiers ajoutés dans le dossier isolé `docs/academic-deliverables/` (`?? docs/academic-deliverables/`).
- **Code applicatif & documentation historique** : `0` modification sur Java, Python, Frontend, Compose, Config-repo, migrations SQL ou `docs/{design,contracts,decisions,implementation,verification}/`.
- **Action recommandée suivante** : relire les livrables sur `task/rebuild-academic-deliverables`, renseigner les métadonnées nominatives `[À compléter]` sur les pages de garde si souhaité puis régénérer les PDF via `python docs/academic-deliverables/report-generation/scripts/build_reports.py`, et autoriser explicitement le `git commit`.
