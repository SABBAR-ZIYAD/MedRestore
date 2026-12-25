# MedRestore — implementation log

Append one entry per approved substep. This file is the current implementation record; `docs/verification/PROGRESS.md` is the preserved P00.09 snapshot. Never rewrite historical results to look like execution evidence.

## 2026-12-07 — Handoff created (documentation only)

- P00.01–P00.09 local design prepared: five locally complete, four conditional. See P00.09 report and G00; all 66 runtime verification statuses NOT RUN.
- User clarified greenfield: old source code no longer exists. No migration/recovery tasks. DL teammate owns fresh models and real inference deliverables; frontend external. Backend-only Java/infrastructure and integration scope confirmed.
- P02.01 proposed in chat, environment commands supplied, no terminal outputs received. No actual workspace/repo setup or code/test execution asserted. Start substep A, read-only environment audit.
- Handoff preserves two original supplied Markdown files and all previous P00.09 documentation. Added supervised agent instructions, scope supplement, task tracker and guide. Proposed choices needing approval: package group, exact verified pins, standalone TLS edge packaging, mock fixture implementation. No new technical contract or requirement introduced.
- G00 remains OPEN; EC-07/10/13 and dedicated diagram/spec validation pending. External ownership changes recorded in supplement; no old repo access required. Any dependent work with an unresolved applicable gate requires recorded user review/exception.

## 2026-12-07 — P02.01 substeps A–B

- **User approval:** explicit chat approval for P02.01A, followed by explicit approval for P02.01B.
- **A — environment inspection:** workspace confirmed at `Z:\Projects\MedRestore Backend`; no Git repository existed. `javac` 21.0.10, Maven 3.9.14 running on Java 21.0.10, Git 2.53.0, Docker 29.6.2 and Docker Compose 5.3.1 were available; Docker daemon 29.6.2 responded. Plain `java` resolves to Java 8 because Oracle `java8path` precedes JDK 21 on PATH, while `JAVA_HOME`, `javac` and Maven resolve to JDK 21. No environment changes or installations were made.
- **B — repository/layout:** initialized a fresh Git repository on branch `main`; preserved all imported documentation; created the approved empty backend, infrastructure, configuration, test and workflow directories; added root `.gitignore` for Maven/Java output, IDE metadata, local environment files, credentials, runtime data and local analysis output. No Java, Python, frontend, credentials or commit created.
- **Commands/results:** environment/version commands and Docker daemon check exited successfully; `git init -b main` succeeded; 15 approved directories were created or confirmed. Repository had no commits at this point.
- **Tests:** no application tests applicable; no application code exists. Ignore-rule and repository-status verification performed after the documentation update.
- **Open item:** direct `java` PATH resolution should be corrected or explicitly scoped before build tooling relies on it. Exact Spring Boot/Cloud/springdoc versions remain conditional for P02.01C.
- **Next proposed substep:** P02.01C, read-only official compatibility/resolvability research followed by recording exact approved pins; not started.

## Entry template (append below)

```text
Date / task / substep:
User approval reference:
Status / scope:
Files changed:
Commands / actual exit codes:
Tests passed / failed / skipped / not run:
Evidence path / commit if authorized:
Decisions / ADRs / open issues:
Requirement IDs updated (only with actual evidence):
Next proposed task (not started):
```

## 2026-12-11 — P02.01C version research and artifact checks

- **User approval:** user directed step-by-step execution after the proposed P02.01C scope, with review before the next step.
- **Scope:** official Boot/Cloud/springdoc compatibility, local Java/Maven state and Maven Central artifact resolution. No application code, POM, wrapper, install or global PATH change.
- **Files changed:** `docs/decisions/VERSION-MANIFEST.md`, this log and `TASK-TRACKER.md`.
- **Commands/results:** `java -version` = Java 8; `javac -version` = 21.0.10; `mvn -version` = 3.9.14 on Java 21.0.10. Maven `dependency:get` for Boot parent 4.1.3, Cloud BOM 2025.1.5 and springdoc WebMVC UI 3.2.1 direct artifacts: each exit 0. Transitive resolution of Boot WebMVC 4.1.3, springdoc 3.2.1, Cloud Eureka Server 5.0.4, Config 5.0.7 and Gateway WebFlux 5.0.5: each exit 0. Exploratory Eureka 5.0.5: exit 1, artifact absent; corrected against Cloud BOM's Netflix 5.0.4.
- **Tests:** no compilation, six-module effective POM, application tests or startup: no project POM or code exists. EC-13 remains conditional; G00 open. No requirement row marked runtime verified.
- **Evidence:** [version manifest](../decisions/VERSION-MANIFEST.md) includes official source links, selected candidates, commands and limitations. Review the installed Oracle JDK versus baseline Temurin preference when packaging.
- **Next proposed substep:** P02.01D parent POM and Maven wrapper, after user review and separate approval. No work on D started.

## 2026-12-12 — P02.01D Maven parent and wrapper

