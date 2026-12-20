from typing import Any, Type
import torch.nn as nn

from medrestore.models.dncnn import DnCNN
from medrestore.models.unet import LightUNet, ResidualLightUNet

MODEL_REGISTRY: dict[str, Type[nn.Module]] = {
    "dncnn": DnCNN,
    "lightunet": LightUNet,
    "light_unet": LightUNet,
    "residuallightunet": ResidualLightUNet,
}


def register_model(name: str, cls: Type[nn.Module]) -> None:
    MODEL_REGISTRY[name.lower()] = cls


def build_model(name: str, **kwargs: Any) -> nn.Module:
    key = name.lower()
    if key not in MODEL_REGISTRY:
        available = ", ".join(MODEL_REGISTRY.keys())
        raise KeyError(f"Model '{name}' not found. Available models: {available}")
    return MODEL_REGISTRY[key](**kwargs)


def count_params(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters())


__all__ = ["DnCNN", "LightUNet", "ResidualLightUNet", "MODEL_REGISTRY", "build_model", "count_params", "register_model"]
