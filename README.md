# MedRestore SAI-2

<p align="center">
  <strong>Secure, asynchronous image restoration with microservices and deep learning</strong>
</p>

<p align="center">
  EMSI Marrakech · Group 1 · Academic engineering project
</p>

<p align="center">
  <a href="https://github.com/SABBAR-ZIYAD/MedRestore/actions/workflows/backend-ci.yml"><img src="https://github.com/SABBAR-ZIYAD/MedRestore/actions/workflows/backend-ci.yml/badge.svg?branch=main" alt="Backend CI on main"></a>
  <img src="https://img.shields.io/badge/Java-21-ED8B00?logo=openjdk&logoColor=white" alt="Java 21">
  <img src="https://img.shields.io/badge/Spring_Boot-4.1.3-6DB33F?logo=springboot&logoColor=white" alt="Spring Boot">
  <img src="https://img.shields.io/badge/Python-PyTorch-EE4C2C?logo=pytorch&logoColor=white" alt="Python and PyTorch">
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker Compose">
</p>

<p align="center">
  <a href="#getting-started">Getting started</a> ·
  <a href="#software-architecture">Architecture</a> ·
  <a href="#screenshots-and-demo">Demo</a> ·
  <a href="#testing-and-results">Results</a> ·
  <a href="#documentation">Documentation</a>
</p>

![MedRestore restoration showcase](screenshots/RestorationShowCase.png)

## Table of contents

