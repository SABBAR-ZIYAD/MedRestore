# Catalogue des API REST — Restoration Service (`:8083`)

Contrat OpenAPI machine-readable associé : [contracts/openapi/restoration-service.yaml](../../contracts/openapi/restoration-service.yaml).

## 1. Endpoints publics utilisateur (via API Gateway)

| Méthode | Chemin | Contrôleur | Auth | Codes HTTP | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/models` | `ModelController.list` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403` | Retourne la liste des versions disponibles (`available = true`) de `model_versions` avec identifiant, famille, version et drapeau `defaultModel`. |
| `POST` | `/api/restorations` | `RestorationController.submit` | `GatewayTokenFilter` + `JwtOwner` | `202`, `400`, `401`, `404`, `409`, `503` | Accepte `{ sourceAssetId, mode, model?, modelVersionId? }`. En `MANUAL`, privilégie `modelVersionId` (ou `model` si `modelVersionId` est null) ; en `AUTOMATIC`, sélectionne `defaultModel()`. Réserve la source puis crée job + attempt 1 + outbox. En-tête `Location: /api/restorations/{jobId}`. |
| `GET` | `/api/restorations` | `RestorationController.list` | `GatewayTokenFilter` + `JwtOwner` | `200`, `400`, `401` | Liste paginée (`page >= 0`, `1 <= size <= 100`) des jobs de l'utilisateur triés par `created_at DESC`. |
| `GET` | `/api/restorations/{jobId}` | `RestorationController.get` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `404` | Détail complet d'un job (`status`, `attemptCount`, `sourceAvailable`, `resultAvailable`, `inferenceDurationMs`, `failureReason`, `retryOfJobId`, tentatives). `Cache-Control: no-store`. |
| `POST` | `/api/restorations/{jobId}/retry` | `RestorationController.retry` | `GatewayTokenFilter` + `JwtOwner` | `202`, `401`, `404`, `409`, `503` | Crée un nouveau job (`retryOfJobId = jobId`) si le job source est `FAILED`, disponible (`sourceAvailable`) et avec le même modèle. |

## 2. Endpoint interne inter-services (`X-Service-Token`)

| Méthode | Chemin | Contrôleur | Jeton requis | Codes HTTP | Usage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/internal/restorations/{jobId}/result-authorization` | `OfficialResultController.authorize` | `ASSET_SERVICE_TOKEN` | `200`, `401`, `403`, `404` | Vérifie qu'un actif résultat (`resultId` query param) appartient bien au `jobId` et à l'`ownerId` demandés pour un job `COMPLETED` officiel. Utilisé en mode *fail-closed* par `AssetController`. |
