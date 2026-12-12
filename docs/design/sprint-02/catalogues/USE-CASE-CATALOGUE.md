# T2.6 — Principal use-case specifications

Status: revision 1.1 — reconciled with approved V01–V12; V10 conditional. All 14 SPEC identifiers and traceability preserved. Design only.

## Shared constraints

Protected requests require active session and appropriate role; ownership enforced by owning service. Internal calls use scoped service credentials, not user sessions. NFR-01–03 apply to protected operations; NFR-05–06/11 to upload; NFR-07/12 to retention; NFR-14–17/26 to processing and retry. Performance targets remain unbenchmarked. HTTP/DTO/event semantics are defined in the revised [REST catalogue](REST-API-CATALOGUE.md) and [event catalogue](EVENT-CATALOGUE.md); machine-readable validation P00.07.

## SPEC-01 — Account registration

**Objective:** Account registration.

**Traceability:** UC-01; ID-01; BP-01; FR-01.

**Primary actor:** Visitor.

**Supporting participants:** Identity.

**Preconditions:** Public registration available.

**Trigger:** Submit registration data.

### Main success scenario

1. Validate normalized email (trim/lowercase, max 254), full name (trim/nonblank, max 150), password (12–128 Unicode code points, no trimming); enforce unique email and registration IP limit.
2. Hash password using Argon2id.
3. create ACTIVE account with ROLE_USER.
4. return confirmation.

**Alternatives:** None; login is a separate operation.

**Exceptions:** Invalid data 400, duplicate email 409, throttling 429 + Retry-After, dependency failure 503: do not claim account creation.

**Postconditions:** Active account created; no session issued.

**Business rules:** No client-selected roles or email verification.

## SPEC-02 — Authentication and session lifecycle

**Objective:** Authentication and session lifecycle.

**Traceability:** UC-02,03; ID-02, ID-03, ID-04, ID-10; BP-01; FR-02,03,05.

**Primary actor:** Visitor / User / Administrator.

**Supporting participants:** Gateway, Identity.

**Preconditions:** Login: credentials; refresh: valid refresh cookie; logout: active session.

**Trigger:** Login, refresh or logout request.

### Main success scenario

1. Login: verify trusted Origin, enforce login request/failure limits, verify credentials and active account.
2. Create absolute seven-day session and one hashed opaque refresh token.
3. Issue RS256 access JWT (max 900s, bounded by session expiry), HttpOnly refresh cookie and signed double-submit CSRF cookie; access token in browser memory.

**Alternatives:** Refresh: validate credential and CSRF controls, rotate token and issue JWT. Logout: revoke current session and refresh tokens; clear browser credentials. Gateway validates JWT, then authoritative active session and current roles at Identity; target validates JWT and role/ownership.

**Exceptions:** Invalid credentials, suspended account, expired/revoked/previously rotated refresh: reject. Identity outage: fail closed with 503 (do not treat as logout); throttling 429 + Retry-After. If explicit logout cannot reach server, clear local credentials without claiming server revocation.

**Postconditions:** Valid session issued or rotated; logout revokes current session.

**Business rules:** Refresh does not require valid access JWT; roles independent; old refresh hash rejected, no strict family replay tracking; ambiguous refresh requires fresh login. Refresh/logout require exact trusted Origin and signed session-bound CSRF. Rotate both cookies; no blind mutation retries.

## SPEC-03 — Profile management

**Objective:** Profile management.

**Traceability:** UC-04; ID-05, ID-10; BP-01; FR-04,05.

**Primary actor:** User / Administrator.

**Supporting participants:** Gateway, Identity.

**Preconditions:** Active session.

**Trigger:** Read or update own profile.

### Main success scenario

1. Resolve account from security context.
2. read or validate allowed fields.
3. persist permitted changes.
4. return profile.

**Alternatives:** Read-only consultation.

**Exceptions:** Invalid fields or unauthorized access: reject.

**Postconditions:** Own profile returned or updated.

**Business rules:** No role or status modification through profile.

## SPEC-04 — Image upload

**Objective:** Image upload.

**Traceability:** UC-05; AS-01; BP-02; FR-06–09.

**Primary actor:** User.

**Supporting participants:** Gateway, Identity, Asset.

**Preconditions:** Active USER session; anonymized or synthetic image.

**Trigger:** Submit one file and storage mode.

### Main success scenario

