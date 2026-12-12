# API-04 — Inference REST API contracts
Status: proposed for validation. References: Sprint 1 architecture (Inference, NFR-21, observability), CD-04, SD-08, SD-13, SD-14, API-02 and API-03.

## Scope
Python/PyTorch worker, stateless, no database or direct object storage. FastAPI/Uvicorn operational HTTP server on private Docker DNS inference-service:8000. No gateway routes or host-published port. Processing commands and outcomes use RabbitMQ exclusively.

## Incoming endpoints
| Method | Path | Caller | Success | Failure |
|---|---|---|---|---|
| GET | /health/live | Docker health probe | 200 | 503 for detected fatal internal failure; no response if process dead |
| GET | /health/ready | Internal monitoring | 200 | 503 |
| GET | /metrics | Prometheus | 200 | 503 if exporter unavailable |

Health responses are application/json, Cache-Control: no-store. Liveness example: `{"status":"UP","service":"inference-service"}`. Readiness example: `{"status":"UP","checks":{"worker":"UP","rabbitmq":"UP","modelRegistry":"UP"}}`. DOWN checks yield overall DOWN and 503. These operational responses intentionally differ from business Problem Details; unexpected application errors use safe Problem Details where applicable. No credentials, paths, stack traces or user data.

Liveness is independent of external dependencies. Readiness uses locally maintained consumer-loop state, established RabbitMQ connection/channel/consumer and initialized readable configured checkpoint references; no model warmup required, no network calls per probe. A busy worker is not inherently unready. Asset/Restoration outages are handled by per-execution dependency policies rather than synchronous readiness probes. HTTP readiness alone does not pause RabbitMQ delivery: consumer startup/reconnect/backoff must enforce worker readiness. Health server must remain responsive during inference; worker execution must not block its event loop. Fatal worker failures must be supervised or cause process exit; temporary broker outages reconnect with bounded backoff. Docker health status alone does not restart a container.

## Metrics
Prometheus exposition via prometheus-client; negotiated supported content type (example text/plain; version=0.0.4; charset=utf-8).
| Metric | Type | Labels |
|---|---|---|
| medrestore_inference_worker_ready | Gauge | none |
| medrestore_inference_jobs_in_progress | Gauge | none |
| medrestore_inference_attempts_total | Counter | outcome=success/failure |
| medrestore_inference_duration_seconds | Histogram | model=DNCNN/LIGHT_UNET |
| medrestore_inference_claims_total | Counter | decision=granted/busy/obsolete/deferred/error |
| medrestore_inference_redeliveries_total | Counter | none |
| medrestore_inference_publication_failures_total | Counter | none |

Attempts counter records local execution outcomes once per execution, not authoritative job completion. Duration measures model invocation only; proposed buckets 0.1,0.25,0.5,1,2,5,10,30 seconds. No UUIDs, email, filenames or arbitrary error messages in metric labels. Counters reset on restart; no durable metrics database in worker. Prometheus optional Compose profile.

## Outbound REST dependencies (existing contracts)
- POST /internal/restorations/{jobId}/attempts/{n}/claim: restoration:attempt:claim; same executionId for ambiguous claim retry.
- GET /internal/assets/{id}/content: asset:source:read; jobId, attemptNumber, executionId query context.
- POST /internal/assets/results: asset:result:register; multipart PNG and source/job/attempt/execution identifiers; idempotent registration.
Use HTTPX, scoped X-Service-Token, Docker DNS, 2s connect/10s standard response and 30s binary deadline, bounded by remaining execution lease. No user JWT forwarding. No direct REST outcome submission. Confirm outcome publication before acknowledging original delivery; redelivery does not allocate an attempt.

## Operational security and configuration
No user authentication on operational endpoints; private Compose network only, no public gateway mapping. This is a local MVP trust boundary, not production isolation. Proposed Docker probe /health/live every 15s, timeout 3s, retries 3, start period 30s. Readiness monitored separately. No new services, queues, tables or public endpoints.

## Validation limitations
Exact endpoint paths, probe settings, metric names/buckets and readiness semantics are proposals. Actual checkpoint mapping, runtime worker supervision, event-loop isolation and health behavior are not tested. No OpenAPI or implementation produced. T2.15 must align communication catalogue and earlier class/sequence diagrams with approved API contracts.
