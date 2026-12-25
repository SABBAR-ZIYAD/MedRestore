# Catalogue des Interfaces HTTP — Inference Service (`:8000`)

Contrat OpenAPI machine-readable associé : [contracts/openapi/inference-service.yaml](../../contracts/openapi/inference-service.yaml).

`inference-service` fonctionne selon deux points d'entrée distincts :

## 1. Worker AMQP actif en production Compose (`inference_service/app/worker.py`)

| Méthode | Chemin | Port | Codes HTTP | Rôle |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health` | `:8000` | `200`, `503`, `404` | Sonde HTTP légère (`serve_health` sur `ThreadingHTTPServer`) retournant `{"status": "UP"|"DOWN", "workerReady": bool}` utilisée par Docker `healthcheck`. |

Aucune route métier `/api/**` n'est exposée en mode worker actif : les échanges de fichiers avec `asset-service` sont initiés en **client** via `AssetClient` (`httpx.Client` avec `X-Service-Token`).

## 2. API Standalone FastAPI optionnelle (`inference_service/app/main.py`)

Non démarrée par `compose.yaml`, présente pour exécution isolée/expérimentale :

| Méthode | Chemin | Paramètres | Codes HTTP | Description |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/health/live` | — | `200` | Retourne `{"status": "ok"}`. |
| `GET` | `/health/ready` | — | `200`, `503` | Vérifie l'existence de `catalog.root` et d'au moins un `best_model.pt`. |
| `GET` | `/models` | — | `200` | Liste les checkpoints découverts (`id`, `architecture`, `dataset`, `image_size`, `seed`, `experiment`). |
| `POST` | `/restore` | `model_id` (form), `image` (file) | `200`, `404`, `413`, `422`, `500` | Inférence synchrone directe retournant une image `image/png` 8 bits niveaux de gris. |