1. Validate one PNG/JPEG frame, signatures, byte length and decoded dimensions/pixel count before full decode; successfully decode actual content.
2. Sanitize unnecessary metadata without resizing the original; orientation must be corrected exactly once. Asset applies EXIF transforms once before stripping metadata; Inference never reapplies orientation (EC-01). Record actual stored dimensions.
3. Store private object through Asset Service in SeaweedFS.
4. Commit metadata.
5. Return 201 and AVAILABLE asset ID.

**Alternatives:** TEMPORARY or PERSISTENT storage.

**Exceptions:** Invalid/corrupt image 400; unsupported/animated format 415; oversized bytes/dimensions 413. Storage/DB failure: no available asset claimed; best-effort object cleanup only where safe, manual orphan reconciliation for ambiguous failures (EC-06).

**Postconditions:** Original stored independently of results.

**Business rules:** PNG/JPEG; 10,000,000 bytes; each dimension ≤4096; ≤16 million pixels; preserve source resolution without resizing (orientation may swap dimensions); sanitized original need not be byte-identical; metadata stripping does not guarantee anonymity.

## SPEC-05 — Workspace and original preview

**Objective:** Workspace and original preview.

**Traceability:** UC-06,07; AS-02, AS-03; BP-02,04; FR-10,11.

**Primary actor:** User.

**Supporting participants:** Gateway, Identity, Asset.

**Preconditions:** Active USER session.

**Trigger:** Open workspace or original preview.

### Main success scenario

1. List owned available persistent originals.
2. select asset.
3. independently authorize and return preview.

**Alternatives:** Temporary original accessible by ID until unavailable; preview may be requested independently.

**Exceptions:** Unknown, unowned or unavailable asset: reject without disclosure; dependency failure: report error.

**Postconditions:** No state change.

**Business rules:** No public storage URLs; workspace excludes temporary assets.

## SPEC-06 — Asynchronous restoration

**Objective:** Asynchronous restoration.

**Traceability:** UC-09,10,13; RS-01, RS-02, RS-05, RS-08, RS-09, RS-10, AS-08, AS-09, AS-11, AS-12, AS-10, IN-01, IN-02, IN-03, IN-04, IN-05; BP-03,06; FR-14–18,21–29,35.

**Primary actor:** User.

**Supporting participants:** Gateway, Identity, Restoration, Asset, Inference.

**Preconditions:** Active USER session; owned available original; supported model.

**Trigger:** Submit source ID and mode.

### Main success scenario

1. Validate source.
2. resolve pinned model.
3. Acquire idempotent reservation under original asset lock before job commit.
4. Commit job, attempt 1 and request outbox atomically in Restoration DB.
5. Return 202 + Location after durable commit; broker not required.
6. dispatch RestorationRequested.
7. worker confirms InferenceStarted, retrieves source, does not reapply orientation (already corrected at ingestion, EC-01), composites alpha over black, converts grayscale, resizes bilinear to 64×64, normalizes [0,1], executes pinned checkpoint, measures inference duration, validates finite output and shape, clips/quantizes/encodes PNG.
8. Register immutable result by job/attempt while reservation active; existing per-attempt result returned unchanged.
9. publish confirmed InferenceSucceeded and acknowledge.
10. Restoration applies eligible current-attempt outcome under job lock and atomically commits COMPLETED + terminal outbox; publish confirmed RestorationCompleted.
11. Asset atomically releases existing reservation and updates retention based on terminalAt; duplicate terminal event no-op.

**Alternatives:** Automatic configured DNCNN default (model omitted); manual DNCNN or LIGHT_UNET; persistent source reuse creates new job.

**Exceptions:** Invalid source/model: reject; failed submission: best-effort release only after confirmed rollback and no in-flight acquire; ambiguous commit requires manual inspection, never release solely on 404; broker outage retains outbox; processing failure follows SPEC-08.

**Postconditions:** Accepted job PENDING; normal processing reaches COMPLETED with registered result or FAILED via SPEC-08; unresolved PENDING jobs may need operator intervention.

**Business rules:** One source per job; immutable model version; CPU default; result inherits storage mode; no overwrite; only current accepted official result visible; duplicate computation possible, not duplicate visible output. EC-03 provisional temporary expiry and manual persistent orphan reconciliation; EC-02 authoritative Restoration receipt clock and strict deadline.

## SPEC-07 — Job status consultation

**Objective:** Job status consultation.

**Traceability:** UC-11; RS-03; BP-04; FR-19.

**Primary actor:** User.

**Supporting participants:** Gateway, Identity, Restoration.

**Preconditions:** Active USER session; owned job.

**Trigger:** Open job status.

### Main success scenario

