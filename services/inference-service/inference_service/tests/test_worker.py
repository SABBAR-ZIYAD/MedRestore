import hashlib
import json
import threading
import time
from io import BytesIO
from types import SimpleNamespace
from uuid import uuid4

import pytest
import torch
from PIL import Image

from inference_service.app import worker
from inference_service.app.worker_models import ModelManifest
from inference_service.app.worker_processor import process_image
from medrestore.models import build_model


def command():
    return {'eventId': str(uuid4()), 'schemaVersion': 1, 'occurredAt': '2026-12-20T12:00:00Z', 'correlationId': str(uuid4()), 'payload': {'jobId': str(uuid4()), 'sourceAssetId': str(uuid4()), 'model': 'DNCNN', 'modelVersion': 'v1', 'attemptNumber': 1}}


@pytest.fixture
def manifest(tmp_path):
    entries = []
    for name, model in [('DNCNN', 'DnCNN'), ('LIGHT_UNET', 'LightUNet')]:
        folder = tmp_path / name
        folder.mkdir()
        path = folder / 'best_model.pt'
        size = 64 if name == 'DNCNN' else 224
        torch.save({'model_name': model, 'image_size': size, 'state_dict': build_model(model).state_dict()}, path)
        entries.append({'model': name, 'version': 'v1', 'checkpoint': f'{name}/best_model.pt', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
    path = tmp_path / 'manifest.json'
    path.write_text(json.dumps(entries))
    return ModelManifest(tmp_path, path, 'cpu')


def test_manifest_refuses_checksum_mismatch(manifest):
    path = manifest.catalog.root / 'DNCNN/best_model.pt'
    path.write_bytes(b'changed')
    with pytest.raises(ValueError, match='checksum'):
        ModelManifest(manifest.catalog.root, manifest.catalog.root / 'manifest.json', 'cpu')


def test_validates_envelope():
    event = command()
    assert worker.validate_command(json.dumps(event).encode()) == event
    event['payload']['attemptNumber'] = 4
    with pytest.raises(ValueError):
        worker.validate_command(json.dumps(event).encode())


@pytest.mark.parametrize(('model', 'size'), [('DNCNN', 64), ('LIGHT_UNET', 224)])
def test_real_preprocess_and_inference(manifest, model, size):
    source = BytesIO()
    Image.new('RGBA', (80, 40), (200, 30, 40, 100)).save(source, format='PNG')
    result = process_image(manifest.catalog.root, 'cpu', manifest.checkpoint(model, 'v1'), manifest.image_size(model, 'v1'), source.getvalue(), time.monotonic() + 30, threading.Event())
    with Image.open(BytesIO(result)) as image:
        assert image.size == (size, size)
        assert image.mode == 'L'


class FakeChannel:
    is_open = True
    def __init__(self):
        self.messages = []
        self.acks = []
        self.rejects = []
        self.fail_outcome = False
    def basic_publish(self, **kwargs):
        if self.fail_outcome and kwargs['routing_key'] != 'inference.started':
            raise RuntimeError('unconfirmed')
        self.messages.append((kwargs['routing_key'], json.loads(kwargs['body'])))
    def basic_ack(self, delivery_tag):
        self.acks.append(delivery_tag)
    def basic_reject(self, delivery_tag, requeue):
        self.rejects.append((delivery_tag, requeue))


class FakeConnection:
    def __init__(self):
        self.callbacks = []
    def add_callback_threadsafe(self, callback):
        self.callbacks.append(callback)


class FakeAsset:
    def get_source(self, job, deadline):
        return b'source'
    def register_result(self, job, image, deadline):
        return str(uuid4())


def test_worker_confirms_outcome_before_ack(manifest, monkeypatch):
    monkeypatch.setattr(worker, 'process_image', lambda *args: b'png')
    instance = worker.Worker(manifest, FakeAsset(), None)
    channel = instance.channel = FakeChannel()
    connection = instance.connection = FakeConnection()
    instance.on_delivery(channel, SimpleNamespace(delivery_tag=7), SimpleNamespace(headers={'traceparent': 'trace'}), json.dumps(command()).encode())
    instance.active.join(timeout=5)
    assert [m[0] for m in channel.messages] == ['inference.started']
    assert channel.acks == []
    connection.callbacks.pop()()
    assert [m[0] for m in channel.messages] == ['inference.started', 'inference.succeeded']
    assert channel.acks == [7]


def test_worker_requeues_if_outcome_unconfirmed(manifest, monkeypatch):
    monkeypatch.setattr(worker, 'process_image', lambda *args: b'png')
    instance = worker.Worker(manifest, FakeAsset(), None)
    channel = instance.channel = FakeChannel()
    channel.fail_outcome = True
    connection = instance.connection = FakeConnection()
    instance.on_delivery(channel, SimpleNamespace(delivery_tag=8), SimpleNamespace(headers={}), json.dumps(command()).encode())
    instance.active.join(timeout=5)
    connection.callbacks.pop()()
    assert channel.acks == []
    assert channel.rejects == [(8, True)]


def test_worker_rejects_malformed_and_reports_missing_version(manifest):
    instance = worker.Worker(manifest, FakeAsset(), None)
    channel = instance.channel = FakeChannel()
    connection = instance.connection = FakeConnection()
    instance.on_delivery(channel, SimpleNamespace(delivery_tag=1), SimpleNamespace(headers={}), b'{}')
    assert channel.rejects == [(1, False)]
    event = command()
    event['payload']['modelVersion'] = 'not-installed'
    instance.on_delivery(channel, SimpleNamespace(delivery_tag=2), SimpleNamespace(headers={}), json.dumps(event).encode())
    instance.active.join(timeout=5)
    connection.callbacks.pop()()
    assert channel.messages[-1][0] == 'inference.failed'
    assert channel.messages[-1][1]['payload']['errorCode'] == 'CHECKPOINT_NOT_FOUND'
    assert channel.acks == [2]
