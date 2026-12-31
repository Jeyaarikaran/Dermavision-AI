"""
DermaVision AI V17.0.2 — Real Inference, Authentication & Grad-CAM Smoke Tests (Check #19).

Uses isolated temporary checkpoints (`pretrained=False`) and zero-dependency ASGI calls so
that real PyTorch EfficientNet-B0 inference, Grad-CAM hook activation/backprop, FastAPI
`/api/v1/predict` + `/api/v1/explain`, and `scrypt` authentication execute offline without
modifying `artifacts/checkpoints/best_model.pt`.
"""

from __future__ import annotations

import base64
import io
import sys
from pathlib import Path
from typing import Tuple

import numpy as np
import torch
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from asgi_client import SyncASGIClient as TestClient
from backend.app.core import security
from backend.app.main import app
from backend.app.services import explain_service, inference_service
from dermavision.engine.checkpoint import CANONICAL_CLASSES, compute_checkpoint_sha256
from dermavision.inference.predictor import DermaVisionPredictor
from dermavision.models import create_model
from dermavision.models.gradcam import GradCAM
from backend.app.services.image_validation import MAX_BATCH_FILES


def _create_isolated_baseline_checkpoint(ckpt_path: Path) -> str:
    torch.manual_seed(7)
    model = create_model(
        architecture="efficientnet_b0",
        variant="baseline",
        num_classes=len(CANONICAL_CLASSES),
        pretrained=False,
        dropout_rate=0.0,
    )
    # Calibrate BatchNorm running statistics via cumulative moving average so the
    # isolated offline checkpoint mirrors a trained backbone's O(1) feature scale
    # rather than attenuating through 16 uncalibrated MBConv+SE blocks.
    bn_momenta = []
    for mod in model.modules():
        if isinstance(mod, torch.nn.BatchNorm2d):
            bn_momenta.append((mod, mod.momentum))
            mod.reset_running_stats()
            mod.momentum = None
    model.train()
    with torch.no_grad():
        for _ in range(2):
            model(torch.randn(4, 3, 224, 224))
    for mod, orig_momentum in bn_momenta:
        mod.momentum = orig_momentum
    model.eval()

    payload = {
        "epoch": 1,
        "best_val_macro_f1": 0.5,
        "arch_variant": "baseline",
        "temperature": 1.0,
        "classes": list(CANONICAL_CLASSES),
        "class_to_idx": {c: i for i, c in enumerate(CANONICAL_CLASSES)},
        "idx_to_class": {i: c for i, c in enumerate(CANONICAL_CLASSES)},
        "model_state_dict": model.state_dict(),
        "config": {"architecture": "efficientnet_b0", "training_regime": "full_finetune"},
    }
    ckpt_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, ckpt_path)
    return compute_checkpoint_sha256(ckpt_path)


def _make_sample_lesion_png_bytes(size: Tuple[int, int] = (240, 200)) -> Tuple[Image.Image, bytes]:
    rng = np.random.default_rng(123)
    h, w = size[1], size[0]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((yy - h * 0.5) / (h * 0.25)) ** 2 + ((xx - w * 0.5) / (w * 0.25)) ** 2
    mask = np.clip(1.0 - r2, 0.0, 1.0)
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :, 0] = np.clip((1.0 - mask) * 215 + mask * 110 + rng.normal(0, 8, (h, w)), 0, 255)
    arr[:, :, 1] = np.clip((1.0 - mask) * 180 + mask * 70 + rng.normal(0, 8, (h, w)), 0, 255)
    arr[:, :, 2] = np.clip((1.0 - mask) * 160 + mask * 60 + rng.normal(0, 8, (h, w)), 0, 255)
    pil_img = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    return pil_img, buf.getvalue()


