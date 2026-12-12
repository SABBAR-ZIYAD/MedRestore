# MedRestore Java backend

Greenfield Java 21 backend foundation for MedRestore. This repository currently has six Spring Boot application scaffolds and the project design/contracts. Business APIs, persistence, messaging, storage and deployment are later tasks; the external inference worker and frontend are owned by other workstreams.

## Modules

| Module | Role | Current state |
|---|---|---|
| `services/identity-service` | Identity and sessions | WebMVC context scaffold only |
| `services/asset-service` | Image assets | WebMVC context scaffold only |
| `services/restoration-service` | Restoration jobs | WebMVC context scaffold only |
| `infrastructure/discovery-server` | Eureka | Standalone server context scaffold |
| `infrastructure/config-server` | Native Config Server | Server context scaffold; no configuration files served/tested yet |
| `gateway` | Reactive API Gateway | WebFlux context scaffold; zero routes |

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

Follow [AGENTS.md](AGENTS.md) for supervised, one-step-at-a-time development. Do not put real credentials, keys, model weights or patient data in this repository.
