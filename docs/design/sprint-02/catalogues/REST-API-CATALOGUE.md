# API-01 — Identity REST contracts
Status: revision 1.1 — V04/V09 approved textual contract; design only. Sources: BP-01, BP-07, DB-01, T2.10; see [SD-01–SD-12](../SEQUENCE-CATALOGUE.md) for the P00.06 sequence mapping; native rendering pending.

Public prefix /api stripped by Gateway; internal routes never exposed. JSON camelCase, UUID strings, UTC ISO-8601 timestamps. Reject unknown request fields. Authentication responses Cache-Control: no-store.

| Method and public path | Request | Success | Authorization | Errors |
|---|---|---|---|---|
| POST /api/auth/register | email,password,fullName | 201 UserResponse | public | 400,409,429,503 |
| POST /api/auth/login | email,password | 200 TokenResponse + cookies | public | 400,401,403,429,503 |
| POST /api/auth/refresh | no body; refresh cookie + CSRF header | 200 TokenResponse + rotated cookies | refresh credential | 401,403,429,503 |
| POST /api/auth/logout | no body; bearer + CSRF header | 204 + clear cookies | active session | 401,403,503 |
| GET /api/users/me | none | 200 UserResponse | active session | 401,503 |
| PATCH /api/users/me | fullName | 200 UserResponse | active session | 400,401,503 |
| GET /api/admin/users | page=0,size=20 (max 100) | 200 PageResponse<UserResponse> | ROLE_ADMIN | 400,401,403,503 |
| PATCH /api/admin/users/{id}/status | status ACTIVE/SUSPENDED | 200 UserResponse | ROLE_ADMIN | 400,401,403,404,409,503 |
| PATCH /api/admin/users/{id}/roles | roles nonempty unique array | 200 UserResponse | ROLE_ADMIN | 400,401,403,404,409,503 |
| POST /internal/auth/session/validate (no /api) | user bearer JWT + scoped gateway credential | 200 SessionValidationResponse | gateway only | 401,403,503 |

## DTOs
UserResponse: id UUID, email string, fullName string, status enum, roles array of ROLE_USER/ROLE_ADMIN, createdAt timestamp. TokenResponse: accessToken string, tokenType Bearer, expiresIn integer seconds (<=900 and remaining session lifetime). PageResponse: items array, page,size,totalElements,totalPages; sort createdAt DESC,id DESC. SessionValidationResponse: userId,sessionId,roles,expiresAt; only returned for active session and account, JWT roles match current roles. No hashes or secrets in DTOs.

## Approved validation and security
Email trim/lowercase, max 254, valid syntax. Full name trim, nonblank max 150. Registration password 12–128 Unicode code points, no trimming or composition rules, Argon2id. Login accepts nonempty password up to 128 code points. Duplicate email 409. No auto-login. Login and register require JSON and trusted Origin for browser requests; login CSRF protection by exact Origin check, reject missing/untrusted Origin on browser auth routes. Refresh/logout require exact trusted Origin and signed double-submit CSRF bound to session, header equals readable CSRF cookie; no new DB entity. Refresh cookie medrestore_refresh HttpOnly, Secure, SameSite=Lax, Path=/api/auth, host-only; readable medrestore_csrf cookie Secure, SameSite=Lax, Path=/, host-only. Rotate both on refresh; expiry capped by absolute session expiry. Clear using same cookie scope. Same-origin frontend via Nginx/Gateway required for standard demo; local loopback HTTP synthetic-data exception only. Access JWT in memory, RS256, claims iss,aud,sub,sid,roles,iat,exp,jti; validate signature, issuer, audience, expiry and current session. Private signing key Identity only. Internal service auth: separate high-entropy scoped bearer credential in X-Service-Token (not user Authorization), injected from environment, constant-time validation; gateway scope identity:session:validate. TLS outside local loopback/private Compose lab; no credentials logged. Exact secrets/config in implementation. No public key endpoint needed initially; configured public key. Only current refresh hash is accepted; old hashes rejected, no family replay tracking; no blind retries; on ambiguous refresh require fresh login. 503 on dependency failure, not logout. Rate limits: login 5 failed attempts/15min/normalized email and 30 requests/min/IP; register 5/hour/IP; refresh 20/min/IP. Bounded in-memory counters with expiration; 429 + Retry-After; trust only configured proxy IP headers (EC-08). No extra persistent table. RSA 2048 bits; issuer medrestore-identity, audience medrestore-api; first-admin bootstrap from ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_FULL_NAME only if no administrator exists; no overwrite or silent promotion.

