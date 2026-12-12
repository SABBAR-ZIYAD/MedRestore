# T2.13 — Event contracts (revision 1.1)

Approved V07/V09 textual contract; machine-readable schema verification P00.07. RestorationRequested is a command; the remaining seven are events.
Exchange `medrestore.exchange` durable topic. Durable quorum business queues (single broker node): inference.jobs binds restoration.requested; restoration.events binds inference.* and asset.deleted/asset.expired; asset.events binds restoration.completed/failed; medrestore.dlq via durable DLX medrestore.dlx, routing key dead. Persistent messages, mandatory routing + publisher confirms, manual ACK, prefetch 1. JSON envelope: eventId UUID, schemaVersion=1, occurredAt UTC timestamp, correlationId UUID, payload object; traceparent optional header. No binaries, JWT or secrets.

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

One outbox publisher per Asset/Restoration, configurable 1s polling; business state + event committed atomically, Restoration available_at gates retry dispatch. Publisher retries same eventId with capped backoff; mark published only confirmed routable. Worker confirms started before computation and outcome before ACK. Consumer ACK after committed transition; duplicate/stale attempts no-op; job lock serializes transitions. Started sets PROCESSING and startedAt once; success may arrive before Started and completes current eligible attempt (EC-02 receipt clock and strict deadline; early outcome fallback); terminal events immutable. Recovery scheduler every 10s closes eligible PROCESSING attempts at or after the 60s deadline (EC-02); outcomes past deadline rejected, next attempt 5s/15s delay, max three. PENDING queue wait not timeout. Retry transient ASSET_TIMEOUT, STORAGE_UNAVAILABLE, PROCESSING_TIMEOUT; permanent INVALID_IMAGE, UNSUPPORTED_MODEL, CHECKPOINT_NOT_FOUND, SOURCE_DELETED, INVALID_MODEL_OUTPUT. Restoration validates classification. Worker duplicate computation possible; result uniqueness and official authorization prevent duplicate visible output. Asset terminal handler locks source, releases active reservation and updates expiry atomically; duplicate no-op. Asset lifecycle events set matching job availability false; never change terminal status. Poison messages reject to DLQ; transient failed delivery target three total failures using quorum delivery-limit, separate from three business attempts; RabbitMQ 4.3 candidate uses basic.reject(requeue=true) for counted failure, malformed reject without requeue; verify off-by-one, client and broker behavior EC-07/V10; inspect DLQ manually, no blind replay. DLQ does not automatically fail job. Operator repairs PENDING jobs or orphan reservations after checking state. No inbox, no extra event types. Approved design, not runtime tested. Non-official per-attempt artifacts remain private; cleanup EC-03, availability races EC-04, heartbeat and owning-channel ACK EC-11. No automatic DLQ replay. Exact reason codes and schema details selected in EC-12.

## P00.07 machine-readable candidates

See [contract index](../../../contracts/README.md) and [local verification report](../../../verification/P00.07-REPORT.md). Earlier statements about absence of schema validation refer to the prior revision. Local schema/example/reference checks passed; official conformance checks, runtime and official specification validation remain open; EC-12 design selected.


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. EC-02: accepted Started receipt clock under job lock, strict deadline, early outcome receipt fallback. EC-03/04: provisional temporary expiry and early unmatched deletion race; flags advisory. EC-07 remains conditional. EC-12 asset.deleted reason USER_REQUESTED/SOURCE_DELETED, asset.expired RETENTION_EXPIRED. Model version max 128; eight keys unchanged.
