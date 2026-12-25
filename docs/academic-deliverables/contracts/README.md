# Contrats Techniques Machine-Readable — MedRestore

Ce répertoire rassemble les spécifications formelles reconstruites **strictement depuis le code source vérifié** de MedRestore :

## OpenAPI 3.1 (Interfaces HTTP / REST)

| Microservice | Fichier | Contrôleurs couverts |
| :--- | :--- | :--- |
| Identity Service (`:8081`) | [identity-service.yaml](openapi/identity-service.yaml) | `AuthController`, `ProfileController`, `InternalAuthController` |
| Asset Service (`:8082`) | [asset-service.yaml](openapi/asset-service.yaml) | `AssetController`, `InternalAssetController`, `ResultController` |
| Restoration Service (`:8083`) | [restoration-service.yaml](openapi/restoration-service.yaml) | `ModelController`, `RestorationController`, `OfficialResultController` |
| Inference Service (`:8000`) | [inference-service.yaml](openapi/inference-service.yaml) | `worker.py` (`/health`) + `main.py` (`/health/live`, `/health/ready`, `/models`, `/restore`) |

## AsyncAPI 3.0 (Événements RabbitMQ 4.3.8)

| Domaine | Fichier | Canaux / Queues / Messages |
| :--- | :--- | :--- |
| MedRestore Async Events | [medrestore-events.yaml](asyncapi/medrestore-events.yaml) | `medrestore.exchange` (topic), `inference.jobs`, `restoration.events`, `asset.events`, `medrestore.dlq` — 8 types de messages (`restoration.*`, `inference.*`, `asset.*`) |

## Écarts documentés par rapport aux anciens contrats historiques (`docs/contracts/`)

1. **Conservation du préfixe `/api` au Gateway** : `PublicRoutes` ne retire pas `/api` (aucun `StripPrefix`).
2. **Corps vide sur suppression d'actif** : `DELETE /api/assets/{id}` retourne `202` ou `204` avec un corps vide (`Void`).
3. **Sélection explicite par `modelVersionId`** : `POST /api/restorations` accepte `modelVersionId` (privilégié en mode `MANUAL`) ou `model`.
4. **Format réel `ProblemDetails`** : `{ type, title, status, detail, instance, code, errors }` sans champ `traceId`.
5. **Routes `/api/admin/**`** : autorisées dans `GatewayAccessFilter` (`ROLE_ADMIN`), absentes de `identity-service` (non implémentées).
