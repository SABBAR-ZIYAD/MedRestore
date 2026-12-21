# MedRestore inference REST service

This service contains a standalone FastAPI REST interface and a separate RabbitMQ worker. The worker consumes restoration jobs, fetches source images through Asset, registers results, and publishes inference events. The REST endpoints must not be exposed publicly without authentication and authorization. A synthetic end-to-end lab verified the Asset and Restoration integration; the Gateway and Identity path still needs verification.

## Model weights

Weights are not included in Git or in the Docker image. Place approved checkpoints in a private directory outside this repository, preserving a separate directory per training run and its `best_model.pt` and, optionally, `config.yaml`. Set `MEDRESTORE_MODEL_ROOT` to that directory. Only obtain model files from a trusted source. The service requires a checkpoint containing the architecture name and state dictionary.

Ignoring files prevents normal accidental staging; it does not restrict access to a file shared with someone or stop forced Git additions. Review the staged diff before committing, and configure remote secret/artifact checks independently. If users must be individually approved and access later revoked, keep weights on a server you control and grant or revoke authenticated API access. Anyone who receives a copy of weights can retain or redistribute it.

## Run locally

From `services/inference-service`, using Python 3.11+:

```bash
python -m pip install -r inference_service/requirements.txt
export MEDRESTORE_MODEL_ROOT=/absolute/path/to/private/results
uvicorn inference_service.app.main:app --host 127.0.0.1 --port 8000
```

Visit `http://localhost:8000/docs`. The model directory is scanned recursively for `best_model.pt`. Its IDs identify individual runs, not necessarily the best overall model. One model is cached per server process and requests are serialized per process.

## Docker

From `services/inference-service`:

```bash
docker build -t medrestore-inference .
docker run --rm -p 127.0.0.1:8000:8000 -v /absolute/path/to/private/results:/models:ro medrestore-inference
```

The image uses CPU by default. A suitable PyTorch build and GPU runtime are required for GPU inference. Weights are mounted read-only and are not part of the image.

## API

- `GET /health/live`: process liveness.
- `GET /health/ready`: checks that the model directory contains a checkpoint; it does not load or validate every checkpoint.
- `GET /models`: lists IDs and available training metadata from adjacent `config.yaml` files.
- `POST /restore`: multipart fields `model_id` and `image`; returns a grayscale PNG. Use an exact ID from `/models`.

```bash
curl http://localhost:8000/models
curl -X POST http://localhost:8000/restore \
  -F 'model_id=benchmark_64/runs/breastmnist_DnCNN_baseline_seed0/best_model.pt' \
  -F 'image=@noisy.png' --output restored.png
```

The image must be single-channel grayscale. The service resizes it to the selected checkpoint’s training dimensions and returns a PNG at that size; the caller does not provide a size. Model performance depends on its training dataset, image size and noise distribution. These research models are not validated for clinical use.

| Variable | Default | Meaning |
| --- | --- | --- |
| `MEDRESTORE_MODEL_ROOT` | `results/` in this service | Directory containing checkpoints |
| `MEDRESTORE_DEVICE` | `cpu` | PyTorch device, for example `cuda:0` |
| `MEDRESTORE_MAX_UPLOAD_BYTES` | `10485760` | Maximum image upload bytes |
| `MEDRESTORE_MAX_IMAGE_PIXELS` | `4194304` | Maximum decoded pixel count |

The service does not implement user approval, API keys, TLS or authorization. In a deployed architecture these controls must be implemented and verified by the gateway or another trusted access layer. It does not persist input or output images.

## Tests

After installing `pytest` and `httpx`, run from this directory:

```bash
python -m pytest inference_service/tests -q
```

## Model selection

The Restoration service uses DnCNN as the automatic default. In manual mode, users can choose an available DnCNN or LightUNet model. The deployment must register an available DnCNN version as the default and register any manually selectable versions in Restoration; the same model names and version strings must be present in the worker manifest. No production model versions are registered by this repository automatically. DnCNN is a convenient default, not a claim that it wins every benchmark.

## RabbitMQ worker

The worker is a separate process from the REST server. It uses the existing `medrestore.exchange` and `inference.jobs` topology, which must already be provisioned by the backend. It accepts the backend's `DNCNN` and `LIGHT_UNET` model names and only versions explicitly listed in a private model manifest. Unlike the standalone REST interface, the worker reads the selected checkpoint’s training size, resizes the input to that size, and registers a grayscale PNG with Asset. The caller does not provide an image size; output dimensions match the selected checkpoint. It has one execution slot and uses publisher confirms before acknowledging jobs. The worker exposes the private `GET /health` endpoint on port 8000 by default.

