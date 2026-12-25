# Catalogue des Événements Métier — Restoration Service (`:8083`)

Contrat AsyncAPI associé : [contracts/asyncapi/medrestore-events.yaml](../../contracts/asyncapi/medrestore-events.yaml).

## 1. Commandes et événements publiés (`outbox_messages` → `RestorationMessaging.publish()`)

Sondage SQL toutes les **1 s** sur `outbox_messages` avec condition **`available_at <= CURRENT_TIMESTAMP`**, permettant d'implémenter nativement le délai de backoff (+5 s pour tentative 2, +15 s pour tentative 3) sans temporisation dans RabbitMQ :

| Routing key | Destinataire (Queue) | Contenu du `payload` | Signification |
| :--- | :--- | :--- | :--- |
| `restoration.requested` | `inference.jobs` | `{ jobId, sourceAssetId, model, modelVersion, attemptNumber }` | Commande d'inférence vers le worker Python. |
| `restoration.completed` | `asset.events` | `{ jobId, sourceAssetId, resultAssetId, attemptNumber }` | Clôture réussie ; libère la réservation et déclenche TTL 24 h si source temporaire. |
| `restoration.failed` | `asset.events` | `{ jobId, sourceAssetId, attemptNumber, failureReason }` | Clôture terminale en échec ; libère la réservation. |

## 2. Événements consommés (`RestorationMessaging.consume()`)

Consommation par `basicGet("restoration.events", false)` toutes les **1 s**, acheminée vers `JobStateMachine` sous verrou pessimiste SQL (`SELECT ... FOR UPDATE OF j`) :

| Routing key | Source | Méthode `JobStateMachine` | Règle d'idempotence / fencing |
| :--- | :--- | :--- | :--- |
| `inference.started` | Worker Python | `started(jobId, attemptNumber)` | Ignoré silencieusement si `attemptNumber != current` ou statut déjà avancé (`PENDING → PROCESSING`). |
| `inference.succeeded` | Worker Python | `succeeded(jobId, attemptNumber, resultId, durationMs)` | Clôture le job (`COMPLETED`) si la tentative courante correspond ; insère `restoration.completed`. |
| `inference.failed` | Worker Python | `failed(jobId, attemptNumber, errorCode, retryable)` | Si `retryable && attempt < 3` → crée tentative `attempt + 1` (`eligible_at + 5s / +15s`). Sinon → `FAILED` + `restoration.failed`. |
| `asset.deleted` / `asset.expired` | Asset Service | `assetGone(assetId)` | Met à jour `source_available = false` ou `result_available = false` sur les jobs liés. |
