# Version manifest — P02.01C

**Status:** Java foundation versions pinned in the root parent POM and Maven wrapper; six-module scaffold build verified on this machine. Runtime integration and full EC-13 remain unverified. Java target is 21.

| Component | Java foundation version | Evidence |
|---|---|---|
| Java | 21 | `javac -version`: 21.0.10; `mvn -version`: Oracle Java 21.0.10. Plain `java -version` resolves Oracle Java 8 (`java8path` earlier on PATH). Scope `JAVA_HOME`/PATH to JDK 21 for Java commands; do not change the global environment without review. The design names Temurin, but the installed JDK is Oracle; vendor alignment remains a packaging choice. |
| Maven | Installed and wrapper-pinned 3.9.14 | `mvn -version` and `.\mvnw.cmd -version` report 3.9.14 on Java 21. The generated wrapper plugin version is 3.3.4, `only-script`; wrapper distribution URL is pinned to Maven Central. Boot 4.1 requires Maven 3.6.3 or later. |
| Spring Boot | 4.1.3 | [Official release](https://spring.io/blog/2026/11/20/spring-boot-4-1-3-available-now/); [Boot 4.1 requirements](https://docs.spring.io/spring-boot/4.1/system-requirements.html). Parent POM resolved from Maven Central, exit 0; `spring-boot-starter-webmvc:4.1.3` plus transitives resolved, exit 0. |
| Spring Cloud | 2025.1.5 | [Official release](https://spring.io/blog/2026/11/20/spring-cloud-2025-1-5-has-been-released/) states compatibility with Boot 4.0.x and 4.1.x. BOM resolved, exit 0. Locally resolved BOM manages Netflix 5.0.4, Config 5.0.7 and Gateway 5.0.5. Their relevant starters plus transitives resolved, exit 0. Use BOM-managed starter versions rather than hardcoding them. |
| springdoc OpenAPI | 3.2.1 | [Official compatibility information](https://springdoc.org/index.html) states 3.2.1 runs on Boot 4.1. WebMVC UI starter resolved directly and with transitives, exit 0. Runtime OpenAPI generation remains untested. |
| PostgreSQL | 17.12, official image digest `sha256:97fb53376be3e4fb1a8a61421daa69dcc3bf2fa39bda3259f5245f9a455af1a9` | [Official release](https://www.postgresql.org/docs/17/release-17-12.html); image pull and three-database isolation/restart smoke passed on local Docker amd64. [Evidence](../verification/runtime/P02.03-POSTGRES.md). Not an application migration test. |
| RabbitMQ | 4.3.8-management, official image digest `sha256:232bd41fe23db3dc49f27eb78b978d67e0a1dfd05375a1334a2093df44fee701` | [Release information](https://www.rabbitmq.com/release-information), [definitions import](https://www.rabbitmq.com/docs/definitions); local image pull, topology, routing and three-rejection DLQ smoke passed in a fresh lab. [Evidence](../verification/runtime/P02.04-RABBITMQ.md). AMQP publisher confirms and client authorization remain unverified. |

## Checks and limits

- P02.01H: [six-module reactor evidence](../verification/runtime/P02.01H-REACTOR.md) records wrapper `clean verify` exit 0, six passing context tests, effective POM and per-module dependency tree exits 0. Boot 4.1.3/Cloud 2025.1.5 BOM-managed starters resolved together. No live HTTP, database, RabbitMQ, S3 or deployment compatibility evidence yet.

- P02.01D: root `pom.xml` imports Boot 4.1.3 and Cloud 2025.1.5 BOMs, sets Java release 21, and manages compiler, Surefire and Boot plugin versions. The wrapper 3.9.14 ran `-version`, parent-only `help:effective-pom`, and parent-only `validate`, each exit 0. At that step no module POMs existed; module declarations and full reactor verification were completed in later increments.

- All Maven `dependency:get` checks ran from the repository root with no project POM, using Maven 3.9.14 on Java 21. The three parent/BOM/springdoc artifact checks (`-Dtransitive=false`) returned exit 0. Boot WebMVC, springdoc WebMVC UI, Netflix Eureka Server 5.0.4, Config 5.0.7 and Gateway WebFlux 5.0.5 transitive resolution checks returned exit 0.
- An exploratory request for Eureka Server **5.0.5** returned exit 1 (`artifact absent`). The actual Cloud BOM specifies Netflix **5.0.4**, which resolved. A Config 5.0.5 artifact also resolved, but the BOM specifies **5.0.7**. Neither exploratory version is selected as an explicit starter pin.
- The P02.01C artifact checks established release-line compatibility and local Maven Central resolvability. Later P02.01H evidence established an effective project POM and six-module scaffold build, but not a live Spring Cloud compatibility verifier result, Eureka/Config/Gateway integration, or springdoc runtime output. EC-13 and G00 remain open until applicable later evidence is recorded.
- Spring Boot 4.2.0 and Cloud 2026.0.0 are also available as of this check, but the documented 4.1.3/2025.1.5 line is compatible and was retained to avoid an unneeded baseline change.
