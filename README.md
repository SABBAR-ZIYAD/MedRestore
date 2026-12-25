# MedRestore SAI-2

*Restore images through a secure microservice workflow*

**EMSI Marrakech · Groupe 1**

## Overview

MedRestore is an academic image restoration prototype. Users can create an account, upload and manage images, submit restoration jobs, and inspect or download authorized results when a compatible model checkpoint is available.

The browser interface uses six static HTML pages, native CSS and vanilla JavaScript modules. Java 21/Spring Boot services coordinate private image storage and asynchronous jobs with a Python/PyTorch inference worker.

This is an educational prototype. It is not a clinical device and makes no medical diagnostic or effectiveness claims.

## Why MedRestore SAI-2?

### Secure image handling

Asset validates uploads, enforces ownership, and stores source and result images in private SeaweedFS storage. The browser does not access object storage directly.

### Asynchronous restoration

Restoration records jobs and commands through a transactional outbox. RabbitMQ carries work to the Python inference worker and returns its outcomes.

### Account and session controls

Identity manages accounts, roles, sessions and refresh tokens. The Gateway checks signed access tokens and active sessions on protected requests.

### Traceable job state

Restoration tracks model selection, job status, attempts and retries. A result is available only after the job accepts it as the official result.

### Honest model requirements

Private model checkpoints are not included in the repository. Actual inference requires a compatible checkpoint and matching model catalogue; the application does not simulate a result when they are absent.

### Framework-free interface

The browser app uses HTML, CSS and vanilla JavaScript. `medrestore-classic.html` is a visual reference, not a frontend framework or application dependency.

## Technologies

