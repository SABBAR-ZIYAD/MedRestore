# Catalogue des Événements Métier — Asset Service (`:8082`)

Contrat AsyncAPI associé : [contracts/asyncapi/medrestore-events.yaml](../../contracts/asyncapi/medrestore-events.yaml).

## 1. Événements publiés (`outbox_messages` → `AssetMessaging.publish()`)

Exécuté toutes les **5 s** (`@Scheduled(fixedDelay = 5000)`), publie vers l'exchange topic `medrestore.exchange` avec `mandatory = true` et confirmation éditeur (`waitForConfirmsOrDie`), puis marque `published_at`.

| Routing key | Déclencheur | Consommateur | Payload (`schemaVersion = 1`) | Effet côté consommateur |
| :--- | :--- | :--- | :--- | :--- |
| `asset.deleted` | `DeletionWorker.process()` après confirmation `storage.absent(key)` | `restoration.events` (`RestorationMessaging`) | `{ "assetId": UUID }` | `JobStateMachine.assetGone(assetId)` : passe `source_available=false` ou `result_available=false`. |
| `asset.expired` | `DeletionWorker.process()` sur actif marqué `EXPIRED` par `expireBatch()` | `restoration.events` (`RestorationMessaging`) | `{ "assetId": UUID }` | Idem : reflète l'indisponibilité dans l'historique des jobs. |

## 2. Événements consommés (`AssetMessaging.consumeTerminal()`)

Sondage RabbitMQ par `basicGet("asset.events", false)` toutes les **5 s** :

| Routing key consommée | File | Action Transactionnelle (`AssetRepository.terminal`) | Gestion d'erreurs / DLQ |
| :--- | :--- | :--- | :--- |
| `restoration.completed` | `asset.events` | Supprime la réservation `(sourceAssetId, jobId)` et recalcule `expires_at = terminalAt + 24h` sur l'actif source si `TEMPORARY` et qu'aucune autre réservation n'est active. | `basicAck` après commit JDBC ; en cas d'exception, `basicReject(..., requeue = true)` jusqu'à `x-delivery-limit: 2` puis DLX `medrestore.dlx` → `medrestore.dlq`. |
| `restoration.failed` | `asset.events` | Même libération de réservation et rafraîchissement d'expiration `+24h`. | Idem. |
