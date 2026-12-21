# MedRestore Java backend

Greenfield Java 21 backend foundation for MedRestore. This repository has six Spring Boot application scaffolds, private local infrastructure (PostgreSQL, RabbitMQ, SeaweedFS), Eureka/Config integration, Docker Compose packaging and backend CI. The repository also contains an inference worker and a separately developed frontend. See the execution log for the implemented MVP slices and their verification limits.

## Modules

## MVP execution order

This is a one-week school-project MVP. Follow the [MVP execution plan](docs/implementation/MVP-EXECUTION-PLAN.md): complete Identity, then Asset, then Restoration, then Gateway, then integrate the teammate's Python worker, and add Caddy at the end. The repository's broader design documents preserve future requirements, but they do not mean that production-scale hardening is part of this week's deliverable.

| Module | Role | Current state |
|---|---|---|
| `services/identity-service` | Identity and sessions | MVP implementation |
| `services/asset-service` | Image assets | MVP implementation |
| `services/restoration-service` | Restoration jobs | MVP implementation |
| `infrastructure/discovery-server` | Eureka | Live local and Compose registration verified |
| `infrastructure/config-server` | Native Config Server | Native config retrieval verified locally and in Compose |
| `gateway` | Reactive API Gateway | MVP routes and authentication |

## Build on Windows PowerShell

Use a JDK 21 installation. Check `java -version`, `javac -version`, and `.\mvnw.cmd -version` before building; each must use Java 21. On the development machine used for [P02.01H](docs/verification/runtime/P02.01H-REACTOR.md), Maven and `javac` used Java 21 while plain `java` resolved to Java 8. If needed, set `JAVA_HOME` to the JDK 21 directory and prepend its `bin` directory to `PATH` **in the current PowerShell session** before running Java commands. No machine-wide PATH change is required.

From the repository root:

```powershell
.\mvnw.cmd -version
.\mvnw.cmd -B -ntp clean verify
.\mvnw.cmd -B -ntp -pl services/identity-service -am test
```

The Maven wrapper downloads pinned Maven 3.9.14 on first use. The foundation build uses the Boot 4.1.3 and Cloud 2025.1.5 BOMs. It requires Maven Central access for uncached artifacts but does not need Docker or live infrastructure for its current context tests. On non-Windows systems, use `./mvnw`.

## Project guidance and evidence

- [Current backend scope](docs/implementation/BACKEND-HANDOFF.md), [execution guide](docs/implementation/BACKEND-EXECUTION-GUIDE.md), [task tracker](docs/implementation/TASK-TRACKER.md), and [implementation log](docs/implementation/IMPLEMENTATION-LOG.md).
- [Version manifest](docs/decisions/VERSION-MANIFEST.md), [six-module build evidence](docs/verification/runtime/P02.01H-REACTOR.md), [implementation baseline](docs/decisions/IMPLEMENTATION-BASELINE.md), and [active contracts](docs/contracts/README.md).
- [Open issues](docs/decisions/OPEN-ISSUES.md). G00 design validation and full runtime compatibility remain open. The six context tests are foundation evidence, not verification of business requirements or end-to-end behavior.
- [Local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md) explains the empty-value template and preflight check; no actual credentials are tracked.

## Local infrastructure

Copy `.env.example` to ignored `.env` and set strong disposable lab values. See [local secrets setup](docs/runbooks/LOCAL-SECRETS-SETUP.md). PostgreSQL, RabbitMQ and SeaweedFS initialization and tested limits are recorded in the [runtime reports](docs/verification/runtime/). For SeaweedFS, run `scripts/Initialize-SeaweedConfig.ps1` before starting Compose and `scripts/Initialize-SeaweedBucket.ps1` after it starts. RabbitMQ scoped users are initialized by `scripts/Initialize-RabbitMq.ps1`. The Java JARs must be built before Docker image builds.

```powershell
.\mvnw.cmd -B -ntp clean verify
docker compose -p medrestore-lab up -d --build
```

The base profile publishes no host ports. The existing Nginx edge definition is retained as historical foundation work; the MVP edge will use lightweight Caddy after the application services and Gateway are complete. No public API routes have been configured in Gateway yet. [Compose evidence](docs/verification/runtime/P02.07-COMPOSE.md) records the current topology.

Follow [AGENTS.md](AGENTS.md) for project scope and work review. Do not put real credentials, keys, model weights or patient data in this repository.

## Inference worker

The Python [inference service](services/inference-service/README.md) integrates with the Restoration and Asset services through RabbitMQ and internal HTTP. The example configuration uses DnCNN for automatic requests and offers LightUNet for manual requests. The chosen checkpoint determines the processing dimensions; callers do not provide an image size. Checkpoints are supplied separately and are not included in Git or the image.
