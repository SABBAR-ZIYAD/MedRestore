from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
import torch
from fastapi.testclient import TestClient
from PIL import Image

from inference_service.app import main
from inference_service.app.catalog import Catalog
from medrestore.models import build_model


@pytest.fixture
def client(tmp_path, monkeypatch):
    for name in ('DnCNN', 'LightUNet', 'ResidualLightUNet'):
        folder = tmp_path / name
        folder.mkdir()
        size = 224 if name == 'LightUNet' else 64
        torch.save({'model_name': name, 'image_size': size, 'state_dict': build_model(name).state_dict()}, folder / 'best_model.pt')
        (folder / 'config.yaml').write_text(f'model_name: {name}\nimage_size: {size}\ndataset: breastmnist\nseed: 0\n')
    monkeypatch.setattr(main, 'catalog', Catalog(tmp_path, 'cpu'))
    return TestClient(main.app)


def image_bytes(size=(16, 16), mode='L'):
    result = BytesIO()
    Image.new(mode, size, color=128 if mode == 'L' else 'red').save(result, 'PNG')
    return result.getvalue()


def test_catalog_health_and_models(client):
    assert client.get('/health/live').status_code == 200
    assert client.get('/health/ready').status_code == 200
    models = client.get('/models').json()['models']
    assert {m['architecture'] for m in models} == {'DnCNN', 'LightUNet', 'ResidualLightUNet'}
    assert all(m['dataset'] == 'breastmnist' for m in models)


@pytest.mark.parametrize('name', ['DnCNN', 'LightUNet', 'ResidualLightUNet'])
def test_restore_each_model(client, name):
    result = client.post('/restore', data={'model_id': f'{name}/best_model.pt'}, files={'image': ('input.png', image_bytes(), 'image/png')})
    assert result.status_code == 200, result.text
    assert result.headers['content-type'] == 'image/png'
    image = Image.open(BytesIO(result.content))
    size = 224 if name == 'LightUNet' else 64
    assert image.size == (size, size)
    assert image.mode == 'L'
    assert np.asarray(image).dtype == np.uint8


def test_invalid_requests(client):
    def send(model_id, image):
        return client.post('/restore', data={'model_id': model_id}, files={'image': ('input.png', image, 'image/png')})
    assert send('../best_model.pt', image_bytes()).status_code == 404
    assert send('DnCNN/best_model.pt', b'garbage').status_code == 422
    assert send('DnCNN/best_model.pt', image_bytes((15, 16))).status_code == 200
    assert send('DnCNN/best_model.pt', image_bytes(mode='RGB')).status_code == 422


def test_missing_catalog(monkeypatch, tmp_path):
    monkeypatch.setattr(main, 'catalog', Catalog(tmp_path / 'missing', 'cpu'))
    assert TestClient(main.app).get('/health/ready').status_code == 503