def _build_multipart_upload(
    field_name: str,
    filename: str,
    content: bytes,
    content_type: str = "image/png",
    extra_fields: dict[str, str] | None = None,
) -> Tuple[bytes, str]:
    boundary = "----DermaVisionSmokeBoundary7d9e3f"
    parts: list[bytes] = []
    if extra_fields:
        for k, v in extra_fields.items():
            parts.append(
                (
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{k}"\r\n\r\n'
                    f"{v}\r\n"
                ).encode("utf-8")
            )
    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8")
        + content
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def test_real_predictor_and_gradcam_cpu_smoke(tmp_path: Path):
    ckpt_path = tmp_path / "artifacts" / "checkpoints" / "smoke_best.pt"
    full_sha = _create_isolated_baseline_checkpoint(ckpt_path)

    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")
    pil_img, _ = _make_sample_lesion_png_bytes((240, 200))

    res = predictor.predict(pil_img)
    assert res["predicted_code"] in CANONICAL_CLASSES
    assert set(res["probabilities"].keys()) == set(CANONICAL_CLASSES)
    assert abs(sum(res["probabilities"].values()) - 1.0) < 1e-3
    assert res["checkpoint_sha256"] == full_sha[:16]
    assert res["inference_ms"] >= 0.0

    # Real Grad-CAM forward + backward pass on EfficientNet-B0 features[-1]
    gradcam = GradCAM(model=predictor.model, device="cpu")
    heatmap = gradcam.generate_heatmap(predictor.transform(pil_img), target_class_idx=4)
    assert heatmap.shape == (224, 224)
    assert np.isfinite(heatmap).all()
    assert float(heatmap.min()) >= 0.0 and float(heatmap.max()) <= 1.0
    assert len(gradcam.target_layer._forward_hooks) == 0
    assert len(gradcam.target_layer._backward_hooks) == 0

    # Verify guaranteed non-degenerate OK attribution on the model's top predicted class
    overlay_top = gradcam.generate_overlay(pil_img, target_class=res["predicted_code"])
    assert overlay_top["target_class"] == res["predicted_code"]
    assert overlay_top["attribution_status"] == "OK"
    assert 0 <= overlay_top["hotspot_coords"]["x"] < 240
    assert 0 <= overlay_top["hotspot_coords"]["y"] < 200
    assert 0.0 <= overlay_top["hotspot_coords_norm"]["x"] <= 1.0
    assert 0.0 <= overlay_top["hotspot_coords_norm"]["y"] <= 1.0

    # Verify explicit target_class="mel" contract (honest hotspot bounds when OK, None when flat)
    overlay = gradcam.generate_overlay(pil_img, target_class="mel")
    assert overlay["target_class"] == "mel"
    assert overlay["heatmap_base64"].startswith("data:image/png;base64,")
    assert overlay["raw_heatmap_base64"].startswith("data:image/png;base64,")
    assert overlay["contour_base64"].startswith("data:image/png;base64,")
    assert overlay["contour_base64"] != overlay["heatmap_base64"]
    if overlay["attribution_status"] == "OK":
        assert 0 <= overlay["hotspot_coords"]["x"] < 240
        assert 0 <= overlay["hotspot_coords"]["y"] < 200
        assert 0.0 <= overlay["hotspot_coords_norm"]["x"] <= 1.0
        assert 0.0 <= overlay["hotspot_coords_norm"]["y"] <= 1.0
    else:
        assert overlay["attribution_status"] == "FLAT_OR_ZERO_GRADIENT"
        assert overlay["hotspot_coords"] is None
        assert overlay["hotspot_coords_norm"] is None
    assert tuple(overlay["image_dimensions"]) == (240, 200)
    assert len(gradcam.target_layer._forward_hooks) == 0
    assert len(gradcam.target_layer._backward_hooks) == 0


