# Portable Jenkins for MedRestore

The same Dockerized Jenkins controller runs with Docker Desktop's Debian WSL integration or on a Linux teammate's machine. It has a separate Compose project under [`ci/`](../../ci/) and does not become part of the application stack.

## Start

1. Install Docker and Compose. On Windows, enable Docker Desktop → Settings → Resources → WSL Integration → Debian. Check `docker info` inside Debian.
2. Copy `ci/.env.example` to `ci/.env`. Set `JENKINS_ADMIN_USER` and `JENKINS_ADMIN_PASSWORD` locally. `ci/.env` is ignored by Git and excluded from the Jenkins image build context. On Linux or WSL, set `DOCKER_GID` to the output of `stat -c %g /var/run/docker.sock` so Jenkins can use the Docker engine.
3. Create a dedicated SSH key at `ci/secrets/jenkins-github-key` (for example, `ssh-keygen -t ed25519 -f ci/secrets/jenkins-github-key -N ""`). Add the contents of `ci/secrets/jenkins-github-key.pub` to GitHub repository **Settings → Deploy keys** with **Allow write access** disabled. The private key stays local: `ci/secrets/` is ignored by Git and excluded from the image build context. Each teammate can register their own read-only deploy key.
4. From the `ci` directory, run `docker compose up -d --build`. Open `http://localhost:18081/` in Firefox. The Compose volume preserves Jenkins jobs and settings across restarts.
5. Jenkins creates the **MedRestore** Pipeline from SCM job and enables SCM polling on startup. Open the job to see builds; the initial build can also be started manually. Later pushes are picked up automatically.

The administrator account is configured from the local `ci/.env` through Jenkins Configuration as Code. Do not add that file to Git. Jenkins is bound to loopback; the Docker socket grants the CI container substantial host control, so do not expose this Jenkins endpoint publicly.

Jenkins polls GitHub every two minutes and builds when it detects a new revision. Multiple rapid pushes between polls may be grouped. A separate webhook requires a reachable Jenkins URL.
The Jenkins job uses GitHub's SSH endpoint on port 443 to fetch this private repository with the read-only deploy key.

## Pipeline checks

- Tracked file privacy checks.
- Active contract and edge-case validators.
- Maven `clean verify` across all six Java applications, with JUnit reports.
- Python inference tests with generated test checkpoints.
- Frontend JavaScript syntax and API unit tests.
- Compose configuration, application image builds, and the inference worker image build (without private weights).

The pipeline does not deploy the application or claim a browser-to-real-model test. Those require an isolated running lab and private checkpoints.
