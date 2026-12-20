from pathlib import Path
from typing import Any
import numpy as np
import torch
import torch.nn as nn

from medrestore.models import build_model


def load_checkpoint(
    checkpoint_path: str | Path,
    device: str = "cpu",
) -> tuple[nn.Module, dict[str, Any]]:
    """Loads a saved checkpoint and instantiates the model from stored metadata."""
    path = Path(checkpoint_path)
    if not path.exists():
        raise FileNotFoundError(f"Checkpoint not found at: {checkpoint_path}")

    checkpoint = torch.load(path, map_location=device, weights_only=False)

    if isinstance(checkpoint, dict) and "model_name" in checkpoint:
        model_name = checkpoint["model_name"]
        model_kwargs = checkpoint.get("model_kwargs", {})
        state_dict = checkpoint["state_dict"]
        metadata = checkpoint
    else:
        model_name = "DnCNN"
        model_kwargs = {}
        state_dict = checkpoint
        metadata = {"model_name": model_name, "model_kwargs": model_kwargs}

    model = build_model(model_name, **model_kwargs)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()

    return model, metadata


def restore(
    image_array: np.ndarray,
    model: nn.Module,
    device: str = "cpu",
) -> np.ndarray:
    """Restores a noisy image array using a trained model.

    Input requirements:
        - Type: np.ndarray
        - Dtype: np.uint8 (scaled by 1/255) or floating point already in [0.0, 1.0]
        - Shape: (H, W), (H, W, 1), or (1, H, W)
        - Dimensions: Height and width must be divisible by 4.
    """
    if not isinstance(image_array, np.ndarray):
        raise TypeError(f"Expected np.ndarray, got {type(image_array)}")

    if image_array.dtype == np.uint8:
        norm_img = image_array.astype(np.float32) / 255.0
    elif np.issubdtype(image_array.dtype, np.floating):
        min_val = float(image_array.min()) if image_array.size > 0 else 0.0
        max_val = float(image_array.max()) if image_array.size > 0 else 0.0
        if min_val < 0.0 or max_val > 1.0:
            raise ValueError(
                f"Floating point image values must be in [0.0, 1.0], got range [{min_val:.4f}, {max_val:.4f}]."
            )
        norm_img = image_array.astype(np.float32)
    else:
        raise TypeError(
            f"Unsupported image array dtype: {image_array.dtype}. Expected np.uint8 or floating point in [0.0, 1.0]."
        )

    ndim = norm_img.ndim
    if ndim == 2:
        h, w = norm_img.shape
        batch = torch.from_numpy(norm_img).unsqueeze(0).unsqueeze(0)
        mode = "2d"
    elif ndim == 3:
        if norm_img.shape[0] == 1:
            h, w = norm_img.shape[1], norm_img.shape[2]
            batch = torch.from_numpy(norm_img).unsqueeze(0)
            mode = "chw"
        elif norm_img.shape[2] == 1:
            h, w = norm_img.shape[0], norm_img.shape[1]
            batch = torch.from_numpy(norm_img.transpose(2, 0, 1)).unsqueeze(0)
            mode = "hwc"
        else:
            raise ValueError(
                f"Expected single-channel image, but got shape {norm_img.shape}."
            )
    else:
        raise ValueError(
            f"Expected 2D (H, W) or 3D single-channel image, got {ndim}D array with shape {norm_img.shape}."
        )

    if h % 4 != 0 or w % 4 != 0:
        raise ValueError(
            f"Input height ({h}) and width ({w}) must be divisible by 4 "
            "because U-Net downsampling steps require divisibility by 4. "
            "Please pad or resize the image before calling restore()."
        )

    model.eval()
    batch = batch.to(device)

    with torch.no_grad():
        restored = torch.clamp(model(batch), 0.0, 1.0)

    out = restored.cpu().numpy()

    if mode == "2d":
        return out[0, 0].astype(np.float32)
    if mode == "chw":
        return out[0].astype(np.float32)
    return out[0].transpose(1, 2, 0).astype(np.float32)
