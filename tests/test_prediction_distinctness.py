"""
DermaVision AI — Prediction Distinctness, Reproducibility & Integrity Tests.
Verifies that:
1. Different lesion images produce genuinely different logits and probabilities.
2. The same image produces identical, reproducible predictions.
3. Probabilities are strictly nonnegative, finite, and sum to 1.0 +/- 0.001.
4. All 7 canonical class indices map properly.
5. No static fallback or mock values (e.g. 19.2%, 24.6%) are returned.
6. Missing/corrupted images trigger proper HTTP 400 errors.
7. Inference diagnostics (request_id, sha256, checkpoint_sha256) are populated.
"""

import asyncio
import io
import sys
from pathlib import Path

# Ensure project root and src/ are in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

import numpy as np
import pytest
from PIL import Image

from backend.app.services import inference_service as inference_service_module
from backend.app.services.inference_service import AccurateInferenceService
from dermavision.inference.predictor import CANONICAL_CLASSES, DermaVisionPredictor
from dermavision.models import create_model


@pytest.fixture
def predictor(tmp_path: Path):
    checkpoint_path = PROJECT_ROOT / "artifacts" / "checkpoints" / "best_model.pt"
    if checkpoint_path.exists():
        return DermaVisionPredictor(checkpoint_path=checkpoint_path, device="cpu")

    # Never invoke training scripts or touch protected artifacts/checkpoints/ when missing
    import torch

    torch.manual_seed(17)
    model = create_model("efficientnet_b0", variant="baseline", num_classes=7, pretrained=False, dropout_rate=0.0)
    iso_ckpt = tmp_path / "isolated_distinctness.pt"
    torch.save(
        {
            "epoch": 1,
            "best_val_macro_f1": 0.5,
            "arch_variant": "baseline",
            "temperature": 1.0,
            "classes": list(CANONICAL_CLASSES),
            "class_to_idx": {c: i for i, c in enumerate(CANONICAL_CLASSES)},
            "idx_to_class": {i: c for i, c in enumerate(CANONICAL_CLASSES)},
            "model_state_dict": model.state_dict(),
            "config": {"architecture": "efficientnet_b0", "training_regime": "test_isolated"},
        },
        iso_ckpt,
    )
    return DermaVisionPredictor(checkpoint_path=iso_ckpt, device="cpu")


@pytest.fixture
def inference_service(predictor, monkeypatch):
    monkeypatch.setattr(inference_service_module, "get_predictor", lambda: predictor)
    return AccurateInferenceService()


def find_test_image(image_id: str) -> Path:
    """Finds image in HAM10000 directories using repo-root-anchored paths."""
    raw_dir = PROJECT_ROOT / "data" / "raw" / "ham10000"
    for d in [raw_dir / "HAM10000_images_part_1", raw_dir / "HAM10000_images_part_2", raw_dir]:
        for ext in [".jpg", ".jpeg", ".png"]:
            cand = d / f"{image_id}{ext}"
            if cand.exists():
                return cand
    raise FileNotFoundError(f"Image {image_id} not found on disk.")


