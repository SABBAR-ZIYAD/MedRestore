# MedRestore

MedRestore is an academic image restoration application built as a small microservice system. It combines a Java 21/Spring Boot backend, a browser frontend, private object storage, asynchronous messaging, and a Python inference worker. The project demonstrates how independently deployed services can cooperate around an image-processing job.

## Architecture

<img width="1002" height="882" alt="image" src="https://github.com/user-attachments/assets/4242b473-2273-426b-905b-8e8f8da80a29" />


| Component | Responsibility |
| --- | --- |
| Frontend and Nginx | Serve the browser UI and forward same-origin `/api` requests. |
| API Gateway | Expose approved public routes, verify signed access tokens, and check active sessions with Identity. |
| Identity Service | Manage accounts, passwords, sessions, refresh tokens, and roles. |
| Asset Service | Validate uploads, enforce ownership, and store source and result images privately. |
| Restoration Service | Manage model selection, jobs, attempts, retries, and final result state. |
| Inference worker | Consume jobs, load a separately supplied checkpoint, process an image, and publish a result event. |
| Discovery and Config Servers | Provide Eureka registration and native Spring configuration. |
| PostgreSQL | Host three separate logical databases, with credentials scoped to their owning services. |
| RabbitMQ | Carry restoration commands and inference and asset events. |
| SeaweedFS | Provide a private S3-compatible image store owned by Asset. |

## A restoration request

1. A user signs in through Identity. The Gateway checks the signed token and active session on protected requests.
2. Asset accepts a source image, stores its metadata in its own database and its bytes in SeaweedFS.
3. Restoration verifies access to the source, creates a job, and records a command in a transactional outbox.
4. RabbitMQ delivers that command to the Python worker. With an available checkpoint, the worker obtains the source from Asset, runs inference, registers the result with Asset, and publishes a success or failure event.
5. Restoration updates the job state. The browser polls the job and the owner can preview or download the result.

The services keep their own data boundaries; the browser has no direct access to PostgreSQL, RabbitMQ, SeaweedFS, or private worker routes. See [the MVP execution plan](docs/implementation/MVP-EXECUTION-PLAN.md), [API contracts](docs/contracts/README.md), and [runtime evidence](docs/verification/runtime/) for implementation details and verification limits.

## Running the application

Install Docker with Compose. Run `cp .env.example .env` to copy the public example credentials into an ignored local file. These values are for disposable labs only; replace them for any other use. Create local JWT and HTTPS keys as described in [local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md). Generate the ignored SeaweedFS S3 configuration with `scripts/Initialize-SeaweedConfig.ps1` before the first startup. The published configuration starts the frontend and Java services with their infrastructure:

```powershell
docker compose up -d --build
```

On first startup, initialize scoped RabbitMQ users with `scripts/Initialize-RabbitMq.ps1` and the private S3 bucket with `scripts/Initialize-SeaweedBucket.ps1`, then confirm service health with `docker compose ps`. Open `https://localhost:8443/login`. Java images build their JARs inside Docker. The private model checkpoint is not included in this repository. The [inference service](services/inference-service/README.md) contains the model and worker code, but actual restoration requires a compatible checkpoint and a matching model catalogue; no result is simulated when these are absent.

For a classroom demo with synthetic images, an optional Compose override exposes the Eureka, RabbitMQ and SeaweedFS dashboards on the host loopback interface after the base images have been built:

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

These dashboards are optional and do not start inference. For a real restoration, configure the ignored local model paths and add `-f compose.inference.yaml` to the Compose command. RabbitMQ Management requires the local admin account to be initialized. The SeaweedFS filer can change stored files; use synthetic data only. To close the additional dashboard ports, recreate those three containers with the base configuration: `docker compose up -d --no-build --no-deps discovery-server rabbitmq seaweedfs`.

The project is an educational prototype. It is not a clinical device or a claim of medical diagnostic performance. The current verification record distinguishes isolated backend and inference tests from a full live browser-to-model test.

## Jenkins continuous integration

The root [Jenkinsfile](Jenkinsfile) checks that private checkpoint and secret files are not tracked, validates the contracts, runs the six-module Java test build and the Python inference tests with generated test checkpoints, checks browser JavaScript syntax and API behavior, validates Compose, and builds the public container images. It does not deploy or require private model weights.

Follow the [portable Jenkins setup guide](docs/runbooks/JENKINS-LOCAL.md) to run the separate `ci/` Compose stack with Docker Desktop or Linux. Jenkins creates the Pipeline from SCM job automatically. The administrator account comes from an ignored local `ci/.env`. The pipeline polls GitHub every two minutes and runs when it detects a new revision; rapid pushes between polls may be grouped. It reports Maven JUnit results without needing private checkpoints. Jenkins must remain running for polling to detect changes.

The frontend now has JavaScript syntax and API unit tests, plus an earlier synthetic Gateway/API smoke test. There is no automated browser interaction suite. The pipeline does not claim end-to-end frontend or real-model coverage until those tests and a disposable Compose lab are added.

## Project and rights

MedRestore was developed by students as a school project. This repository is public to allow academic evaluation and grading. The original student-authored materials are all rights reserved; public visibility does not itself authorize reuse for other purposes, subject to applicable law, GitHub's terms, and permissions previously granted. Third-party assets and dependencies retain their own licenses; see [frontend notices](frontend/THIRD-PARTY-NOTICES.md).
