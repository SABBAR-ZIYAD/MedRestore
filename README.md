# MedRestore SAI-2

*Secure image restoration powered by microservices and deep learning.*

**EMSI Marrakech · Group 1**

## Overview

MedRestore is a web application that allows users to upload noisy images and restore them using DnCNN and LightUNet deep-learning models. It combines a Spring Boot microservice architecture with a Python inference worker to process restoration requests asynchronously.

The project was developed for the Microservices and Deep Learning modules at EMSI Marrakech. It is an academic prototype, not a clinically validated medical device.

## Table of Contents

- [Features](#features)
- [Software Architecture](#software-architecture)
- [Technical Stack](#technical-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Docker Configuration](#docker-configuration)
- [API Documentation](#api-documentation)
- [Usage](#usage)
- [Screenshots & Demo](#screenshots--demo)
- [Testing & Results](#testing--results)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [Team & Contact](#team--contact)
- [License](#license)

## Features

- **User authentication:** Registration, login, profiles and secure session management.
- **Image management:** Upload, preview, download and delete private images.
- **AI restoration:** Automatic DnCNN or manual selection of an available DnCNN/LightUNet model version.
- **Asynchronous processing:** RabbitMQ handles background jobs while the interface remains responsive.
- **Restoration history:** Track job status, retry eligible failures and compare original and restored images.
- **Secure storage:** Private SeaweedFS storage with ownership-based access control.

## Software Architecture

![MedRestore Architecture](docs/media/MedRestore-Architecture.png)

| Component | Responsibility |
| --- | --- |
| Nginx | HTTPS entry point and frontend hosting |
| API Gateway | API routing, JWT and session validation |
| Discovery Server | Eureka service discovery |
| Config Server | Centralized configuration |
| Identity Service | Users, authentication and sessions |
| Asset Service | Image management and private storage |
| Restoration Service | Jobs, models and retry management |
| Inference Service | Deep-learning image restoration |
| RabbitMQ | Asynchronous communication |
| PostgreSQL | Three service-owned logical databases |
| SeaweedFS | S3-compatible image storage |

The services communicate through REST APIs and RabbitMQ. Restoration requests return a job ID without waiting for inference; the Python worker processes the image in the background and publishes the result. See the [architecture and sequence diagrams](docs/design/README.md) for more details.

## Technical Stack

![Java](https://img.shields.io/badge/Java_21-ED8B00?style=for-the-badge&logo=openjdk&logoColor=white)
![Spring Boot](https://img.shields.io/badge/Spring_Boot-6DB33F?style=for-the-badge&logo=springboot&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![RabbitMQ](https://img.shields.io/badge/RabbitMQ-FF6600?style=for-the-badge&logo=rabbitmq&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Nginx](https://img.shields.io/badge/Nginx-009639?style=for-the-badge&logo=nginx&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-D24939?style=for-the-badge&logo=jenkins&logoColor=white)

- **Backend:** Java 21, Spring Boot 4.1.3, Spring Cloud Gateway, Eureka, Spring Config, Spring Security.
- **Deep learning:** Python, PyTorch, DnCNN and LightUNet.
- **Frontend:** HTML, CSS and vanilla JavaScript.
- **Data & messaging:** PostgreSQL 17, SeaweedFS, RabbitMQ.
- **DevOps:** Docker Compose, Nginx, Maven, GitHub Actions and Jenkins.

## Project Structure

```text
MedRestore/
├── frontend/                 # Web interface
├── gateway/                  # API Gateway
├── services/
│   ├── identity-service/      # User management
│   ├── asset-service/         # Image management
│   ├── restoration-service/   # Job orchestration
│   └── inference-service/     # AI worker
├── infrastructure/
│   ├── discovery-server/     # Eureka
│   ├── config-server/        # Spring Cloud Config
│   ├── postgres/             # Database initialization
│   └── rabbitmq/             # Broker configuration
├── config-repo/              # Service configuration
├── scripts/                  # Local setup scripts
├── tests/                    # Smoke tests
├── docs/                     # Reports, diagrams and contracts
├── screenshots/              # Application previews
├── compose.yaml              # Application deployment
├── compose.inference.yaml    # AI worker overlay
├── Jenkinsfile               # CI pipeline
└── pom.xml                   # Maven parent project
```

## Getting Started

### Prerequisites

- Git
- Docker Desktop or Docker Engine with Docker Compose v2
- PowerShell 7 and OpenSSL 3
- Private model checkpoints for real inference

### Installation

1. **Clone the repository**

   ```powershell
   git clone https://github.com/SABBAR-ZIYAD/MedRestore.git
   cd MedRestore
   Copy-Item .env.example .env
   ```

2. **Configure the environment**

   Follow the [local secrets and certificate guide](docs/runbooks/LOCAL-SECRETS-SETUP.md) to generate the signing keys and localhost HTTPS certificate, configure `.env` and trust your local CA.

3. **Initialize the infrastructure and start the application**

   ```powershell
   ./scripts/Test-LocalConfig.ps1 -EnvFile .env
   ./scripts/Initialize-SeaweedConfig.ps1
   docker compose -p medrestore-lab up -d --wait postgres rabbitmq seaweedfs
   ./scripts/Initialize-RabbitMq.ps1
   ./scripts/Initialize-SeaweedBucket.ps1
   docker compose -p medrestore-lab up -d --build
   docker compose -p medrestore-lab ps
   ```

   If SeaweedFS is still starting, wait for its S3 endpoint before rerunning the bucket initialization.

4. **Access MedRestore**

   Open [https://localhost:8443/login](https://localhost:8443/login) after the services are healthy.

5. **Enable AI restoration**

   Obtain the authorized private checkpoints, configure their manifest and register the model versions following the [inference setup guide](services/inference-service/README.md). Then run:

   ```powershell
   docker compose -p medrestore-lab -f compose.yaml -f compose.inference.yaml up -d --build inference-service
   ```

   The base stack runs without model weights, but real restoration requires the worker and registered models.

## Docker Configuration

| File | Purpose |
| --- | --- |
| [compose.yaml](compose.yaml) | Frontend, Java services and infrastructure |
| [compose.inference.yaml](compose.inference.yaml) | Python inference worker with read-only model mounts |
| [compose.demo.yaml](compose.demo.yaml) | Optional local infrastructure dashboards |
| [.env.example](.env.example) | Environment configuration template |

Stop the base application with `docker compose -p medrestore-lab down`. If using the worker, include both Compose files as in step 5. Never commit actual credentials, private keys or model weights.

## API Documentation

The public API is accessed through `https://localhost:8443/api`.

| Endpoint | Description |
| --- | --- |
| `POST /api/auth/login` | Authenticate a user |
| `POST /api/assets` | Upload an image |
| `GET /api/assets` | List owned images |
| `GET /api/models` | Retrieve available models |
| `POST /api/restorations` | Submit a restoration job |
| `GET /api/restorations/{jobId}` | Check job status |
| `GET /api/assets/{id}/download` | Download an authorized image |

Full specifications: [OpenAPI REST contracts](docs/contracts/openapi/README.md) · [AsyncAPI RabbitMQ events](docs/contracts/asyncapi/README.md).

## Usage

1. Create an account and log in.
2. Upload an image to your workspace.
3. Select automatic restoration or a specific model.
4. Submit the restoration and wait for completion.
5. Compare the images and download the result.

## Screenshots & Demo

<table>
  <tr>
    <td><strong>Sign Up</strong><br><img src="screenshots/SignUp.png" alt="Sign up"></td>
    <td><strong>Workspace</strong><br><img src="screenshots/WorkSpace.png" alt="Workspace"></td>
  </tr>
  <tr>
    <td><strong>New Restoration</strong><br><img src="screenshots/NewRestoration.png" alt="New restoration"></td>
    <td><strong>Restoration Result</strong><br><img src="screenshots/RestorationShowCase.png" alt="Restoration result"></td>
  </tr>
</table>

### Demo Video

![MedRestore demo preview](screenshots/VideoPreview.webp)

[Watch the full demo video (MP4)](screenshots/Video.mp4)

## Testing & Results

| Verification | Recorded result |
| --- | --- |
| Gateway API checks | [18 synthetic checks passed](docs/verification/runtime/P07-GATEWAY-MVP.md) |
| Real model integration | [12 configured model choices completed in Firefox](https://github.com/SABBAR-ZIYAD/MedRestore/pull/7) |
| Discovery startup (Java CDS) | [11.10 s → 5.98 s, a 46.1% reduction](https://github.com/SABBAR-ZIYAD/MedRestore/pull/4) |
| Backend CI | [Successful GitHub Actions run](https://github.com/SABBAR-ZIYAD/MedRestore/actions/runs/51852460092) |

[GitHub Actions](.github/workflows/backend-ci.yml) and [Jenkins](Jenkinsfile) provide build and verification pipelines. The model integration results required private checkpoints; they do not establish clinical effectiveness or production scalability.

## Documentation

- [Complete academic report (PDF)](docs/academic-deliverables/Rapport-Complet-MedRestore.pdf)
- [Architecture, UML and BPMN diagrams](docs/academic-deliverables/README.md)
- [API and event contracts](docs/contracts/README.md)
- [Inference service guide](services/inference-service/README.md)
- [Runtime verification records](docs/verification/runtime/)
- [Jenkins setup](docs/runbooks/JENKINS-LOCAL.md)

## Contributing

Create a branch from `main`, commit your changes and submit a pull request. Include relevant tests and keep credentials and private model files outside Git.

## Team & Contact

**EMSI Marrakech — Group 1**

- [Mohammed Lachir](mailto:mohammed.lachir@emsi-edu.ma)
- [Yassine Amjad](mailto:yassine.amjad@emsi-edu.ma)
- [Ziyad Sabbar](mailto:ziyad.sabbar@emsi-edu.ma)

For questions or feedback, open a [GitHub issue](https://github.com/SABBAR-ZIYAD/MedRestore/issues).

## License

This repository is public for academic evaluation. Project materials remain subject to the applicable rights and permissions; third-party components retain their respective licenses. See the [third-party notices](frontend/THIRD-PARTY-NOTICES.md).
