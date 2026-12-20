from functools import lru_cache
from pathlib import Path
import os
import threading

import torch
import yaml

from medrestore.models import build_model


class Catalog:
    def __init__(self, root: Path, device: str):
        self.root = root.resolve()
        self.device = device
        self.lock = threading.Lock()
        self.image_sizes = {}
        self.load = lru_cache(maxsize=1)(self._load)

    def list(self):
        models = []
        if not self.root.is_dir():
            return models
        for path in sorted(self.root.rglob('best_model.pt')):
            if not path.resolve().is_relative_to(self.root):
                continue
            config_path = path.parent / 'config.yaml'
            try:
                config = yaml.safe_load(config_path.read_text()) or {} if config_path.exists() else {}
                if not isinstance(config, dict):
                    config = {}
            except (OSError, yaml.YAMLError):
                config = {}
            models.append({
                'id': path.relative_to(self.root).as_posix(),
                'architecture': config.get('model_name'),
                'dataset': config.get('dataset'),
                'image_size': config.get('image_size'),
                'seed': config.get('seed'),
                'experiment': config.get('experiment_name'),
            })
        return models

    def resolve(self, model_id: str) -> Path:
        path = (self.root / model_id).resolve()
        if not path.is_relative_to(self.root) or path.name != 'best_model.pt' or not path.is_file():
            raise FileNotFoundError(model_id)
        return path

    def _load(self, model_id: str):
        checkpoint = torch.load(self.resolve(model_id), map_location=self.device, weights_only=True)
        if not isinstance(checkpoint, dict) or 'model_name' not in checkpoint or 'state_dict' not in checkpoint:
            raise ValueError('Checkpoint is missing model metadata or weights')
        size = checkpoint.get('image_size')
        if type(size) is not int or size < 4 or size > 4096 or size % 4:
            raise ValueError('Checkpoint has an invalid image size')
        model = build_model(checkpoint['model_name'], **checkpoint.get('model_kwargs', {}))
        model.load_state_dict(checkpoint['state_dict'])
        model.to(self.device).eval()
        self.image_sizes[model_id] = size
        return model


def from_environment():
    root = Path(os.environ.get('MEDRESTORE_MODEL_ROOT', Path(__file__).resolve().parents[2] / 'results'))
    return Catalog(root, os.environ.get('MEDRESTORE_DEVICE', 'cpu'))
