# MedRestore SAI-2

### Secure image restoration through a Java microservice backend and a Python inference worker

**EMSI Marrakech · Groupe 1**

MedRestore is an academic image restoration prototype. Its browser interface uses six static HTML pages, native CSS and vanilla JavaScript modules. The backend uses Java 21 and Spring Boot services, with private image storage, asynchronous job messaging and a Python/PyTorch inference worker.

> **Academic evaluation only.** This repository is public so authorized teaching staff can inspect and grade the MedRestore school project. Public visibility does not authorize exploitation or reuse outside that evaluation, subject to GitHub's applicable terms, legal exceptions, third-party rights, and permissions granted for earlier releases. Original project materials in this publication are offered under the [MedRestore Academic Evaluation License](LICENSE); see [copyright](COPYRIGHT.md) and [recorded contributors](AUTHORS.md). This is not an open-source release.

## Table of contents

- [Project overview](#project-overview)
- [Key capabilities](#key-capabilities)
- [Technology](#technology)
- [Architecture](#architecture)
- [Restoration request flow](#restoration-request-flow)
- [API and event contracts](#api-and-event-contracts)
- [Screenshots and demo](#screenshots-and-demo)
- [Run locally](#run-locally)
- [Verification and limitations](#verification-and-limitations)
- [Jenkins continuous integration](#jenkins-continuous-integration)
- [Project documentation](#project-documentation)
- [Project and license](#project-and-license)

## Project overview

MedRestore demonstrates how independently deployed services can cooperate around an image-processing job. Users can create an account, upload and manage images, submit restoration jobs, and inspect or download authorized results when a compatible model checkpoint is available.

This is an educational prototype, not a clinical device and not a claim of medical diagnostic performance.

## Key capabilities

- Account registration, login, session refresh and profile management.
- Image upload with validation and private object storage owned by Asset.
- Asynchronous restoration jobs with status, attempts and retry handling.
- Protected image preview and download with ownership and official-result checks.
- A framework-free browser UI built with HTML, CSS and vanilla JavaScript.

## Technology

| Area | Project technology |
| --- | --- |
| Browser interface | Six static HTML pages, native CSS and vanilla JavaScript modules |
| Edge and routing | Nginx HTTPS edge and Spring Cloud Gateway |
| Business backend | Java 21 and Spring Boot: Identity, Asset and Restoration |
| Inference | Python and PyTorch worker; compatible checkpoint supplied separately |
| Databases | PostgreSQL 17 with separate Identity, Asset and Restoration databases |
| Messaging | RabbitMQ for restoration commands and service events |
| Object storage | Private SeaweedFS S3 API, accessed only by Asset |
| Service infrastructure | Eureka Discovery and native Spring Config Server |
| Local orchestration | Docker Compose |
| Continuous integration | Jenkins Pipeline |

## Architecture

![MedRestore architecture](docs/media/MedRestore-Architecture.png)

The browser reaches the application through Nginx and the Gateway. Java business services own separate databases. Asset owns private S3 access. Restoration coordinates jobs and communicates asynchronously with the Python worker through RabbitMQ. The current browser uses HTML, CSS and vanilla JavaScript; `medrestore-classic.html` is a visual reference.

| Component | Responsibility |
| --- | --- |
| Frontend and Nginx | Serve the static browser UI and forward same-origin `/api` requests. |
| API Gateway | Expose approved public routes, verify signed access tokens, and check active sessions with Identity. The current MVP Gateway preserves `/api`. |
| Identity Service | Manage accounts, passwords, sessions, refresh tokens and roles. |
| Asset Service | Validate uploads, enforce ownership, and store source and result images privately. |
| Restoration Service | Manage model selection, jobs, attempts, retries and final result state. |
| Inference worker | Consume jobs, load a separately supplied checkpoint, process an image, and publish an outcome event. |
| Discovery and Config Servers | Provide Eureka registration and native Spring configuration. |
| PostgreSQL | Host three separate logical databases, with credentials scoped to their owning services. |
| RabbitMQ | Carry restoration commands and inference and asset events. |
| SeaweedFS | Provide a private S3-compatible image store owned by Asset. |

## Restoration request flow

1. A user signs in through Identity. The Gateway checks the signed token and active session on protected requests.
2. Asset accepts a source image, stores its metadata in its own database and its bytes in SeaweedFS.
3. Restoration verifies access to the source, creates a job, and records a command in a transactional outbox.
4. RabbitMQ delivers that command to the Python worker. With an available checkpoint, the worker obtains the source from Asset, runs inference, registers the result with Asset, and publishes a success or failure event.
5. Restoration updates the job state. The browser polls the job and the owner can preview or download the result.

The browser has no direct access to PostgreSQL, RabbitMQ, SeaweedFS or private worker routes.

## API and event contracts

Browser requests use the Gateway's public `/api` routes. The repository includes machine-readable OpenAPI contracts for Identity, Asset, Restoration and Inference, plus an AsyncAPI contract for RabbitMQ messages.

- [Contract index](docs/contracts/README.md)
- [OpenAPI contracts](docs/contracts/openapi/README.md)
- [AsyncAPI events](docs/contracts/asyncapi/README.md)
- [Data and event catalogues](docs/design/sprint-02/catalogues/)

The contracts and their local checks do not by themselves establish complete runtime or external specification conformance; see the verification records below.

## Screenshots and demo

Screenshots and a walkthrough will be added here when captured from the project UI.

| Preview | Status |
| --- | --- |
| Login and registration | Screenshot placeholder — pending capture (`docs/media/screenshots/login.png`) |
| Workspace and image upload | Screenshot placeholder — pending capture (`docs/media/screenshots/workspace.png`) |
| Restoration status and result | Screenshot placeholder — pending capture (`docs/media/screenshots/restoration-result.png`) |

**Demo video:** Placeholder — link or video file pending.

## Run locally

### Prerequisites and local configuration

Install Docker with Compose. Copy `.env.example` to an ignored `.env`, set disposable local credentials and paths, and create local JWT and HTTPS keys as described in [local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md). Generate the ignored SeaweedFS S3 configuration with `scripts/Initialize-SeaweedConfig.ps1` before first startup.

### Start the application

The published configuration starts the frontend and Java services with their infrastructure:

```powershell
docker compose up -d --build
```

On first startup, initialize scoped RabbitMQ users with `scripts/Initialize-RabbitMq.ps1` and the private S3 bucket with `scripts/Initialize-SeaweedBucket.ps1`. Confirm service health with `docker compose ps`, then open `https://localhost:8443/login`.

Java images build their JARs inside Docker. The private model checkpoint is not included in this repository. The [inference service](services/inference-service/README.md) contains the worker code, but actual restoration requires a compatible checkpoint and matching model catalogue. No result is simulated when these are absent.

### Optional local dashboards

For a classroom demo with synthetic images, an optional Compose override exposes the Eureka, RabbitMQ and SeaweedFS dashboards on host loopback after the base images have been built:

```powershell
docker compose -f compose.yaml -f compose.demo.yaml up -d --no-build
```

| Dashboard | Local address |
| --- | --- |
| MedRestore | `https://localhost:8443/` |
| Eureka registry | `http://127.0.0.1:8761/` |
| RabbitMQ Management | `http://127.0.0.1:15672/` |
| SeaweedFS filer | `http://127.0.0.1:8888/buckets/` |
| SeaweedFS master | `http://127.0.0.1:9333/` |
| SeaweedFS volume | `http://127.0.0.1:18080/ui/index.html` |

These dashboards are optional and do not start inference. For a real restoration, configure ignored local model paths and add `-f compose.inference.yaml` to the Compose command. RabbitMQ Management requires the local admin account to be initialized. The SeaweedFS filer can change stored files; use synthetic data only. To close the additional dashboard ports, recreate those three containers with the base configuration:

```powershell
docker compose up -d --no-build --no-deps discovery-server rabbitmq seaweedfs
```

## Verification and limitations

The repository records isolated backend and inference tests, frontend JavaScript syntax/API checks and synthetic Gateway/API smoke coverage. There is no automated browser interaction suite, and a full live browser-to-real-checkpoint restoration has not been established. Jenkins checks do not deploy the application or require private model weights.

The private model checkpoint and verified model catalogue remain external requirements for actual inference. Do not treat generated test checkpoints or mocks as real model evidence. This project makes no clinical effectiveness claims.

See [runtime verification records](docs/verification/runtime/), [frontend verification](frontend/VERIFICATION.md), and the [frontend guide](frontend/README.md) for details and limits.

## Jenkins continuous integration

The root [Jenkinsfile](Jenkinsfile) checks that private checkpoint and secret files are not tracked, validates contracts, runs the six-module Java test build and Python inference tests with generated test checkpoints, checks browser JavaScript syntax and API behavior, validates Compose and builds public container images. It does not deploy or require private model weights.

Follow the [portable Jenkins setup guide](docs/runbooks/JENKINS-LOCAL.md) to run the separate `ci/` Compose stack with Docker Desktop or Linux. Jenkins creates the Pipeline from SCM job automatically. The administrator account comes from an ignored local `ci/.env`. The pipeline polls GitHub every two minutes and runs when it detects a new revision; rapid pushes between polls may be grouped. It reports Maven JUnit results without private checkpoints. Jenkins must remain running for polling to detect changes.

The frontend has JavaScript syntax and API unit tests, plus an earlier synthetic Gateway/API smoke test. There is no automated browser interaction suite. The pipeline does not claim end-to-end frontend or real-model coverage until those tests and a disposable Compose lab are added.

## Project documentation

- [MVP execution plan](docs/implementation/MVP-EXECUTION-PLAN.md) — current implementation order and scope.
- [Backend handoff](docs/implementation/BACKEND-HANDOFF.md) — active project scope and decisions.
- [Contracts](docs/contracts/README.md) — REST, events and schemas.
- [Runtime evidence](docs/verification/runtime/) — recorded checks and limits.
- [Local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md) — local credentials and keys.
- [Jenkins setup](docs/runbooks/JENKINS-LOCAL.md) — portable CI instructions.
- [Frontend guide](frontend/README.md) and [frontend verification](frontend/VERIFICATION.md).
- [Design and diagrams](docs/design/README.md).

## Project and license

**MedRestore SAI-2 · EMSI Marrakech · Groupe 1**

Developed by the MedRestore project team in a school context. The current terms for original project materials are in the [MedRestore Academic Evaluation License](LICENSE). Earlier versions published under MIT retain the permissions already granted for those versions. Third-party assets and dependencies retain their own licenses; see [frontend notices](frontend/THIRD-PARTY-NOTICES.md). The team should verify contributor and school rights before publication of these revised terms.