- **User approval:** explicit instruction to begin coding after review of P02.01C.
- **Scope/files:** added root `pom.xml`, `mvnw`, `mvnw.cmd`, `.mvn/wrapper/maven-wrapper.properties`; updated version manifest, tracker and this log. No service source or module POM created.
- **Decision:** `ma.medrestore:medrestore-parent:0.1.0-SNAPSHOT`, packaging `pom`, Java release 21, Boot 4.1.3 and Cloud 2025.1.5 BOM imports, managed compiler 3.14.1, Surefire 3.5.4 and Boot plugin 4.1.3. The `ma.medrestore` group is the execution guide's suggested group; review before modules. No module declarations until module POMs exist, so the parent remains valid alone.
- **Commands/results:** initial unquoted wrapper generation split `-Dmaven=3.9.14` in PowerShell and exited 1; rerun with quoted arguments exited 0. `.\mvnw.cmd -version` exited 0, Maven 3.9.14 on Java 21.0.10. `.\mvnw.cmd -N -B -ntp help:effective-pom '-Doutput=target/effective-pom.xml'` exited 0. `.\mvnw.cmd -N -B -ntp validate` exited 0.
- **Tests/limits:** parent-only Maven validation, no application compile/test or runtime checks. Plain `java` still resolves Java 8; wrapper uses Java 21 through `JAVA_HOME`. EC-13 and G00 remain open. No requirement runtime status changed.
- **Next proposed substep:** P02.01E, first business module only (Identity), after user review and separate approval.

## 2026-12-12 — P02.01E Identity scaffold

- **User approval:** explicit “next” after P02.01D review; scope limited to first business module.
- **Files:** added `services/identity-service/pom.xml`, `src/main/java/ma/medrestore/identity/IdentityApplication.java`, `src/main/resources/application.yml`, `src/test/java/ma/medrestore/identity/IdentityApplicationTest.java`; registered module in root `pom.xml`; updated tracker and log.
- **Implementation:** minimal Spring Boot 4.1.3 WebMVC application named `identity-service`, with starter test dependency and executable JAR repackaging. No auth, DB, routes, migrations or infrastructure configuration yet. The test verifies the isolated Spring application context starts without those unbuilt dependencies.
- **Command/result:** `.\mvnw.cmd -B -ntp -pl services/identity-service -am clean verify` exited 0. Reactor parent and Identity SUCCESS; one test run, zero failures/errors/skips; JAR repackaged. Compiler used Java release 21.
- **Limit:** Mockito/Byte Buddy emitted dynamic agent warnings during the test; no test failure. Address if future JDK/build policy requires explicit agent setup. No service HTTP startup, runtime integration or contract compliance claimed. Requirement runtime statuses unchanged.
- **Next proposed substep:** P02.01E Asset scaffold only, after user review and separate approval.

## 2026-12-12 — P02.01E Asset scaffold

- **User approval:** explicit “next” after Identity scaffold review; scope limited to Asset module.
- **Files:** added `services/asset-service/pom.xml`, `src/main/java/ma/medrestore/asset/AssetApplication.java`, `src/main/resources/application.yml`, `src/test/java/ma/medrestore/asset/AssetApplicationTest.java`; registered module in root `pom.xml`; updated tracker and log.
- **Implementation:** minimal Spring Boot 4.1.3 WebMVC application named `asset-service`, with starter test dependency and executable JAR repackaging. No asset routes, database, S3, AMQP or migrations yet. Test verifies the isolated Spring context starts.
- **Command/result:** `.\mvnw.cmd -B -ntp -pl services/asset-service -am clean verify` exited 0. Parent and Asset SUCCESS; one test run, zero failures/errors/skips; executable JAR repackaged. Compiler used Java release 21.
- **Limit:** Mockito/Byte Buddy dynamic agent warning also appeared; no test failure. Identity was not rerun by this targeted reactor command. No HTTP startup or contract/runtime verification claimed; requirement statuses unchanged.
- **Next proposed substep:** P02.01E Restoration scaffold only, after user review and separate approval.

## 2026-12-12 — P02.01E Restoration scaffold

- **User approval:** explicit “next” after Asset scaffold review; scope limited to Restoration module.
- **Files:** added `services/restoration-service/pom.xml`, `src/main/java/ma/medrestore/restoration/RestorationApplication.java`, `src/main/resources/application.yml`, `src/test/java/ma/medrestore/restoration/RestorationApplicationTest.java`; registered module in root `pom.xml`; updated tracker and log.
- **Implementation:** minimal Spring Boot 4.1.3 WebMVC application named `restoration-service`, with starter test dependency and executable JAR repackaging. No REST routes, database, RabbitMQ, models, job logic or migrations yet. Test verifies the isolated Spring context starts.
- **Command/result:** `.\mvnw.cmd -B -ntp -pl services/restoration-service -am clean verify` exited 0. Parent and Restoration SUCCESS; one test run, zero failures/errors/skips; executable JAR repackaged. Compiler used Java release 21.
- **Limit:** Mockito/Byte Buddy dynamic agent warning appeared; no test failure. Identity and Asset were not rerun by this targeted command. No HTTP startup or contract/runtime verification claimed; requirement statuses unchanged.
- **Next proposed substep:** P02.01F Discovery Server scaffold only, after user review and separate approval.

## 2026-12-12 — P02.01F Discovery Server scaffold