![Java 21](https://img.shields.io/badge/Java_21-ED8B00?style=for-the-badge&logo=openjdk&logoColor=white)
![Spring Boot](https://img.shields.io/badge/Spring_Boot-6DB33F?style=for-the-badge&logo=springboot&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![PostgreSQL 17](https://img.shields.io/badge/PostgreSQL_17-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white)
![JavaScript](https://img.shields.io/badge/Vanilla_JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Docker Compose](https://img.shields.io/badge/Docker_Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-009639?style=for-the-badge&logo=nginx&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-D24939?style=for-the-badge&logo=jenkins&logoColor=white)

## Software architecture

![MedRestore architecture](docs/media/MedRestore-Architecture.png)

| Component | Role |
| --- | --- |
| `nginx` and browser UI | Serve six static HTML pages and proxy same-origin requests. The UI uses native CSS and vanilla JavaScript. |
| `gateway` | Route approved public requests, verify signed access tokens and check active sessions. The current MVP preserves `/api`. |
| `identity-service` | Accounts, passwords, sessions, refresh tokens and roles. |
| `asset-service` | Upload validation, ownership, image lifecycle and exclusive private S3 access. |
| `restoration-service` | Model selection, jobs, attempts, retries and official result state. |
| Python inference worker | Consume jobs, load a separately supplied checkpoint, process images and publish outcomes. |
| Discovery and Config Servers | Eureka service registration and native Spring configuration. |
| PostgreSQL 17 | Three separate logical databases for Identity, Asset and Restoration, with service-scoped credentials. |
| RabbitMQ | Restoration commands and inference/asset events. |
| SeaweedFS | Private S3-compatible image object storage, accessed only by Asset. |

The browser cannot directly access PostgreSQL, RabbitMQ, SeaweedFS or private worker routes. See the [sequence diagrams](docs/design/sprint-02/SEQUENCE-CATALOGUE.md) for request and event scenarios.

## Table of contents

- [Overview](#overview)
- [Why MedRestore SAI-2?](#why-medrestore-sai-2)
- [Technologies](#technologies)
- [Software architecture](#software-architecture)
- [API documentation](#api-documentation)
- [Screenshots and demo](#screenshots-and-demo)
- [Getting started](#getting-started)
- [Usage](#usage)
- [Verification and limitations](#verification-and-limitations)
- [Jenkins continuous integration](#jenkins-continuous-integration)
- [Documents](#documents)
- [Contact](#contact)
- [License and project rights](#license-and-project-rights)

---

## API documentation

Browser requests go through the Gateway at `https://localhost:8443` in the local setup. The current MVP Gateway preserves the `/api` prefix. The repository contains OpenAPI contracts for Identity, Asset, Restoration and Inference, plus an AsyncAPI contract for RabbitMQ messages.

| Area | Example operations |
| --- | --- |
| Identity | Register/login, refresh/logout, own profile and admin account operations |
| Asset | Upload/list images, preview/download, delete and private worker/reservation operations |
| Restoration | Submit jobs, list models, check job status and retry eligible failures |
| Events | Restoration requests, inference outcomes, terminal job events and asset lifecycle events |

- [Contract index](docs/contracts/README.md)
- [OpenAPI files and operation counts](docs/contracts/openapi/README.md)
- [AsyncAPI event catalogue](docs/contracts/asyncapi/README.md)
- [Detailed REST, event and data catalogues](docs/design/sprint-02/catalogues/)

Local contract checks do not by themselves establish complete runtime or external specification conformance. See [verification records](docs/verification/runtime/).

### Screenshots

Screenshots will be added after capture from the project UI.

#### Login and registration

_Screenshot placeholder — `docs/media/screenshots/login.png`_

#### Workspace and image upload

_Screenshot placeholder — `docs/media/screenshots/workspace.png`_

#### Restoration status and result

_Screenshot placeholder — `docs/media/screenshots/restoration-result.png`_

### Demo video

_Video placeholder — add a project walkthrough link or file after recording._

---

## Getting started

### Prerequisites

- Docker with Compose
- Git to get the code
- A web browser
- Local JWT and HTTPS keys, plus disposable lab credentials

Application services and their runtime dependencies are containerized. The frontend is static HTML/CSS/JavaScript and has no frontend package-manager build step.

### Installation

1. Clone the repository:

   ```bash
   git clone https://github.com/SABBAR-ZIYAD/MedRestore.git
   cd MedRestore
   ```

2. Copy `.env.example` to an ignored local `.env`. Set disposable local values and paths, then create local JWT and HTTPS keys using the [local secrets setup guide](docs/runbooks/LOCAL-SECRETS-SETUP.md). Generate the ignored SeaweedFS configuration before first startup:

   ```powershell
   Copy-Item .env.example .env
   ./scripts/Initialize-SeaweedConfig.ps1
   ```

3. Build and start the application:

   ```powershell
   docker compose up -d --build
   ```

4. On first startup, initialize scoped RabbitMQ users and the private S3 bucket, then check service health:

   ```powershell
   ./scripts/Initialize-RabbitMq.ps1
   ./scripts/Initialize-SeaweedBucket.ps1
   docker compose ps
   ```

5. Open `https://localhost:8443/login`.

The private model checkpoint is not included. Actual restoration requires a compatible checkpoint and matching model catalogue; no result is simulated when these are absent. See the [inference service guide](services/inference-service/README.md).

## Usage

### Open the application

Open `https://localhost:8443/login` and use the account and image workflows available in the browser UI.

### Check containers

```powershell
docker compose ps
```

### View service logs

```powershell
docker compose logs -f gateway identity-service asset-service restoration-service
```

### Optional local dashboards

For a classroom demo with synthetic images, expose the Eureka, RabbitMQ and SeaweedFS dashboards on host loopback:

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

These dashboards are optional and do not start inference. To enable the inference Compose service, configure ignored local model paths and add `-f compose.inference.yaml`. RabbitMQ Management requires the local admin account to be initialized. Use synthetic data only; the SeaweedFS filer can change stored files. To close the dashboard ports, recreate those three containers with the base configuration:

```powershell
docker compose up -d --no-build --no-deps discovery-server rabbitmq seaweedfs
```

## Verification and limitations

The repository records isolated backend and inference tests, frontend JavaScript syntax/API checks and synthetic Gateway/API smoke coverage. There is no automated browser interaction suite, and a full live browser-to-real-checkpoint restoration has not been established. Jenkins checks do not deploy the application or require private model weights.

The private checkpoint and verified model catalogue remain external requirements for actual inference. Generated test checkpoints and mocks are not evidence of real model behavior. MedRestore makes no clinical effectiveness claims.

See [runtime verification records](docs/verification/runtime/), [frontend verification](frontend/VERIFICATION.md) and the [frontend guide](frontend/README.md).

## Jenkins continuous integration

The root [Jenkinsfile](Jenkinsfile) checks that private checkpoint and secret files are not tracked, validates contracts, runs the six-module Java test build and Python inference tests with generated test checkpoints, checks browser JavaScript syntax and API behavior, validates Compose and builds public container images. It does not deploy or require private model weights.

Follow the [portable Jenkins setup guide](docs/runbooks/JENKINS-LOCAL.md) to run the separate `ci/` Compose stack with Docker Desktop or Linux. Jenkins creates the Pipeline from SCM job automatically. Its administrator account comes from an ignored local `ci/.env`. The pipeline polls GitHub every two minutes; rapid pushes between polls may be grouped. It reports Maven JUnit results without private checkpoints. Jenkins must remain running for polling to detect changes.

The frontend has JavaScript syntax and API unit tests, plus an earlier synthetic Gateway/API smoke test. There is no automated browser interaction suite. The pipeline does not claim end-to-end frontend or real-model coverage.

## Documents

| Document | Description |
| --- | --- |
| [MVP execution plan](docs/implementation/MVP-EXECUTION-PLAN.md) | Current implementation order and scope |
| [Backend handoff](docs/implementation/BACKEND-HANDOFF.md) | Active backend scope and decisions |
| [Contracts](docs/contracts/README.md) | REST, events and schemas |
| [Runtime evidence](docs/verification/runtime/) | Recorded checks and limits |
| [Local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md) | Local credentials, keys and certificates |
| [Jenkins setup](docs/runbooks/JENKINS-LOCAL.md) | Portable CI instructions |
| [Frontend guide](frontend/README.md) | UI routes and frontend behavior |
| [Frontend verification](frontend/VERIFICATION.md) | Frontend checks and limitations |
| [Design index](docs/design/README.md) | Design documents and diagrams |

## Contact

For a project question or issue, open a [GitHub issue](https://github.com/SABBAR-ZIYAD/MedRestore/issues). Team member names and supervisor details were not available in the repository information used for this README.

## License and project rights

**MedRestore SAI-2 · EMSI Marrakech · Groupe 1**

The repository is public for academic evaluation and grading. Original student-authored materials are subject to the project’s recorded rights and any permissions granted for earlier releases. Third-party assets and dependencies retain their own licenses; see [frontend notices](frontend/THIRD-PARTY-NOTICES.md). Public visibility alone does not authorize reuse. Confirm current project and school rights before redistributing materials.

---

**MedRestore SAI-2** — Secure image restoration through a Java microservice backend and a Python inference worker.
