"""
DermaVision AI V17 — Phase 1 Geometry, EXIF Orientation & Float32 Alignment Tests.

Covers:
1. Portrait, landscape, and square image handling with exact output PNG alignment.
2. All 8 EXIF orientations (1..8) with exif_transpose FIRST, then RGB conversion,
   plus non-RGB color mode recording (`L`, `RGBA`).
3. Native float32 activation-map restoration & known marker coordinate back-projection
   within native resolution tolerance (`7x7` and `14x14`).
4. Probability parity within 0.0001 across CLI pipeline, /api/v1/predict,
   /api/v1/batch-predict, and /api/v1/explain.
5. Unrotated RGB images matching direct transform logits/probabilities identically.
"""

from __future__ import annotations

import base64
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
from backend.app.main import app
from backend.app.services import explain_service, inference_service
from dermavision.engine.checkpoint import CANONICAL_CLASSES
from dermavision.inference.geometry import (
    build_preprocessing_transform,
    load_and_preprocess_image,
    restore_activation_map_float32,
)
from dermavision.inference.predictor import DermaVisionPredictor
from dermavision.models import create_model
from dermavision.models.gradcam import GradCAM


def _create_isolated_baseline_checkpoint(ckpt_path: Path) -> None:
    torch.manual_seed(17)
    model = create_model(
        architecture="efficientnet_b0",
        variant="baseline",
        num_classes=len(CANONICAL_CLASSES),
        pretrained=False,
        dropout_rate=0.0,
    )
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