- **User approval:** explicit “next” after Restoration scaffold review; scope limited to Discovery Server.
- **Files:** added `infrastructure/discovery-server/pom.xml`, `src/main/java/ma/medrestore/discovery/DiscoveryServerApplication.java`, `src/main/resources/application.yml`, `src/test/java/ma/medrestore/discovery/DiscoveryServerApplicationTest.java`; registered module in root `pom.xml`; updated tracker and log.
- **Implementation:** Spring Cloud Netflix Eureka Server with `@EnableEurekaServer`, port 8761, local self-registration and registry fetch disabled. Test loads the Spring context and verifies an `EurekaServerContext` bean; executable JAR repackaging enabled. No client registration or network integration test yet.
- **Commands/results:** first `.\mvnw.cmd -B -ntp -pl infrastructure/discovery-server -am clean verify` exited 1 at test compilation because the test imported `EurekaServerContext` from the wrong package. Inspected resolved Eureka JARs, corrected import to `com.netflix.eureka.EurekaServerContext`, reran the same command: exit 0, one test passed, zero failures/errors/skips; JAR repackaged.
- **Warnings/limits:** context startup logged no Bean Validation provider, development LoadBalancer cache, and Mockito/Byte Buddy dynamic agent warning. These did not fail the scaffold test; production configuration and actual service discovery remain for P02.06. No requirement runtime status changed.
- **Next proposed substep:** P02.01F Config Server scaffold only, after user review and separate approval.

## 2026-12-12 — P02.01F Config Server scaffold

- **User approval:** explicit “next” after Discovery Server scaffold review; scope limited to Config Server.
- **Files:** added `infrastructure/config-server/pom.xml`, `src/main/java/ma/medrestore/config/ConfigServerApplication.java`, `src/main/resources/application.yml`, `src/test/java/ma/medrestore/config/ConfigServerApplicationTest.java`; registered module in root `pom.xml`; updated tracker and log.
- **Implementation:** Spring Cloud Config Server in native filesystem mode on port 8888, using `CONFIG_REPO_PATH` or `config-repo` relative to the process working directory. The empty repository contents and mount/runtime path are to be supplied and verified in P02.06; no secrets added. Test verifies a native `EnvironmentRepository` bean loads. Executable JAR repackaging enabled.
- **Command/result:** `.\mvnw.cmd -B -ntp -pl infrastructure/config-server -am clean verify` exited 0. Parent and Config SUCCESS; one test run, zero failures/errors/skips; executable JAR repackaged. Compiler used Java release 21.
- **Limits:** Mockito/Byte Buddy dynamic agent warning appeared; no failure. No actual config file retrieval, service client integration, or private-network enforcement tested. Other modules were not rerun by this targeted command; requirement statuses unchanged.
- **Next proposed substep:** P02.01G Gateway scaffold only, after user review and separate approval.

## 2026-12-12 — P02.01G Gateway scaffold

- **User approval:** explicit “okay continue” after the five-app foundation review; scope limited to Gateway.
- **Files:** added `gateway/pom.xml`, `src/main/java/ma/medrestore/gateway/GatewayApplication.java`, `src/main/resources/application.yml`, `src/test/java/ma/medrestore/gateway/GatewayApplicationTest.java`; registered module in root `pom.xml`; updated tracker and log.
- **Implementation:** Boot 4.1.3 with BOM-managed Spring Cloud Gateway **WebFlux** starter; no MVC starter, routes, authentication or discovery client yet. Test loads the reactive Gateway context and asserts its route locator returns an empty route list. Executable JAR repackaging enabled.
- **Commands/results:** `.\mvnw.cmd -B -ntp -pl gateway -am clean verify` exited 0; one initial context test passed and JAR repackaged. After strengthening the test to assert zero routes, `.\mvnw.cmd -B -ntp -pl gateway -am test` exited 0; one test passed, zero failures/errors/skips.
- **Warnings/limits:** Hibernate Validator deprecation warning from Gateway route validation and Mockito/Byte Buddy dynamic agent warning appeared. No actual HTTP startup, route authorization or six-module reactor verification claimed; requirement statuses unchanged.
- **Next proposed substep:** P02.01H full six-module reactor verification, effective BOM/dependency inspection and diff review, after user review and separate approval.

## 2026-12-12 — P02.01H full reactor verification

- **User approval:** explicit “continue” after Gateway scaffold review; scope limited to full foundation verification.
- **Files:** added `docs/verification/runtime/P02.01H-REACTOR.md`; updated version manifest, tracker and this log. No Java source changed.
- **Commands/results:** `.\mvnw.cmd -version` exit 0 (Maven 3.9.14, Java 21.0.10); `.\mvnw.cmd -B -ntp clean verify` exit 0 (parent and all six modules SUCCESS, six tests passed, no failures/errors/skips, all six JARs packaged); `help:effective-pom` exit 0; `dependency:tree` exit 0. Gateway WebFlux and business WebMVC direct starters were confirmed from per-module trees.
- **Warnings/limits:** Mockito/Byte Buddy agent warnings persist. All tests are isolated context checks; no service-to-service integration or requirement runtime status verified. EC-13 and G00 remain conditional/open for the larger system. Raw effective POM, dependency trees and Surefire reports are ignored build outputs; concise redacted evidence is in [H report](../verification/runtime/P02.01H-REACTOR.md).
- **Next proposed substep:** P02.01I final setup/evidence documentation and gate review, after user review and separate approval.

## 2026-12-12 — P02.01I foundation setup and evidence review

