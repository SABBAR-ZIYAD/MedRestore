import hashlib
import json
from pathlib import Path

import torch

from inference_service.app.catalog import Catalog
from medrestore.models import build_model


class ModelManifest:
    def __init__(self, root, manifest, device):
        self.catalog = Catalog(Path(root), device)
        document = json.loads(Path(manifest).read_text())
        if not isinstance(document, list) or not document:
            raise ValueError('Model manifest must be a non-empty list')
        self.entries = {}
        for entry in document:
            if set(entry) != {'model', 'version', 'checkpoint', 'sha256'}:
                raise ValueError('Invalid model manifest entry')
            key = (entry['model'], entry['version'])
            if key[0] not in ('DNCNN', 'LIGHT_UNET') or not isinstance(key[1], str) or not key[1].strip() or key in self.entries:
                raise ValueError('Invalid or duplicate model version')
            path = self.catalog.resolve(entry['checkpoint'])
            digest = hashlib.sha256()
            with path.open('rb') as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(chunk)
            if digest.hexdigest() != entry['sha256']:
                raise ValueError('Checkpoint checksum mismatch')
            checkpoint = torch.load(path, map_location='cpu', weights_only=True)
            expected = {'DNCNN': 'dncnn', 'LIGHT_UNET': 'lightunet'}[key[0]]
            if not isinstance(checkpoint, dict) or checkpoint.get('model_name', '').lower().replace('_', '') != expected or 'state_dict' not in checkpoint:
                raise ValueError('Checkpoint architecture or weights mismatch')
            size = checkpoint.get('image_size')
            if type(size) is not int or size < 4 or size > 4096 or size % 4 != 0:
                raise ValueError('Invalid checkpoint image size')
            model = build_model(checkpoint['model_name'], **checkpoint.get('model_kwargs', {}))
            model.load_state_dict(checkpoint['state_dict'])
            self.entries[key] = {'checkpoint': entry['checkpoint'], 'image_size': size}
        if not {'DNCNN', 'LIGHT_UNET'}.issubset({key[0] for key in self.entries}):
            raise ValueError('Manifest must configure DNCNN and LIGHT_UNET')

    def checkpoint(self, model, version):
        entry = self.entries.get((model, version))
        return entry['checkpoint'] if entry else None

    def image_size(self, model, version):
        entry = self.entries.get((model, version))
        return entry['image_size'] if entry else None
