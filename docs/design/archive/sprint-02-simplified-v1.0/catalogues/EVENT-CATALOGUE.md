# T2.13 — Event contracts
Exchange `medrestore.exchange` durable topic. Durable queues: inference.jobs binds restoration.requested; restoration.events binds inference.* and asset.deleted/asset.expired; asset.events binds restoration.completed/failed; medrestore.dlq via durable DLX medrestore.dlx, routing key dead. Persistent messages, mandatory routing + publisher confirms, manual ACK, prefetch 1. JSON envelope: eventId UUID, schemaVersion=1, occurredAt UTC timestamp, correlationId UUID, payload object; traceparent optional header. No binaries, JWT or secrets.

| Message / routing key | Producer → consumer | Payload fields |
|---|---|---|
| RestorationRequested / restoration.requested | Restoration → Inference | jobId,sourceAssetId,model,modelVersion,attemptNumber |
| InferenceStarted / inference.started | Inference → Restoration | jobId,attemptNumber |
| InferenceSucceeded / inference.succeeded | Inference → Restoration | jobId,attemptNumber,resultAssetId,inferenceDurationMs |
| InferenceFailed / inference.failed | Inference → Restoration | jobId,attemptNumber,errorCode,retryable |
| RestorationCompleted / restoration.completed | Restoration → Asset | jobId,sourceAssetId,resultAssetId,terminalAt |
| RestorationFailed / restoration.failed | Restoration → Asset | jobId,sourceAssetId,errorCode,terminalAt |
| AssetDeleted / asset.deleted | Asset → Restoration | assetId,reason,deletedAt |
| AssetExpired / asset.expired | Asset → Restoration | assetId,reason,deletedAt |

All IDs UUID, attemptNumber 1–3, duration nonnegative integer ms, retryable boolean, timestamps UTC, model DNCNN/LIGHT_UNET, version nonblank. Example: `{"eventId":"<uuid>","schemaVersion":1,"occurredAt":"2026-12-05T10:00:00Z","correlationId":"<uuid>","payload":{"jobId":"<uuid>","attemptNumber":1,"errorCode":"ASSET_TIMEOUT","retryable":true}}` (placeholder IDs).

Outbox publisher retries same eventId with capped backoff; mark published only confirmed routable. Worker confirms started before computation and outcome before ACK. Consumer ACK after committed transition; duplicate/stale attempts no-op; job lock serializes transitions. Started sets PROCESSING and startedAt once; success may arrive before started and completes current eligible attempt; terminal events immutable. Recovery scheduler every 10s closes PROCESSING attempts older than 60s; outcomes past deadline rejected, next attempt 5s/15s delay, max three. PENDING queue wait not timeout. Retry transient ASSET_TIMEOUT, STORAGE_UNAVAILABLE, PROCESSING_TIMEOUT; permanent INVALID_IMAGE, UNSUPPORTED_MODEL, CHECKPOINT_NOT_FOUND, SOURCE_DELETED, INVALID_MODEL_OUTPUT. Restoration validates classification. Worker duplicate computation possible; result uniqueness and official authorization prevent duplicate visible output. Asset terminal handler locks source, releases active reservation and updates expiry atomically; duplicate no-op. Asset lifecycle events set matching job availability false; never change terminal status. Poison messages reject to DLQ; transient delivery failure bounded to 3 delivery attempts using RabbitMQ quorum delivery-limit where supported (verify broker version); inspect DLQ manually, no blind replay. DLQ does not automatically fail job. Operator repairs PENDING jobs or orphan reservations after checking state. No inbox, no extra event types. All proposed, not tested.
