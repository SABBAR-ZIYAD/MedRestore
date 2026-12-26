# MedRestore SAI-2

*Restore images through a secure microservice workflow*

**EMSI Marrakech · Groupe 1**

## Overview

MedRestore is an academic image restoration prototype. Users can create an account, upload and manage images, submit restoration jobs, and inspect or download authorized results when a compatible model checkpoint is available.

The browser interface uses six static HTML pages, native CSS and vanilla JavaScript modules. Java 21/Spring Boot services coordinate private image storage and asynchronous jobs with a Python/PyTorch inference worker.

This is an educational prototype. It is not a clinical device and makes no medical diagnostic or effectiveness claims.

## Table of contents

- [Overview](#overview)
- [Software architecture](#software-architecture)
- [Features](#features)
- [Technical stack](#technical-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Docker configuration](#docker-configuration)
- [API documentation](#api-documentation)
- [Screenshots and demo](#screenshots-and-demo)
- [Verification and limitations](#verification-and-limitations)
- [Jenkins continuous integration](#jenkins-continuous-integration)
- [Contributing](#contributing)
- [Documents](#documents)
- [Contact](#contact)
- [License and project rights](#license-and-project-rights)

## Features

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

## Technical stack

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

---

## Project structure

| Path | Contents |
| --- | --- |
| [`frontend/`](frontend/README.md) | Six browser pages, CSS, JavaScript, Nginx image, and UI checks. |
| `gateway/` | Public API routing and session checks. |
| `services/identity-service/` | Accounts, authentication, and sessions. |
| `services/asset-service/` | Image lifecycle and private object storage access. |
| `services/restoration-service/` | Job state, model catalogue, and event processing. |
| [`services/inference-service/`](services/inference-service/README.md) | Inference REST interface, worker, and model loading. |
| `infrastructure/` and `config-repo/` | Supporting services and their configuration. |
| [`docs/`](docs/README.md) | Architecture, contracts, runbooks, and verification records. |
| `Jenkinsfile` and `ci/` | CI pipeline and local Jenkins stack. |

## Getting started

### Prerequisites

- Docker with Compose for the application stack.
- PowerShell for the repository's local initialization scripts.
- OpenSSL 3 for local signing keys and an HTTPS certificate.
- Approved model checkpoints and a matching manifest if you want to run real inference.

### Local setup

1. Clone this repository and enter its root directory. Copy `.env.example` to `.env` with `cp .env.example .env` on Linux or `Copy-Item .env.example .env` in PowerShell. The example values are for a disposable local lab; change them for any other environment.
2. Follow the [local secrets and certificate guide](docs/runbooks/LOCAL-SECRETS-SETUP.md) to create the ignored `secrets/` files and run the configuration preflight.
3. From PowerShell at the repository root, generate the SeaweedFS configuration and start the infrastructure. Initialize the broker users and bucket before starting the application services:

   ```powershell
   ./scripts/Initialize-SeaweedConfig.ps1
   docker compose -p medrestore-lab up -d --wait postgres rabbitmq seaweedfs
   ./scripts/Initialize-RabbitMq.ps1
   ./scripts/Initialize-SeaweedBucket.ps1
   docker compose -p medrestore-lab up -d --build
   docker compose -p medrestore-lab ps
   ```

4. Open `https://localhost:8443/login` after the services are healthy. Trust only the local CA you generated for this lab.

The core stack serves the browser and Java services. For actual restoration, provide approved checkpoint files outside Git, create the private manifest, register matching versions, and start the optional worker as explained in the [inference guide](services/inference-service/README.md). A stack without models can show the UI and account flows but cannot produce a real restored image.

To stop the stack, run `docker compose -p medrestore-lab down`.

## Docker configuration

[`compose.yaml`](compose.yaml) defines the core stack. [`compose.inference.yaml`](compose.inference.yaml) adds the inference worker with read-only mounts for private weights and its manifest. [`compose.demo.yaml`](compose.demo.yaml) exposes selected dashboards on loopback for local demonstrations. The service directories and `frontend/` contain their Dockerfiles.

Local credentials and file paths come from the ignored `.env`; `.env.example` contains disposable example values. Keep checkpoint files, manifests, private keys, and real credentials outside version control.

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

## Screenshots and demo

### Screenshots

#### Sign up

![MedRestore sign-up screen](screenshots/SignUp.png)

#### Workspace

![MedRestore workspace](screenshots/WorkSpace.png)

#### New restoration

![New restoration screen](screenshots/NewRestoration.png)

#### Restoration showcase

![Restoration showcase](screenshots/RestorationShowCase.png)

### Demo video

<p align="center">
  <a href="screenshots/Video.mp4">
    <img src="screenshots/RestorationShowCase.png" alt="Watch the MedRestore demo video" width="800">
  </a>
</p>

<p align="center"><strong><a href="screenshots/Video.mp4">▶ Watch the MedRestore demo (MP4)</a></strong></p>

---

## Verification and limitations

The repository records isolated backend and inference tests, frontend JavaScript syntax/API checks and synthetic Gateway/API smoke coverage. There is no automated browser interaction suite, and a full live browser-to-real-checkpoint restoration has not been established. Jenkins checks do not deploy the application or require private model weights.

The private checkpoint and verified model catalogue remain external requirements for actual inference. Generated test checkpoints and mocks are not evidence of real model behavior. MedRestore makes no clinical effectiveness claims.

See [runtime verification records](docs/verification/runtime/), [frontend verification](frontend/VERIFICATION.md) and the [frontend guide](frontend/README.md).

## Jenkins continuous integration

The root [Jenkinsfile](Jenkinsfile) checks that private checkpoint and secret files are not tracked, validates contracts, runs the six-module Java test build and Python inference tests with generated test checkpoints, checks browser JavaScript syntax and API behavior, validates Compose and builds public container images. It does not deploy or require private model weights.

Follow the [portable Jenkins setup guide](docs/runbooks/JENKINS-LOCAL.md) to run the separate `ci/` Compose stack with Docker Desktop or Linux. Jenkins creates the Pipeline from SCM job automatically. Its administrator account comes from an ignored local `ci/.env`. The pipeline polls GitHub every two minutes; rapid pushes between polls may be grouped. It reports Maven JUnit results without private checkpoints. Jenkins must remain running for polling to detect changes.

The frontend has JavaScript syntax and API unit tests, plus an earlier synthetic Gateway/API smoke test. There is no automated browser interaction suite. The pipeline does not claim end-to-end frontend or real-model coverage.

## Contributing

Open an issue to discuss a change, then work on a branch from `main` and submit a pull request. Include relevant checks and update contracts or runbooks when behavior changes. Do not commit credentials, private model checkpoints, or patient images.

## Documents

| Document | Description |
| --- | --- |
| [Academic deliverables](docs/academic-deliverables/README.md) | Sprint reports, diagrams and catalogues |
| [Contracts](docs/contracts/README.md) | REST, events and schemas |
| [Runtime evidence](docs/verification/runtime/) | Recorded checks and limits |
| [Local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md) | Local credentials, keys and certificates |
| [Jenkins setup](docs/runbooks/JENKINS-LOCAL.md) | Portable CI instructions |
| [Frontend guide](frontend/README.md) | UI routes and frontend behavior |
| [Frontend verification](frontend/VERIFICATION.md) | Frontend checks and limitations |
| [Design index](docs/design/README.md) | Design documents and diagrams |

## Contact

For a project question or issue, contact the team at an EMSI address or open a [GitHub issue](https://github.com/SABBAR-ZIYAD/MedRestore/issues):

- [Yassine Amjad](mailto:yassine.amjad@emsi-edu.ma) — `yassine.amjad@emsi-edu.ma`
- [Ziyad Sabbar](mailto:ziyad.sabbar@emsi-edu.ma) — `ziyad.sabbar@emsi-edu.ma`
- [Mohammed Lachir](mailto:mohammed.lachir@emsi-edu.ma) — `mohammed.lachir@emsi-edu.ma`

## License and project rights

**MedRestore SAI-2 · EMSI Marrakech · Groupe 1**

The repository is public for academic evaluation and grading. Original student-authored materials are subject to the project’s recorded rights and any permissions granted for earlier releases. Third-party assets and dependencies retain their own licenses; see [frontend notices](frontend/THIRD-PARTY-NOTICES.md). Public visibility alone does not authorize reuse. Confirm current project and school rights before redistributing materials.

---

**MedRestore SAI-2** — Secure image restoration through a Java microservice backend and a Python inference worker.