def _make_asymmetric_rgb(size: Tuple[int, int]) -> Image.Image:
    """Creates a spatially distinct image so any flip/rotation error is unmistakable."""
    w, h = size
    arr = np.full((h, w, 3), 210, dtype=np.uint8)
    # Top-left bright red block
    arr[: h // 3, : w // 3] = [235, 30, 30]
    # Bottom-right deep green lesion patch
    arr[(2 * h) // 3 :, (2 * w) // 3 :] = [20, 175, 45]
    # Top-right dark blue stripe
    arr[: h // 4, (2 * w) // 3 :] = [25, 40, 220]
    # Smooth central gradient for non-zero gradients
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    bump = np.exp(-(((xx - w * 0.42) / max(8.0, w * 0.18)) ** 2 + ((yy - h * 0.58) / max(8.0, h * 0.18)) ** 2))
    arr[:, :, 0] = np.clip(arr[:, :, 0].astype(np.float32) - bump * 95.0, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def _encode_image_bytes(img: Image.Image, fmt: str = "PNG") -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


def _decode_data_uri_size(data_uri: str) -> Tuple[int, int]:
    assert data_uri.startswith("data:image/png;base64,")
    raw = base64.b64decode(data_uri.split(",", 1)[1])
    with Image.open(io.BytesIO(raw)) as im:
        return im.size


def _build_multipart_upload(
    field_name: str,
    filename: str,
    content: bytes,
    content_type: str = "image/png",
    extra_fields: Dict[str, str] | None = None,
) -> Tuple[bytes, str]:
    boundary = "----DermaVisionPhase1Boundary42"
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


def test_portrait_landscape_square_geometry_and_provenance(tmp_path: Path, monkeypatch):
    ckpt_path = tmp_path / "phase1_shapes.pt"
    _create_isolated_baseline_checkpoint(ckpt_path)
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")
    monkeypatch.setattr(explain_service, "get_predictor", lambda: predictor)

    client = TestClient(app)
    shapes = [(180, 320), (320, 180), (224, 224)]
    for w, h in shapes:
        img = _make_asymmetric_rgb((w, h))
        png_bytes = _encode_image_bytes(img, "PNG")

        prep = load_and_preprocess_image(png_bytes)
        meta = prep.transform.to_dict()
        assert meta["original_width"] == w
        assert meta["original_height"] == h
        assert meta["oriented_size"] == [w, h]
        assert meta["color_mode"] == "RGB"
        assert meta["exif_orientation"] == 1
        assert meta["crop"] == "none"
        assert math.isclose(meta["resize_scale_x"], 224.0 / w, rel_tol=1e-4, abs_tol=1e-4)
        assert math.isclose(meta["resize_scale_y"], 224.0 / h, rel_tol=1e-4, abs_tol=1e-4)

        body, ct = _build_multipart_upload("file", f"shape_{w}x{h}.png", png_bytes)
        resp = client.post("/api/v1/explain", headers={"Content-Type": ct}, data=body)
        assert resp.status_code == 200
        j = resp.json()
        assert tuple(j["image_dimensions"]) == (w, h)
        assert tuple(j["native_map_resolution"]) == (7, 7)
        assert j["preprocessing"]["crop"] == "none"
        assert _decode_data_uri_size(j["original_image_base64"]) == (w, h)
        assert _decode_data_uri_size(j["heatmap_base64"]) == (w, h)
        assert _decode_data_uri_size(j["alpha_heatmap_base64"]) == (w, h)
        assert _decode_data_uri_size(j["raw_heatmap_base64"]) == (w, h)
        assert _decode_data_uri_size(j["contour_base64"]) == (w, h)


def test_all_eight_exif_orientations_and_color_modes():
    upright = _make_asymmetric_rgb((240, 160))
    upright_np = np.asarray(upright, dtype=np.float32)

    # Inverse transforms from canonical upright image to EXIF-tagged stored bitmap
    inverse_ops = {
        1: lambda im: im,
        2: lambda im: im.transpose(Image.Transpose.FLIP_LEFT_RIGHT),
        3: lambda im: im.transpose(Image.Transpose.ROTATE_180),
        4: lambda im: im.transpose(Image.Transpose.FLIP_TOP_BOTTOM),
        5: lambda im: im.transpose(Image.Transpose.TRANSPOSE),
        6: lambda im: im.transpose(Image.Transpose.ROTATE_90),
        7: lambda im: im.transpose(Image.Transpose.TRANSVERSE),
        8: lambda im: im.transpose(Image.Transpose.ROTATE_270),
    }

    for ori, inv_fn in inverse_ops.items():
        stored = inv_fn(upright)
        exif = Image.Exif()
        exif[274] = ori
        buf = io.BytesIO()
        stored.save(buf, format="JPEG", quality=98, subsampling=0, exif=exif.tobytes())
        raw_bytes = buf.getvalue()

        prep = load_and_preprocess_image(raw_bytes)
        meta = prep.transform.to_dict()
        expected_raw_w, expected_raw_h = (160, 240) if ori in (5, 6, 7, 8) else (240, 160)
        assert meta["exif_orientation"] == ori
        assert meta["original_width"] == expected_raw_w
        assert meta["original_height"] == expected_raw_h
        assert meta["oriented_size"] == [240, 160]
        assert meta["color_mode"] == "RGB"
        assert meta["crop"] == "none"

        got_np = np.asarray(prep.image_rgb, dtype=np.float32)
        mae = float(np.mean(np.abs(got_np - upright_np)))
        assert mae < 5.0, f"EXIF orientation {ori} failed alignment (MAE={mae})"

    # Verify non-RGB color modes (L grayscale, RGBA) are captured BEFORE RGB conversion
    for mode_name in ("L", "RGBA"):
        mode_img = upright.convert(mode_name)
        mode_bytes = _encode_image_bytes(mode_img, "PNG")
        prep_mode = load_and_preprocess_image(mode_bytes)
        m = prep_mode.transform.to_dict()
        assert m["color_mode"] == mode_name
        assert prep_mode.image_rgb.mode == "RGB"
        assert m["oriented_size"] == [240, 160]


def test_known_marker_native_map_back_projection_tolerance():
    test_cases = [
        ((180, 320), (7, 7), (1, 5)),
        ((320, 180), (7, 7), (5, 1)),
        ((224, 224), (14, 14), (3, 10)),
    ]
    for (w, h), (h_nat, w_nat), (spike_r, spike_c) in test_cases:
        native_map = np.zeros((h_nat, w_nat), dtype=np.float32)
        native_map[spike_r, spike_c] = 1.0

        geom = build_preprocessing_transform(
            raw_dimensions=(w, h),
            post_exif_dimensions=(w, h),
            model_input_size=(224, 224),
            native_map_resolution=(h_nat, w_nat),
        )
        restored, valid_mask = restore_activation_map_float32(native_map, geom)
        assert restored.dtype == np.float32
        assert restored.shape == (h, w)
        assert valid_mask.shape == (h, w)

        hotspot, hotspot_norm, _, _, _ = GradCAM._compute_saliency_metrics(
            cam_resized=restored,
            valid_mask=valid_mask,
            orig_w=w,
            orig_h=h,
            attr_status="OK",
            target_layer_name="features[-1]",
            norm_method="gradcam",
            predicted_class="nv",
            predicted_prob=0.5,
            resolved_class="nv",
            target_prob=0.5,
            native_resolution=(h_nat, w_nat),
        )
        assert hotspot is not None and hotspot_norm is not None

        expected_x = (spike_c + 0.5) * (float(w) / float(w_nat))
        expected_y = (spike_r + 0.5) * (float(h) / float(h_nat))
        tol_x = math.ceil(float(w) / (2.0 * float(w_nat))) + 1
        tol_y = math.ceil(float(h) / (2.0 * float(h_nat))) + 1

        assert abs(hotspot["x"] - expected_x) <= tol_x
        assert abs(hotspot["y"] - expected_y) <= tol_y

        expected_nx = (spike_c + 0.5) / float(w_nat)
        expected_ny = (spike_r + 0.5) / float(h_nat)
        assert abs(hotspot_norm["x"] - expected_nx) <= (1.0 / float(w_nat)) + 0.02
        assert abs(hotspot_norm["y"] - expected_ny) <= (1.0 / float(h_nat)) + 0.02


def test_cli_and_api_probability_parity_within_1e4(tmp_path: Path, monkeypatch):
    ckpt_path = tmp_path / "phase1_parity.pt"
    _create_isolated_baseline_checkpoint(ckpt_path)
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")
    monkeypatch.setattr(inference_service, "get_predictor", lambda: predictor)
    monkeypatch.setattr(explain_service, "get_predictor", lambda: predictor)

    img = _make_asymmetric_rgb((210, 315))
    img_path = tmp_path / "parity_portrait.png"
    img_bytes = _encode_image_bytes(img, "PNG")
    img_path.write_bytes(img_bytes)

    # 1. CLI shared loader path
    cli_prep = load_and_preprocess_image(img_path)
    cli_res = predictor.predict_preprocessed(cli_prep)
    cli_probs = cli_res["probabilities"]

    client = TestClient(app)

    # 2. /api/v1/predict
    p_body, p_ct = _build_multipart_upload("file", "parity_portrait.png", img_bytes)
    r_pred = client.post("/api/v1/predict", headers={"Content-Type": p_ct}, data=p_body)
    assert r_pred.status_code == 200
    pred_json = r_pred.json()
    assert pred_json["preprocessing"]["crop"] == "none"

    # 3. /api/v1/batch-predict
    b_body, b_ct = _build_multipart_upload("files", "parity_portrait.png", img_bytes)
    r_batch = client.post("/api/v1/batch-predict", headers={"Content-Type": b_ct}, data=b_body)
    assert r_batch.status_code == 200
    batch_probs = r_batch.json()["results"][0]["prediction"]["probabilities"]

    # 4. /api/v1/explain
    e_body, e_ct = _build_multipart_upload("file", "parity_portrait.png", img_bytes)
    r_exp = client.post("/api/v1/explain", headers={"Content-Type": e_ct}, data=e_body)
    assert r_exp.status_code == 200
    exp_json = r_exp.json()
    assert exp_json["predicted_class"] == cli_res["predicted_code"]
    assert abs(float(exp_json["predicted_probability"]) - float(cli_res["confidence"])) <= 0.0001

    for cls_code in CANONICAL_CLASSES:
        c_val = float(cli_probs[cls_code])
        assert abs(float(pred_json["probabilities"][cls_code]) - c_val) <= 0.0001
        assert abs(float(batch_probs[cls_code]) - c_val) <= 0.0001


def test_unrotated_images_match_direct_rgb_transform(tmp_path: Path):
    from torchvision import transforms as T

    ckpt_path = tmp_path / "phase1_invariance.pt"
    _create_isolated_baseline_checkpoint(ckpt_path)
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")

    img = _make_asymmetric_rgb((300, 200))
    legacy_transform = T.Compose(
        [
            T.Resize((224, 224)),
            T.ToTensor(),
            T.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
        ]
    )
    legacy_tensor = legacy_transform(img.convert("RGB")).unsqueeze(0).to(predictor.device)
    with torch.inference_mode():
        legacy_logits = predictor.model(legacy_tensor).squeeze(0).cpu().numpy()

    prep = load_and_preprocess_image(_encode_image_bytes(img, "PNG"))
    res = predictor.predict_preprocessed(prep)
    got_logits = np.asarray([res["raw_logits"][c] for c in CANONICAL_CLASSES], dtype=np.float64)
    expected_logits = np.asarray([round(float(x), 4) for x in legacy_logits], dtype=np.float64)

    assert np.max(np.abs(got_logits - expected_logits)) <= 1e-4