- **User approval:** explicit “continue” after P02.01H review; scope limited to final P02.01 documentation and gate review.
- **Files:** added root `README.md`; updated `docs/decisions/VERSION-MANIFEST.md`, `docs/decisions/OPEN-ISSUES.md`, `docs/implementation/TASK-TRACKER.md` and this log. No application code or contracts changed.
- **Review:** six module POMs and source/test files remain limited to approved scaffolds. The README lists exact module roles, Java 21/PowerShell wrapper setup, build commands, evidence and limitations. The issue register now marks obsolete legacy-source access superseded and records the verified Java scaffold build without closing EC-13. P02.01 is awaiting user review, not marked DONE.
- **Checks/results:** README local-link check found 11 links and zero missing targets, exit 0; `git diff --check` exit 0. The P02.01H full reactor test evidence remains the applicable build result; no redundant build was run for documentation-only changes. No requirement runtime status changed.
- **Remaining limits:** G00 open, EC-07/10/13 conditional, live integration and business behavior unverified. No Docker topology, credentials, production config or teammate model evidence was created by P02.01.
- **Next proposed substep:** after user reviews P02.01, P02.02 secret/key/certificate setup and `.env.example` planning, one approved increment at a time. Do not start P02.02 as part of this step.

## 2026-12-12 — P02.02 local secrets template and preflight increment

- **User approval:** explicit “next” after P02.01I review. P02.01 marked DONE for its scaffold-only acceptance; this increment begins P02.02.
- **Files:** added `.env.example`, `scripts/Test-LocalConfig.ps1`, `docs/runbooks/LOCAL-SECRETS-SETUP.md`, `docs/verification/runtime/P02.02-LOCAL-CONFIG.md`; extended `.gitignore`; updated root README, tracker and this log. No Java source or real secret material changed.
- **Implementation:** 23 empty configuration names, presence/path preflight that never prints values, and local RSA JWT/local CA/localhost TLS generation instructions. The recipient mapping documents intended secret separation; no actual injection into services exists yet.
- **Checks/results:** empty example rejected with exit 1 and 23 missing names; temporary synthetic config accepted with exit 0 and removed; `.env` and sample key paths ignored by Git. First synthetic run inherited exit 1 despite a pass message; fixed script to explicitly exit 0 and reran. See [evidence](../verification/runtime/P02.02-LOCAL-CONFIG.md).
- **Limits:** OpenSSL unavailable from shell; generation commands, certificate chain/SAN, entropy and app fail-fast tests not run. Current app scaffolds do not consume these variables. P02.02 remains IN PROGRESS pending user review and later service-specific injection/runtime validation. No requirement row marked verified.
- **Next proposed increment:** review this template/preflight, then scope the next P02.02 service configuration validation increment separately. No P02.03 infrastructure changes started.

## 2026-12-12 — P02.02 service-specific Compose injection

- **Authorization:** user explicitly said “Do this now” for the next step.
- **Files:** updated `compose.yaml` to inject owning-service database, broker, S3, service-token, admin and CSRF variables; updated P02.02 evidence and tracker.
- **Checks:** local synthetic lab `.env` passed `docker compose config --quiet`; `.env.example` failed at a missing required password without printing values; preflight correctly still fails for absent JWT/TLS files.
- **Limit:** no placeholder cryptographic material was created. JWT/TLS generation, path checks with real local files, and cryptographic application use remain open. P02.02 is not marked DONE.

## 2026-12-12 — Identity MVP schema and Flyway migration

- **Authorization:** user approved starting Identity Service MVP implementation.
- **Files:** added Identity JDBC/Flyway/PostgreSQL dependencies, native datasource configuration, test exclusions for the scaffold context, and `V1__identity_mvp_schema.sql`; updated tracker and [runtime evidence](../verification/runtime/P03.01-IDENTITY-SCHEMA.md).
- **Implementation:** five Identity tables (`users`, `roles`, `user_roles`, `sessions`, `refresh_tokens`), required uniqueness/check constraints, indexes and idempotent `ROLE_USER`/`ROLE_ADMIN` seed.
- **Checks:** Identity focused Maven test exit 0; package exit 0; Docker image rebuilt; disposable PostgreSQL migration applied successfully; Identity container healthy; table and role queries passed.
- **Compatibility fix:** the first runtime attempt reported Flyway `Unsupported Database: PostgreSQL 17.12`; adding `flyway-database-postgresql` resolved it. No data reset or volume deletion was used.
- **Next single increment:** Identity User model/repository and registration flow. Authentication logic is not yet implemented.

## 2026-12-12 — Identity MVP registration increment

- **Authorization:** user approved the next Identity increment; scope was registration only.
- **Files:** added the Identity user record, JDBC repository, registration request/service and `/api/auth/register` controller; updated the context test to mock the repository while datasource auto-configuration remains disabled; updated tracker and [runtime evidence](../verification/runtime/P03.02-IDENTITY-REGISTRATION.md).
- **Implementation:** trims and lowercases email before application validation, trims full name, enforces the MVP password length in Unicode code points, hashes with Argon2id, assigns `ROLE_USER`, and returns 201 with the public user representation. Duplicate emails return 409.
- **Checks:** focused Maven package/test exit 0; Identity image rebuilt; container healthy; registration through the internal Docker network returned 201 with normalized fields and `ROLE_USER`; duplicate registration returned 409. No password/hash was printed.
- **Limit:** default Spring error JSON is still used for malformed requests; login, JWT/session/refresh/logout, and the remaining problem-details contract are not implemented.
- **Next single increment:** Identity login with JWT issuance, after user review.

## 2026-12-13 — Identity MVP login and access token

