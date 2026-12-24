# Portable Jenkins for MedRestore

The same Dockerized Jenkins controller runs with Docker Desktop's Debian WSL integration or on a Linux teammate's machine. It has a separate Compose project under [`ci/`](../../ci/) and does not become part of the application stack.

## Start

1. Install Docker and Compose. On Windows, enable Docker Desktop → Settings → Resources → WSL Integration → Debian. Check `docker info` inside Debian.
2. Copy `ci/.env.example` to `ci/.env`. Set `JENKINS_ADMIN_USER` and `JENKINS_ADMIN_PASSWORD` locally. `ci/.env` is ignored by Git and excluded from the Jenkins image build context. On Linux or WSL, set `DOCKER_GID` to the output of `stat -c %g /var/run/docker.sock` so Jenkins can use the Docker engine.
3. From the `ci` directory, run `docker compose up -d --build`. Open `http://localhost:18081/` in Firefox. The Compose volume preserves Jenkins jobs and settings across restarts.
4. Create a **Pipeline from SCM** job: repository `https://github.com/SABBAR-ZIYAD/MedRestore-backend.git`, branch `*/main`, script path `Jenkinsfile`. Run it once to activate SCM polling.

The administrator account is configured from the local `ci/.env` through Jenkins Configuration as Code. Do not add that file to Git. Jenkins is bound to loopback; the Docker socket grants the CI container substantial host control, so do not expose this Jenkins endpoint publicly.

Jenkins polls GitHub every two minutes and builds when it detects a new revision. Multiple rapid pushes between polls may be grouped. A separate webhook requires a reachable Jenkins URL.

## Pipeline checks

- Tracked file privacy checks.
- Active contract and edge-case validators.
- Maven `clean verify` across all six Java applications, with JUnit reports.
- Python inference tests with generated test checkpoints.
- Frontend JavaScript syntax and API unit tests.
- Compose configuration and public image builds.

The pipeline does not deploy the application or claim a browser-to-real-model test. Those require an isolated running lab and private checkpoints.
