# BP-04 — Results consultation and retrieval

Status: proposed for validation. Covers FR-19 and FR-30–35. Deletion belongs to BP-06; retries to BP-05; new restorations to BP-03.

![BPMN-04](../diagrams/bpmn/BPMN-04-results.svg)

[Editable BPMN](../sources/bpmn/BPMN-04-results.bpmn)

## Workflow
Each request is a separate process instance. Gateway verifies JWT, active session and USER role. Restoration returns owned job status or paginated persistent history. For a completed job the frontend can request source/result content from Asset, which independently verifies ownership and availability. The diagram abstracts these separate REST calls into one consultation workflow. Identity session checks are abstracted in the Gateway task. Errors return through the gateway.

## Proposed rules
- Poll every 2 seconds while PENDING or PROCESSING; stop on terminal state, navigation away or authentication failure. Back off on transient errors.
- COMPLETED is independent of asset availability. Expired/deleted content is unavailable; metadata may remain. FAILED exposes a safe error and retry eligibility.
- Compare original and restored side by side; label the original dimensions and 64 × 64 result. No diagnostic or quality claims.
- Persistent history only, newest first, default 20 items per page. Temporary jobs accessible by ID while retained; metadata retention still to be finalized in BP-06.
- Download restored PNG via Asset; never expose object storage credentials or public URLs.
- Re-restoration of an available persistent original creates a new job; no overwrite.
- 401 unauthenticated, 403 missing role, 404 unknown/unowned/unavailable asset (proposed), 503 dependency unavailable. Final API contracts in T2.12.

No new services, queues or databases. No WebSocket/SSE. BPMN XML references checked; external editor import and runtime behavior untested.