- **Authorization:** user said “continue”; scope was the next single Identity login increment.
- **Files:** added login request/response types, credential lookup and session creation, an RS256 signer using the injected private key, login service/controller wiring, private-key Compose mount and Identity configuration; updated the focused test, tracker and runtime evidence.
- **Implementation:** normalizes the login email, checks Argon2id credentials and `ACTIVE` status, creates a seven-day session, and issues a 15-minute RS256 JWT containing issuer, audience, subject, session, roles, issued-at, expiry and JTI claims.
- **Checks:** Maven package/test exit 0; Compose config exit 0; Identity image rebuilt; PostgreSQL was restored as a stopped lab dependency without volume reset; Identity became healthy; valid login returned HTTP 200 with `Cache-Control: no-store` and `expiresIn: 900`.
- **Limit:** refresh/CSRF cookies, refresh rotation, logout, active-session validation and canonical Problem Details are not implemented yet. No token value was recorded in documentation.
- **Next single increment:** refresh-token and CSRF-cookie flow, after user review.

## 2026-12-13 — Identity MVP refresh rotation and CSRF cookies

- **Authorization:** user said “okay go”; scope was refresh rotation and its required login cookies.
- **Files:** added session-bound opaque refresh issuance/rotation and HMAC CSRF service, wired `/api/auth/refresh`, added secure refresh/CSRF cookies and trusted-Origin enforcement, and updated Identity evidence/tracker.
- **Checks:** Maven package/test exit 0; Compose config exit 0; Identity image rebuilt and healthy; login returned both cookies; refresh with matching cookie/header and configured Origin returned 200; untrusted Origin returned 403. Token values were not recorded.
- **Limit:** logout, active-session validation, rate limiting and canonical Problem Details remain.
- **Next single increment:** logout and session revocation, after user review.

## 2026-12-13 — Identity MVP logout and session revocation

- **Authorization:** user said “go”; scope was logout and session revocation.
- **Files:** added `POST /api/auth/logout`, session revocation and refresh-token deletion, cookie clearing, and runtime evidence/tracker updates.
- **Checks:** Maven package/test exit 0; Identity image rebuilt and healthy; logout returned HTTP 204; replaying the refresh token after logout returned HTTP 401.
- **Limit:** JWT signature/session validation at the Gateway and canonical Problem Details remain.
- **Next single increment:** Identity authoritative session validation endpoint, after user review.

## 2026-12-13 — Identity private session validation

- **Authorization:** user said “next”; scope was the private Gateway session-validation endpoint.
- **Files:** added `POST /internal/auth/session/validate`, active-session/role lookup, scoped `X-Service-Token` validation, Compose injection and runtime evidence/tracker updates.
- **Checks:** Maven package/test exit 0; Identity image rebuilt and healthy; valid bearer plus Gateway token returned HTTP 200 with user/session/roles/expiry; wrong service token returned HTTP 403.
- **Limit:** full JWT signature/issuer/audience validation and canonical Problem Details remain before Gateway integration.
- **Next single increment:** complete JWT verification and error handling, after user review.

## 2026-12-13 — Identity MVP scope closed

- **Decision:** Identity is complete for the one-week school-project MVP.
- **Included:** registration, login/JWT, refresh rotation, CSRF cookies, logout/session revocation, private Gateway session validation, JWT verification, profile read/update and standardized errors.
- **Deferred:** admin management, first-admin bootstrap, rate limiting and extensive production hardening.
- **Next service:** Asset Service, because Restoration depends on asset ownership, metadata and storage lifecycle.

## 2026-12-15 — ML-dependent test scope deferred

- **Decision:** skip tests that require the teammate's Python/deep-learning worker or real model artifacts for now.
- **In scope:** backend-owned Asset database, SeaweedFS storage, ownership, reservations, HTTP contracts and synthetic-file tests.
- **Deferred:** worker/model execution and end-to-end inference/result verification until the teammate's artifact is available.

## 2026-12-13 — Identity JWT verification

- **Authorization:** user said “go”; scope was real JWT verification for session validation.
- **Files:** added RSA public-key loading and JWT verification, mounted the public key into Identity, and updated session validation, tests and evidence.
- **Checks:** Maven package/test exit 0; Identity image rebuilt and healthy; valid RS256 JWT returned HTTP 200; a tampered JWT returned HTTP 401.
- **Limit:** canonical Problem Details and Gateway-side validation remain.
- **Next single increment:** standardized Identity Problem Details responses, after user review.

## 2026-12-12 — P02.03 PostgreSQL lab isolation

- **Authorization:** user approved unattended P02.02–P02.05 work and separate pushes, with synthetic disposable lab credentials. P02.02 runtime service injection remains open; PostgreSQL work is independent of it.
- **Files:** added `compose.yaml`, `.gitattributes`, `infrastructure/postgres/init/10-create-databases.sh`, and [runtime evidence](../verification/runtime/P02.03-POSTGRES.md); updated version manifest and tracker.
- **Commands/results:** official `postgres:17.12` image pull exit 0, digest recorded. Compose config exit 0; fresh lab container creation/start exit 0. Three own-DB TCP connections succeeded; six cross-DB connections were denied. Restart exit 0 and all three own-DB connections succeeded after restart. No host port published.
- **Limits:** local `.env` contains four randomly generated synthetic passwords and is ignored; no values printed/committed. Named volume retained, not reset or deleted. No Flyway or service startup evidence. G00/EC-13 application-level work remains open.

