"""
DermaVision AI V17 — Calibration Sidecar & 6-State OOD Abstention Tests.

Covers:
1. SHA-256-tied external temperature calibration lookup without mutating best_model.pt.
2. Monotonic confidence reduction under T > 1 while preserving argmax ordering.
3. All 6 reliability states (ANALYSIS_FAILED, INSUFFICIENT_IMAGE_QUALITY,
   UNSUPPORTED_IMAGE, OUT_OF_DISTRIBUTION, LOW_CONFIDENCE, PREDICTION_AVAILABLE),
   including unconditional abstention on CLINICAL domain framing.
4. /api/v1/predict and /api/v1/batch-predict OOD abstention on non-skin graphics & tiny images.
5. /api/v1/model-info exposing runtime calibration status and checkpoint temperature.
"""

from __future__ import annotations

import io
import math
import sys
from pathlib import Path
from typing import Dict, Tuple

import numpy as np
import torch
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from asgi_client import SyncASGIClient as TestClient
from backend.app.api.routes import model_info as model_info_route
from backend.app.main import app
from backend.app.services import inference_service
from dermavision.engine.checkpoint import CANONICAL_CLASSES, compute_checkpoint_sha256
from dermavision.evaluation.reliability import (
    compute_reliability_signals,
    evaluate_reliability_state,
    load_external_calibration,
)
from dermavision.inference.predictor import DermaVisionPredictor
from dermavision.models import create_model


CHAMPION_SHA256 = "88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428"


def _create_isolated_baseline_checkpoint(ckpt_path: Path, temperature: float = 1.0) -> str:
    torch.manual_seed(23)
    model = create_model(
        architecture="efficientnet_b0",
        variant="baseline",
        num_classes=len(CANONICAL_CLASSES),
        pretrained=False,
        dropout_rate=0.0,
    )
    model.eval()
    payload = {
        "epoch": 1,
        "best_val_macro_f1": 0.5,
        "arch_variant": "baseline",
        "temperature": temperature,
        "classes": list(CANONICAL_CLASSES),
        "class_to_idx": {c: i for i, c in enumerate(CANONICAL_CLASSES)},
        "idx_to_class": {i: c for i, c in enumerate(CANONICAL_CLASSES)},
        "model_state_dict": model.state_dict(),
        "config": {"architecture": "efficientnet_b0", "training_regime": "full_finetune"},
    }
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, ckpt_path)
    return compute_checkpoint_sha256(ckpt_path)


def _encode_png(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _build_multipart(field_name: str, filename: str, content: bytes) -> Tuple[bytes, str]:
    boundary = "----DermaVisionCalOodBoundary91"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
        f"Content-Type: image/png\r\n\r\n"
    ).encode("utf-8") + content + f"\r\n--{boundary}--\r\n".encode("utf-8")
    return body, f"multipart/form-data; boundary={boundary}"


def test_external_calibration_sha256_binding():
    cal_file = PROJECT_ROOT / "artifacts" / "v17_advanced" / "calibration_temperature.json"
    assert cal_file.exists(), "Expected validation-fitted calibration sidecar under artifacts/v17_advanced/."

    matched = load_external_calibration(CHAMPION_SHA256, calibration_path=cal_file)
    assert matched["calibration_status"] == "POST_HOC_TEMPERATURE_SCALED"
    assert matched["temperature"] > 1.5

    mismatched = load_external_calibration("0" * 64, calibration_path=cal_file)
    assert mismatched["calibration_status"] == "UNCALIBRATED"
    assert math.isclose(mismatched["temperature"], 1.0, abs_tol=1e-6)


def test_temperature_scaling_preserves_argmax_and_reduces_overconfidence():
    logits = np.array([-2.0, 0.5, -1.0, -3.0, 1.2, 4.5, -0.5], dtype=np.float64)
    uncal = compute_reliability_signals(logits, temperature=1.0)
    cal = compute_reliability_signals(logits, temperature=2.95)

    assert uncal["finite"] and cal["finite"]
    uncal_top = max(uncal["probabilities"], key=uncal["probabilities"].get)
    cal_top = max(cal["probabilities"], key=cal["probabilities"].get)
    assert uncal_top == cal_top == "nv"
    assert cal["max_softmax_prob"] < uncal["max_softmax_prob"]
    assert math.isclose(sum(cal["probabilities"].values()), 1.0, abs_tol=1e-3)