def test_api_predict_explain_and_auth_smoke(tmp_path: Path, monkeypatch):
    ckpt_path = tmp_path / "artifacts" / "checkpoints" / "smoke_api.pt"
    full_sha = _create_isolated_baseline_checkpoint(ckpt_path)
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")

    monkeypatch.setattr(inference_service, "get_predictor", lambda: predictor)
    monkeypatch.setattr(explain_service, "get_predictor", lambda: predictor)

    # Scrypt auth flow smoke check
    monkeypatch.setenv("DERMAVISION_USERS_FILE", str(tmp_path / "users.json"))
    monkeypatch.setenv("DERMAVISION_AUTH_SECRET", "smoke-test-secret-0123456789")
    security.clear_revoked_tokens_for_test()
    security.save_user_record(
        email="smoke@example.org",
        password="SmokePassword123!",
        role="researcher",
        name="Smoke Researcher",
    )

    client = TestClient(app)

    r_login = client.post(
        "/api/v1/auth/login",
        json={"email": "smoke@example.org", "password": "SmokePassword123!"},
    )
    assert r_login.status_code == 200
    token = r_login.json()["access_token"]
    r_me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r_me.status_code == 200
    assert r_me.json()["email"] == "smoke@example.org"

    # Real /api/v1/predict multipart smoke
    _, png_bytes = _make_sample_lesion_png_bytes((224, 224))
    pred_body, pred_ct = _build_multipart_upload("file", "lesion_smoke.png", png_bytes)
    r_pred = client.post("/api/v1/predict", headers={"Content-Type": pred_ct}, data=pred_body)
    assert r_pred.status_code == 200
    pred_json = r_pred.json()
    assert pred_json["predicted_code"] in CANONICAL_CLASSES
    assert pred_json["checkpoint_sha256"] == full_sha[:16]
    assert len(pred_json["probabilities"]) == 7

    # Real /api/v1/explain multipart smoke (explicit target_class + guaranteed top predicted class)
    top_cls = pred_json["predicted_code"]
    exp_top_body, exp_top_ct = _build_multipart_upload(
        "file", "lesion_smoke.png", png_bytes, extra_fields={"target_class": top_cls}
    )
    r_exp_top = client.post("/api/v1/explain", headers={"Content-Type": exp_top_ct}, data=exp_top_body)
    assert r_exp_top.status_code == 200
    exp_top = r_exp_top.json()
    assert exp_top["target_class"] == top_cls
    assert exp_top["attribution_status"] == "OK"
    assert 0.0 <= exp_top["lesion_center_norm"]["x"] <= 1.0
    assert 0.0 <= exp_top["lesion_center_norm"]["y"] <= 1.0

    exp_body, exp_ct = _build_multipart_upload(
        "file", "lesion_smoke.png", png_bytes, extra_fields={"target_class": "mel"}
    )
    r_exp = client.post("/api/v1/explain", headers={"Content-Type": exp_ct}, data=exp_body)
    assert r_exp.status_code == 200
    exp_json = r_exp.json()
    assert exp_json["target_class"] == "mel"
    assert exp_json["heatmap_base64"].startswith("data:image/png;base64,")
    assert exp_json["raw_heatmap_base64"].startswith("data:image/png;base64,")
    assert exp_json["contour_base64"].startswith("data:image/png;base64,")
    assert exp_json["contour_base64"] != exp_json["heatmap_base64"]
    if exp_json["attribution_status"] == "OK":
        assert 0.0 <= exp_json["lesion_center_norm"]["x"] <= 1.0
        assert 0.0 <= exp_json["lesion_center_norm"]["y"] <= 1.0
    else:
        assert exp_json["attribution_status"] == "FLAT_OR_ZERO_GRADIENT"
        assert exp_json["lesion_center_norm"] is None
    assert exp_json["image_dimensions"] == [224, 224]
    raw_png = base64.b64decode(exp_json["heatmap_base64"].split(",", 1)[1])
    with Image.open(io.BytesIO(raw_png)) as hm_im:
        assert hm_im.size == (224, 224)

    # Second explain request proves no hook leaks across requests
    r_exp2 = client.post("/api/v1/explain", headers={"Content-Type": exp_ct}, data=exp_body)
    assert r_exp2.status_code == 200
    assert len(predictor.model.features[-1]._forward_hooks) == 0
    assert len(predictor.model.features[-1]._backward_hooks) == 0


def _build_multi_file_upload(files: list[tuple[str, bytes, str]]) -> Tuple[bytes, str]:
    boundary = "----DermaVisionBatchBoundary8a2c"
    parts: list[bytes] = []
    for filename, content, ctype in files:
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'
                f"Content-Type: {ctype}\r\n\r\n"
            ).encode("utf-8")
            + content
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def test_upload_validation_and_batch_predict_guards(tmp_path: Path, monkeypatch):
    ckpt_path = tmp_path / "artifacts" / "checkpoints" / "smoke_guard.pt"
    _create_isolated_baseline_checkpoint(ckpt_path)
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")
    monkeypatch.setattr(inference_service, "get_predictor", lambda: predictor)
    monkeypatch.setattr(explain_service, "get_predictor", lambda: predictor)

    client = TestClient(app)

    # 1. Disguised non-image payload rejected via magic byte check on /predict & /explain
    bad_body, bad_ct = _build_multipart_upload("file", "spoofed.png", b"NOT_A_VALID_PNG_BINARY_12345")
    assert client.post("/api/v1/predict", headers={"Content-Type": bad_ct}, data=bad_body).status_code == 400
    assert client.post("/api/v1/explain", headers={"Content-Type": bad_ct}, data=bad_body).status_code == 400

    # 2. Oversized image payload (>15MB) rejected with 413
    oversized = b"\x89PNG\r\n\x1a\n" + (b"0" * (16 * 1024 * 1024))
    big_body, big_ct = _build_multipart_upload("file", "huge.png", oversized)
    assert client.post("/api/v1/predict", headers={"Content-Type": big_ct}, data=big_body).status_code == 413

    # 3. Mixed batch predict handles per-file validation cleanly and enforces MAX_BATCH_FILES
    _, png_bytes = _make_sample_lesion_png_bytes((224, 224))
    batch_body, batch_ct = _build_multi_file_upload([
        ("good.png", png_bytes, "image/png"),
        ("bad.png", b"corrupt_magic_bytes_here", "image/png"),
    ])
    r_batch = client.post("/api/v1/batch-predict", headers={"Content-Type": batch_ct}, data=batch_body)
    assert r_batch.status_code == 200
    b_json = r_batch.json()
    assert b_json["total_processed"] == 2
    assert b_json["successful"] == 1
    assert b_json["failed"] == 1

    too_many_body, too_many_ct = _build_multi_file_upload(
        [(f"img_{i}.png", png_bytes, "image/png") for i in range(MAX_BATCH_FILES + 1)]
    )
    assert client.post("/api/v1/batch-predict", headers={"Content-Type": too_many_ct}, data=too_many_body).status_code == 400