## Administration and idempotency
Status/roles replace desired state; valid no-op 200 without revocation. Actual change atomically revokes all target sessions. No self-suspension or self-role mutation; preserve >=1 active admin and >=1 role per account. Advisory lock and actor revalidation as DB-01. Fresh login after reactivation. GET safe; PATCH desired-state repeatable; POST register/login/refresh not blindly retried. Logout repeat after revocation may return 401. Internal session check read-only and repeatable. No Identity AMQP events.

## Errors
application/problem+json (RFC 9457 style), type about:blank, title,status,detail,instance,code,traceId, optional errors array {field,message}. No raw rejected secrets or stack traces. 400 validation,401 authentication (WWW-Authenticate Bearer on bearer-protected routes),403 authorization/CSRF,404 missing admin target,409 conflict,415 unsupported media type,503 dependency failure (including authoritative session timeout). Gateway preserves errors; authoritative session timeout 503, other upstream timeouts 504. 429 throttling + Retry-After; canonical error codes selected in P00.08 registry. Codes: VALIDATION_ERROR, EMAIL_ALREADY_EXISTS, INVALID_CREDENTIALS, INVALID_SESSION, INVALID_REFRESH_TOKEN, CSRF_INVALID, FORBIDDEN, USER_NOT_FOUND, LAST_ACTIVE_ADMIN, DEPENDENCY_UNAVAILABLE. Generic login/refresh failures.

Local schema/example/reference validation performed in P00.07–P00.09; dedicated specification conformance and runtime tests not performed. JWT issuer/audience and rate limits approved; runtime validation pending. Traceability ID-01–10, UC-01–04/20–23, FR-01–05/37–40.

# Asset and Restoration
Public routes require active ROLE_USER and ownership; 401/403/404 as appropriate. JSON unless multipart/binary. Shared PageResponse and ProblemDetails above. Internal X-Service-Token scoped by caller; 401 invalid credential, 403 wrong scope. UUIDs validated, unknown fields rejected. 503 dependency failure, 504 non-auth upstream timeout. No blind POST retry.

| Method/path | Request | Success | Other errors |
|---|---|---|---|
| POST /api/assets | multipart file,storageMode | 201 AssetResponse | 400,413,415,503 |
| GET /api/assets | page,size | 200 PageResponse<AssetResponse> | 400,503 |
| GET /api/assets/{id} | none | 200 AssetResponse | 404,503 |
| GET /api/assets/{id}/preview | none | 200 binary inline | 404,503 |
| GET /api/assets/{id}/download | none | 200 binary attachment | 404,503 |
| DELETE /api/assets/{id} | none | 202 DeletionResponse or 204 | 404,409,503 |
| GET /internal/assets/{id} | ownerId query | 200 SourceResponse | 404,409,503 |
| POST /internal/assets/{id}/reservations | jobId,ownerId | 201 or 200 ReservationResponse | 404,409,503 |
| DELETE /internal/assets/{id}/reservations/{jobId} | none | 204 | 409,503 |
| GET /internal/assets/{id}/content | jobId query | 200 binary | 404,409,503 |
| POST /internal/assets/results | multipart file,sourceAssetId,jobId,attemptNumber | 201 or 200 ResultResponse | 400,404,409,413,415,503 |
| POST /api/restorations | sourceAssetId,mode,model? | 202 JobAcceptedResponse | 400,404,409,503 |
| GET /api/restorations | page,size | 200 PageResponse<JobResponse> | 400,503 |
| GET /api/restorations/{jobId} | none | 200 JobResponse | 404,503 |
| POST /api/restorations/{jobId}/retry | none | 202 JobAcceptedResponse | 404,409,503 |
| GET /api/models | none | 200 ModelListResponse | 503 |
| GET /internal/restorations/{jobId}/result-authorization | ownerId,resultAssetId query | 200 OfficialResultResponse | 404,503 |
| GET /health | none | 200 or 503 HealthResponse | 503 |

