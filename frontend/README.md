# MedRestore frontend MVP

Six static HTML pages, native CSS and JavaScript modules. No package manager or build step. The visual reference is `../medrestore-classic.html`. The browser calls only same-origin `/api` routes.

## Start

The existing `nginx` Compose service now builds `frontend/Dockerfile` and serves the UI plus the `/api` reverse proxy. Supply the existing TLS files and backend environment as described in `docs/runbooks/LOCAL-SECRETS-SETUP.md`, then run:

```powershell
docker compose --profile edge build nginx
docker compose --profile edge up -d
```

Open `https://localhost:8443/login`. Gateway routes and active-session checks are now implemented; see `../docs/verification/runtime/P07-GATEWAY-MVP.md`. The real Python worker and verified model catalogue are external dependencies. A catalogue with no available models intentionally disables restoration.

## Routes and public APIs

| Page | Public API calls |
|---|---|
| `/login` | `POST /api/auth/login`, `POST /api/auth/refresh` |
| `/register` | `POST /api/auth/register` |
| `/workspace` | `GET /api/assets`, `GET /api/restorations`, `GET /api/assets/{id}/preview`, `GET /api/assets/{id}/download`, `DELETE /api/assets/{id}` |
| `/restorations/new` | `GET /api/models`, `GET /api/assets`, `POST /api/assets`, `POST /api/restorations` |
| `/restorations/{jobId}` | `GET /api/restorations/{jobId}`, `GET /api/assets/{id}/preview`, `GET /api/assets/{id}/download`, `POST /api/restorations/{jobId}/retry` |
| `/profile` | `GET /api/users/me`, `PATCH /api/users/me`, `POST /api/auth/logout` |

Protected pages renew the in-memory access token through the HttpOnly refresh cookie on direct navigation. The readable CSRF cookie supplies `X-CSRF-Token` for refresh/logout. Tokens and image data are never stored in localStorage. Only the theme preference is persisted. Previews use authorized Fetch and temporary Blob URLs.

## Known contract differences and limits

- The active backend controllers use `/api` paths internally, while the older design says Gateway strips `/api`. The MVP Gateway preserves `/api`; this documented contract difference requires design reconciliation.
- `AssetResponse` has no filename field. The workspace displays a short asset ID instead of inventing a filename.
- The current Asset delete handler returns 202 with an empty body, whereas the design catalogue describes a `DeletionResponse`. The frontend accepts the status and refreshes the list.
- No model rows are seeded for release. The disposable lab's synthetic model fixtures are unavailable and are not shown as genuine choices.
- There is no upload idempotency key or submission idempotency API. The UI disables repeated submission after an uncertain network/503 result and directs the user to the returned job ID when present.
- The supplied prototype contains illustrative images and jobs; the implemented frontend does not copy or display those fixtures.

See `VERIFICATION.md` for the checks actually run and remaining integration work.
