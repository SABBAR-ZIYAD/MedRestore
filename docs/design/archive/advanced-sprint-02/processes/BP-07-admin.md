# BP-07 — Account administration

FR-37–40. Administrator submits authenticated request; Gateway checks active session; Identity enforces ROLE_ADMIN. List users or validate target and requested status/role change. Reject invalid changes; commit valid changes and revoke all target sessions atomically when status or roles change. Return outcome. No RabbitMQ required.

## Proposed decisions
- Bootstrap first administrator locally using environment-provided credentials; no public admin registration.
- Roles USER and ADMIN independent; no self-suspension or self-role modification; preserve at least one active administrator (serialize checks).
- Suspension blocks login, refresh and protected requests; reactivation requires fresh login. Already accepted jobs continue.
- Revoke all target sessions on actual status or role change; no-op changes do not revoke.
- List users with pagination (20), no passwords or token data.
- No account deletion, image access or model administration.

XML parsed; external editor import and runtime behavior untested.