## 2026-12-12 — P02.04 RabbitMQ broker lab

- **Authorization:** user approved unattended work and separate pushes through P02.08.
- **Files:** extended `compose.yaml`; added broker configuration/definitions and idempotent user setup + synthetic smoke scripts; updated version manifest, tracker and [runtime evidence](../verification/runtime/P02.04-RABBITMQ.md).
- **Results:** official RabbitMQ 4.3.8 image pinned by digest; fresh project imported two exchanges, four queues and nine bindings. Four users were initialized from ignored lab `.env`, with queue and routing permissions. Eight persistent-message routes passed; unroutable publish reported; three rejected deliveries reached DLQ; restart retained users and topology.
- **Correction:** observed `x-delivery-limit=3` causes DLQ after four rejects, so committed fresh definition uses `2`. Existing first lab queue keeps old argument and must not be presented as corrected.
- **Limits:** management API was used for smoke tests; AMQP confirms, returns, manual ACK and scoped client authorization remain unverified. No volume deleted. EC-07 remains partly open.

## 2026-12-12 — P02.05 SeaweedFS private S3 lab

- **Authorization:** user's unattended approval through P02.08 includes this increment and separate push.
- **Files:** added private `storage` network, pinned SeaweedFS service/volume, ignored credential generation and idempotent private-bucket init scripts; updated tracker, manifest and [runtime evidence](../verification/runtime/P02.05-SEAWEEDFS.md).
- **Results:** official 4.57 image pulled and started; authenticated bucket create/put/get/delete passed; wrong and anonymous reads returned 403; a different bucket creation was denied; object persisted across restart; deleted object returned 404. Compose config exit 0 and no host port published.
- **Limits:** Java AWS SDK integration and app-level ownership remain later work. Local credentials and test files stayed ignored; no volume deleted.

## 2026-12-12 — P02.06 live Discovery and Config increment

- **Authorization:** user approved unattended work and separate pushes through P02.08.
- **Files:** added five nonsecret native config files, Config/Eureka clients to four Java modules, strict imports, isolated test configs; updated tracker and [live evidence](../verification/runtime/P02.06-CLOUD.md).
- **Results:** first reactor exit 1 correctly exposed missing Config Server in old context tests. After test isolation, full clean verify exit 0 with six passing tests. Packaged Config Server returned two property sources for all four clients; Eureka listed all four UP on ports 8080–8083. A client pointed to unavailable Config Server exited 1. Six test processes were stopped.
- **Limits:** service secret injection and missing-key fail-fast from P02.02 remain open; Compose container networking/mounts follow in P02.07. No business endpoints or requirements claimed.

## 2026-12-12 — P02.07 private Compose runtime and Nginx definition

- **Authorization:** user approved unattended work and separate pushes through P02.08, including standalone Nginx.
- **Files:** six separate Java Dockerfiles, five-network Compose topology, read-only native config mount and Nginx edge profile/config; updated tracker and [runtime evidence](../verification/runtime/P02.07-COMPOSE.md).
- **Results:** pinned Temurin and Nginx image pulls succeeded. Compose config exit 0, six Java image builds exit 0, nine backend containers started. All four Java clients registered UP through container DNS and fetched mounted native config. No host ports published in base profile.
- **Limits:** no TLS cert/key generated: automatic approval review blocked the earlier local OpenSSL test without a detailed reason. Nginx syntax/runtime and HTTPS were not tested. Java/S3 healthchecks, app credential injection and full-system integration remain open.
- **Readiness follow-up:** added Actuator to all six Java applications and Compose readiness probes. Maven clean verify exit 0; six images rebuilt; after one expected startup-failure probe cycle, all six Java containers reported healthy, as did PostgreSQL and RabbitMQ. SeaweedFS healthcheck and Nginx TLS runtime remain open.

## 2026-12-12 — P02.08 backend CI setup

- **Authorization:** user approved unattended work and separate pushes through P02.08.
- **Files:** added backend GitHub Actions workflow, updated README, tracker and [local CI evidence](../verification/runtime/P02.08-CI.md).
- **Local checks:** six-module Maven clean verify exit 0; both custom contract validators exit 0 (22 edge cases); Compose config exit 0; six Java image builds exit 0. No formal OpenAPI/AsyncAPI validator run.
- **Limit:** first GitHub Actions run was pending at documentation time; clean-clone CI evidence and full G00/G02 gates are not claimed.
- **GitHub follow-up:** first run on `d8bef38` failed because `mvnw` lacked executable Git mode (exit 126). Separate commit `0dd67e8` set mode `100755`. Rerun `48912744532` succeeded across contracts, Maven/tests, Compose config and all six Java image builds. [Evidence](../verification/runtime/P02.08-CI.md). P02.08 backend CI foundation marked DONE; formal spec validation and full G00/G02 remain open.

## 2026-12-12 — P02.04 real AMQP follow-up

- **Authorization:** remains within user's approved unattended P02.04 scope.
- **Files:** added isolated Pika AMQP smoke test and pinned transient test image/helper; updated [broker evidence](../verification/runtime/P02.04-RABBITMQ.md) and tracker.
- **Results:** test image built after initial private-network pip failure; AMQP smoke exit 0. Persistent publish with confirm, mandatory unroutable return, manual ACK, three rejects to DLQ, and two scoped permission denials passed on fresh broker.
- **Limit:** original `medrestore-lab` queues retain the older delivery limit. No queue or volume was deleted; migration remains explicit before app messaging. Java client/outbox and worker behavior remain later tasks.

