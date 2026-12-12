# BP-02 / BPMN-02 — Image acquisition and workspace management

Status: proposed for validation (T2.2). References: Sprint 1 FR-06–11, NFR-01–06, NFR-11–12 and T1.5/T1.8/T1.11. BP-01 is validated by the user.

![BPMN-02](../diagrams/bpmn/BPMN-02-assets.svg)

[Editable BPMN 2.0 model](../sources/bpmn/BPMN-02-assets.bpmn)

## Scope and participants

External participant: authenticated User with ROLE_USER. Admin-only accounts have no image access. Gateway verifies JWT and active session (consults Identity synchronously); Asset validates authority and ownership and owns image metadata and private object storage. The database/object store are resources of Asset, not actors or separate business lanes. No inference or restoration job is triggered by upload. No RabbitMQ message is needed in this process; deletion/expiration events belong to BP-06.

## Operations

| Operation | Preconditions | Successful outcome | Failure |
|---|---|---|---|
| Upload | Active USER session, one file, explicitly selected storage mode | Available ORIGINAL asset, owner from security context, UUID, private object key, metadata and storage mode | Invalid image/mode, unauthorized request, or storage/database failure; no available asset exposed |
| List workspace | Active USER session | Only own available persistent originals, with pagination to define | Unauthorized request or service unavailable |
| Preview original | Active USER session, owned available original ID | Authorized original preview, temporary or persistent | Missing, inaccessible, expired or unavailable asset; no information disclosure |

The model branches on authentication, operation, input validity and storage mode. Storage tasks abstract the object write, metadata commit, publication of an available asset only on success and compensating cleanup if the write/commit fails. Storage is not a distributed ACID transaction: recovery of orphan files is a detailed-design requirement. Existing results and jobs are handled in BP-04; deletion and expiration in BP-06. Requests are independent; listing or preview need not follow upload in the same request.

## Proposed Sprint 2 validation rules

| Rule | Proposal |
|---|---|
| File count | One image per upload |
| Format | Actual PNG or JPEG, single frame, 2D; verify decoded content rather than trusting extension or MIME |
| Maximum file size | 10 MB = 10,000,000 bytes, enforced before/while reading upload |
| Decoded image bounds | Width and height each 1–4096 pixels, maximum 16,000,000 pixels; enforce before full decoding when possible |
| Color images | Accept supported RGB/RGBA and grayscale; worker converts to grayscale during BP-03 (transparency handling to specify there); retain original pixel content |
| Malformed input | Reject corrupt, truncated, invalid or unsupported files; reject animated/multi-frame images |
| Metadata | Strip unnecessary sensitive metadata (e.g. GPS, comments), preserve original pixel content without resizing or denoising; retain only necessary safe display information such as orientation; exact sanitization approach to verify |
| Privacy | Only anonymous/synthetic images; metadata stripping is not proof of anonymization and cannot remove identifiers embedded in pixels |
| Storage | Private S3-compatible object store with generated identifiers, no public bucket or arbitrary user paths |
| Temporary assets | Accessible by their owned asset ID until expired, absent from persistent workspace. Existing 24 h after terminal job state baseline retained; abandoned upload deadline and shared-job rules to define in BP-06 |
| Persistent assets | Listed in personal workspace and retained until explicit deletion; may be reused in multiple jobs |

The 64 × 64 resize, grayscale conversion and normalization happen during inference, not at upload. Preserve the source image independently of the derived result. Sanitized originals are not necessarily byte-for-byte copies of uploads; metadata changes must not overwrite the source with restored data.

## Open details

- Storage compensation and idempotency of repeated upload requests; concrete DTO and HTTP status mapping.
- Preview streaming/format and exact metadata sanitation; alpha-channel and orientation handling.
- Temporary retention for abandoned uploads and simultaneous jobs; active-job deletion protection in BP-06.
- Concrete decoder limits and memory usage need implementation tests; no benchmark or clinical validation performed.

## Validation scope

Non-executable BPMN 2.0 XML collaboration with external user pool, MedRestore pool, Gateway/Asset lanes, message start/end events, service tasks, XOR gateways, message flows, sequence flows and BPMN DI coordinates. XML parse and reference integrity checked; SVG and PNG locally rendered and inspected. No formal BPMN XSD validation or external editor import test. Error outcomes from storage/list/preview are abstracted in tasks; no executable exception workflow or distributed transaction is implied.
