# P07 Gateway MVP — 2026-12-16

Disposable local `medrestorebackend` Compose lab; synthetic account and 64 × 64 PNG only. No real model or Python worker was used. No secrets, tokens or image bytes are included here.

## Implementation

- Three explicit Eureka-backed service routes; Gateway applies an exact HTTP method/path allowlist for the 20 documented public operations. Private `/internal`, Actuator and unknown API routes have no public route.
- Gateway verifies RS256 JWT signature, issuer, audience, expiry, claims and role; calls Identity's scoped `/internal/auth/session/validate` for each protected request; checks user/session/roles/expiry against the JWT; overwrites caller-supplied `X-Service-Token` before forwarding. Identity outage fails closed with 503, invalid session with 401.
- Current business controllers map `/api/...` themselves. The older design specifies `StripPrefix=1`; using it now would make every live controller return 404. Gateway preserves `/api` until the service mappings or contract are changed in a coordinated revision. No private service route was exposed to solve this mismatch.
- Eureka advertises stable Docker service hostnames for Identity, Asset and Restoration. Before this change, recreating Identity left a cached container ID and Gateway returned 500/503 for public registration until registry refresh.
- The frontend Nginx edge now uses a host-ingress-capable `edge` network; the other internal service/database/messaging/storage networks remain internal. HTTPS is loopback-bound at `127.0.0.1:8443`.
- The ignored local `.env` trusted origin was changed from the previous dev origin to `https://localhost:8443` so refresh/logout use the same browser origin. No credential value was changed or printed.
- SeaweedFS one-volume lab capacity prevented upload; the non-destructive `-volume.max=8` setting allowed a new private object. Existing storage data remained mounted.
- RabbitMQ persistent lab had no users. `scripts/Initialize-RabbitMq.ps1 -Project medrestorebackend` restored admin and scoped service accounts from the existing ignored `.env`; recent broker logs showed no further credential failures. No broker volume was deleted.

## Evidence

| Check | Result |
|---|---|
| `mvnw.cmd -B -ntp -pl gateway -am package` | Exit 0; Gateway test context and path/service-token tests passed |
| `docker compose --profile edge config --quiet` | Exit 0 |
| `docker compose --profile edge up -d --build` | Exit 0; six Java and edge containers started, owning services healthy |
| `python -u tests/smoke/gateway_mvp.py` | Exit 0; 18 synthetic checks passed over HTTPS |
| Private internal route | 404 |
| Anonymous asset route | 401 |
| Register and login | 201, 200 |
| Profile read/update; Asset list; Restoration history; model catalogue | All 200 |
| Temporary PNG upload; owned metadata, private preview/download | 201, then 200 each |
| Refresh, profile after refresh, logout, old token reuse | 200, 200, 204, 401 |

## Remaining limits

- The model catalogue contains no verified available model. The UI correctly disables restoration submission. Real job processing and result quality require the teammate's Python worker and verified model artifacts. The synthetic Gateway smoke did not create a job or consume AMQP messages.
- Gateway does not yet provide P07.04 circuit-breaker policy or a dedicated response-timeout/error translation matrix for all downstream faults. Normal application Problem Details are forwarded; an unhandled downstream DNS failure during the first registry startup was observed as 500 before stable hostnames were configured. Broader fault injection remains open.
- The active lab uses Nginx as the frontend/TLS edge; the older MVP plan mentions Caddy. The user-provided frontend brief explicitly selected Nginx. Update the plan in a separate design reconciliation if required.