1. Authorize ownership.
2. return status and safe metadata.
3. poll every 2 seconds while PENDING/PROCESSING.

**Alternatives:** Stop polling on terminal state, navigation or auth failure; back off transient errors.

**Exceptions:** Unknown/unowned job or unavailable dependency: reject/report error.

**Postconditions:** No state change.

**Business rules:** COMPLETED independent of asset availability; FAILED exposes safe error and retry eligibility.

## SPEC-08 — Failure recovery and manual retry

**Objective:** Failure recovery and manual retry.

**Traceability:** UC-12; RS-04, RS-11, RS-09, RS-10, AS-08, AS-09, AS-10, AS-11, AS-12, IN-01, IN-04, IN-05, IN-06; BP-05,06; FR-20,29.

**Primary actor:** User (manual); Inference outcome or internal scheduler (automatic).

**Supporting participants:** Restoration, Asset, Inference; Gateway/Identity for manual.

**Preconditions:** Current attempt failure or exceeded fixed processing deadline; manual: owned eligible FAILED job, available source and pinned model.

**Trigger:** Failure event, deadline exceeded or retry request.

### Main success scenario

1. Validate message and current eligible attempt under job lock; ignore duplicate/stale well-formed outcomes.
2. Classify error against canonical transient/permanent codes; never trust retryable flag alone.
3. For transient failure with budget, close prior attempt and atomically schedule same job PENDING with next attempt/outbox available_at after 5s then 15s. Keep reservation.
4. Otherwise commit FAILED and terminal outbox; publish RestorationFailed with confirmation.
5. Asset releases existing reservation and updates retention on terminal event, idempotently.

**Alternatives:** Manual retry creates new job with same pinned version and fresh budget via SPEC-06; preserve original. Broker redelivery repeats same attempt; duplicate/stale outcomes acknowledged as no-ops; non-official artifacts never exposed and comprehensive automatic cleanup is not guaranteed (EC-03, operator reconciliation).

**Exceptions:** Permanent failure or exhausted budget: terminal FAILED. Malformed/poison messages: DLQ and reconciliation. Broker outage does not consume attempt; stuck PENDING requires operator inspection and same eligible attempt republish, not blind DLQ replay.

**Postconditions:** New attempt scheduled, terminal failure recorded, or new manual job accepted.

**Business rules:** Three total business attempts (initial + two retries); fixed 60s deadline from InferenceStarted/started_at set once, scan every 10s. Queue wait excluded; Restoration UTC receipt clock under lock; now < started_at + 60s, early eligible outcome uses receipt fallback, late Started no-op (EC-02). Attempt-number fencing retained; no retry of permanent errors; worker confirms outcome before ACK, consumers ACK after commit. Manual retry requires owned FAILED job, retryable final failure, available source and original pinned model; new job references retry_of_job_id, parent unchanged.

## SPEC-09 — Result preview, comparison and download

**Objective:** Result preview, comparison and download.

**Traceability:** UC-14,15,16; AS-03, AS-05, AS-06; BP-04; FR-30–32.

**Primary actor:** User.

**Supporting participants:** Gateway, Identity, Asset, Restoration.

**Preconditions:** Active USER session; owned completed job with available result.

**Trigger:** Select preview, compare or download.

### Main success scenario

1. Resolve accepted result.
2. Authorize asset ownership, local lifecycle and effective expiry; for restored asset verify official job/result/owner match with Restoration. Fail closed if authority unavailable.
3. stream preview or PNG download.

**Alternatives:** Comparison retrieves both original and result separately; display dimensions side by side.

**Exceptions:** Deleted/expired/unowned content unavailable; dependency error reported.

**Postconditions:** No state change.

**Business rules:** No public object URLs; original dimensions vs 64×64 result; no diagnostic claims.

## SPEC-10 — Restoration history and metadata

**Objective:** Restoration history and metadata.

**Traceability:** UC-17,18; RS-06, RS-07; BP-04,06; FR-33,34.

**Primary actor:** User.

**Supporting participants:** Gateway, Identity, Restoration.

**Preconditions:** Active USER session.

**Trigger:** Open history or job details.

### Main success scenario

1. List owned persistent jobs newest first, 20 per page.
2. return selected job metadata.

**Alternatives:** Temporary metadata by ID only; failed jobs and deleted-result metadata retained.

**Exceptions:** Unknown/unowned job: reject; dependency failure: report error.

**Postconditions:** No state change.

**Business rules:** No image binaries in history; availability separate from status.

## SPEC-11 — Deletion and expiration

