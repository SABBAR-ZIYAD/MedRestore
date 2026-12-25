# Catalogue des Événements Métier — Inference Service (`:8000`)

Contrat AsyncAPI associé : [contracts/asyncapi/medrestore-events.yaml](../../contracts/asyncapi/medrestore-events.yaml).

## 1. Commande consommée (`Worker.on_delivery` sur file `inference.jobs`)

- **QoS / Concurrence** : `basic_qos(prefetch_count=1)`, `auto_ack=False`, confirmation éditeur (`confirm_delivery()`).
- **Validation stricte (`validate_command`)** :
  - Enveloppe exacte `{ eventId, schemaVersion=1, occurredAt (Z), correlationId, payload }`.
  - Payload exact `{ jobId, sourceAssetId, model IN ('DNCNN','LIGHT_UNET'), modelVersion (1..128), attemptNumber (1..3) }`.
  - En cas d'échec de validation : `basic_reject(requeue=False)` → acheminé vers `medrestore.dlx` → `medrestore.dlq`.

## 2. Événements publiés sur `medrestore.exchange`

Identifiant `eventId` généré de manière déterministe par `uuid5(UUID(command['eventId']), routing_key)` ; en-tête `traceparent` propagé ; `delivery_mode = 2` ; `mandatory = True` :

| Routing key | Condition | Payload | Conséquence / ACK |
| :--- | :--- | :--- | :--- |
| `inference.started` | Dès réception valide, avant spawn | `{ jobId, attemptNumber }` | Si échec de publication : `basic_reject(requeue=True)`. Sinon lancement thread `Worker.execute`. |
| `inference.succeeded` | Image résultat déposée avant `deadline` (60 s) | `{ jobId, attemptNumber, resultAssetId, inferenceDurationMs }` | `basic_ack(delivery_tag)` ; ré-vérifie `monotonic() < deadline` avant envoi. |
| `inference.failed` | `JobFailure(code, retryable)` ou exception inattendue | `{ jobId, attemptNumber, errorCode, retryable }` | `basic_ack(delivery_tag)` une fois publié. Codes connus : `CHECKPOINT_NOT_FOUND` (false), `INVALID_IMAGE` (false), `INVALID_MODEL_OUTPUT` (false), `SOURCE_DELETED` (false), `ASSET_TIMEOUT` (true), `STORAGE_UNAVAILABLE` (true), `PROCESSING_TIMEOUT` (true). |