## 2026-12-15 — P04 Asset MVP continuation

- **Scope:** continue Asset Service through real SeaweedFS upload/download, scoped reservation/content/result endpoints, basic deletion lifecycle and image processing. Python model tests skipped per user instruction.
- **Changes:** Flyway V2 adds immutable job/attempt result identity; separate Restoration and Inference credentials; reservation and result registration guards; source metadata endpoint; original/result image decoding and metadata-free encoding; deletion worker; official Restoration result authority client, which fails closed while Restoration is incomplete.
- **Runtime evidence:** [P04 Asset checkpoint](../verification/runtime/P04-ASSET-MVP.md). Synthetic upload/download, register/replay, paged list, idempotent reservation and deletion paths were exercised in the local Compose lab. Wrong internal/Gateway token was denied. Deleted asset reads now return 404 instead of 500. S3 absence is checked before DELETED.
- **Build:** final Asset reactor `verify` exited 0; four tests passed (three image processing tests plus context startup). No Git push in this increment, per user's latest preference.
- **Open at this checkpoint:** official result download depended on Restoration authorization; retention/events and broader tests were addressed further below. Gateway session checks remain separate work. Asset Service is not marked fully complete.
- **Lifecycle follow-up:** V3 added deletion reasons and the Asset outbox. RabbitMQ publisher uses persistent mandatory messages and positive confirms before marking rows published. A real synthetic deletion reached `restoration.events`; synthetic terminal failure released a reservation and extended temporary expiry. Final Maven `verify` exited 0 with five tests. The broker outage stop/restart test was rejected by automatic approval review without a detailed reason, so outage recovery remains unverified. Result-only public deletion is guarded by the official-result authority client and awaits the Restoration endpoint for a live test.

## 2026-12-15 — P05 Restoration Service MVP

- **Scope:** implement the one-week school MVP's Restoration service after the Asset slice, using only synthetic images and lab-only model version fixtures. No Python training, real model or frontend work.
- **Files:** added Flyway V1 four-table schema, JWT/Gateway guards, Asset reservation client, job/model/official-result APIs, transactional job and attempt state machine, durable RabbitMQ outbox publisher/consumer and timeout recovery; updated Compose and Config Server settings.
- **Evidence:** [P05 Restoration MVP checkpoint](../verification/runtime/P05-RESTORATION-MVP.md). Synthetic backend happy path reached official result download 200. Ownership, duplicate/stale events, three transient attempts, manual retry, permanent failure and timeout recovery were exercised in the disposable lab.
- **Limit:** teammate worker and verified model artifacts remain external; the lab-only `synthetic-mvp-fixture` rows are not a release seed. Broader contract/concurrency/broker outage testing remains open. No push performed per user's preference.
- **CI-style local follow-up:** repository-wide `mvnw.cmd -B -ntp clean verify` exited 0; parent and all six Java applications SUCCESS. Both local design contract validators and Compose edge-profile config exited 0. Restoration image rebuilt and healthy; a fresh temporary AUTOMATIC submission and terminal failure passed against the current container.
- **Lab fixture closeout:** both synthetic model version rows were disabled after the smoke tests; `/api/models` returned an empty list. Seven synthetic commands remain in the disposable `inference.jobs` queue and must be isolated or drained before connecting the teammate's real worker.

## 2026-12-16 — P07 Gateway MVP and frontend browser edge

- **Scope:** implement the Gateway so the six-page frontend reaches the three Java business services through the same-origin HTTPS `/api` path; leave real inference to the teammate.
- **Changes:** added three Eureka-backed routes, exact method/path allowlist, RS256/JWT and active Identity session validation, role matching and scoped downstream service token. Gateway keeps `/api` because current controllers require it, despite older StripPrefix design wording. Changed the Compose edge network to permit loopback host ingress and mounted Gateway's JWT public key. Stable Docker service hostnames prevent stale container-ID routes after restarts.
- **Lab fixes:** adjusted ignored local trusted origin to the HTTPS frontend origin; increased SeaweedFS volume capacity without deleting data; restored RabbitMQ scoped users through the existing initialization script using ignored local credentials. No secret values were printed or committed.
- **Evidence:** [P07 Gateway MVP](../verification/runtime/P07-GATEWAY-MVP.md). Gateway Maven package/tests and Compose config passed; 18 synthetic HTTPS checks passed, including register/login, all three service read paths, temporary PNG upload, private image access, refresh, logout and revoked-session rejection.
- **Limits:** no verified available model or Python worker. Full restoration result flow and broader Gateway failure matrix remain open; current lab contains prior synthetic inference commands that must not be given to the real worker.


## 2026-12-20 — Model-sized inference results

