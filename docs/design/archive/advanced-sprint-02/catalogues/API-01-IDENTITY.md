# API-01 — Identity REST contracts
Status: proposed for validation. Design only. Sources: BP-01, BP-07, DB-01, T2.10, SD-01/02/12/13.

Public prefix /api stripped by Gateway; internal routes never exposed. JSON camelCase, UUID strings, UTC ISO-8601 timestamps. Reject unknown request fields. Authentication responses Cache-Control: no-store.

| Method and public path | Request | Success | Authorization | Errors |
|---|---|---|---|---|
| POST /api/auth/register | email,password,fullName | 201 UserResponse | public | 400,409,503 |
| POST /api/auth/login | email,password | 200 TokenResponse + cookies | public | 400,401,403,503 |
| POST /api/auth/refresh | no body; refresh cookie + CSRF header | 200 TokenResponse + rotated cookies | refresh credential | 401,403,503 |
| POST /api/auth/logout | no body; bearer + CSRF header | 204 + clear cookies | active session | 401,403,503 |
| GET /api/users/me | none | 200 UserResponse | active session | 401,503 |
| PATCH /api/users/me | fullName | 200 UserResponse | active session | 400,401,503 |
| GET /api/admin/users | page=0,size=20 (max 100) | 200 PageResponse<UserResponse> | ROLE_ADMIN | 400,401,403,503 |
| PATCH /api/admin/users/{id}/status | status ACTIVE/SUSPENDED | 200 UserResponse | ROLE_ADMIN | 400,401,403,404,409,503 |
| PATCH /api/admin/users/{id}/roles | roles nonempty unique array | 200 UserResponse | ROLE_ADMIN | 400,401,403,404,409,503 |
| POST /internal/auth/session/validate (no /api) | user bearer JWT + scoped gateway credential | 200 SessionValidationResponse | gateway only | 401,403,503 |

## DTOs
UserResponse: id UUID, email string, fullName string, status enum, roles array of ROLE_USER/ROLE_ADMIN, createdAt timestamp. TokenResponse: accessToken string, tokenType Bearer, expiresIn integer seconds (<=900 and remaining session lifetime). PageResponse: items array, page,size,totalElements,totalPages; sort createdAt DESC,id DESC. SessionValidationResponse: userId,sessionId,roles,expiresAt; only returned for active session and account, JWT roles match current roles. No hashes or secrets in DTOs.

## Validation and security proposals
Email trim/lowercase, max 254, valid syntax. Full name trim, nonblank max 150. Registration password 12–128 Unicode code points, no trimming or composition rules, Argon2id. Login accepts nonempty password up to 128 code points. Duplicate email 409. No auto-login. Login and register require JSON and trusted Origin for browser requests; login CSRF protection by exact Origin check, reject missing/untrusted Origin on browser auth routes. Refresh/logout require exact trusted Origin and signed double-submit CSRF bound to session, header equals readable CSRF cookie; no new DB entity. Refresh cookie medrestore_refresh HttpOnly, Secure, SameSite=Lax, Path=/api/auth, host-only; readable medrestore_csrf cookie Secure, SameSite=Lax, Path=/, host-only. Rotate both on refresh; expiry capped by absolute session expiry. Clear using same cookie scope. Same-origin frontend via gateway/reverse proxy preferred; local loopback HTTP synthetic-data exception only. Access JWT in memory, RS256, claims iss,aud,sub,sid,roles,iat,exp,jti; validate signature, issuer, audience, expiry and current session. Private signing key Identity only. Proposed internal service auth: separate high-entropy scoped bearer credential in X-Service-Token (not user Authorization), injected from environment, constant-time validation; gateway scope identity:session:validate. TLS outside local loopback/private Compose lab; no credentials logged. Exact secrets/config in implementation. No public key endpoint needed initially; configured public key. Strict refresh replay revokes affected session, no blind retries; on ambiguous refresh require fresh login. 503 on dependency failure, not logout. Login throttling design remains open; no extra persistent table.

## Administration and idempotency
Status/roles replace desired state; valid no-op 200 without revocation. Actual change atomically revokes all target sessions. No self-suspension or self-role mutation; preserve >=1 active admin and >=1 role per account. Advisory lock and actor revalidation as DB-01. Fresh login after reactivation. GET safe; PATCH desired-state repeatable; POST register/login/refresh not blindly retried. Logout repeat after revocation may return 401. Internal session check read-only and repeatable. No Identity AMQP events.

## Errors
application/problem+json (RFC 9457 style), type about:blank, title,status,detail,instance,code,traceId, optional errors array {field,message}. No raw rejected secrets or stack traces. 400 validation,401 authentication (WWW-Authenticate Bearer on bearer-protected routes),403 authorization/CSRF,404 missing admin target,409 conflict,415 unsupported media type,503 dependency failure (including authoritative session timeout). Gateway preserves errors; 504 mapping for other services deferred. Codes: VALIDATION_ERROR, EMAIL_ALREADY_EXISTS, INVALID_CREDENTIALS, INVALID_SESSION, INVALID_REFRESH_TOKEN, CSRF_INVALID, FORBIDDEN, USER_NOT_FOUND, LAST_ACTIVE_ADMIN, DEPENDENCY_UNAVAILABLE. Generic login/refresh failures.

No OpenAPI validation or runtime tests performed. Exact JWT issuer/audience configuration and rate limits pending. Traceability ID-01–10, UC-01–04/20–23, FR-01–05/37–40.
