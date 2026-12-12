# CD-04 — Inference Service
Status: proposed for validation. References: BP-03, BP-05, UC-SERVICE-04, SPEC-06/08, FR-21–29.

![Class diagram](../diagrams/classes/CD-04-inference.svg)

The 12 classes/interfaces in the editable DOT model are proposed logical Python abstractions, not existing repository classes. No persistent entities or database. Tensor denotes the conceptual normalized model input/output; actual NumPy/PyTorch adapter contract requires repository verification.

## Responsibilities and relationships
InferenceProcessor depends on ImagePreprocessor, ImagePostprocessor, ModelRegistry, AssetClient and OutcomePublisher. It consumes ProcessingCommand and produces ProcessingOutcome. Each command contains exactly one immutable ModelReference. ModelRegistry resolves that reference to a RestorationModel implementation; DnCNNAdapter and LightUNetAdapter realize the interface. Registry may cache loaded checkpoints in memory; no durable worker state. AssetClient and OutcomePublisher are ports; HTTPX/Pika adapters and consumer acknowledgement belong to T2.14. OutcomePublisher must confirm publication before consumer acknowledgement. DTO fields are conceptual, not final wire contracts (T2.13).

## Execution and invariants
Validate command; publish start; retrieve source through scoped Asset REST; apply orientation once, composite alpha over black, grayscale, bilinear resize 64×64, normalize [0,1]; resolve exact read-only checkpoint, run evaluation/inference mode on CPU by default; measure model execution duration in milliseconds; reject invalid shape/nonfinite output, clip, quantize and encode grayscale PNG. Register result idempotently by jobId and attemptNumber before success publication. Failure outcome contains safe error code and retryability, not a successful result ID. Success outcome contains result ID and duration, not error fields. Malformed commands follow DLQ policy. Confirm outcome before ack; redelivery is the same business attempt. Restoration owns retry scheduling and job state; Asset owns binaries and metadata. No direct object storage, database or public business REST access.

## Traceability
| Use case | Classes |
|---|---|
| IN-01 | InferenceProcessor, ImagePreprocessor, ImagePostprocessor, ModelRegistry, RestorationModel, adapters, ProcessingCommand, ModelReference |
| IN-02 | AssetClient |
| IN-03 | AssetClient, ImagePostprocessor |
| IN-04 | OutcomePublisher, ProcessingCommand |
| IN-05/06 | ProcessingOutcome, OutcomePublisher |

## Open decisions
Checkpoint mapping and preprocessing compatibility, exact message envelope, fencing, error taxonomy, adapter signatures and timeout behavior remain unverified or deferred. No implementation or runtime tests. Graphviz source is editable and renders SVG/PNG; no formal UML editor validation.