AssetResponse: id,type,storageMode,contentType,size,width,height,status,sourceAssetId?,jobId?,createdAt,expiresAt?. DeletionResponse: id,status=DELETING. SourceResponse: AssetResponse plus ownerId. ReservationResponse: jobId,assetId,createdAt,storageMode. ResultResponse: resultAssetId,sourceAssetId,jobId,attemptNumber. Internal reservation/validation caller Restoration; content/result caller Inference; official authorization caller Asset. Active reservation required for binary and result registration; same job/attempt returns immutable existing result, no overwrite. Release only after confirmed rollback with no in-flight acquire; uncertain outcomes require manual inspection. Public metadata and binary access check owner, local lifecycle and official result for restored assets. No-store; MIME actual; generated download filename. Workspace persistent originals only. PNG/JPEG single frame, max 10,000,000 bytes, 4096 each dimension and 16M pixels; grayscale/RGB/RGBA; sanitize metadata, preserve original resolution without resizing; Asset applies EXIF before stripping; Inference does not reapply (EC-01), store actual dimensions. Result 64x64 grayscale PNG.
JobAcceptedResponse: jobId,status=PENDING,attemptCount=1,retryOfJobId?; Location job URL. JobResponse: jobId,sourceAssetId,resultAssetId?,sourceStorageMode,mode,model{name,version},status,attemptCount,sourceAvailable,resultAvailable,inferenceDurationMs?,failureReason?,retryEligible,retryOfJobId?,createdAt,completedAt?. ModelListResponse: items[{id,name,version,defaultModel}]. OfficialResultResponse: jobId,resultAssetId,completedAt,sourceStorageMode. Model required only MANUAL, absent AUTOMATIC; DNCNN/LIGHT_UNET. Pin version. History persistent only, page 0 size 20 max100, createdAt DESC,id DESC. Poll 2s, stop terminal, backoff on transient errors. Retry only owned FAILED with retryable final attempt, available source and pinned model; new job, parent unchanged. Availability and retryEligible advisory. 202 after durable commit even broker down. 503 ambiguous commit may include jobId; do not resubmit blindly.
HealthResponse: status UP/DOWN, workerReady boolean; private inference:8000, no gateway route; process responsive even when broker down, 503 when worker unready. No public inference endpoint. Optional metrics under observability profile; excluded from endpoint count. HTTPX Docker DNS. Standard connect 2s/read 10s, binary deadline 30s, bounded by remaining attempt processing budget. Service credentials scoped per operation; no user JWT in messages. 28 custom endpoints total (20 public, 8 internal including health). Generic Actuator excluded.


## Contract closure notes

No endpoint additions. 9 Identity + 6 Asset + 5 Restoration public; 1 Identity + 5 Asset + 1 Restoration + 1 Inference private. Gateway explicit allowlist; no discovery route exposure. Unknown/not-owned/unavailable returns 404 without disclosure. Standard read 10s, connect 2s; 504 non-auth upstream timeout. Auth responses no-store; private binary/metadata no-store; binary multipart overhead accommodates valid 10MB file. For restored public reads, require official result authority and effective expiry, fail closed on missing authority. Ambiguous reservation/result/submit mutations are not blindly retried. Repeat deletion, exact field lengths/nullability, canonical error/reason codes and schemas P00.07/08 (EC-12). OpenAPI files under docs/contracts/openapi; local schema checks passed; dedicated conformance and runtime tests pending.

## P00.07 machine-readable candidates

See [contract index](../../../contracts/README.md) and [local verification report](../../../verification/P00.07-REPORT.md). Earlier statements about absence of schema validation refer to the prior revision. Local schema/example/reference checks passed; official conformance checks, runtime and official specification validation remain open; EC-12 design selected.


## P00.08 — Edge-case reconciliation

[EC-01–EC-14 decision register](../../../decisions/EDGE-CASE-REGISTER.md) and [SQL constraint contract](../../../decisions/SQL-CONSTRAINT-CONTRACT.md) supplement this document. EC-08/09/12/14: scoped Gateway transport credential at backend, exact Origin and signed CSRF, selected limiter policy, state-dependent nullable fields and canonical errors. Owned DELETING repeat 202, DELETED 204, not owned/unknown 404; retry creates new job; internal replay cannot resurrect assets. EC-04 flags advisory; public read checks live Asset and official authority. Unexpected 500 INTERNAL_ERROR, ambiguous submit 503 with jobId if known.
