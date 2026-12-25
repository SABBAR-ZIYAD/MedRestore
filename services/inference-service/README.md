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

The Restoration service uses one configured DnCNN version as the automatic default. In manual mode, users can choose an exact available DnCNN or LightUNet checkpoint version. The deployment must register the default and every selectable version in Restoration; the same model names and version strings must be present in the worker manifest. No production model versions are registered by this repository automatically. DnCNN is a convenient default, not a claim that it wins every benchmark.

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

The checked-in `config/manifest.example.json` is a template only. It contains no usable checkpoint selection or trained parameters. Create a private manifest with paths and checksums for checkpoints that you are authorized to run. Set `MEDRESTORE_MODEL_ROOT` to the private checkpoint directory and `MEDRESTORE_MODEL_MANIFEST` to the manifest path. These variables are local configuration and must not be committed.

The published Compose application starts the Java services and browser without the worker. To add real inference on a machine that has private checkpoints, use the separate Compose inference overlay and register the matching versions in Restoration. Validate the manifest before registration:

```powershell
python services/inference-service/scripts/register_models.py --model-root $env:MEDRESTORE_MODEL_ROOT --manifest $env:MEDRESTORE_MODEL_MANIFEST --check
python services/inference-service/scripts/register_models.py --model-root $env:MEDRESTORE_MODEL_ROOT --manifest $env:MEDRESTORE_MODEL_MANIFEST --default-version your-dncnn-default-version
docker compose -f compose.yaml -f compose.inference.yaml up -d --build inference-service
```

The registration script validates every private checkpoint and registers every manifest entry. Use `--default-version` to choose the DnCNN version for automatic requests. If a different default is already registered, review and change the registry explicitly before rerunning registration. Manual requests use exact version IDs returned by `/api/models`. Source image size need not equal the checkpoint training size; the worker resizes it and produces a square image at that size. Without valid checkpoints, no real inference result is available.
