"""
DermaVision AI V17.0 — Security & Champion Containment Tests.

Covers:
  - Champion overwrite prevention (ChampionOverwriteError)
  - Checkpoint SHA-256 and class taxonomy integrity verification (CheckpointIntegrityError)
  - Scrypt password hashing, signed expiring dv1. tokens, logout revocation, RBAC (401/403)
  - V17.0 HTTP 403 block on direct live checkpoint activation
  - Path traversal rejection on /models/registry/activate and /dataset/image/{image_id}
  - Relative-only filesystem path exposure in /models/registry
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import torch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from asgi_client import SyncASGIClient as TestClient
from backend.app.core import security
from backend.app.main import app
from dermavision.engine.checkpoint import (
    CANONICAL_CLASSES,
    ChampionOverwriteError,
    CheckpointIntegrityError,
    CheckpointManager,
    compute_checkpoint_sha256,
    verify_checkpoint_integrity,
)


def _dummy_tiny_ckpt(path: Path, classes=None, variant: str = "baseline") -> str:
    payload = {
        "epoch": 1,
        "best_val_macro_f1": 0.5,
        "arch_variant": variant,
        "model_state_dict": {"fc.weight": torch.zeros((7, 4))},
        "classes": classes if classes is not None else list(CANONICAL_CLASSES),
        "config": {"architecture": "efficientnet_b0", "training_regime": "full_finetune"},
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, path)
    return compute_checkpoint_sha256(path)


def test_champion_overwrite_protection(tmp_path: Path):
    protected = tmp_path / "best_model.pt"
    _dummy_tiny_ckpt(protected)

    mgr = CheckpointManager(checkpoint_dir=tmp_path, protected_paths=[protected], allow_champion_overwrite=False)
    tiny_model = torch.nn.Linear(4, 7)
    opt = torch.optim.SGD(tiny_model.parameters(), lr=0.01)

    with pytest.raises(ChampionOverwriteError):
        mgr.save(
            model=tiny_model,
            optimizer=opt,
            scheduler=None,
            epoch=1,
            metrics={"val_macro_f1": 0.6},
            best_val_macro_f1=0.6,
            arch_variant="baseline",
            is_best=True,
        )


def test_checkpoint_integrity_verification(tmp_path: Path):
    ckpt = tmp_path / "valid.pt"
    sha = _dummy_tiny_ckpt(ckpt)

    verified = verify_checkpoint_integrity(ckpt, expected_sha256=sha, expected_classes=CANONICAL_CLASSES)
    assert verified["_verified_sha256"] == sha

    with pytest.raises(CheckpointIntegrityError):
        verify_checkpoint_integrity(ckpt, expected_sha256="0" * 64)

    bad_cls = tmp_path / "bad_classes.pt"
    _dummy_tiny_ckpt(bad_cls, classes=list(reversed(CANONICAL_CLASSES)))
    with pytest.raises(CheckpointIntegrityError):
        verify_checkpoint_integrity(bad_cls, expected_classes=CANONICAL_CLASSES)

    corrupt = tmp_path / "corrupt.pt"
    corrupt.write_bytes(b"not a valid torch checkpoint")
    with pytest.raises(CheckpointIntegrityError):
        verify_checkpoint_integrity(corrupt)


def test_auth_scrypt_rbac_and_revocation(tmp_path: Path, monkeypatch):
    users_file = tmp_path / "users.json"
    monkeypatch.setenv("DERMAVISION_USERS_FILE", str(users_file))
    monkeypatch.setenv("DERMAVISION_AUTH_SECRET", "unit-test-secret-key-0123456789")
    security.clear_revoked_tokens_for_test()

    security.save_user_record(
        email="researcher@example.org",
        password="StrongPassword123!",
        role="researcher",
        name="Researcher User",
    )
    security.save_user_record(
        email="admin@example.org",
        password="AdminPassword123!",
        role="admin",
        name="Admin User",
    )

    client = TestClient(app)

    # Unauthenticated protected calls fail with 401
    r_me_unauth = client.get("/api/v1/auth/me")
    assert r_me_unauth.status_code == 401

    r_act_unauth = client.post("/api/v1/models/registry/activate", json={"filename": "best_model.pt"})
    assert r_act_unauth.status_code == 401

    # Wrong password rejected
    r_bad = client.post("/api/v1/auth/login", json={"email": "researcher@example.org", "password": "wrong"})
    assert r_bad.status_code == 401

    # Researcher login succeeds, receives dv1. token, blocked by admin RBAC (403)
    r_res = client.post(
        "/api/v1/auth/login",
        json={"email": "researcher@example.org", "password": "StrongPassword123!"},
    )
    assert r_res.status_code == 200
    res_token = r_res.json()["access_token"]
    assert res_token.startswith("dv1.")

    r_res_admin = client.post(
        "/api/v1/admin/training/jobs",
        headers={"Authorization": f"Bearer {res_token}"},
        json={},
    )
    assert r_res_admin.status_code == 403

    # Logout revokes token
    r_out = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {res_token}"})
    assert r_out.status_code == 200 and r_out.json()["token_revoked"] is True
    r_me_revoked = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {res_token}"})
    assert r_me_revoked.status_code == 401

    # Admin login validates traversal and enforces V17.0 403 activation lock
    r_adm = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.org", "password": "AdminPassword123!"},
    )
    assert r_adm.status_code == 200
    adm_headers = {"Authorization": f"Bearer {r_adm.json()['access_token']}"}

    r_trav = client.post(
        "/api/v1/models/registry/activate",
        headers=adm_headers,
        json={"filename": "../evil.pt"},
    )
    assert r_trav.status_code == 400

    r_locked = client.post(
        "/api/v1/models/registry/activate",
        headers=adm_headers,
        json={"filename": "candidate.pt"},
    )
    assert r_locked.status_code == 403
    assert "V17.0" in r_locked.json()["detail"]


def test_dataset_image_id_traversal_rejected():
    client = TestClient(app)
    for bad_id in ["..", "ISIC_*", "ISIC..123", "foo$bar"]:
        resp = client.get(f"/api/v1/dataset/image/{bad_id}")
        assert resp.status_code in (400, 404)

    resp_wildcard = client.get("/api/v1/dataset/image/abc*def")
    assert resp_wildcard.status_code == 400


def test_registry_no_absolute_host_paths_or_unhandled_corrupt_errors(tmp_path: Path, monkeypatch):
    from backend.app.api.routes import registry as reg_route

    ckpt_dir = tmp_path / "artifacts" / "checkpoints"
    runs_dir = tmp_path / "artifacts" / "training_runs"
    ckpt_dir.mkdir(parents=True)
    runs_dir.mkdir(parents=True)

    _dummy_tiny_ckpt(ckpt_dir / "best_model.pt")
    (ckpt_dir / "broken.pt").write_bytes(b"corrupt")

    monkeypatch.setattr(reg_route, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(reg_route, "CHECKPOINTS_DIR", ckpt_dir)
    monkeypatch.setattr(reg_route, "TRAINING_RUNS_DIR", runs_dir)

    client = TestClient(app)
    resp = client.get("/api/v1/models/registry")
    assert resp.status_code == 200
    body = resp.json()
    assert body["direct_activation_enabled"] is False
    by_name = {m["filename"]: m for m in body["models"]}
    assert by_name["best_model.pt"]["valid"] is True
    assert by_name["broken.pt"]["valid"] is False
    assert by_name["broken.pt"]["status"] == "corrupted"
    # Ensure relative path only (no Windows drive letters or tmp_path root)
    assert str(tmp_path) not in json.dumps(body)


def test_admin_jobs_rbac_and_model_info_integrity(tmp_path: Path, monkeypatch):
    from backend.app.api.routes import admin as admin_route
    from backend.app.api.routes import model_info as model_info_route

    # Setup isolated training history and checkpoint in tmp_path
    art_dir = tmp_path / "artifacts"
    ckpt_dir = art_dir / "checkpoints"
    ckpt_dir.mkdir(parents=True)
    valid_sha = _dummy_tiny_ckpt(ckpt_dir / "valid_ckpt.pt")
    (ckpt_dir / "corrupt_ckpt.pt").write_bytes(b"corrupt")
    (art_dir / "training_history.json").write_text(
        json.dumps({"experiment_id": "mock_run_v17", "variant": "baseline", "epochs_completed": 5}),
        encoding="utf-8",
    )

    monkeypatch.setattr(admin_route, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("DERMAVISION_USERS_FILE", str(tmp_path / "users.json"))
    monkeypatch.setenv("DERMAVISION_AUTH_SECRET", "unit-test-secret-key-0123456789")
    security.clear_revoked_tokens_for_test()
    security.save_user_record(email="res@example.org", password="StrongPassword123!", role="researcher", name="Res")
    security.save_user_record(email="adm@example.org", password="AdminPassword123!", role="admin", name="Adm")

    client = TestClient(app)

    # Admin job lookup enforces auth & RBAC & exact job_id matching
    assert client.get("/api/v1/admin/training/jobs/mock_run_v17").status_code == 401
    res_tok = client.post("/api/v1/auth/login", json={"email": "res@example.org", "password": "StrongPassword123!"}).json()["access_token"]
    assert client.get("/api/v1/admin/training/jobs/mock_run_v17", headers={"Authorization": f"Bearer {res_tok}"}).status_code == 403

    adm_tok = client.post("/api/v1/auth/login", json={"email": "adm@example.org", "password": "AdminPassword123!"}).json()["access_token"]
    adm_hdr = {"Authorization": f"Bearer {adm_tok}"}
    assert client.get("/api/v1/admin/training/jobs/nonexistent_run", headers=adm_hdr).status_code == 404
    r_ok = client.get("/api/v1/admin/training/jobs/mock_run_v17", headers=adm_hdr)
    assert r_ok.status_code == 200 and r_ok.json()["job_id"] == "mock_run_v17"

    # Model info verifies checkpoint integrity regardless of CWD
    monkeypatch.setattr(model_info_route, "_DEFAULT_CKPT", ckpt_dir / "valid_ckpt.pt")
    r_mi = client.get("/api/v1/model-info")
    assert r_mi.status_code == 200
    assert r_mi.json()["available"] is True
    assert r_mi.json()["checkpoint_sha256_prefix"] == valid_sha[:16]

    monkeypatch.setattr(model_info_route, "_DEFAULT_CKPT", ckpt_dir / "corrupt_ckpt.pt")
    r_bad_mi = client.get("/api/v1/model-info")
    assert r_bad_mi.status_code == 200
    assert r_bad_mi.json()["available"] is False


def test_all_backend_routes_resolve_true_repo_root_and_unique_registry_ids(tmp_path: Path, monkeypatch):
    from backend.app.api.routes import (
        admin as admin_route,
        dataset_explorer as explorer_route,
        experiments as exp_route,
        health as health_route,
        model_info as model_info_route,
        registry as reg_route,
        system as sys_route,
    )
    from backend.app.services import explain_service as exp_svc

    expected_root = PROJECT_ROOT.resolve()
    for mod, attr in [
        (health_route, "_PROJECT_ROOT"),
        (sys_route, "_PROJECT_ROOT"),
        (reg_route, "_PROJECT_ROOT"),
        (explorer_route, "PROJECT_ROOT"),
        (exp_route, "_PROJECT_ROOT"),
        (model_info_route, "_PROJECT_ROOT"),
        (admin_route, "_PROJECT_ROOT"),
        (exp_svc, "_PROJECT_ROOT"),
    ]:
        resolved = getattr(mod, attr).resolve()
        assert resolved == expected_root, f"{mod.__name__}.{attr} resolved to {resolved}, expected {expected_root}"
        assert (resolved / "configs" / "data.yaml").exists()

    # Verify unique model_ids across root and training_runs/ and resilience to None metrics/config
    ckpt_dir = tmp_path / "artifacts" / "checkpoints"
    run_ckpt_dir = tmp_path / "artifacts" / "training_runs" / "exp_alpha" / "checkpoints"
    ckpt_dir.mkdir(parents=True)
    run_ckpt_dir.mkdir(parents=True)
    _dummy_tiny_ckpt(ckpt_dir / "best_model.pt")
    run_ckpt = run_ckpt_dir / "best_model.pt"
    _dummy_tiny_ckpt(run_ckpt)
    raw = torch.load(run_ckpt, map_location="cpu", weights_only=False)
    raw["metrics"] = None
    raw["config"] = None
    torch.save(raw, run_ckpt)

    monkeypatch.setattr(reg_route, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(reg_route, "CHECKPOINTS_DIR", ckpt_dir)
    monkeypatch.setattr(reg_route, "TRAINING_RUNS_DIR", tmp_path / "artifacts" / "training_runs")

    client = TestClient(app)
    r = client.get("/api/v1/models/registry")
    assert r.status_code == 200
    ids = [m["model_id"] for m in r.json()["models"]]
    assert len(ids) == len(set(ids)) == 2
    assert "best_model" in ids
    assert "exp_alpha/best_model" in ids