- **Scope:** use each selected checkpoint's recorded image size for worker preprocessing and output, and permit Asset to store model-sized grayscale PNG results. Callers do not provide image dimensions.
- **Changes:** checkpoint metadata validation, REST and worker preprocessing and output checks, Asset image validation and actual dimension persistence, V4 constraint migration, and the Asset API contract. Existing image limits remain in force.
- **Evidence:** Python inference-service tests passed 13; the Asset Maven reactor passed 5 tests with Java 21; 23 contract schema checks passed. Real DnCNN and LightUNet 224-pixel checkpoints produced 224×224 grayscale PNGs. All 74 checkpoint files had supported size metadata. In a disposable PostgreSQL 16 container, migrations V1–V4 applied and a 224×224 result row was accepted. A RabbitMQ 3.13 smoke test ran a real 224×224 DnCNN checkpoint and registered its result with a simulated Asset endpoint.
- **Limits:** no end-to-end execution against the full backend; broker and checkpoint selection need production-like verification. These tests do not establish which checkpoints are universally best.

## 2026-12-20 — Default model clarification

- **Decision:** use DnCNN as the automatic default and allow a user to choose DnCNN or LightUNet in manual mode. Existing Restoration controller and model lookup implement this policy.
- **Limit:** a verified DnCNN version still needs to be registered as available and default in Restoration, and matching versions must be configured in the worker manifest. No runtime model seeding or full integration was performed in this clarification.

## 2026-12-20 — Inference model configuration and isolated integration

- **Scope:** example 224×224 DnCNN default and manual LightUNet, verified manifest, repeatable registration SQL and private Compose overlay. The weights remain outside Git and the image.
- **Selection:** fixed learning rate, 100 epochs, PneumoniaMNIST; DnCNN seed 2 and LightUNet seed 1 have the lowest validation loss among their architecture's three seeds in that study. This is a dataset-specific starting configuration, not a universal winner.
- **Evidence:** manifest verified against both local checkpoints and their hashes; CPU-only inference image built; base plus inference Compose configuration validated. Registry SQL tested against disposable PostgreSQL 16 for idempotence and refusal of conflicting available versions. In a disposable lab, synthetic image upload and restoration completed with both automatic DnCNN and manual LightUNet; each official result downloaded as 224×224 grayscale PNG. The lab used the real Asset, Restoration, model worker, RabbitMQ 3.13 and SeaweedFS with temporary storage. Gateway and Identity were bypassed with a lab-signed token.
- **Limits:** no user deployment or production database registration was performed; local secrets and infrastructure must be configured. RabbitMQ 4.3 delivery-limit behavior, full authentication/Gateway flow and long-running reliability remain unverified.

## 2026-12-24 — P02.02 disposable local example values

- **Scope:** Populate the existing environment example with public disposable lab values and document the remaining setup.
- **Checks:** `docker compose --env-file .env.example config --quiet` exited 0; `git diff --check` exited 0.
- **Limits:** Compose interpolation does not validate key files, initialize RabbitMQ or SeaweedFS, or establish service readiness. The example credentials are public and unsuitable outside disposable local labs. PowerShell preflight was not run because `pwsh` was unavailable.

## P02.07 — Preserve the published port on the login redirect

- **Change:** The Nginx root redirect returns `Location: /login` so the browser retains the original HTTPS host and port.
- **Evidence:** Compose validation, the Nginx-only image build, and `nginx -t` exited 0. Both `https://localhost:8443/` and `https://127.0.0.1:8443/` returned 302 with the relative location and 200 after following it with the local CA. Only the Nginx container was replaced.

## P02.07 — Local demo dashboards

- **Change:** The optional `compose.demo.yaml` publishes Eureka, RabbitMQ Management, and the SeaweedFS filer, master and volume UIs on loopback. Its bridge permits host port publishing because the existing service networks are internal. The dashboard containers retain their original networks.
- **Evidence:** Both Compose configurations validated. The existing images and volumes started with the override. Docker reported all five added bindings on `127.0.0.1`, and every dashboard URL returned HTTP 200 with HTML. The base configuration still publishes only Nginx on 8443.
- **Limit:** The RabbitMQ login page responded before the local admin account was initialized. Use only synthetic files with the demo filer UI.

## P02.04 — Initialize the local RabbitMQ dashboard account

- **Change:** Created the existing Compose-configured administrator in the running local broker and granted access to the `medrestore` vhost.
- **Evidence:** Authenticated requests to `/api/whoami` and `/api/queues/medrestore` succeeded. Four queues were visible. RabbitMQ was not restarted, and application accounts were outside this step.

## P02.06 — Discovery image startup pilot

- **Scope:** Discovery only. The image extracts the Spring Boot JAR and generates a Java 21 Class Data Sharing archive with networking disabled. Training and runtime use the same pinned JRE.
- **Build:** `docker build --progress=plain -f infrastructure/discovery-server/Dockerfile -t medrestore/discovery-server:cds-pilot .` exited 0. The Maven package layer came from BuildKit's cache.
- **Runtime:** Three interleaved starts each of the existing image, the extracted JAR without the application archive, and the CDS image. Each run used a disposable container with networking disabled. All nine returned `UP` from `/actuator/health/readiness` and a valid response from `/eureka/apps`. JVM logging confirmed the application archive opened in all three CDS runs. A separate smoke run passed using the default image entrypoint and environment.
- **Medians:** Existing image, 11.10 s to readiness and 38.20 CPU-seconds. Extracted JAR, 7.99 s and 27.42 CPU-seconds. CDS, 5.98 s and 21.13 CPU-seconds. CPU was sampled from the container's cgroup at readiness. Docker image size increased from 598.8 MB to 684.7 MB.
- **Limits:** Single-service results on the local host. No evidence for full-stack startup, idle CPU, or other Java services. No gate or requirement status changed.
