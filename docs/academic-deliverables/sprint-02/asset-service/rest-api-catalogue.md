# Catalogue des API REST — Asset Service (`:8082`)

Contrat OpenAPI machine-readable associé : [contracts/openapi/asset-service.yaml](../../contracts/openapi/asset-service.yaml).

## 1. Endpoints publics utilisateur (via API Gateway)

| Méthode | Chemin | Contrôleur | Auth / Contrôles | Codes HTTP | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/assets` | `AssetController.upload` | `GatewayTokenFilter` + `JwtOwner` | `201`, `400`, `401`, `403`, `413`, `415` | Upload multipart `file` (max 10 Mo, PNG/JPEG) + `storageMode` (`TEMPORARY` +24h ou `PERSISTENT`), nettoyage EXIF 1–8, stockage S3 + insertion DB (compensation S3 si erreur DB). |
| `GET` | `/api/assets` | `AssetController.list` | `GatewayTokenFilter` + `JwtOwner` | `200`, `400`, `401`, `403` | Liste paginée (`page >= 0`, `1 <= size <= 100`) des actifs `AVAILABLE` appartenant à l'utilisateur. |
| `GET` | `/api/assets/{id}` | `AssetController.get` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403`, `404` | Métadonnées d'un actif (`Cache-Control: no-store`). Si `RESTORED`, vérifie d'abord `OfficialResultAuthorization.require()`. |
| `GET` | `/api/assets/{id}/preview` | `AssetController.preview` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403`, `404`, `503` | Flux binaire `inline` (`Cache-Control: no-store`) depuis SeaweedFS. Autorisation officielle *fail-closed* exigée pour `RESTORED`. |
| `GET` | `/api/assets/{id}/download` | `AssetController.download` | `GatewayTokenFilter` + `JwtOwner` | `200`, `401`, `403`, `404`, `503` | Flux binaire `attachment; filename=asset-{id}.{png|jpg}` (`Cache-Control: no-store`). Même garde *fail-closed* pour `RESTORED`. |
| `DELETE` | `/api/assets/{id}` | `AssetController.delete` | `GatewayTokenFilter` + `JwtOwner` | `202`, `204`, `401`, `403`, `404`, `409`, `503` | **Corps de réponse vide (`ResponseEntity<Void>`)** : `204` si déjà purgé, `202` si marqué `DELETING`, `409` si réservation active, `403`/`404` sinon. |

## 2. Endpoints internes inter-services (`X-Service-Token`)

| Méthode | Chemin | Contrôleur | Jeton requis | Codes HTTP | Usage |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `GET` | `/internal/assets/{id}` | `InternalAssetController.source` | `RESTORATION_SERVICE_TOKEN` | `200`, `401`, `404` | Vérifie existence/propriété (`ownerId`) d'un actif source `AVAILABLE`. |
| `POST` | `/internal/assets/{id}/reservations` | `InternalAssetController.reserve` | `RESTORATION_SERVICE_TOKEN` | `200`, `201`, `401`, `409` | Crée ou retourne une réservation `(asset_id, job_id)` de manière idempotente. |
| `DELETE` | `/internal/assets/{id}/reservations/{jobId}` | `InternalAssetController.release` | `RESTORATION_SERVICE_TOKEN` | `204`, `401` | Libère une réservation (compensation). |
| `GET` | `/internal/assets/{id}/content` | `InternalAssetController.content` | `INFERENCE_SERVICE_TOKEN` | `200`, `401`, `404`, `409` | Stream l'image source uniquement s'il existe une réservation active `(id, jobId)`. |
| `POST` | `/internal/assets/results` | `ResultController.result` | `INFERENCE_SERVICE_TOKEN` | `200`, `201`, `400`, `401`, `409`, `413` | Valide le PNG grayscale (`ImageProcessor.result()`), vérifie réservation, écrit `results/{jobId}/{attempt}-{resultId}.png` en S3 et insère en `assets`. |

> **Note de divergence documentaire** : contrairement aux anciens documents de spécification, `DELETE /api/assets/{id}` retourne un corps HTTP **vide** (`Void`) et ne renvoie pas d'objet JSON `DeletionResponse`.