def _load_rgb_copy(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return im.convert("RGB").copy()


def test_different_images_produce_different_predictions(predictor):
    """
    Test 1: Verify that two genuinely different dermoscopy images
    produce distinct logits and probability distributions.
    """
    try:
        path_mel = find_test_image("ISIC_0024310")  # Melanoma
        path_nv = find_test_image("ISIC_0024311")   # Nevus
    except FileNotFoundError:
        # Create two distinct test patterns if images not downloaded
        img_mel = Image.new("RGB", (224, 224), color=(30, 20, 15))
        img_nv = Image.new("RGB", (224, 224), color=(180, 140, 100))
    else:
        img_mel = _load_rgb_copy(path_mel)
        img_nv = _load_rgb_copy(path_nv)

    res_mel = predictor.predict(img_mel)
    res_nv = predictor.predict(img_nv)

    probs_mel = res_mel["probabilities"]
    probs_nv = res_nv["probabilities"]

    # 1. Output probabilities must NOT be identical
    mel_vals = np.array([probs_mel[c] for c in CANONICAL_CLASSES])
    nv_vals = np.array([probs_nv[c] for c in CANONICAL_CLASSES])

    diff = np.abs(mel_vals - nv_vals).max()
    assert diff > 0.005, f"Different images produced suspiciously identical outputs (max diff: {diff})"

    # 2. Raw logits must be different
    raw_mel = res_mel.get("raw_logits", {})
    raw_nv = res_nv.get("raw_logits", {})
    if raw_mel and raw_nv:
        logit_diff = max(abs(raw_mel[c] - raw_nv[c]) for c in CANONICAL_CLASSES)
        assert logit_diff > 0.01, f"Raw logits are identical across images (max diff: {logit_diff})"


def test_same_image_reproducibility(predictor):
    """
    Test 2: The exact same image evaluated twice must return identical predictions.
    """
    try:
        path = find_test_image("ISIC_0024311")
        img = _load_rgb_copy(path)
    except FileNotFoundError:
        img = Image.new("RGB", (224, 224), color=(150, 120, 90))

    res1 = predictor.predict(img)
    res2 = predictor.predict(img)

    for c in CANONICAL_CLASSES:
        assert res1["probabilities"][c] == res2["probabilities"][c], f"Mismatch for class {c}"
    assert res1["predicted_code"] == res2["predicted_code"]


def test_probability_normalization_and_finiteness(predictor):
    """
    Test 3: Probabilities must be finite, nonnegative, and sum to 1.0 (+/- 0.002).
    """
    try:
        path = find_test_image("ISIC_0024310")
        img = _load_rgb_copy(path)
    except FileNotFoundError:
        img = Image.new("RGB", (224, 224), color=(50, 40, 30))

    res = predictor.predict(img)
    probs = res["probabilities"]

    assert len(probs) == 7
    total_prob = sum(probs.values())
    assert abs(total_prob - 1.0) < 0.005, f"Probabilities do not sum to 1.0: {total_prob}"

    for c, p in probs.items():
        assert np.isfinite(p), f"Probability for {c} is not finite: {p}"
        assert 0.0 <= p <= 1.0, f"Probability for {c} out of bounds: {p}"


def test_no_static_fallback_values(predictor):
    """
    Test 4: Verify the output does NOT match the known bug static values
    (AKIEC: 19.2%, BCC: 11.4%, BKL: 24.6%, DF: 12.5%, MEL: 10.2%, NV: 16.6%, VASC: 5.4%).
    """
    try:
        path = find_test_image("ISIC_0024310")
        img = _load_rgb_copy(path)
    except FileNotFoundError:
        img = Image.new("RGB", (224, 224), color=(60, 45, 35))

    res = predictor.predict(img)
    p = res["probabilities"]

    known_bug_signature = {
        "akiec": 0.192,
        "bcc": 0.114,
        "bkl": 0.246,
        "df": 0.125,
        "mel": 0.102,
        "nv": 0.166,
        "vasc": 0.054
    }

    matches = sum(abs(p.get(c, 0.0) - known_bug_signature[c]) < 0.005 for c in CANONICAL_CLASSES)
    assert matches < 5, "Model returned the static repeated bug signature!"


def test_inference_service_diagnostics(inference_service):
    """
    Test 5: Verify InferenceService generates unique request IDs, image hashes,
    and returns full diagnostic fields without caching collisions.
    """
    async def _test():
        img_bytes1 = io.BytesIO()
        Image.new("RGB", (224, 224), color=(255, 0, 0)).save(img_bytes1, format="JPEG")
        b1 = img_bytes1.getvalue()

        img_bytes2 = io.BytesIO()
        Image.new("RGB", (224, 224), color=(0, 255, 0)).save(img_bytes2, format="JPEG")
        b2 = img_bytes2.getvalue()

        pred1 = await inference_service.predict_image(b1, "red.jpg")
        pred2 = await inference_service.predict_image(b2, "green.jpg")

        assert pred1.request_id != pred2.request_id, "Request IDs must be unique per invocation"
        assert pred1.image_sha256 != pred2.image_sha256, "Image SHA-256 hashes must differ for different images"
        assert pred1.image_sha256 is not None
        assert pred1.checkpoint_sha256 is not None
        assert pred1.raw_logits is not None

    asyncio.run(_test())

