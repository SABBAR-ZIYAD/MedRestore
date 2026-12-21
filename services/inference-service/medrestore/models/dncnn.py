import torch
import torch.nn as nn


class DnCNN(nn.Module):
    """Small DnCNN: predicts the noise, output = input - predicted noise."""

    def __init__(
        self,
        in_channels: int = 1,
        num_layers: int = 7,
        num_features: int = 64,
    ) -> None:
        super().__init__()
        layers = [
            nn.Conv2d(in_channels, num_features, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
        ]
        for _ in range(num_layers - 2):
            layers += [
                nn.Conv2d(num_features, num_features, kernel_size=3, padding=1, bias=False),
                nn.BatchNorm2d(num_features),
                nn.ReLU(inplace=True),
            ]
        layers.append(nn.Conv2d(num_features, in_channels, kernel_size=3, padding=1, bias=False))
        self.dncnn = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return x - self.dncnn(x)
