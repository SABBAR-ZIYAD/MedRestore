# BP-01 / BPMN-01 — Identity and authentication

Status: proposed for validation (T2.2). References: Sprint 1 FR-01–05, NFR-01–03, security baseline T1.11. Token refresh is part of the approved security baseline.

![BPMN-01](../diagrams/bpmn/BPMN-01-identity.svg)

[Editable BPMN 2.0 model](../sources/bpmn/BPMN-01-identity.bpmn)

## Participants and boundary

- External pool: Visitor / User / Administrator (different actor states, not one authorization role).
- MedRestore pool: API Gateway and Identity Service lanes. Identity owns the account, session and refresh-token data. The gateway checks access tokens and consults Identity for active-session verification. The diagram abstracts that synchronous internal call; T2.3 and T2.9–10 detail it.
- Frontend is represented by the external request/response boundary; it is not an additional human actor.
- No RabbitMQ or other business services needed for this process.

## Operations and outcomes

| Operation | Access condition | Success | Failure |
|---|---|---|---|
| Register | Public | Create account with ROLE_USER | Invalid data or duplicate email; no account created |
| Login | Public | Check password and active account; issue access token and refresh cookie | Reject invalid credentials or inactive account without revealing account details |
| Refresh | Valid refresh cookie and CSRF controls; no valid access JWT required | Rotate refresh token and issue access JWT | Reject invalid, expired, revoked or replayed token |
| Logout | Protected; active session | Revoke current session and its refresh tokens; clear browser credentials | Fail closed when authentication/session cannot be established |
| Profile | Protected; active session | Read or update only own allowed profile fields | Reject invalid fields or unauthorized access |

The initial exclusive gateway determines whether the access JWT/session check is necessary. Public registration and login and the refresh-cookie exception bypass that check; refresh still authenticates using its refresh token. The second exclusive gateway selects exactly one operation. Registration and login are independent requests, not a mandatory combined transaction. Every operation returns success or error; failure details are abstracted inside tasks for the overview and will be modeled in use cases, sequence diagrams and API contracts. No credentials or patient images in logs.

## Proposed details awaiting validation

- New self-registered users are active immediately; no email verification or administrator approval workflow. Duplicate email rejected; no automatic login on registration.
- Logout is an authenticated operation; if access token expires, the client can refresh before logout. Clear browser credentials locally even if the server cannot be reached, but do not claim server revocation until confirmed.
- Registration never accepts a role from the client; role changes belong to BP-07.
- Exact JWT claims, refresh replay handling, cookie/CSRF settings, status and error contracts, and admin bootstrap remain open for detailed design.

## Validation scope

The .bpmn file is a non-executable BPMN 2.0 XML collaboration with two pools, two system lanes, message start/end events, service tasks, exclusive gateways, sequence flows, message flows and BPMN DI coordinates. XML parsing, references and SVG rendering checked; not formally schema-validated or imported into an external BPMN editor in this session. The SVG is a matching local rendering of the model, not an export from bpmn.io.