def test_reliability_six_states_and_clinical_abstention():
    thresholds: Dict[str, float] = {
        "thresholds_source": "TEST_THRESHOLDS",
        "energy_max_ood": -5.0,
        "entropy_max_confidence": 1.6,
        "margin_min_confidence": 0.25,
        "msp_min_confidence": 0.55,
        "quality_min_dim": 64,
        "quality_min_sharpness": 0.4,
        "quality_min_contrast": 0.4,
    }
    good_quality = {"width": 224, "height": 224, "sharpness_score": 4.0, "contrast_score": 4.0}
    strong_logits = np.array([0.1, 0.2, 0.1, 0.0, 0.3, 6.0, 0.1], dtype=np.float64)
    strong_sig = compute_reliability_signals(strong_logits, temperature=1.0)

    # 1. ANALYSIS_FAILED
    res_fail = evaluate_reliability_state({"finite": False}, good_quality, {"image_domain": "DERMOSCOPIC"}, thresholds)
    assert res_fail["reliability_status"] == "ANALYSIS_FAILED" and res_fail["abstained"] is True

    # 2. INSUFFICIENT_IMAGE_QUALITY
    bad_qual = {"width": 32, "height": 32, "sharpness_score": 0.1, "contrast_score": 0.1}
    res_qual = evaluate_reliability_state(strong_sig, bad_qual, {"image_domain": "DERMOSCOPIC"}, thresholds)
    assert res_qual["reliability_status"] == "INSUFFICIENT_IMAGE_QUALITY" and res_qual["abstained"] is True

    # 3. UNSUPPORTED_IMAGE
    res_unsup = evaluate_reliability_state(strong_sig, good_quality, {"image_domain": "UNSUPPORTED", "reason": "Non-skin"}, thresholds)
    assert res_unsup["reliability_status"] == "UNSUPPORTED_IMAGE" and res_unsup["abstained"] is True

    # 4a. OUT_OF_DISTRIBUTION (CLINICAL domain always abstains even with strong score)
    res_clin = evaluate_reliability_state(strong_sig, good_quality, {"image_domain": "CLINICAL"}, thresholds)
    assert res_clin["reliability_status"] == "OUT_OF_DISTRIBUTION" and res_clin["abstained"] is True

    # 4b. OUT_OF_DISTRIBUTION (high energy score)
    high_energy_sig = dict(strong_sig)
    high_energy_sig["energy_score"] = -1.0
    res_energy = evaluate_reliability_state(high_energy_sig, good_quality, {"image_domain": "DERMOSCOPIC"}, thresholds)
    assert res_energy["reliability_status"] == "OUT_OF_DISTRIBUTION" and res_energy["abstained"] is True

    # 5. LOW_CONFIDENCE
    flat_logits = np.array([1.1, 1.0, 0.9, 0.8, 0.95, 1.05, 0.85], dtype=np.float64)
    flat_sig = compute_reliability_signals(flat_logits, temperature=2.5)
    # Keep energy safely below energy_max_ood so LOW_CONFIDENCE gate triggers cleanly
    flat_sig["energy_score"] = -9.0
    res_low = evaluate_reliability_state(flat_sig, good_quality, {"image_domain": "DERMOSCOPIC"}, thresholds)
    assert res_low["reliability_status"] == "LOW_CONFIDENCE" and res_low["abstained"] is True

    # 6. PREDICTION_AVAILABLE
    strong_sig_ok = dict(strong_sig)
    strong_sig_ok["energy_score"] = -9.0
    res_ok = evaluate_reliability_state(strong_sig_ok, good_quality, {"image_domain": "DERMOSCOPIC"}, thresholds)
    assert res_ok["reliability_status"] == "PREDICTION_AVAILABLE" and res_ok["abstained"] is False


def test_api_predict_returns_abstention_on_non_skin_and_tiny_images(tmp_path: Path, monkeypatch):
    ckpt_path = tmp_path / "isolated_ood.pt"
    _create_isolated_baseline_checkpoint(ckpt_path)
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")
    monkeypatch.setattr(inference_service, "get_predictor", lambda: predictor)

    client = TestClient(app)

    # High-contrast cyan/blue non-skin digital graphic -> passes quality gate, triggers UNSUPPORTED_IMAGE
    arr = np.zeros((224, 224, 3), dtype=np.uint8)
    arr[:, :, :] = [15, 200, 235]
    arr[::16, :, :] = [20, 40, 240]
    arr[:, ::16, :] = [10, 230, 120]
    non_skin = Image.fromarray(arr, mode="RGB")
    non_skin_bytes = _encode_png(non_skin)
    p_body, p_ct = _build_multipart("file", "nonskin.png", non_skin_bytes)
    r_pred = client.post("/api/v1/predict", headers={"Content-Type": p_ct}, data=p_body)
    assert r_pred.status_code == 200
    j_pred = r_pred.json()
    assert j_pred["abstained"] is True
    assert j_pred["reliability_status"] == "UNSUPPORTED_IMAGE"
    assert j_pred["image_domain"] == "UNSUPPORTED"
    assert len(j_pred["abstention_reasons"]) >= 1
    assert j_pred["predicted_code"] in CANONICAL_CLASSES
    assert len(j_pred["probabilities"]) == 7

    # Batch predict propagates the exact same abstention gates on a tiny flat image
    tiny = Image.new("RGB", (32, 32), color=(180, 140, 120))
    tiny_bytes = _encode_png(tiny)
    b_body, b_ct = _build_multipart("files", "tiny.png", tiny_bytes)
    r_batch = client.post("/api/v1/batch-predict", headers={"Content-Type": b_ct}, data=b_body)
    assert r_batch.status_code == 200
    item_pred = r_batch.json()["results"][0]["prediction"]
    assert item_pred["abstained"] is True
    assert item_pred["reliability_status"] == "INSUFFICIENT_IMAGE_QUALITY"


def test_model_info_exposes_calibration_fields(tmp_path: Path, monkeypatch):
    ckpt_path = tmp_path / "isolated_model_info.pt"
    _create_isolated_baseline_checkpoint(ckpt_path, temperature=1.0)
    monkeypatch.setattr(model_info_route, "_DEFAULT_CKPT", ckpt_path)

    client = TestClient(app)
    r = client.get("/api/v1/model-info")
    assert r.status_code == 200
    j = r.json()
    assert j["available"] is True
    assert j["checkpoint_temperature"] == 1.0
    assert j["calibration_status"] == "UNCALIBRATED"
