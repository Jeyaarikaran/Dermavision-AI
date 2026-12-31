"""
DermaVision AI V17.0 — Data Authenticity & Anti-Fabrication Tests.

Verifies:
  - /health (liveness) vs /ready (real dependency probe, 503 when checkpoint/manifests missing)
  - Zero fabricated fallback experiments or fake 0.95 / 0.035 / 0.838 / 0.2415 values
  - Zero silent weights=None pretrained fallback in efficientnet.py
  - Static source audit ensuring banned V15/V16 fake literals do not exist in runtime code
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from asgi_client import SyncASGIClient as TestClient
from backend.app.main import app


def test_health_vs_ready_separation(tmp_path: Path, monkeypatch):
    from backend.app.api.routes import health as health_route

    client = TestClient(app)
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "alive"

    # When default checkpoint & manifests are pointed at an empty directory, /ready must return 503
    monkeypatch.setattr(health_route, "_DEFAULT_CKPT", tmp_path / "missing.pt")
    monkeypatch.setattr(health_route, "_MANIFESTS_DIR", tmp_path / "missing_manifests")

    r_ready = client.get("/ready")
    assert r_ready.status_code == 503
    payload = r_ready.json()
    assert payload["ready"] is False
    assert payload["model_loaded"] is False
    assert len(payload["reasons"]) >= 2


def test_experiments_and_history_never_fabricate_when_missing(tmp_path: Path, monkeypatch):
    from backend.app.api.routes import admin as admin_route
    from backend.app.api.routes import experiments as exp_route

    empty_artifacts = tmp_path / "artifacts"
    empty_artifacts.mkdir(parents=True)

    monkeypatch.setattr(exp_route, "ARTIFACTS_DIR", empty_artifacts)
    monkeypatch.setattr(admin_route, "_PROJECT_ROOT", tmp_path)

    client = TestClient(app)

    r_exp = client.get("/api/v1/experiments")
    assert r_exp.status_code == 200
    exp_body = r_exp.json()
    assert exp_body["available"] is False
    assert exp_body["experiments"] == []

    r_hist = client.get("/api/v1/training/history")
    assert r_hist.status_code == 200
    hist_body = r_hist.json()
    assert hist_body["available"] is False
    assert hist_body["live_training_supported"] is False
    assert hist_body["runs"] == []

    r_eval = client.get("/api/v1/evaluation")
    assert r_eval.status_code == 200
    eval_body = r_eval.json()
    assert eval_body["available"] is False
    assert eval_body["metrics"] is None


def test_experiments_preserves_null_for_uncomputed_roc_auc_and_ece(tmp_path: Path, monkeypatch):
    from backend.app.api.routes import admin as admin_route
    from backend.app.api.routes import experiments as exp_route

    artifacts = tmp_path / "artifacts"
    artifacts.mkdir(parents=True)
    eval_payload = {
        "experiment_id": "v17_test_run",
        "variant": "baseline",
        "training_regime": "full_finetune",
        "epoch": 6,
        "test_samples": 100,
        "temperature": 1.0,
        "metrics": {
            "overall_accuracy": 0.75,
            "balanced_accuracy": 0.65,
            "macro_f1": 0.62,
            "macro_precision": 0.63,
            "macro_recall": 0.65,
            "per_class": {
                "bcc": {"precision": 0.80, "recall": 0.74, "f1": 0.77, "support": 20},
                "mel": {"precision": 0.69, "recall": 0.33, "f1": 0.45, "support": 20},
            },
        },
        "confusion_matrix": [[1, 0], [0, 1]],
    }
    (artifacts / "evaluation_results.json").write_text(json.dumps(eval_payload), encoding="utf-8")

    monkeypatch.setattr(exp_route, "ARTIFACTS_DIR", artifacts)
    monkeypatch.setattr(admin_route, "_PROJECT_ROOT", tmp_path)

    client = TestClient(app)
    r_exp = client.get("/api/v1/experiments")
    assert r_exp.status_code == 200
    row = r_exp.json()["experiments"][0]
    assert row["metrics"]["macro_roc_auc"] is None
    assert row["metrics"]["expected_calibration_error"] is None

    r_eval = client.get("/api/v1/evaluation")
    assert r_eval.status_code == 200
    m = r_eval.json()["metrics"]
    assert m["macro_roc_auc"] is None
    assert m["expected_calibration_error"] is None


def test_efficientnet_pretrained_failure_does_not_fallback_silently(monkeypatch):
    from dermavision.models import efficientnet as eff_mod

    def _boom(*args, **kwargs):
        raise RuntimeError("Simulated offline weight download failure")

    monkeypatch.setattr(eff_mod.models, "efficientnet_b0", _boom)

    with pytest.raises(RuntimeError, match="Failed to load pretrained EfficientNet-B0"):
        eff_mod.DermaVisionEfficientNet(pretrained=True)


def test_static_runtime_scan_has_no_banned_v15_fake_literals():
    banned_literals = [
        "FALLBACK_EXPERIMENTS",
        "dermavision-v16-session-token",
        "DEMO_USER",
        "0.2415",
        "0.838",
        "2685.0",
        "ready_to_train_hybrid",
    ]
    scan_roots = [
        PROJECT_ROOT / "backend" / "app",
        PROJECT_ROOT / "frontend" / "src",
    ]

    hits = []
    for root in scan_roots:
        for path in root.rglob("*"):
            if path.is_file() and path.suffix in {".py", ".ts", ".tsx"}:
                content = path.read_text(encoding="utf-8", errors="ignore")
                for token in banned_literals:
                    if token in content:
                        hits.append((str(path.relative_to(PROJECT_ROOT)), token))

    assert hits == [], f"Banned fake/legacy literals found in runtime code: {hits}"


def test_v17_governance_status_and_evaluation_unknown_run_id(tmp_path: Path, monkeypatch):
    import json
    from backend.app.api.routes import admin as admin_route
    from backend.app.api.routes import experiments as exp_route

    manifests = tmp_path / "data" / "manifests"
    cand_dir = manifests / "v17_clean_candidate"
    reports_dir = tmp_path / "artifacts" / "reports"
    manifests.mkdir(parents=True)
    cand_dir.mkdir(parents=True)
    reports_dir.mkdir(parents=True)

    sample_csv = "image_id,lesion_id,dx\nISIC_0000001,HAM_1,mel\n"
    for fname in ("unified_train.csv", "unified_val.csv", "unified_test.csv"):
        (manifests / fname).write_text(sample_csv, encoding="utf-8")

    (reports_dir / "v17_dataset_governance_audit.json").write_text(
        json.dumps({
            "dataset_version": "16.0.0-unified",
            "audit_status": "HOLD_DUPLICATES_DETECTED",
            "lesion_leakage_checked": True,
            "lesion_overlap_count": 0,
            "synthetic_singleton_count": 10,
            "exact_within_split_duplicate_groups": 47,
            "exact_cross_split_duplicate_groups": 0,
            "perceptual_unprocessed_candidate_pairs": 0,
        }),
        encoding="utf-8",
    )
    (cand_dir / "dataset_version.json").write_text(
        json.dumps({
            "dataset_version": "17.0.0-clean-candidate",
            "status": "PENDING_EXPLICIT_APPROVAL",
            "approved_for_training": False,
            "total_records": 24844,
            "split_counts": {"train": 17000, "val": 3900, "test": 3944},
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(admin_route, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(exp_route, "ARTIFACTS_DIR", tmp_path / "artifacts")
    client = TestClient(app)

    r_status = client.get("/api/v1/admin/dataset/status")
    assert r_status.status_code == 200
    st = r_status.json()
    assert st["governance"]["audit_status"] == "HOLD_DUPLICATES_DETECTED"
    assert st["governance"]["exact_within_split_duplicate_groups"] == 47
    assert st["clean_candidate"]["approved_for_training"] is False

    r_pub = client.get("/api/v1/datasets/integrity")
    assert r_pub.status_code == 200
    assert r_pub.json()["clean_candidate"]["version"] == "17.0.0-clean-candidate"

    # Unknown run_id must return not_found rather than silently falling back to V16 root evaluation
    r_eval = client.get("/api/v1/evaluation?run_id=does_not_exist_run")
    assert r_eval.status_code == 200
    assert r_eval.json()["available"] is False
    assert r_eval.json()["status"] == "not_found"


def test_v17_governance_status_real_nested_schema_and_clean_candidate(tmp_path: Path, monkeypatch):
    import hashlib
    import json
    from backend.app.api.routes import admin as admin_route

    manifests = tmp_path / "data" / "manifests"
    cand_dir = manifests / "v17_clean_candidate"
    reports_dir = tmp_path / "artifacts" / "reports"
    manifests.mkdir(parents=True)
    cand_dir.mkdir(parents=True)
    reports_dir.mkdir(parents=True)

    sample_csv = "image_id,lesion_id,dx\nISIC_0000001,HAM_1,mel\n"
    live_hashes = {}
    for fname in ("unified_train.csv", "unified_val.csv", "unified_test.csv"):
        p = manifests / fname
        p.write_text(sample_csv, encoding="utf-8")
        live_hashes[fname] = hashlib.sha256(p.read_bytes()).hexdigest()

    (reports_dir / "v17_dataset_governance_audit.json").write_text(
        json.dumps({
            "audit_version": "v17.0.4",
            "algorithm_version": "v17.0.4-multiscale-aperture-ssim-ncc",
            "dataset_version": "v16_canonical_baseline",
            "timestamp": "2026-12-02T10:39:28Z",
            "scan_completed": True,
            "integrity_gate_passed": True,
            "gate_failure_reasons": [],
            "dependent_training_allowed": False,
            "training_block_reasons": [
                "197 UNRESOLVED cross-source quarantine overlaps",
                "90 cross-split unresolved perceptual candidates",
            ],
            "manifest_sha256": live_hashes,
            "counters": {
                "exact_duplicate_groups": 47,
                "within_split_exact_duplicate_groups": 47,
                "cross_split_exact_duplicate_groups": 0,
                "perceptual_candidate_pairs": 5214,
                "confirmed_candidate_pairs": 285,
                "confirmed_near_duplicates": 285,
                "rejected_candidate_pairs": 4262,
                "cross_split_confirmed_candidate_pairs": 2,
                "unresolved_candidate_pairs": 667,
                "cross_split_unresolved_candidate_pairs": 90,
                "budget_excluded_pairs": 0,
                "synthetic_singleton_records": 2083,
                "missing_patient_identifiers": 24895,
                "quarantine_overlaps": 198,
                "unresolved_quarantine_overlaps": 197,
                "prohibited_quarantine_overlaps": 0,
            },
            "lesion_leakage": {"leaked_real_lesions_count": 0},
            "provenance_summary": {
                "synthetic_singleton_records": 2083,
                "patient_level_guarantee_possible": False,
            },
            "quarantine_audit": {
                "total_overlaps": 198,
                "unresolved_overlap_count": 197,
                "prohibited_overlap_count": 0,
            },
        }),
        encoding="utf-8",
    )
    (reports_dir / "v17_quarantine_overlap_report.json").write_text(
        json.dumps({"summary": {"total_overlaps": 198, "unresolved_overlaps": 197, "prohibited_overlaps": 0}}),
        encoding="utf-8",
    )
    (cand_dir / "dataset_version.json").write_text(
        json.dumps({
            "dataset_version": "v17.0.3-clean-candidate",
            "approval_status": "PENDING_EXPLICIT_APPROVAL",
            "approved_for_training": False,
            "retained_total_records": 24316,
            "excluded_total_records": 579,
            "split_counts": {"train": 16990, "val": 3674, "test": 3652},
        }),
        encoding="utf-8",
    )
    (cand_dir / "v17_clean_candidate_governance_audit.json").write_text(
        json.dumps({
            "scan_completed": True,
            "integrity_gate_passed": True,
            "dependent_training_allowed": True,
            "counters": {"cross_split_exact_duplicate_groups": 0},
            "lesion_leakage": {"leaked_real_lesions_count": 0},
        }),
        encoding="utf-8",
    )

    monkeypatch.setattr(admin_route, "_PROJECT_ROOT", tmp_path)
    client = TestClient(app)

    resp = client.get("/api/v1/admin/dataset/status")
    assert resp.status_code == 200
    st = resp.json()
    gov = st["governance"]
    assert gov["audit_available"] is True
    assert gov["stale"] is False
    assert gov["audit_status"] == "INTEGRITY_PASSED_TRAINING_BLOCKED"
    assert gov["dependent_training_allowed"] is False
    assert gov["exact_within_split_duplicate_groups"] == 47
    assert gov["exact_cross_split_duplicate_groups"] == 0
    assert gov["perceptual_candidate_pairs"] == 5214
    assert gov["perceptual_verified_match_pairs"] == 285
    assert gov["perceptual_unprocessed_candidate_pairs"] == 0
    assert gov["perceptual_false_positive_pairs"] == 4262
    assert gov["cross_split_verified_perceptual_match_groups"] == 2
    assert gov["quarantine_overlap_count"] == 198
    assert len(gov["blocked_reasons"]) == 2

    cand = st["clean_candidate"]
    assert st["clean_candidate_available"] is True
    assert cand["version"] == "v17.0.3-clean-candidate"
    assert cand["status"] == "PENDING_EXPLICIT_APPROVAL"
    assert cand["total_records"] == 24316
    assert cand["approved_for_training"] is False
    assert cand["audit_status"] == "PASSED"


def test_v17_governance_status_missing_malformed_and_stale_artifacts(tmp_path: Path, monkeypatch):
    import json
    from backend.app.api.routes import admin as admin_route

    manifests = tmp_path / "data" / "manifests"
    reports_dir = tmp_path / "artifacts" / "reports"
    manifests.mkdir(parents=True)
    reports_dir.mkdir(parents=True)

    sample_csv = "image_id,lesion_id,dx\nISIC_0000001,HAM_1,mel\n"
    for fname in ("unified_train.csv", "unified_val.csv", "unified_test.csv"):
        (manifests / fname).write_text(sample_csv, encoding="utf-8")

    monkeypatch.setattr(admin_route, "_PROJECT_ROOT", tmp_path)
    client = TestClient(app)

    # 1. Missing governance audit artifact -> explicit unavailable state, never fabricated
    r_missing = client.get("/api/v1/admin/dataset/status")
    assert r_missing.status_code == 200
    st_missing = r_missing.json()
    assert st_missing["governance"]["audit_available"] is False
    assert st_missing["governance"]["audit_status"] == "MISSING_AUDIT_ARTIFACT"
    assert st_missing["dependent_training_allowed"] is False
    assert st_missing["clean_candidate_available"] is False

    # 2. Malformed governance audit JSON -> explicit malformed state, never masks via legacy fallback
    (reports_dir / "duplicate_report.json").write_text(
        json.dumps({"lesion_leakage": {"status": "PASSED", "leaked_lesion_count": 0}, "exact_duplicates": {"cross_split_groups": 0}}),
        encoding="utf-8",
    )
    gov_path = reports_dir / "v17_dataset_governance_audit.json"
    gov_path.write_text("{not-valid-json", encoding="utf-8")

    r_malformed = client.get("/api/v1/admin/dataset/status")
    assert r_malformed.status_code == 200
    st_malformed = r_malformed.json()
    assert st_malformed["validation_status"] == "MALFORMED_GOVERNANCE_ARTIFACT"
    assert st_malformed["governance"]["audit_available"] is False
    assert st_malformed["governance"]["audit_status"] == "MALFORMED_ARTIFACT"
    assert st_malformed["dependent_training_allowed"] is False
    assert "Malformed" in st_malformed["governance"]["error"]

    # 3. Stale governance audit (manifest_sha256 mismatch) -> blocks training even if audit claimed allowed
    gov_path.write_text(
        json.dumps({
            "scan_completed": True,
            "integrity_gate_passed": True,
            "dependent_training_allowed": True,
            "manifest_sha256": {"unified_train.csv": "0" * 64},
            "counters": {"within_split_exact_duplicate_groups": 0, "cross_split_exact_duplicate_groups": 0},
        }),
        encoding="utf-8",
    )
    r_stale = client.get("/api/v1/admin/dataset/status")
    assert r_stale.status_code == 200
    st_stale = r_stale.json()
    assert st_stale["validation_status"] == "STALE_GOVERNANCE_AUDIT"
    assert st_stale["governance"]["stale"] is True
    assert st_stale["governance"]["audit_available"] is False
    assert st_stale["governance"]["audit_status"] == "STALE_MANIFEST_MISMATCH"
    assert st_stale["dependent_training_allowed"] is False
    assert st_stale["governance"]["dependent_training_allowed"] is False