def test_gradcam_plusplus_alpha_overlay_invalid_class_and_concurrency(tmp_path: Path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    ckpt_path = tmp_path / "artifacts" / "checkpoints" / "smoke_xai_v17.pt"
    _create_isolated_baseline_checkpoint(ckpt_path)
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")
    monkeypatch.setattr(inference_service, "get_predictor", lambda: predictor)
    monkeypatch.setattr(explain_service, "get_predictor", lambda: predictor)

    client = TestClient(app)
    _, rect_png = _make_sample_lesion_png_bytes((320, 240))

    # 1. Invalid target_class and invalid method must return HTTP 400 (no silent fallback to mel)
    bad_cls_body, bad_cls_ct = _build_multipart_upload(
        "file", "rect.png", rect_png, extra_fields={"target_class": "not_a_class"}
    )
    assert client.post("/api/v1/explain", headers={"Content-Type": bad_cls_ct}, data=bad_cls_body).status_code == 400

    bad_m_body, bad_m_ct = _build_multipart_upload(
        "file", "rect.png", rect_png, extra_fields={"target_class": "mel", "method": "invalid_algo"}
    )
    assert client.post("/api/v1/explain", headers={"Content-Type": bad_m_ct}, data=bad_m_body).status_code == 400

    # 2. Omitted target_class defaults to genuine top predicted class + Grad-CAM++ RGBA alpha overlay on 320x240
    auto_body, auto_ct = _build_multipart_upload(
        "file", "rect.png", rect_png, extra_fields={"method": "gradcam++"}
    )
    r_auto = client.post("/api/v1/explain", headers={"Content-Type": auto_ct}, data=auto_body)
    assert r_auto.status_code == 200
    exp_json = r_auto.json()
    assert exp_json["target_class"] == exp_json["predicted_class"]
    assert exp_json["image_dimensions"] == [320, 240]
    assert exp_json["alpha_heatmap_base64"].startswith("data:image/png;base64,")
    assert exp_json["contour_base64"].startswith("data:image/png;base64,")
    assert exp_json["contour_base64"] != exp_json["heatmap_base64"]
    assert exp_json["attribution_status"] == "OK"
    assert 0.0 <= exp_json["weighted_centroid_norm"]["x"] <= 1.0
    assert 0.0 <= exp_json["weighted_centroid_norm"]["y"] <= 1.0
    sm = exp_json["saliency_metrics"]
    assert sm["method_code"] == "gradcam++"
    assert 0.0 <= sm["high_activation_area_pct"] <= 100.0
    assert 0.0 <= sm["border_attention_ratio"] <= 1.0

    alpha_bytes = base64.b64decode(exp_json["alpha_heatmap_base64"].split(",", 1)[1])
    with Image.open(io.BytesIO(alpha_bytes)) as alpha_im:
        assert alpha_im.mode == "RGBA"
        assert alpha_im.size == (320, 240)

    # 3. Predict returns explicit quality_status & domain_suitability_status
    pred_body, pred_ct = _build_multipart_upload("file", "rect.png", rect_png)
    r_pred = client.post("/api/v1/predict", headers={"Content-Type": pred_ct}, data=pred_body)
    assert r_pred.status_code == 200
    p_json = r_pred.json()
    assert p_json["quality"]["quality_status"] in {"GOOD", "WARNING"}
    assert p_json["domain_suitability_status"] == "DOMAIN_SUITABILITY_UNVERIFIED"

    # 4. Concurrent /predict and /explain share MODEL_EXECUTION_LOCK without hook leaks or race errors
    def _worker(idx: int) -> int:
        c = TestClient(app)
        if idx % 2 == 0:
            b, ct = _build_multipart_upload("file", f"p_{idx}.png", rect_png)
            return c.post("/api/v1/predict", headers={"Content-Type": ct}, data=b).status_code
        m = "gradcam++" if idx % 4 == 1 else "gradcam"
        b, ct = _build_multipart_upload("file", f"e_{idx}.png", rect_png, extra_fields={"method": m})
        return c.post("/api/v1/explain", headers={"Content-Type": ct}, data=b).status_code

    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = list(pool.map(_worker, range(6)))
    assert codes == [200] * 6
    assert len(predictor.model.features[-1]._forward_hooks) == 0
    assert len(predictor.model.features[-1]._backward_hooks) == 0