Create a JSON manifest outside Git. Each path is relative to `MEDRESTORE_MODEL_ROOT`; obtain each SHA-256 with `sha256sum` and agree the exact version strings with the backend. Both architectures need a verified checkpoint with its training image size recorded in checkpoint metadata. Select versions using a documented benchmark criterion; the service does not infer a universally best checkpoint. Example structure (replace values):

```json
[
  {"model": "DNCNN", "version": "your-dncnn-version", "checkpoint": "path/to/dncnn/best_model.pt", "sha256": "replace-with-sha256"},
  {"model": "LIGHT_UNET", "version": "your-unet-version", "checkpoint": "path/to/unet/best_model.pt", "sha256": "replace-with-sha256"}
]
```

Supply these environment variables before starting the worker:

- `MEDRESTORE_MODEL_ROOT`: private checkpoint directory.
- `MEDRESTORE_MODEL_MANIFEST`: absolute path of the manifest.
- `MEDRESTORE_DEVICE`: PyTorch device; defaults to `cpu`.
- `ASSET_SERVICE_URL`: private Asset service URL.
- `INFERENCE_SERVICE_TOKEN`: scoped Asset credential.
- `RABBITMQ_INFERENCE_USER` and `RABBITMQ_INFERENCE_PASSWORD`: scoped broker credentials.
- `RABBITMQ_HOST`, `RABBITMQ_PORT`, `RABBITMQ_VHOST`: defaults `rabbitmq`, `5672`, `medrestore`.
- `WORKER_HEALTH_PORT`: defaults to `8000`; choose another port when the REST API runs on the same host.

Start from this service directory:

```bash
python -m inference_service.app.worker
```

For Docker, run the same image with command `python -m inference_service.app.worker`, mount the manifest and weights read-only, and provide the variables through your deployment's secret mechanism. The worker and REST API do not need to run together. A synthetic lab exercised the worker with real checkpoints, Asset, Restoration, RabbitMQ and object storage; it did not exercise the Gateway or Identity services.

## Backend setup with Docker Compose

The separate `compose.inference.yaml` overlay adds the private worker without changing the base backend startup. First complete the backend's local secrets, RabbitMQ scoped-user and SeaweedFS initialization. Start the backend and ensure the Restoration database migration has completed. Do not connect a real worker to an existing lab queue until old synthetic or stale jobs have been inspected.

The checked-in `config/manifest.example.json` provides a reproducible starting selection, using two 224×224 PneumoniaMNIST checkpoints from the 100-epoch fixed-learning-rate study: DnCNN seed 2 and LightUNet seed 1. Each had the lowest validation loss among the three fixed-rate seeds for its architecture on that dataset. Training and validation used synthetic noise, and performance varies by dataset and noise level; these are not universally best models. The example contains only paths and hashes, not weights. To use different versions, make a private manifest and update both entries, their paths, version strings, and checksums.

After downloading and extracting the restricted ZIP, set `MEDRESTORE_MODEL_ROOT` to the extracted `medrestore-weights` directory and `MEDRESTORE_MODEL_MANIFEST` to the absolute path of the example or your private manifest. These values can be set in the ignored local `.env`; `MEDRESTORE_DEVICE` defaults to `cpu` and `MEDRESTORE_CPU_THREADS` defaults to `1`. The mount paths must be accessible to the Docker daemon.

From the repository root, with the Python inference requirements installed locally, set the two non-secret paths in your shell and validate the manifest first:

```bash
export MEDRESTORE_MODEL_ROOT=/absolute/path/to/medrestore-weights
export MEDRESTORE_MODEL_MANIFEST="$PWD/services/inference-service/config/manifest.example.json"
python services/inference-service/scripts/register_models.py \
  --model-root "$MEDRESTORE_MODEL_ROOT" --manifest "$MEDRESTORE_MODEL_MANIFEST" --check
```

The following command validates again and registers the matching versions in the local Restoration database. It uses the Compose PostgreSQL administrator through `docker compose exec`; use `--project` if the project name differs from `medrestore-lab`. It refuses to replace different available versions or another default, and re-running it with the same versions is safe. Do not use it against a production database without reviewing the changes.

```bash
python services/inference-service/scripts/register_models.py \
  --model-root "$MEDRESTORE_MODEL_ROOT" --manifest "$MEDRESTORE_MODEL_MANIFEST"

docker compose -p medrestore-lab -f compose.yaml -f compose.inference.yaml \
  up -d --build inference-service
```

With the example manifest, automatic requests use DnCNN; manual requests can choose DnCNN or LightUNet. The caller does not supply image dimensions. Each job's version is pinned when submitted, and the worker derives the image size from its validated checkpoint. If the selected version is unavailable, the worker reports failure instead of silently using another model.