- [Overview](#overview)
- [Features](#features)
- [Software architecture](#software-architecture)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Usage](#usage)
- [API documentation](#api-documentation)
- [Screenshots and demo](#screenshots-and-demo)
- [Testing and results](#testing-and-results)
- [Continuous integration](#continuous-integration)
- [Known limitations](#known-limitations)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [Team and contact](#team-and-contact)
- [License and project rights](#license-and-project-rights)

## Overview

MedRestore is an academic image restoration platform that combines distributed software engineering with deep learning. It addresses two challenges: managing private image data and long-running restoration requests reliably, and applying trained neural networks to noisy grayscale images.

The application lets users register, upload images, choose a restoration model, track the background job, and compare or download the restored output. A Java/Spring backend coordinates authenticated requests and job state; a separate Python/PyTorch worker performs inference.

The project demonstrates microservice decomposition, service discovery, centralized configuration, asynchronous communication, data ownership, containerized deployment and model integration.

> **Academic scope:** MedRestore is a research prototype, not a clinical device. Use synthetic or authorized non-sensitive images. Neither the integration tests nor the offline model experiments establish diagnostic accuracy or clinical effectiveness.

## Features

| Feature | Description |
| --- | --- |
| Authentication | Registration, login, refresh/logout and personal profile; signed access tokens and session validation. |
| Private image management | Validated PNG/JPEG uploads, ownership checks, preview, download and deletion through the Asset service. |
| Background processing | Restoration submissions persist jobs and return an identifier without waiting for model execution. |
| Model selection | Automatic DnCNN default or manual selection of an exact available DnCNN/LightUNet checkpoint version. |
| Job tracking | Status polling, attempt tracking, automatic retry and eligible user-initiated retry. |
| Result inspection | Authorized original/restored image comparison and result download. |
| Reproducible infrastructure | Docker Compose, centralized configuration, service discovery and checked-in API/event contracts. |

Actual inference requires separately supplied, authorized model weights and a matching manifest. There are no simulated restoration results when models are unavailable.

## Software architecture

![MedRestore software architecture](docs/media/MedRestore-Architecture.png)

### Components and responsibilities

| Component | Responsibility | Persistence |
| --- | --- | --- |
| [Nginx and browser UI](frontend/) | HTTPS entry point, six static pages, same-origin API reverse proxy | None |
| [API Gateway](gateway/) | Public route allowlist, JWT verification, active-session check, routing | None |
| [Identity Service](services/identity-service/) | Accounts, credentials, roles, sessions, refresh tokens | `identity_db` |
| [Asset Service](services/asset-service/) | Image validation, ownership, lifecycle, private S3 access | `asset_db` + SeaweedFS |
| [Restoration Service](services/restoration-service/) | Model registry, jobs, attempts, transactional outbox, official result state | `restoration_db` |
| [Inference Service](services/inference-service/) | RabbitMQ worker, checkpoint validation, PyTorch inference and outcome publication | No application database |
| [Discovery Server](infrastructure/discovery-server/) | Eureka service registration and discovery | None |
| [Config Server](infrastructure/config-server/) | Centralized configuration from the mounted [config repository](config-repo/) | Configuration files |
| PostgreSQL | Three service-owned logical databases with scoped credentials | Named volume |
| RabbitMQ | Asynchronous commands, outcomes and lifecycle events | Named volume |
| SeaweedFS | Private S3-compatible image object storage, accessed by Asset only | Named volume |

### Restoration workflow

```mermaid
sequenceDiagram
    actor U as Browser
    participant G as Nginx / Gateway
    participant A as Asset
    participant R as Restoration
    participant Q as RabbitMQ
    participant W as Inference worker
    Note over U,G: Authenticated session
    U->>G: Upload image
    G->>A: Validate and store image
    A-->>G: Asset identifier
    G-->>U: Asset identifier
    U->>G: Submit restoration
    G->>R: Create job
    R->>A: Reserve owned source
    R->>R: Commit job, attempt and outbox
    R-->>G: HTTP 202 + job identifier
    G-->>U: HTTP 202 + job identifier
    R->>Q: Publish restoration request
    Q->>W: Deliver job
    W->>A: Fetch source image
    W->>W: Load selected model and restore
    W->>A: Register result image
    W->>Q: Publish outcome
    Q->>R: Deliver inference outcome
    R->>R: Accept official result
    U->>G: Poll job and request result
    G->>R: Read job state
    R-->>G: Status and result identifier
    G-->>U: Status and result identifier
    U->>G: Download completed result
    G->>A: Authorized result access
    A-->>G: Result bytes
    G-->>U: Result bytes
```

### Design patterns and security

- **API Gateway & service discovery:** public requests enter through Nginx and Gateway; Eureka resolves registered Java services. The current Gateway preserves the `/api` prefix.
- **Database per service:** Identity, Asset and Restoration own separate logical databases and credentials; they do not share domain tables. The local lab uses one PostgreSQL server, not three physically independent servers.
- **Synchronous REST and asynchronous messaging:** REST handles interactive requests and source reservations; RabbitMQ decouples inference from the browser.
- **Transactional outbox & publisher confirms:** job, attempt and outgoing work are written together. The publisher confirms delivery before marking the outbox record published. Duplicate/stale outcomes are guarded using job and attempt identifiers; exactly-once delivery is not claimed.
- **Retries & failure handling:** up to three attempts, retry delays of 5 and 15 seconds and a 60-second attempt time limit. An eligible manual retry creates a new linked job. Broker acknowledgement follows confirmed outcome publication; dead-letter handling helps isolate undeliverable work.
- **Defense in depth:** Argon2id password hashing, RS256 JWT verification, active-session validation, CSRF protection for cookie-backed operations, ownership checks, scoped internal credentials and private Docker networks.

See the [sequence catalogue](docs/design/sprint-02/SEQUENCE-CATALOGUE.md) and [academic design deliverables](docs/academic-deliverables/README.md) for detailed UML, BPMN and data models.

## Technology stack

| Layer | Technology |
| --- | --- |
| Backend | Java 21, Spring Boot 4.1.3, Spring Cloud 2025.1.5, Spring Security, Maven Wrapper |
| Service infrastructure | Spring Cloud Gateway, Netflix Eureka, Spring Cloud Config, Actuator |
| Deep learning | Python, PyTorch, DnCNN, LightUNet; FastAPI for the separate standalone REST interface; Pika for the AMQP worker |
| Persistence | PostgreSQL 17.12, Flyway migrations, SeaweedFS 4.57 (S3 API) |
| Messaging | RabbitMQ 4.3.8 (AMQP) in the current Compose topology |
| Frontend | HTML5, CSS3, vanilla JavaScript; no npm build step |
| Deployment | Docker, Docker Compose, Nginx, local TLS |
| Verification | JUnit, pytest, Node.js test runner, OpenAPI 3.1, AsyncAPI 3.0 |
| CI | GitHub Actions and a local Jenkins pipeline |

Versions above are taken from [pom.xml](pom.xml), [compose.yaml](compose.yaml) and the service configuration; Python dependencies are specified in [requirements.txt](services/inference-service/inference_service/requirements.txt).

## Project structure

```text
MedRestore/
├── .github/workflows/       GitHub Actions CI
├── ci/                      Local Jenkins environment
├── config-repo/             Centralized Spring configuration
├── docs/                    Design, reports, contracts and verification
├── frontend/                Static HTML, CSS, JS and frontend tests
├── gateway/                 Spring Cloud API Gateway
├── infrastructure/
│   ├── config-server/        Spring Cloud Config application
│   ├── discovery-server/     Eureka application
│   ├── postgres/             Database initialization
│   └── rabbitmq/             Broker topology and configuration
├── services/
│   ├── identity-service/     Account and session domain (Java)
│   ├── asset-service/        Image and storage domain (Java)
│   ├── restoration-service/  Job orchestration (Java)
│   └── inference-service/    Model execution (Python)
├── screenshots/             UI screenshots and demo recording
├── scripts/                 Local setup and infrastructure checks
├── tests/smoke/             Runtime smoke-test scripts
├── .env.example              Local configuration template
├── compose.yaml              Base local application
├── compose.inference.yaml    Private model worker overlay
├── compose.demo.yaml         Optional local infrastructure dashboards
├── Jenkinsfile               Jenkins pipeline
├── mvnw / mvnw.cmd            Maven Wrapper (Linux / Windows)
└── pom.xml                   Six-module Java Maven reactor
```

Java applications contain their own `pom.xml`, `Dockerfile`, `src/main` and tests. The business services use controller, domain/repository and security code with service-owned migrations. The Python [inference_service package](services/inference-service/inference_service/) contains the worker, REST interface and tests; [medrestore](services/inference-service/medrestore/) contains the model implementation.

## Getting started

### 1. Prerequisites

- Git and a running Docker Engine or Docker Desktop with Docker Compose v2.
- PowerShell 7 (`pwsh`) for the repository initialization helpers and OpenSSL 3 for local keys and certificates.
- A browser and access to the local HTTPS origin.
- Optional for development: JDK 21, Python 3.11+ (with virtual environment) and Node.js. Private inference also requires authorized model artifacts and Python dependencies for registration.

The following commands use PowerShell 7 from the repository root, including on Linux when PowerShell is installed. Use a disposable local environment; do not publish it to the internet.

### 2. Clone and configure

```powershell
git clone https://github.com/SABBAR-ZIYAD/MedRestore.git
cd MedRestore
Copy-Item .env.example .env
New-Item -ItemType Directory -Force secrets | Out-Null
```

Follow the [local secrets and certificate guide](docs/runbooks/LOCAL-SECRETS-SETUP.md) to:

1. Configure `.env` (the example credentials are public and suitable only for a disposable lab).
2. Generate an RS256 signing key pair and a localhost TLS certificate signed by a local CA.
3. Verify the certificate and trust only that local CA using your browser/OS trust procedure. Keep `TRUSTED_ORIGIN=https://localhost:8443` for the default deployment.

Then validate the configuration and generate the ignored SeaweedFS configuration:

```powershell
./scripts/Test-LocalConfig.ps1 -EnvFile .env
./scripts/Initialize-SeaweedConfig.ps1
docker compose -p medrestore-lab config --quiet
```

Do not commit `.env`, `secrets/`, certificates' private keys, private manifests or model weights.

### 3. Initialize infrastructure and start the application

```powershell
docker compose -p medrestore-lab up -d --wait postgres rabbitmq seaweedfs
./scripts/Initialize-RabbitMq.ps1 -Project medrestore-lab
./scripts/Initialize-SeaweedBucket.ps1 -Project medrestore-lab
docker compose -p medrestore-lab up -d --build
docker compose -p medrestore-lab ps
```

If bucket initialization fails while SeaweedFS is starting, inspect its logs, wait until its S3 listener is ready, then rerun the initialization helper. Wait for the Java services to become healthy.

Open **[https://localhost:8443/login](https://localhost:8443/login)** using the trusted localhost certificate. The base application supports account and image management; the real inference worker is not started by `compose.yaml`. Without a registered available checkpoint, the restoration UI does not offer genuine model choices.

### 4. Enable real deep-learning inference (requires private artifacts)

Obtain trusted, authorized DnCNN and LightUNet checkpoints from the project team. They are intentionally not included in Git or the container image.

- Create a private manifest following [manifest.example.json](services/inference-service/config/manifest.example.json), with exact version names, relative checkpoint paths and SHA-256 values.
- Configure absolute host paths for `MEDRESTORE_MODEL_ROOT` and `MEDRESTORE_MODEL_MANIFEST` in `.env`. Use the same paths for the registration command below.
- Inspect any stale/synthetic jobs before connecting the real worker. Wait until Restoration migrations are complete.

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r services/inference-service/inference_service/requirements.txt

# Replace these paths with your local, authorized artifacts.
$modelRoot = "C:/private/medrestore/models"
$manifest = "C:/private/medrestore/manifest.json"

./.venv/Scripts/python.exe services/inference-service/scripts/register_models.py --model-root $modelRoot --manifest $manifest --check
./.venv/Scripts/python.exe services/inference-service/scripts/register_models.py --model-root $modelRoot --manifest $manifest --project medrestore-lab --default-version YOUR_DNCNN_VERSION

docker compose -p medrestore-lab -f compose.yaml -f compose.inference.yaml config --quiet
docker compose -p medrestore-lab -f compose.yaml -f compose.inference.yaml up -d --build inference-service
docker compose -p medrestore-lab -f compose.yaml -f compose.inference.yaml ps
```

On Linux use `./.venv/bin/python` instead of `./.venv/Scripts/python.exe`. Replace `YOUR_DNCNN_VERSION` with an exact version from the verified manifest. If another automatic default is already registered, review the registry rather than forcing a replacement. The default Compose worker runs on CPU and mounts the artifacts read-only.

See the [inference setup guide](services/inference-service/README.md) for manifest format, registration details and the separate standalone FastAPI interface.

### 5. Stop and troubleshoot

```powershell
docker compose -p medrestore-lab logs --tail=100 gateway identity-service asset-service restoration-service
docker compose -p medrestore-lab -f compose.yaml -f compose.inference.yaml logs --tail=100 inference-service
docker compose -p medrestore-lab -f compose.yaml -f compose.inference.yaml down
```

For a base-only deployment, omit both `-f` options and the worker log command. Keep named volumes to preserve local data; do not use `down -v` unless you intentionally want to erase the lab. The optional `compose.demo.yaml` overlay publishes local-only infrastructure dashboards and is not required to use MedRestore.

## Usage

1. **Register and log in:** create an account through the browser.
2. **Upload:** add an authorized PNG/JPEG image in the workspace or new-restoration page.
3. **Select the model:** choose automatic restoration or an available exact model version.
4. **Submit and monitor:** the interface polls the job instead of holding the browser request open during inference.
5. **Inspect results:** when the job completes, compare the source and result and download the authorized output. Retry eligible failed jobs when appropriate.

The worker resizes the input to the checkpoint's square training dimensions (e.g. 64, 128 or 224 pixels in the verified local catalogue). It does not preserve a non-square source aspect ratio.

## API documentation

All public endpoints are exposed through the local HTTPS Gateway origin. Protected requests require a valid access token and session. Private service endpoints, broker and storage are not public API surfaces.

| Method and path | Purpose |
| --- | --- |
| `POST /api/auth/register` | Create an account |
| `POST /api/auth/login` | Authenticate |
| `POST /api/auth/refresh` | Refresh the access token using the session cookie and CSRF token |
| `POST /api/auth/logout` | Revoke the session |
| `GET /api/users/me` | Read the current user's profile |
| `POST /api/assets` | Upload an image (multipart) |
| `GET /api/assets` | List owned assets |
| `GET /api/assets/{id}/preview` | Authorized image preview |
| `GET /api/assets/{id}/download` | Authorized download |
| `DELETE /api/assets/{id}` | Request deletion |
| `GET /api/models` | List available restoration model versions |
| `POST /api/restorations` | Submit an asynchronous job (202 Accepted) |
| `GET /api/restorations/{jobId}` | Read job status |
| `POST /api/restorations/{jobId}/retry` | Submit an eligible linked retry |

Example request body for automatic restoration, after uploading an owned asset:

```json
{
  "sourceAssetId": "22222222-2222-4222-8222-222222222222",
  "mode": "AUTOMATIC"
}
```

Example accepted response (illustrative identifiers):

```json
{
  "jobId": "33333333-3333-4333-8333-333333333333",
  "status": "PENDING",
  "attemptCount": 1
}
```

For manual selection use `mode: MANUAL` and a `modelVersionId` from `GET /api/models`. Poll the returned job identifier; do not blindly resubmit a request after an ambiguous failure.

| Specification | Format |
| --- | --- |
| [Identity](docs/contracts/openapi/identity-service.yaml) | OpenAPI 3.1 |
| [Asset](docs/contracts/openapi/asset-service.yaml) | OpenAPI 3.1 |
| [Restoration](docs/contracts/openapi/restoration-service.yaml) | OpenAPI 3.1 |
| [Inference](docs/contracts/openapi/inference-service.yaml) | OpenAPI 3.1 |
| [RabbitMQ event catalogue](docs/contracts/asyncapi/medrestore-events.yaml) | AsyncAPI 3.0 |

These are design contracts; refer to the [contract index](docs/contracts/README.md) for validation scope and acknowledged differences. In particular, the current Gateway preserves `/api`; planned administration endpoints are not advertised here as implemented.

## Screenshots and demo

<table>
  <tr>
    <td width="50%"><strong>Account registration</strong><br><img src="screenshots/SignUp.png" alt="Sign up page"></td>
    <td width="50%"><strong>Personal workspace</strong><br><img src="screenshots/WorkSpace.png" alt="Workspace"></td>
  </tr>
  <tr>
    <td><strong>New restoration</strong><br><img src="screenshots/NewRestoration.png" alt="Model selection and upload"></td>
    <td><strong>Restoration result</strong><br><img src="screenshots/RestorationShowCase.png" alt="Original and restored image comparison"></td>
  </tr>
</table>

<p align="center">
  <img src="screenshots/VideoPreview.webp" alt="Silent looping preview of the MedRestore demo" width="800">
</p>

[**Watch the full MedRestore demo with sound (MP4)**](screenshots/Video.mp4)

## Testing and results

### Integration and academic verification

The following results are recorded evidence from specific development runs, not a claim that every test has been rerun on the current revision.

| Verification | Recorded result | Evidence |
| --- | --- | --- |
| Gateway and authenticated API | 18 synthetic HTTPS checks passed; no worker involved | [Gateway smoke report](docs/verification/runtime/P07-GATEWAY-MVP.md) |
| Worker integration | Automatic DnCNN and manual LightUNet returned downloadable 224 × 224 results; Identity/Gateway bypassed in this earlier lab | [PR #1](https://github.com/SABBAR-ZIYAD/MedRestore/pull/1) |
| Compose startup | Java services, infrastructure and Nginx started; HTTPS login returned 200 | [PR #6](https://github.com/SABBAR-ZIYAD/MedRestore/pull/6) |
| Browser-to-worker integration | All 12 configured private model choices completed in local Firefox, with expected 64/128/224 pixel outputs | [PR #7](https://github.com/SABBAR-ZIYAD/MedRestore/pull/7) |
| Contract validation | 28 REST operations; 212 positive and 45 negative examples checked in the recorded PR | [PR #7](https://github.com/SABBAR-ZIYAD/MedRestore/pull/7) |
| Academic deliverables | 29/29 documented tasks, 35 diagrams, including six BPMN processes; four OpenAPI and one AsyncAPI document | [Final academic audit](docs/academic-deliverables/FINAL-AUDIT.md) |
| Backend CI | Successful GitHub Actions run at commit `fb9a30f` | [CI run](https://github.com/SABBAR-ZIYAD/MedRestore/actions/runs/51852460092) |

### Microservice performance: Java Class Data Sharing (CDS)

Discovery Server uses an extracted Spring Boot JAR and a Java 21 CDS archive to reduce startup work. The isolated benchmark measured the median of three starts per configuration.

| Metric | Before CDS | With CDS | Change |
| --- | ---: | ---: | ---: |
| Time to readiness | 11.10 s | 5.98 s | −46.1% |
| Startup CPU | 38.20 CPU-s | 21.13 CPU-s | −44.7% |
| Local image size | 598.8 MB | 684.7 MB | +14.3% |

Source: [Discovery CDS benchmark (PR #4)](https://github.com/SABBAR-ZIYAD/MedRestore/pull/4). The improvement trades additional image size for reduced Discovery startup work. It is not a platform-wide throughput or latency benchmark.

### Deep-learning evaluation

The project team's academic article reports offline 224 × 224 experiments across two datasets, four noise levels and three seeds with 50 training epochs. Reported aggregate values:

| Model | Same-domain PSNR (dB) | Same-domain SSIM | Transfer PSNR (dB) | Transfer SSIM |
| --- | ---: | ---: | ---: | ---: |
| DnCNN | 30.00 | 0.778 | 28.33 | 0.699 |
| LightUNet (direct) | 29.95 | 0.792 | 27.58 | 0.686 |

PSNR measures pixel reconstruction fidelity in decibels; SSIM measures structural similarity. These offline report values are separate from the 12 integration runs, which checked completion and dimensions, not image quality. These figures come from the team's separately supplied academic article (not the architectural report linked below); its training artifacts are not distributed in this repository. Do not interpret these results as clinical validation, a universal model ranking, or production inference performance.

### Run local developer checks

With JDK 21, Python and Node.js installed, run from the repository root:

```powershell
./mvnw.cmd -B -ntp clean verify
python -m venv .venv-checks
./.venv-checks/Scripts/python.exe -m pip install PyYAML==6.0.3 jsonschema==4.26.0
./.venv-checks/Scripts/python.exe docs/contracts/validate_contracts.py
./.venv-checks/Scripts/python.exe docs/contracts/validate_edge_cases.py
node --test frontend/tests/api.test.mjs
```

On Linux use `./mvnw` and `./.venv-checks/bin/python`. For inference tests, install the Python dependencies and pytest in a virtual environment, then run `python -m pytest inference_service/tests -q` from `services/inference-service` (with that environment active). Generated test checkpoints are not proof of restoration quality.

The repository's contract validators are custom consistency checks, not complete formal OpenAPI or AsyncAPI conformance validation.

## Continuous integration

| Pipeline | Coverage | Execution |
| --- | --- | --- |
| [GitHub Actions](.github/workflows/backend-ci.yml) | Contract checks, six Java applications, Compose validation, six Java image builds | Push and pull request |
| [Jenkins](Jenkinsfile) | Tracked-secret/weight checks, contracts, Java and Python tests, frontend syntax/API tests and container builds | Local SCM polling (approximately every two minutes) |

Use the [portable Jenkins setup guide](docs/runbooks/JENKINS-LOCAL.md) to start its separate local Docker Compose environment. Jenkins uses ignored local credentials and publishes Maven JUnit results. Jenkins is configured; a successful Jenkins execution is not asserted here. Neither pipeline deploys to production or demonstrates real model quality.

## Known limitations

- Actual model weights and the usable private manifest are not distributed with the repository; a fresh checkout cannot reproduce the real-model demo without authorized access.
- The 12 Firefox restoration runs were local integration evidence with private artifacts, not an automated end-to-end browser regression suite.
- Single local PostgreSQL, RabbitMQ and SeaweedFS instances are shared infrastructure dependencies. Load, multi-instance resilience and production scalability have not been established.
- Broader fault injection, explicit rate limiting, production observability and planned administration endpoints are not established as completed features.
- Local TLS, example credentials and deployment settings are for a development lab, not a production hardening recipe.
- Offline evaluation and functional restoration do not establish clinical suitability; never use this prototype for medical decisions.

## Documentation

| Resource | Contents |
| --- | --- |
| [Complete academic report](docs/academic-deliverables/Rapport-Complet-MedRestore.pdf) | Architecture, detailed microservice design and diagrams |
| [Academic deliverables](docs/academic-deliverables/README.md) | Sprint reports, Draw.io sources, UML/BPMN and validation |
| [Traceability matrix](docs/academic-deliverables/TRACEABILITY-MATRIX.md) | Requirements-to-deliverables mapping |
| [Design index](docs/design/README.md) | Architecture decisions and design documentation |
| [Contracts](docs/contracts/README.md) | APIs, events and payload schemas |
| [Runtime verification](docs/verification/runtime/) | Recorded integration checks and limitations |
| [Local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md) | Configuration, signing keys and certificates |
| [Inference guide](services/inference-service/README.md) | Model manifests, registration and worker |
| [Frontend guide](frontend/README.md) | UI routes and implementation |
| [Frontend verification](frontend/VERIFICATION.md) | Frontend tests and scope |
| [Jenkins setup](docs/runbooks/JENKINS-LOCAL.md) | Local continuous integration |

## Contributing

Open an issue to discuss changes, create a dedicated branch from `main`, and submit a reviewed pull request. Include relevant checks and update contracts or runbooks if behavior changes. Never commit credentials, private checkpoints or patient images.

## Team and contact

**EMSI Marrakech — Group 1**

- [Mohammed Lachir](mailto:mohammed.lachir@emsi-edu.ma)
- [Yassine Amjad](mailto:yassine.amjad@emsi-edu.ma)
- [Ziyad Sabbar](mailto:ziyad.sabbar@emsi-edu.ma)

Joint academic project in microservices and deep learning. For questions, contact the team using their EMSI email addresses above or open a [GitHub issue](https://github.com/SABBAR-ZIYAD/MedRestore/issues).

## License and project rights

MedRestore SAI-2 is public for academic evaluation and grading. Original student-authored materials remain subject to the project's recorded rights and applicable permissions. Third-party assets and dependencies retain their respective licenses; see [frontend notices](frontend/THIRD-PARTY-NOTICES.md). No blanket open-source license is asserted. Confirm the project team's and school's permissions before redistributing materials.

---

<sub>MedRestore SAI-2 · EMSI Marrakech · Microservices & Deep Learning</sub>
