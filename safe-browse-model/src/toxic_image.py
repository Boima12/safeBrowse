"""Shared MobileNetV2 model and preprocessing for image inference."""

from pathlib import Path
from threading import Lock

import torch
from PIL import Image, ImageOps
from torch import nn
from torchvision import transforms
from torchvision.models import mobilenet_v2

CLASS_NAMES = ("Safe", "Sensitive", "Violence", "Gore")
IMAGE_SIZE = 224
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def build_model() -> nn.Module:
    model = mobilenet_v2(weights=None)
    model.classifier[1] = nn.Linear(model.classifier[1].in_features, len(CLASS_NAMES))
    return model


class ToxicImageClassifier:
    def __init__(self, checkpoint_path: Path, device: str | None = None):
        if not checkpoint_path.is_file():
            raise FileNotFoundError(
                f"Image model checkpoint not found: {checkpoint_path}. "
                "Run imageFilterModel.ipynb to train and save toxicImageFilter.pth first."
            )

        self.device = torch.device(device or ("cuda" if torch.cuda.is_available() else "cpu"))
        checkpoint = torch.load(checkpoint_path, map_location=self.device, weights_only=True)
        if checkpoint.get("class_names") != list(CLASS_NAMES):
            raise ValueError(f"Checkpoint class order must be {list(CLASS_NAMES)}.")
        if checkpoint.get("image_size") != IMAGE_SIZE:
            raise ValueError(f"Checkpoint image_size must be {IMAGE_SIZE}.")

        self.model = build_model()
        self.model.load_state_dict(checkpoint["model_state_dict"], strict=True)
        self.model.to(self.device).eval()
        mean = checkpoint.get("mean", IMAGENET_MEAN)
        std = checkpoint.get("std", IMAGENET_STD)
        self.transform = transforms.Compose(
            [
                transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
                transforms.ToTensor(),
                transforms.Normalize(mean, std),
            ]
        )
        self._inference_lock = Lock()

    def predict(self, image: Image.Image) -> dict:
        image = ImageOps.exif_transpose(image).convert("RGB")
        tensor = self.transform(image).unsqueeze(0).to(self.device)
        with self._inference_lock, torch.inference_mode():
            probabilities = torch.softmax(self.model(tensor), dim=1)[0].cpu().tolist()

        label_id = max(range(len(probabilities)), key=probabilities.__getitem__)
        harmful_score = round(float(1.0 - probabilities[0]), 4)
        return {
            "label_id": label_id,
            "label": CLASS_NAMES[label_id],
            "probabilities": {
                name: round(float(probabilities[index]), 4)
                for index, name in enumerate(CLASS_NAMES)
            },
            "harmful_score": harmful_score,
            "should_blur": label_id != 0,
        }
