# UC-SERVICE-04 — Inference Service

Status: proposed for validation. Baseline: validated BP-03, BP-05 and BP-06; global UC-09 and UC-12.

## Actors and use cases

| ID | Capability | External actor | Traceability |
|---|---|---|---|
| IN-01 | Execute image restoration | Restoration (initiator) | FR-21–28, UC-09/12 |
| IN-02 | Retrieve source image | Asset (supporting) | BP-03, AS-11 |
| IN-03 | Register restored image | Asset (supporting) | BP-03/05, AS-12 |
| IN-04 | Report processing start | Restoration (recipient) | BP-03/05, RS-09 |
| IN-05 | Report successful outcome | Restoration (recipient) | FR-29, RS-10 |
| IN-06 | Report failed outcome | Restoration (recipient) | FR-29, RS-11 |

![Diagram](../diagrams/use-cases/UC-04-inference.svg)

Associations express participation, not network direction. No include/extend: retrieval, registration and outcome reporting are conditional on execution progress and redelivery. Internal preprocessing and model execution are steps of IN-01.

## Normal execution

Consume RestorationRequested; validate command and pinned model version; publish InferenceStarted; retrieve source through scoped internal Asset REST; decode and apply orientation once; composite alpha over black; convert grayscale, resize bilinear to 64×64, normalize [0,1]; execute pinned checkpoint in evaluation/inference mode (CPU default); measure model execution duration; validate shape and finite output, clip, quantize and encode grayscale PNG; register result idempotently by jobId and attemptNumber; publish InferenceSucceeded with result ID and duration; acknowledge command after confirmed outcome. On processing failure publish InferenceFailed with safe error code and retryability indication; acknowledge after confirmed outcome. Restoration decides retries and owns job status. Malformed commands follow DLQ policy. Redelivery is same attempt; duplicate computation may occur but must not create duplicate visible results.

## Boundaries

Python/PyTorch stateless worker; read-only versioned checkpoints; no database, direct object storage access, public REST or direct Restoration REST. Internal health/metrics are operational, not business use cases. No new events. Consumes RestorationRequested; produces InferenceStarted, InferenceSucceeded, InferenceFailed. Asset calls use internal REST. Existing model compatibility, checkpoint mapping, attempt fencing and exact contracts remain to be verified or designed. No implementation or runtime tests performed. Graphviz rendered SVG/PNG; no dedicated UML editor validation.
