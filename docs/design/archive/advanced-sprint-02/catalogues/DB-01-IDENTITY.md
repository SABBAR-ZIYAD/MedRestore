# DB-01 — Identity relational schema
Proposed for validation, based on CD-01, T2.8, SD-01/02/12 and T2.10. Design only.

## Tables
All columns NOT NULL except those explicitly nullable. UUID application-generated; timestamps TIMESTAMPTZ. Local foreign keys use RESTRICT; no account deletion in MVP.

| Table | Columns |
|---|---|
| users | id UUID PK; email VARCHAR(254) UNIQUE; password_hash TEXT; full_name VARCHAR(150); status VARCHAR(16); created_at TIMESTAMPTZ |
| roles | id UUID PK; name VARCHAR(32) UNIQUE |
| user_roles | user_id UUID FK users; role_id UUID FK roles; composite PK (user_id, role_id) |
| sessions | id UUID PK; user_id UUID FK users; created_at, expires_at TIMESTAMPTZ; revoked_at TIMESTAMPTZ nullable |
| refresh_tokens | id UUID PK; session_id UUID FK sessions; token_hash CHAR(64) UNIQUE; issued_at, expires_at TIMESTAMPTZ; consumed_at, revoked_at TIMESTAMPTZ nullable |

## Constraints and indexes
- Status ACTIVE/SUSPENDED; role name ROLE_USER/ROLE_ADMIN; seed both roles. Email trimmed and lowercased by application, DB checks canonical representation; nonblank full name. Proposed lengths 254/150.
- Session expires_at > created_at; revoked_at >= created_at if present. Token expires_at > issued_at; consumed_at and revoked_at >= issued_at if present. Cross-row token expiry <= session expiry enforced in service.
- Proposed SHA-256 hex digest of cryptographically random opaque 256-bit refresh credential; unique digest, no raw token persistence. Argon2id encoded password hash in TEXT.
- Partial unique index refresh_tokens(session_id) WHERE consumed_at IS NULL AND revoked_at IS NULL. Stronger than one usable token: at most one unconsumed/unrevoked record, even if expired. Rotation consumes old before inserting new; expired session cannot rotate.
- Additional indexes user_roles(role_id,user_id), sessions(user_id) WHERE revoked_at IS NULL, refresh_tokens(session_id). PK/UQ already indexed. No time-dependent partial index.
- Minimum one role per user and minimum one active admin after bootstrap enforced by transactional service operations, not ordinary CHECK constraints. All admin mutations serialize with transaction-level advisory lock; revalidate actor; lock user then session then token. Bootstrap uses same lock and fails safely on conflicting existing email. Registration atomically inserts user and default role.
- Access JWT 15 min maximum, capped at remaining session lifetime; absolute session 7 days. Rotate refresh token atomically, retain consumed hashes at least until session expiry for strict replay detection. Replay revokes affected session. No-op admin changes do not revoke. No raw JWT persistence.
- No automatic credential record purge in this design; retention review later. Full name only editable. No cross-service FK.

## Traceability
CD-01; DATA-DICTIONARY; BP-01/07; SD-01/02/12; ID-01–10; FR-01–05,37–40. Earlier class catalogue contains superseded open decisions; reconcile at T2.15. Exact API and security contracts T2.12. No SQL migration executed or database constraints tested.
