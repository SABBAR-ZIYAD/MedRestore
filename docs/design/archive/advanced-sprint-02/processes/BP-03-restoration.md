# BP-03 / BPMN-03 — Asynchronous image restoration

Status: proposed for validation (T2.2). BPMN-01 and BPMN-02 validated. References: Sprint 1 FR-14–19, FR-21–29, NFR-14–17 and NFR-26; T1.5, T1.8, T1.9, T1.11 and T1.12. Failure/retry is BP-05; consultation/retrieval is BP-04; deletion/expiration is BP-06.

![BPMN-03](../diagrams/bpmn/BPMN-03-restoration.svg)

[Editable BPMN 2.0 model](../sources/bpmn/BPMN-03-restoration.bpmn)

## Participants and scope

| Participant | Responsibility |
|---|---|
| User | Submit a request for one owned source image and choose automatic/manual mode |
| Gateway | Verify JWT, session and USER authority; route request and return HTTP response |
| Identity | Check active session (abstracted within Gateway task) |
| Restoration | Validate request, pin model version, persist job and outbox, publish command, consume outcomes, manage job status |
| Asset | Validate source owner, type and availability; serve content; register restored PNG idempotently; handle terminal lifecycle events |
| Inference | Consume commands, preprocess, run selected checkpoint, postprocess, register result and publish outcomes |
| RabbitMQ | Transport commands/events; represented by labeled AMQP message flows, not a human actor |

The collaboration contains an external User pool, an orchestration pool with Gateway and Restoration lanes, an abstracted Asset participant and a separate Inference participant. BPMN sequence flows remain within their own process; REST and AMQP interactions across participants use message flows. Asset's internal behavior is documented in BP-02/BP-06 and subsequent sequence/API designs. The worker branch models the successful attempt; failure publication and retry mechanics are referenced in BP-05.

## Main scenario

1. Authenticated user submits `sourceAssetId`, mode (`AUTOMATIC` or `MANUAL`) and a model when manual.
2. Gateway checks token, USER authority and session with Identity. Restoration independently validates the forwarded JWT/ownership. Restoration calls Asset to check an owned available ORIGINAL asset. Reject invalid or unavailable requests; no job is accepted.
3. Resolve model: automatic uses the configured DnCNN default; manual selects DnCNN or LightUNet. Resolve an available exact checkpoint version; persist immutable version on the job. Reject invalid model/mode combinations.
4. In one local transaction, create `PENDING` job, first business attempt and pending `RestorationRequested` outbox message. A commit failure returns an error, never HTTP 202. Proposed first-attempt initialization is refined in the schema.
5. After commit the HTTP 202 response (job ID, initial PENDING state) and scheduled outbox dispatch are independent. The scheduler publishes via RabbitMQ using confirms and detects unroutable messages; retain unpublished entries on broker failure. `PENDING` may persist until the worker begins.
6. Worker consumes command and publishes `InferenceStarted`; Restoration processes only valid current-attempt events and records PROCESSING if appropriate. Started is not a prerequisite for consuming success; late/duplicate events cannot regress terminal state.
7. Worker fetches original through Asset internal REST, using scoped service authentication. No direct database or object-storage access.
8. Worker decodes, normalizes, restores and encodes the derived PNG using the pinned checkpoint. Record model inference duration in milliseconds (exclude upload, queue and download; exact timing definition to verify in implementation).
9. Register derived image via Asset internal REST idempotently. Asset stores file and metadata, associates original/job/attempt identifiers as needed and returns resultAssetId only on success. The derived asset inherits source owner and storage mode (proposed). No overwriting original pixels.
10. Publish `InferenceSucceeded` with job/attempt/resultAssetId/duration and broker confirm. Acknowledge consumed command only after successful registration and confirmed outcome. Recovery may redeliver the same attempt; do not expose duplicate results.
11. Restoration deduplicates and checks attempt fencing. In a local transaction, persist COMPLETED, result association, duration, completion time and terminal `RestorationCompleted` outbox entry. Acknowledge the consumed event only after the required durable processing; duplicate/stale events are ignored safely. Scheduler publishes the terminal event with confirms; Asset uses it for retention. If current outcome is a failure, hand off to BP-05.
12. UI observes status via separate authenticated polling (BP-04); no push notification, synchronous ML response or cancellation. Source/result availability is distinct from COMPLETED status.

## Proposed preprocessing defaults (new Sprint 2 decisions)

- Apply safe orientation exactly once before processing; convert grayscale/RGB to 8-bit grayscale. Composite transparency over black before grayscale conversion to avoid undefined hidden RGB pixels. If accepting unsigned 16-bit grayscale PNG, map nominal 0–65535 to 0–255 explicitly rather than clipping; actual decoder support to verify. Other unsupported pixel encodings are rejected at validation.
- Resize directly to 64 × 64 with bilinear interpolation. This can distort non-square images; original dimensions/pixels are preserved in the separately stored source. No full-resolution or clinical-quality claim.
- Convert to floating point and normalize to [0,1]. Invoke the pinned PyTorch checkpoint in evaluation/inference mode; clip finite output to [0,1], quantize to 8-bit grayscale, encode PNG. Invalid shape or non-finite output is a failure, not a valid image.
- Exact preprocessing must be checked against existing training/inference repository before implementation; these are proposed defaults, not a claim that training used identical resizing or conversion.

## Failure and consistency boundaries

| Condition | Expected outcome |
|---|---|
| Authentication/authorization or source/model validation fails | Reject before job creation |
| Job/outbox commit fails | Error, no successful acceptance |
| RabbitMQ unavailable after commit | Accepted job stays pending, outbox retries |
| Inference/Asset call fails | BP-05 determines retryability, attempts and terminal failure |
| Worker stops before acknowledgement | Broker redelivery of same attempt; idempotency and fencing required |
| Duplicate or stale result event | Never overwrite current/terminal state; cleanup of obsolete outputs to define |
| Result registration succeeds but outcome publish fails | Retry publication or redelivery; reuse same attempt's registration |
| Source becomes unavailable | Reject processing or coordinate retention; active-job protection detailed in BP-06 |

## Open decisions

- Atomic source protection/reservation versus deletion: a simple REST availability check does not prevent a race. Design ownership/reservation/release and compensation in BP-06/T2.12, no new business service. Terminal retention is 24 h after terminal state; simultaneous jobs and abandoned uploads remain open.
- Exact idempotency key and result registration/attempt fencing, visibility of intermediate outputs, inbox deduplication, outbox fields and DLQ reconciliation in later tasks. The visible result must be tied to the successful current attempt.
- Model artifact identifiers, checkpoint mapping and preprocessing compatibility need repository verification. No runtime or performance test performed.
- HTTP error/status mapping, idempotent client submission and DTOs in T2.12. Events and payloads in T2.13.

## Validation scope

Non-executable BPMN 2.0 collaboration with message events, service/send/receive tasks, XOR and parallel gateways, sequence flows, message flows and BPMN DI coordinates. XML parse, unique IDs, reference integrity, same-process sequence flow and DI edge count checked. SVG and PNG locally rendered/visually inspected. No formal BPMN schema validation or external BPMN editor import test. Exception paths for database/broker/worker errors are abstracted or delegated to BP-05; the diagram does not imply an executable orchestration engine. Parallel branches depict logical independence, not a guarantee that the HTTP response arrives before the broker dispatch.