**Objective:** Deletion and expiration.

**Traceability:** UC-08,19; AS-04, AS-07, AS-10, RS-12; BP-06; FR-12,13,36.

**Primary actor:** User (manual); internal scheduler (automatic).

**Supporting participants:** Asset, Restoration; Gateway/Identity for manual.

**Preconditions:** Owned asset for manual; expired temporary asset for automatic; no blocking reservation.

**Trigger:** Delete request or scheduled cleanup.

### Main success scenario

1. Serialize deletion and reservation check.
2. Commit target DELETING and block access.
3. Remove binary outside database locks and confirm object absence.
4. mark DELETED and persist lifecycle event in local outbox.
5. Restoration updates availability.

**Alternatives:** Original deletion schedules associated results for removal (no SQL cascade); individual result deletion preserves original. Scheduler every 5 min: unused original expires upload+24h; terminal release extends temporary original expiry to max(existing, terminalAt+24h); any active reservation blocks expiry; official temporary result expires at job completion+24h even if terminal event delayed. Persistent expiry NULL.

**Exceptions:** Active reservation: manual 409 or skip expiration; storage failure leaves DELETING for retry; duplicate events idempotent.

**Postconditions:** Binaries removed; metadata and job outcomes preserved.

**Business rules:** Persistent assets never auto-expire; terminal events release reservations; no automatic metadata purge.

## SPEC-12 — Administrative account listing

**Objective:** Administrative account listing.

**Traceability:** UC-20; ID-06, ID-10; BP-07; FR-37.

**Primary actor:** Administrator.

**Supporting participants:** Gateway, Identity.

**Preconditions:** Active ADMIN session.

**Trigger:** Open account listing.

### Main success scenario

1. Verify role.
2. retrieve paginated accounts.
3. return permitted account fields.

**Alternatives:** Navigate pages; 20 accounts per page.

**Exceptions:** Unauthorized or dependency unavailable: reject/report error.

**Postconditions:** No state change.

**Business rules:** Never expose password hashes or tokens; no asset access.

## SPEC-13 — Role management

**Objective:** Role management.

**Traceability:** UC-21; ID-07, ID-10; BP-07; FR-38.

**Primary actor:** Administrator.

**Supporting participants:** Gateway, Identity.

**Preconditions:** Active ADMIN session; target exists.

**Trigger:** Submit role change.

### Main success scenario

1. Verify role and target.
2. validate supported roles and safeguards.
3. serialize last-admin check.
4. commit actual role change and revoke target sessions atomically.

**Alternatives:** No-op leaves sessions unchanged.

**Exceptions:** Self-role modification, invalid roles or loss of last active admin: reject.

**Postconditions:** Roles updated; target must authenticate again.

**Business rules:** USER and ADMIN independent; no public admin registration.

## SPEC-14 — Account suspension and reactivation

**Objective:** Account suspension and reactivation.

**Traceability:** UC-22,23; ID-08, ID-09, ID-10; BP-07; FR-39,40.

**Primary actor:** Administrator.

**Supporting participants:** Gateway, Identity.

**Preconditions:** Active ADMIN session; target exists.

**Trigger:** Submit account status change.

### Main success scenario

1. Verify target and safeguards.
2. serialize last-admin check.
3. update status and revoke all target sessions atomically on actual change.

**Alternatives:** Reactivate to ACTIVE; fresh login required; no-op leaves sessions unchanged.

**Exceptions:** Self-suspension or loss of last active admin: reject.

**Postconditions:** Suspended account cannot login, refresh or make subsequent protected requests; reactivated account may login.

**Business rules:** Accepted jobs continue; assets preserved; bootstrap first admin from environment without overwriting credentials.

## Remaining implementation clarifications

Approved contracts supersede earlier alternatives: best-effort confirmed rollback compensation, attempt-number fencing, official-result authorization, simple refresh rotation and scoped internal credentials. EC-01–EC-14 are addressed in the decision register; runtime evidence remains open, particularly orientation, deadline clock, non-official result cleanup and deletion races. BPMN-05/06 participant/lanes and all seven workflows revised in P00.04 (editor import pending); UML corrections P00.05–P00.06; schemas P00.07; traceability P00.09. No runtime or clinical validation.


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. SPEC-01/02: EC-08/09; SPEC-04: EC-01/06; SPEC-06/08: EC-02/05/07/10/11; SPEC-07/09/10: EC-03/04; SPEC-11: EC-03/06/12; all protected use cases: EC-14. These exact rules supersede ambiguous older alternatives, no new use cases.
