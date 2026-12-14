# MedRestore backend — one-week MVP execution plan

**Decision date:** 2026-12-12 (Africa/Casablanca)

## Goal

Deliver a demonstrable school-project MVP in one week. The MVP must show the main flow working with the teammate's Python inference worker:

```text
register/login → upload image → submit restoration → Python inference → result → authenticated download
```

This is an academic MVP. It is not a production platform, a clinical product, or a complete high-availability deployment.

## Implementation order

Work on one service at a time and finish its smallest usable vertical slice before moving forward:

1. **Identity Service — MVP complete:** users, password hashing, login, RS256 access JWT, refresh sessions, session validation, logout, profile and standardized errors.
2. **Asset Service:** image upload validation, ownership, metadata, private SeaweedFS storage, source reservation, source retrieval for the worker and result registration.
3. **Restoration Service:** job submission, model selection, RabbitMQ command publishing, status polling, success/failure handling and the essential retry path.
4. **API Gateway:** explicit public routes, JWT/session checks, forwarding to the three business services and `/api` path handling.
5. **Python worker integration:** connect the teammate's existing worker to the agreed RabbitMQ, Asset and Restoration contracts; use a mock only when the real artifact is unavailable and label it clearly.
6. **Caddy edge:** add the lightweight reverse proxy and local HTTPS after the application services and Gateway work.
7. **MVP demonstration and verification:** run the happy path plus a small set of failure cases and record actual evidence.

Identity MVP scope is intentionally closed. Admin management, first-admin bootstrap, rate limiting and extensive production hardening are deferred because they are not required for the one-week school demonstration. Asset Service is next because Restoration depends on asset ownership, metadata and storage lifecycle.

## MVP acceptance

The MVP is ready for the school demonstration when:

- A user can register and log in.
- Protected requests use a valid JWT and revoked sessions are rejected.
- A user can upload a supported synthetic image and retrieve its metadata.
- A restoration job can be submitted and its status can be polled.
- The worker can consume the job, run the teammate model or an explicitly labelled development fixture, and return a result.
- The result is stored privately and can be downloaded by the owner.
- Gateway exposes only the intended public routes.
- The main Compose lab starts, GitHub Actions passes, and the happy path has recorded evidence.

## Deferred for the MVP

These remain documented requirements or later hardening work, but they do not delay the first usable school MVP unless they are needed for correctness or security:

- Production high availability, clustering and deployment.
- Full observability stack and distributed tracing.
- Exhaustive performance testing and production SLO claims.
- Full automated recovery and orphan reconciliation.
- Complete formal BPMN, PlantUML, OpenAPI and AsyncAPI gate closure.
- Frontend implementation in this repository.
- Real model training, provenance and benchmark ownership held by the teammate.
- Tests requiring the teammate's Python/deep-learning worker or real model artifacts. Backend-owned storage, ownership, reservation and contract tests remain in scope using synthetic files.
- Nginx. The approved edge choice is now Caddy; it comes after the application services.

Deferred items must not be described as completed. Existing contracts, ownership boundaries, authentication checks and private storage rules still apply to the MVP.

## Working rule

Each increment changes one service or one narrowly related concern, runs its relevant tests, updates the tracker and implementation log, then stops for review. Do not batch the next service into the current increment.
