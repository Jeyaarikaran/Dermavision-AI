"""
DermaVision AI V17 — Exhaustive Full-Stack Audit Regression Tests.

Covers critical ML, security, concurrency, API contract, and data-integrity fixes:
1. CheckpointManager protects BOTH best_model.pt and last_checkpoint.pt before any write.
2. FocalLoss computes unweighted p_t and registers alpha as a device-moving buffer.
3. compute_ovr_roc_auc handles score ties with average mid-ranks and returns None on single-class splits;
   TemperatureScaler enforces strictly positive T.
4. Grad-CAM++ denominator stability under negative activations, transformer attention detach & dynamic pos_embed,
   and strict model variant validation.
5. /api/v1/batch-predict preserves exact input index order and propagates HTTP 503 when model is unavailable.
6. /api/v1/evaluation rejects path-traversal run_id with HTTP 400 and loads valid isolated training_runs.
7. Non-ASCII Bearer token returns HTTP 401 (never 500), corrupt users.json is never wiped,
   admin POST /training/jobs returns HTTP 501, and GET /auth/status works.
8. /api/v1/dataset/explorer handles NaN search fields and non-numeric age; /dataset/image enforces RAW_DATA_ROOT.
9. /api/v1/admin/dataset/status surfaces missing_files/corrupt_files, tolerates malformed counter types,
   and POST /dataset/validate preserves audit_timestamp while recording validated_at.
10. /api/v1/system/monitoring returns hardware telemetry and security headers are applied across responses.
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
from pathlib import Path
from typing import Tuple

import numpy as np
import pytest
import torch
import torch.nn as nn
import torch.nn.functional as F
from fastapi import HTTPException, status
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from asgi_client import SyncASGIClient as TestClient
from backend.app.api.routes import admin as admin_route
from backend.app.api.routes import dataset_explorer as explorer_route
from backend.app.api.routes import experiments as exp_route
from backend.app.api.routes import system as system_route
from backend.app.core import security
from backend.app.main import app
from backend.app.services import inference_service
from dermavision.engine.checkpoint import (
    CANONICAL_CLASSES,
    ChampionOverwriteError,
    CheckpointManager,
)
from dermavision.engine.trainer import FocalLoss
from dermavision.evaluation.calibration import TemperatureScaler
from dermavision.evaluation.metrics import compute_ovr_roc_auc
from dermavision.inference.predictor import DermaVisionPredictor
from dermavision.models import create_model
from dermavision.models.gradcam import GradCAM
from dermavision.models.transformer import VisionTransformerBridge


def _make_png_bytes(size: Tuple[int, int] = (64, 48), color: Tuple[int, int, int] = (140, 90, 80)) -> bytes:
    im = Image.new("RGB", size, color=color)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def _build_multi_upload(items: list[tuple[str, bytes, str]]) -> Tuple[bytes, str]:
    boundary = "----DermaVisionAuditRegressionBoundary9911"
    parts: list[bytes] = []
    for filename, payload, ctype in items:
        parts.append(
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'
                f"Content-Type: {ctype}\r\n\r\n"
            ).encode("utf-8")
            + payload
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def test_checkpoint_manager_protects_both_best_and_last_before_write(tmp_path: Path):
    ckpt_dir = tmp_path / "protected_ckpts"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    best_p = ckpt_dir / "best_model.pt"
    last_p = ckpt_dir / "last_checkpoint.pt"
    best_sentinel = b"SENTINEL_BEST_DO_NOT_OVERWRITE"
    last_sentinel = b"SENTINEL_LAST_DO_NOT_OVERWRITE"
    best_p.write_bytes(best_sentinel)
    last_p.write_bytes(last_sentinel)

    mgr = CheckpointManager(
        checkpoint_dir=ckpt_dir,
        protected_paths=[best_p, last_p],
        allow_champion_overwrite=False,
    )
    tiny = nn.Linear(4, 7)

    with pytest.raises(ChampionOverwriteError):
        mgr.save(
            model=tiny,
            optimizer=None,
            scheduler=None,
            epoch=1,
            metrics={},
            best_val_macro_f1=0.5,
            arch_variant="baseline",
            is_best=True,
        )

    assert best_p.read_bytes() == best_sentinel
    assert last_p.read_bytes() == last_sentinel

    # Even if only best_model.pt is protected, last_checkpoint.pt must NOT be clobbered before failure
    mgr_best_only = CheckpointManager(
        checkpoint_dir=ckpt_dir,
        protected_paths=[best_p],
        allow_champion_overwrite=False,
    )
    with pytest.raises(ChampionOverwriteError):
        mgr_best_only.save(
            model=tiny,
            optimizer=None,
            scheduler=None,
            epoch=2,
            metrics={},
            best_val_macro_f1=0.6,
            arch_variant="baseline",
            is_best=True,
        )
    assert last_p.read_bytes() == last_sentinel


def test_focal_loss_exact_formula_and_buffer_registration():
    alpha = torch.tensor([1.0, 2.0, 0.5, 1.5, 3.0, 0.25, 1.2], dtype=torch.float32)
    criterion = FocalLoss(alpha=alpha, gamma=2.0)

    buffer_names = dict(criterion.named_buffers())
    assert "alpha" in buffer_names

    logits = torch.tensor([[1.2, -0.3, 0.4, 0.0, 2.1, -1.0, 0.2], [-0.5, 1.7, 0.1, 0.2, -0.4, 0.9, 0.0]])
    targets = torch.tensor([4, 1], dtype=torch.long)

    got = criterion(logits, targets)
    ce_raw = F.cross_entropy(logits, targets, reduction="none")
    pt = torch.exp(-ce_raw)
    expected = (alpha[targets] * ((1.0 - pt) ** 2.0) * ce_raw).mean()
    assert torch.isclose(got, expected, atol=1e-6)


def test_metrics_tie_handling_single_class_none_and_positive_temperature():
    # Equal scores -> exact 0.5 via average mid-ranks (regardless of sample order)
    y_true = np.array([1, 0, 1, 0])
    tied_scores = np.array([0.5, 0.5, 0.5, 0.5])
    assert compute_ovr_roc_auc(y_true, tied_scores) == 0.5

    # Perfect separation -> 1.0
    assert compute_ovr_roc_auc(np.array([0, 0, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9])) == 1.0

    # Single-class edge case -> None (never fabricated 0.5)
    assert compute_ovr_roc_auc(np.array([0, 0, 0]), np.array([0.1, 0.5, 0.9])) is None

    # TemperatureScaler enforces strictly positive temperature
    scaler = TemperatureScaler(init_temperature=1.0)
    val_logits = torch.randn(32, 7) * 5.0
    val_labels = torch.randint(0, 7, (32,))
    opt_t = scaler.fit(val_logits, val_labels, max_iter=15)
    assert np.isfinite(opt_t)
    assert 0.05 <= opt_t <= 50.0


def test_gradcam_plusplus_negative_activations_transformer_detach_and_variant_validation():
    with pytest.raises(ValueError, match="Unsupported model variant"):
        create_model("efficientnet_b0", variant="nonexistent_variant", num_classes=7, pretrained=False)

    # VisionTransformerBridge: detached attention weights + dynamic spatial pos_embed interpolation
    bridge = VisionTransformerBridge(in_channels=32, num_tokens=49, num_heads=4, num_layers=1)
    x_large = torch.randn(1, 32, 8, 8, requires_grad=True)  # 64 tokens > 49
    out_large = bridge(x_large)
    assert out_large.shape == (1, 32, 8, 8)
    attn = bridge.get_attention_maps()
    assert attn is not None
    assert attn.requires_grad is False

    # Model producing negative pre-pool activations (like SiLU/LayerNorm) stays finite under Grad-CAM++
    class NegActNet(nn.Module):
        def __init__(self):
            super().__init__()
            self.features = nn.Sequential(
                nn.Conv2d(3, 8, kernel_size=3, padding=1),
                nn.SiLU(),
            )
            self.pool = nn.AdaptiveAvgPool2d(1)
            self.head = nn.Linear(8, 7)

        def forward(self, x):
            f = self.features(x)
            return self.head(self.pool(f).flatten(1))

    torch.manual_seed(42)
    net = NegActNet()
    with torch.no_grad():
        net.features[0].bias.fill_(-1.5)
    gcam = GradCAM(model=net, device="cpu")
    img = Image.new("RGB", (96, 96), color=(120, 80, 70))
    res = gcam.generate_overlay(img, target_class=None, method="gradcam++")
    assert res["attribution_status"] in {"OK", "FLAT_OR_ZERO_GRADIENT"}
    assert res["heatmap_base64"].startswith("data:image/png;base64,")
    assert len(gcam.target_layer._forward_hooks) == 0

    # Zeroed classifier weights must honestly report FLAT_OR_ZERO_GRADIENT and omit hotspot
    with torch.no_grad():
        net.head.weight.zero_()
    res_flat = gcam.generate_overlay(img, target_class="mel", method="gradcam")
    assert res_flat["attribution_status"] == "FLAT_OR_ZERO_GRADIENT"
    assert res_flat["hotspot_coords"] is None
    assert res_flat["hotspot_coords_norm"] is None
    assert len(gcam.target_layer._forward_hooks) == 0


def test_batch_predict_preserves_index_order_and_propagates_503(tmp_path: Path, monkeypatch):
    torch.manual_seed(11)
    model = create_model("efficientnet_b0", variant="baseline", num_classes=7, pretrained=False, dropout_rate=0.0)
    ckpt_path = tmp_path / "batch_test.pt"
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
            "config": {"architecture": "efficientnet_b0", "training_regime": "test"},
        },
        ckpt_path,
    )
    predictor = DermaVisionPredictor(checkpoint_path=ckpt_path, device="cpu")
    monkeypatch.setattr(inference_service, "get_predictor", lambda: predictor)

    client = TestClient(app)
    valid_png = _make_png_bytes((64, 64))
    body, ct = _build_multi_upload([
        ("0_bad.txt", b"plain text", "text/plain"),
        ("1_good.png", valid_png, "image/png"),
        ("2_spoof.png", b"NOT_PNG_BYTES_AT_ALL", "image/png"),
    ])
    resp = client.post("/api/v1/batch-predict", headers={"Content-Type": ct}, data=body)
    assert resp.status_code == 200
    payload = resp.json()
    assert [item["filename"] for item in payload["results"]] == ["0_bad.txt", "1_good.png", "2_spoof.png"]
    assert payload["results"][0]["error"] is not None
    assert payload["results"][1]["prediction"] is not None
    assert payload["results"][2]["error"] is not None
    assert payload["successful"] == 1
    assert payload["failed"] == 2

    # Service outage (503) must propagate instead of returning HTTP 200
    def _raise_503():
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Checkpoint missing")

    monkeypatch.setattr(inference_service, "get_predictor", _raise_503)
    body_one, ct_one = _build_multi_upload([("ok.png", valid_png, "image/png")])
    resp_503 = client.post("/api/v1/batch-predict", headers={"Content-Type": ct_one}, data=body_one)
    assert resp_503.status_code == 503


def test_evaluation_run_id_traversal_rejected_and_isolated_run_served(tmp_path: Path, monkeypatch):
    artifacts_dir = tmp_path / "artifacts"
    iso_run_dir = artifacts_dir / "training_runs" / "exp_iso_01"
    iso_run_dir.mkdir(parents=True, exist_ok=True)
    (iso_run_dir / "evaluation_results.json").write_text(
        json.dumps(
            {
                "experiment_id": "exp_iso_01",
                "epoch": 4,
                "split_id": "unified_val.csv",
                "test_samples": 100,
                "metrics": {"overall_accuracy": 0.77, "balanced_accuracy": 0.65, "macro_f1": 0.64, "per_class": {}},
                "confusion_matrix": [[0] * 7 for _ in range(7)],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(exp_route, "ARTIFACTS_DIR", artifacts_dir)
    client = TestClient(app)

    for bad_id in ("..", ".", "../evaluation_results", "foo/bar", "foo\\bar"):
        r_bad = client.get(f"/api/v1/evaluation?run_id={bad_id}")
        assert r_bad.status_code == 400

    r_ok = client.get("/api/v1/evaluation?run_id=exp_iso_01")
    assert r_ok.status_code == 200
    data = r_ok.json()
    assert data["available"] is True
    assert data["split_id"] == "unified_val.csv"
    assert data["model_variant"] == "unknown"


def test_security_non_ascii_token_401_corrupt_store_and_admin_501(tmp_path: Path, monkeypatch):
    users_file = tmp_path / "users.json"
    monkeypatch.setenv("DERMAVISION_USERS_FILE", str(users_file))
    monkeypatch.setenv("DERMAVISION_AUTH_SECRET", "audit-regression-secret-0123456789")
    security.clear_revoked_tokens_for_test()

    client = TestClient(app)

    # Non-ASCII Bearer token must return 401, never 500
    r_non_ascii = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer dv1.héllo.sig"})
    assert r_non_ascii.status_code == 401

    # auth/status works without credentials
    r_st = client.get("/api/v1/auth/status")
    assert r_st.status_code == 200
    assert r_st.json()["auth_configured"] is False

    # Create admin user and confirm POST /admin/training/jobs returns 501
    security.save_user_record(email="admin@example.org", password="StrongPassword123!", role="admin", name="Admin")
    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.org", "password": "StrongPassword123!"},
    ).json()["access_token"]
    r_501 = client.post(
        "/api/v1/admin/training/jobs",
        headers={"Authorization": f"Bearer {tok}"},
        json={"epochs": 1},
    )
    assert r_501.status_code == 501

    # Corrupt users.json must raise RuntimeError instead of wiping existing accounts
    users_file.write_text("{corrupt json", encoding="utf-8")
    with pytest.raises(RuntimeError, match="corrupted"):
        security.save_user_record(email="second@example.org", password="AnotherPassword123!", role="viewer")
    assert users_file.read_text(encoding="utf-8") == "{corrupt json"


def test_dataset_explorer_nan_search_non_numeric_age_and_path_containment(tmp_path: Path, monkeypatch):
    manifests_dir = tmp_path / "data" / "manifests"
    raw_dir = tmp_path / "data" / "raw"
    outside_dir = tmp_path / "outside"
    manifests_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    outside_dir.mkdir(parents=True, exist_ok=True)

    good_img = raw_dir / "ISIC_OK_1.png"
    good_img.write_bytes(_make_png_bytes((32, 32)))
    outside_img = outside_dir / "ISIC_ESCAPED.png"
    outside_img.write_bytes(_make_png_bytes((32, 32)))

    csv_header = "image_id,lesion_id,dx,age,sex,localization,split,image_path\n"
    (manifests_dir / "unified_train.csv").write_text(
        csv_header
        + f"ISIC_OK_1,,mel,unknown,female,back,train,{good_img}\n"
        + f"ISIC_ESCAPED,LES_2,nv,45,male,arm,train,{outside_img}\n",
        encoding="utf-8",
    )
    (manifests_dir / "unified_val.csv").write_text(csv_header, encoding="utf-8")
    (manifests_dir / "unified_test.csv").write_text(csv_header, encoding="utf-8")

    monkeypatch.setattr(explorer_route, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(explorer_route, "MANIFESTS_DIR", manifests_dir)
    monkeypatch.setattr(explorer_route, "RAW_DATA_ROOT", raw_dir.resolve())

    client = TestClient(app)

    # Search for "nan" must NOT match null lesion_id; non-numeric age becomes None
    r_nan = client.get("/api/v1/dataset/explorer?search=nan")
    assert r_nan.status_code == 200
    assert r_nan.json()["total"] == 0

    r_ok = client.get("/api/v1/dataset/explorer?search=ISIC_OK_1")
    assert r_ok.status_code == 200
    rec = r_ok.json()["records"][0]
    assert rec["age"] is None
    assert rec["has_image_file"] is True

    # Authorized image returns 200 image/png; escaped image returns 403
    r_img = client.get("/api/v1/dataset/image/ISIC_OK_1")
    assert r_img.status_code == 200
    assert r_img.headers.get("content-type") == "image/png"

    r_esc = client.get("/api/v1/dataset/image/ISIC_ESCAPED")
    assert r_esc.status_code == 403


def test_admin_missing_files_malformed_counters_and_validate_timestamp(tmp_path: Path, monkeypatch):
    manifests = tmp_path / "data" / "manifests"
    reports = tmp_path / "artifacts" / "reports"
    manifests.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)

    hashes = {}
    for fname, split in [("unified_train.csv", "train"), ("unified_val.csv", "val"), ("unified_test.csv", "test")]:
        p = manifests / fname
        p.write_text(f"image_id,lesion_id,dx,split\nIMG_{split},LES_{split},nv,{split}\n", encoding="utf-8")
        hashes[fname] = hashlib.sha256(p.read_bytes()).hexdigest()

    (reports / "v17_dataset_governance_audit.json").write_text(
        json.dumps(
            {
                "audit_status": "REVIEW_REQUIRED",
                "timestamp": "2026-01-01T00:00:00Z",
                "integrity_gate_passed": True,
                "dependent_training_allowed": False,
                "manifest_sha256": hashes,
                "counters": {
                    "missing_files": 2,
                    "unreadable_files": 1,
                    "within_split_exact_duplicate_groups": "not-an-int",
                    "cross_split_exact_duplicate_groups": 0,
                },
            }
        ),
        encoding="utf-8",
    )

    monkeypatch.setattr(admin_route, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("DERMAVISION_USERS_FILE", str(tmp_path / "users.json"))
    monkeypatch.setenv("DERMAVISION_AUTH_SECRET", "admin-validate-secret-0123456789")
    security.clear_revoked_tokens_for_test()
    security.save_user_record(email="adm@example.org", password="StrongPassword123!", role="admin", name="Admin")

    client = TestClient(app)
    r_st = client.get("/api/v1/admin/dataset/status")
    assert r_st.status_code == 200
    st = r_st.json()
    assert st["missing_files"] == 2
    assert st["corrupt_files"] == 1
    assert st["exact_within_split_duplicate_groups"] is None

    tok = client.post(
        "/api/v1/auth/login",
        json={"email": "adm@example.org", "password": "StrongPassword123!"},
    ).json()["access_token"]
    r_val = client.post("/api/v1/admin/dataset/validate", headers={"Authorization": f"Bearer {tok}"})
    assert r_val.status_code == 200
    val_json = r_val.json()
    assert val_json["audit_timestamp"] == "2026-01-01T00:00:00Z"
    assert isinstance(val_json.get("validated_at"), str)


def test_system_monitoring_and_security_headers(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(system_route, "_PROJECT_ROOT", tmp_path)
    with system_route._storage_lock:
        system_route._storage_cache["last_scanned"] = 0.0
        system_route._storage_cache["scanning"] = False
        system_route._storage_cache["data_size_mb"] = None
        system_route._storage_cache["artifacts_size_mb"] = None

    client = TestClient(app)
    resp = client.get("/api/v1/system/monitoring")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "online"
    assert "gpu" in body and "host" in body and "active_checkpoint" in body
    assert body["host"]["dataset_storage_mb"] == 0.0
    assert body["host"]["artifacts_storage_mb"] == 0.0
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "no-referrer"
    assert resp.headers.get("x-request-id")
