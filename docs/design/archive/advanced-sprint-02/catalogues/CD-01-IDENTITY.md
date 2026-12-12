# CD-01 — Identity Service
Proposed domain model for T2.7; based on Sprint 1 MS-01, BP-01, BP-07, SPEC-01–03 and SPEC-12–14, ID-01–10.

![Class diagram](../diagrams/classes/CD-01-identity.svg)

## Classes
User owns account identity, password hash, profile and status. Role is a shared reference entity. Session represents a login and revocation boundary. RefreshToken represents an opaque credential stored only as a hash; consumed tokens are retained for replay detection. AccountStatus and RoleName are enumerations. UUID and Instant are proposed types. Only fullName is proposed as editable profile data; email changes are not modeled pending confirmation.

## Associations
User–Role many-to-many (0..* on both ends; registration assigns ROLE_USER; whether zero roles is allowed remains open). User–Session: each session belongs to exactly one user, user has zero or more sessions. Session–RefreshToken: each token belongs to one session, session has zero or more token records; successful login creates an initial token atomically. At most one usable refresh token per session at a time. No cross-service associations or database foreign keys. User_roles is a join table, not a domain entity.

## Invariants and application behavior
Unique normalized email; unique role name; unique token hash. Argon2id password hashing; RS256 access JWT not persisted. Login and refresh require ACTIVE account. Refresh consumes old token and issues new token atomically; retain consumed records at least through their validity window. Logout revokes session and its refresh credentials; actual status/role changes revoke all target sessions in same transaction. No-op changes do not revoke. No self-suspension or self-role change; preserve at least one active admin with serialized checks. Gateway verifies session ownership and account status, and rejects revoked sessions. Access JWT expiration and refresh expiry enforced; session validity also requires a nonexpired session lifetime policy, to be finalized with token contracts. No public role assignment or admin registration. Bootstrap is application behavior. Never expose password hashes or token hashes in API responses. Security logging is not a new persistent audit entity.

## Traceability
ID-01 User/Role; ID-02 User/Session/RefreshToken; ID-03 Session/RefreshToken/User; ID-04 Session/RefreshToken; ID-05 User; ID-06 User/Role; ID-07 User/Role/Session; ID-08–09 User/Session; ID-10 User/Session. FR-01–05, FR-37–40; NFR-01–03.

## Open decisions
Exact session lifetime, refresh replay response, token hash algorithm, email normalization, zero-role policy, profile fields, transaction locking and database constraints remain to be finalized in T2.8–12. Methods are conceptual domain operations, not Java signatures. Controllers, services, repositories, DTOs and security adapters deferred to T2.14. Graphviz rendering is not formal UML validation.
