"""Unit test verifying DermaVisionPredictor loads variant='hybrid' via DERMAVISION_CHECKPOINT_PATH
and extract_cbam_spatial_attention returns available=True and status='OK'.
"""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image

from dermavision.engine.checkpoint import CANONICAL_CLASSES
from dermavision.inference.geometry import load_and_preprocess_image
from dermavision.inference.predictor import DermaVisionPredictor
from dermavision.models import create_model
from dermavision.models.gradcam import extract_cbam_spatial_attention


def test_hybrid_predictor_env_override_and_cbam_attention(tmp_path, monkeypatch):
    torch.manual_seed(42)
    model = create_model(
        architecture="efficientnet_b0",
        variant="hybrid",
        num_classes=len(CANONICAL_CLASSES),
        pretrained=False,
    )
    # Warm up BatchNorm running stats with 1 synthetic batch so untrained EfficientNet-B0
    # does not collapse 16 MBConv blocks to 1e-12 (mirrors real trained checkpoint statistics)
    model.train()
    with torch.no_grad():
        _ = model(torch.randn(4, 3, 224, 224))
    model.eval()

    ckpt_path = tmp_path / "synthetic_hybrid.pt"
    torch.save(
        {
            "epoch": 1,
            "best_val_macro_f1": 0.5,
            "arch_variant": "hybrid",
            "model_state_dict": model.state_dict(),
            "class_to_idx": {c: i for i, c in enumerate(CANONICAL_CLASSES)},
            "idx_to_class": {i: c for i, c in enumerate(CANONICAL_CLASSES)},
            "classes": list(CANONICAL_CLASSES),
            "temperature": 1.0,
        },
        ckpt_path,
    )

    monkeypatch.setenv("DERMAVISION_CHECKPOINT_PATH", str(ckpt_path))
    predictor = DermaVisionPredictor(device="cpu")

    # Structured lesion-like synthetic RGB frame (bright central ellipse over shaded skin-tone background)
    yy, xx = np.mgrid[0:240, 0:320]
    arr = np.zeros((240, 320, 3), dtype=np.uint8)
    arr[:, :, 0] = np.clip(185 + (xx // 8), 0, 255).astype(np.uint8)
    arr[:, :, 1] = np.clip(145 + (yy // 10), 0, 255).astype(np.uint8)
    arr[:, :, 2] = 130
    lesion = ((xx - 160) / 55.0) ** 2 + ((yy - 120) / 42.0) ** 2 <= 1.0
    arr[lesion] = [75, 42, 36]
    img = Image.fromarray(arr, mode="RGB")

    res = predictor.predict(img)
    assert res["model_variant"] == "hybrid"
    assert set(res["probabilities"].keys()) == set(CANONICAL_CLASSES)
    assert abs(sum(res["probabilities"].values()) - 1.0) < 1e-3

    prep = load_and_preprocess_image(img, model_input_size=(224, 224))
    cbam_res = extract_cbam_spatial_attention(predictor.model, prep.tensor, device="cpu")
    assert cbam_res["available"] is True
    assert cbam_res["status"] == "OK"
    assert cbam_res["map_f32"] is not None
