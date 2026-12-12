# UC-SERVICE-03 — Restoration Service

Status: proposed for validation.

| Local ID | Use case | Global/process reference | Initiating actor |
|---|---|---|---|
| RS-01 | Submit restoration | UC-09 | User |
| RS-02 | Select model manually | UC-10 | User |
| RS-03 | Consult job status | UC-11 | User |
| RS-04 | Retry eligible failed job | UC-12 | User |
| RS-05 | Restore persistent image again | UC-13 | User |
| RS-06 | Consult persistent history | UC-17 | User |
| RS-07 | Consult job metadata | UC-18 | User |
| RS-08 | List available models | UC-09, UC-10 | User |
| RS-09 | Record processing start | BP-03, BP-05 | Inference Service |
| RS-10 | Apply successful outcome | BP-03, BP-05 | Inference Service |
| RS-11 | Apply failed outcome | BP-05 | Inference Service |
| RS-12 | Update asset availability | BP-06 | Asset Service |

RS-02 extends RS-01 in manual mode; RS-05 includes RS-01. Asset is also a supporting actor for submission, retry and re-restoration (source validation and reservation); Inference is a downstream participant via asynchronous commands. Associations in the diagram emphasize initiating actors. Gateway mediates user requests; Identity verifies sessions. No direct database access across services.

Submission: validate ownership and source availability, acquire reservation, pin model version (DnCNN default), atomically persist job and outbox, return 202. Automatic retries: same job, three total attempts, 5/15 second delays. Manual retry: new job with pinned model and fresh budget, original terminal job unchanged. Outcomes: deduplicate, fence by attempt, accept success only after result registration, publish terminal events through outbox. Asset deletion/expiration changes availability, not job status. Persistent history excludes temporary jobs; temporary metadata accessible by ID. Internal scheduler and broker redelivery are not actors. Exact reservation compensation, fencing and timeout implementation remain open.

Publishes RestorationRequested, RestorationCompleted, RestorationFailed. Consumes InferenceStarted, InferenceSucceeded, InferenceFailed, AssetDeleted, AssetExpired. Owns restoration_db only. No direct REST to Inference.

![Diagram](../diagrams/use-cases/UC-03-restoration.svg)
