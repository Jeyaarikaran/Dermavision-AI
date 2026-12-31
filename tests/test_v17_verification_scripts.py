"""
DermaVision AI V17.0.2 — Verification Scripts Reliability Tests (V17-FIX016).

Verifies:
  - scripts/v17_verify_baseline.py refuses to overwrite an existing trusted backup
  - scripts/v17_verify_baseline.py detects full 64-char SHA-256 mismatches, preserves
    trusted_baseline_hashes, sets FAILED_HASH_VERIFICATION, and exits nonzero (code 1)
  - scripts/v17_verify_baseline.py returns exit code 1 when checks fail
  - scripts/audit_dataset_governance.py archives prior reports into history/, writes
    v17_quarantine_overlap_report.json, and exits 1 when integrity gates fail
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))


def test_verify_baseline_preserves_trusted_backup_and_fails_on_hash_mismatch(tmp_path: Path, monkeypatch):
    import v17_verify_baseline as vb

    # Minimal isolated repo tree
    ckpt = tmp_path / "artifacts" / "checkpoints" / "best_model.pt"
    ckpt.parent.mkdir(parents=True)
    ckpt.write_bytes(b"trusted-champion-bytes")
    trusted_sha = hashlib.sha256(ckpt.read_bytes()).hexdigest()

    snap_path = tmp_path / "docs" / "v17" / "V17_BASELINE_SNAPSHOT.json"
    snap_path.parent.mkdir(parents=True)
    snap_path.write_text(json.dumps({"champion_checkpoint": {"sha256": trusted_sha}}), encoding="utf-8")

    monkeypatch.setattr(vb, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(vb, "run_git_info", lambda: {"branch": "main", "head_commit": "abc", "working_tree_clean": True, "uncommitted_entries": []})
    monkeypatch.setattr(vb, "inspect_environment", lambda: {"python_version": "3.11.3", "torch_version": "2.15.0+cpu", "cuda_available": False, "packages": {}})
    monkeypatch.setattr(
        vb,
        "run_existing_tests_and_build",
        lambda run: {"executed": run, "pytest": {"exit_code": 0, "passed": True}, "frontend_build": {"exit_code": 0, "passed": True}} if run else {"executed": False, "pytest": None, "frontend_build": None},
    )

    # First backup succeeds and creates trusted manifest
    monkeypatch.setattr(sys, "argv", ["v17_verify_baseline.py", "--backup", "--update-snapshot", "--run-checks"])
    assert vb.main() == 0

    b_manifest_path = tmp_path / "artifacts" / "backups" / "v16_baseline_backup" / "backup_manifest.json"
    original_b_manifest_bytes = b_manifest_path.read_bytes()
    snap_data = json.loads(snap_path.read_text(encoding="utf-8"))
    assert snap_data["validation_status"] == "VALIDATED"
    assert snap_data["trusted_baseline_hashes"]["artifacts/checkpoints/best_model.pt"]["sha256"] == trusted_sha

    # Modify live checkpoint bytes -> verifier MUST detect full 64-char mismatch, keep trusted hash, NOT overwrite backup, exit 1
    ckpt.write_bytes(b"tampered-champion-bytes")
    monkeypatch.setattr(sys, "argv", ["v17_verify_baseline.py", "--backup", "--update-snapshot"])
    assert vb.main() == 1
    assert b_manifest_path.read_bytes() == original_b_manifest_bytes

    after_snap = json.loads(snap_path.read_text(encoding="utf-8"))
    assert after_snap["validation_status"] == "FAILED_HASH_VERIFICATION"
    assert after_snap["trusted_baseline_hashes"]["artifacts/checkpoints/best_model.pt"]["sha256"] == trusted_sha
    assert len(after_snap["hash_verification"]["mismatches"]) == 1


def test_verify_baseline_nonzero_exit_when_checks_fail(tmp_path: Path, monkeypatch):
    import v17_verify_baseline as vb

    ckpt = tmp_path / "artifacts" / "checkpoints" / "best_model.pt"
    ckpt.parent.mkdir(parents=True)
    ckpt.write_bytes(b"trusted-bytes")
    (tmp_path / "docs" / "v17").mkdir(parents=True)

    monkeypatch.setattr(vb, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(vb, "run_git_info", lambda: {"branch": "main", "head_commit": "abc", "working_tree_clean": True, "uncommitted_entries": []})
    monkeypatch.setattr(vb, "inspect_environment", lambda: {"python_version": "3.11.3", "torch_version": "2.15.0+cpu", "cuda_available": False, "packages": {}})
    monkeypatch.setattr(
        vb,
        "run_existing_tests_and_build",
        lambda run: {"executed": True, "pytest": {"exit_code": 1, "passed": False}, "frontend_build": {"exit_code": 0, "passed": True}},
    )
    monkeypatch.setattr(sys, "argv", ["v17_verify_baseline.py", "--backup", "--update-snapshot", "--run-checks"])
    assert vb.main() == 1

    snap = json.loads((tmp_path / "docs" / "v17" / "V17_BASELINE_SNAPSHOT.json").read_text(encoding="utf-8"))
    assert snap["validation_status"] == "FAILED_CHECKS"


def test_audit_cli_archives_history_writes_quarantine_json_and_fails_on_prohibited(tmp_path: Path, monkeypatch):
    import audit_dataset_governance as adg

    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    reports_dir = tmp_path / "artifacts" / "reports"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)
    reports_dir.mkdir(parents=True)

    for idx, nm in enumerate(["TR_1.png", "VA_1.png", "TE_1.png"]):
        arr = np.full((64, 64, 3), 50 + idx * 40, dtype=np.uint8)
        Image.fromarray(arr).save(images_dir / nm)

    pd.DataFrame([{"image_id": "TR_1", "lesion_id": "L1", "dx": "nv", "dataset_source": "HAM10000", "image_path": "data/raw/images/TR_1.png", "split": "train"}]).to_csv(manifests_dir / "unified_train.csv", index=False)
    pd.DataFrame([{"image_id": "VA_1", "lesion_id": "L2", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/VA_1.png", "split": "val"}]).to_csv(manifests_dir / "unified_val.csv", index=False)
    pd.DataFrame([{"image_id": "TE_1", "lesion_id": "L3", "dx": "bcc", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TE_1.png", "split": "test"}]).to_csv(manifests_dir / "unified_test.csv", index=False)
    pd.DataFrame([{"image_id": "VA_1", "dataset_source": "ISIC2019", "original_label": "nv", "reason": "Quarantined: Conflicting ground truth label (nv vs mel)"}]).to_csv(manifests_dir / "quarantined_records.csv", index=False)

    out_json = reports_dir / "v17_dataset_governance_audit.json"
    out_json.write_text(json.dumps({"audit_version": "v17.0"}), encoding="utf-8")
    q_json = reports_dir / "v17_quarantine_overlap_report.json"

    monkeypatch.setattr(adg, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "audit_dataset_governance.py",
            "--manifest-dir",
            str(manifests_dir),
            "--output-json",
            str(out_json),
            "--quarantine-report-json",
            str(q_json),
        ],
    )
    rc = adg.main()
    assert rc == 1  # PROHIBITED quarantine overlap causes nonzero gate failure exit code
    assert q_json.exists()
    assert (reports_dir / "history").exists()
    assert len(list((reports_dir / "history").glob("*.json"))) == 1
    q_payload = json.loads(q_json.read_text(encoding="utf-8"))
    assert q_payload["summary"]["prohibited_overlaps"] == 1


def test_audit_cli_then_gate7_roundtrip_and_prepare_clean_candidate(tmp_path: Path, monkeypatch):
    """V17-FIX019 & V17-DATA005 integration: canonical audit path roundtrip + 13-artifact candidate build."""
    import audit_dataset_governance as adg
    import prepare_v17_clean_dataset as prep
    import pytest
    from dermavision.data.governance import (
        GovernanceGateError,
        check_training_governance_gate,
        get_canonical_governance_report_path,
        get_canonical_quarantine_report_path,
    )

    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    # Synthetic textured lesions + within-split exact duplicate + cross-split near duplicate
    rng = np.random.default_rng(7)
    def _save_lesion(path: Path, shift_seed: int = 0, fmt: str = "PNG"):
        h, w = 96, 96
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        tex = np.sin((xx / w) * 14 + shift_seed) * 28 + np.cos((yy / h) * 12) * 22
        arr = np.clip(np.stack([180 + tex, 145 + tex * 0.8, 130 + tex * 0.7], axis=-1) + rng.normal(0, 6, (h, w, 3)), 0, 255).astype(np.uint8)
        Image.fromarray(arr, mode="RGB").save(path, format=fmt)

    _save_lesion(images_dir / "TR_UNRES.png", shift_seed=1)
    _save_lesion(images_dir / "TR_KEEP.png", shift_seed=11)
    _save_lesion(images_dir / "TR_DUP_A.png", shift_seed=2)
    (images_dir / "TR_DUP_B.png").write_bytes((images_dir / "TR_DUP_A.png").read_bytes())
    _save_lesion(images_dir / "VA_CLEAN.png", shift_seed=3)
    with Image.open(images_dir / "TR_DUP_A.png") as im:
        im.save(images_dir / "TE_X_NEAR.jpg", format="JPEG", quality=85)

    df_tr = pd.DataFrame([
        {"image_id": "TR_UNRES", "lesion_id": "L_U1", "dx": "akiec", "dataset_source": "HAM10000", "image_path": "data/raw/images/TR_UNRES.png", "split": "train"},
        {"image_id": "TR_KEEP", "lesion_id": "L_K1", "dx": "bcc", "dataset_source": "HAM10000", "image_path": "data/raw/images/TR_KEEP.png", "split": "train"},
        {"image_id": "TR_DUP_A", "lesion_id": "L_D1", "dx": "nv", "dataset_source": "HAM10000", "image_path": "data/raw/images/TR_DUP_A.png", "split": "train"},
        {"image_id": "TR_DUP_B", "lesion_id": "L_D1", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TR_DUP_B.png", "split": "train"},
    ])
    df_va = pd.DataFrame([
        {"image_id": "VA_CLEAN", "lesion_id": "L_V1", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/VA_CLEAN.png", "split": "val"},
    ])
    df_te = pd.DataFrame([
        {"image_id": "TE_X_NEAR", "lesion_id": "ISIC_SINGLE_TE", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TE_X_NEAR.jpg", "split": "test"},
    ])
    df_tr.to_csv(manifests_dir / "unified_train.csv", index=False)
    df_va.to_csv(manifests_dir / "unified_val.csv", index=False)
    df_te.to_csv(manifests_dir / "unified_test.csv", index=False)
    pd.concat([df_tr, df_va, df_te], ignore_index=True).to_csv(manifests_dir / "unified_split_manifest.csv", index=False)
    pd.DataFrame([
        {"image_id": "TR_UNRES", "dataset_source": "ISIC2019", "original_label": "SCC", "reason": "Quarantined: SCC"}
    ]).to_csv(manifests_dir / "quarantined_records.csv", index=False)

    canon_report = get_canonical_governance_report_path(tmp_path)
    canon_q = get_canonical_quarantine_report_path(tmp_path)

    monkeypatch.setattr(adg, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "audit_dataset_governance.py",
            "--manifest-dir",
            str(manifests_dir),
            "--output-json",
            str(canon_report),
            "--quarantine-report-json",
            str(canon_q),
            "--export-proposed",
        ],
    )
    assert adg.main() == 0
    assert canon_report.exists()

    # Gate 7 blocks canonical split because UNRESOLVED HAM10000 akiec vs ISIC2019 SCC exists
    with pytest.raises(GovernanceGateError, match="UNRESOLVED"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)

    # Prepare clean candidate under data/manifests/v17_clean_candidate
    clean_dir = manifests_dir / "v17_clean_candidate"
    res = prep.prepare_clean_candidate(
        project_root=tmp_path,
        manifest_dir=manifests_dir,
        audit_json_path=canon_report,
        quarantine_json_path=canon_q,
        proposed_dir=canon_report.parent / "v17_proposed",
        output_dir=clean_dir,
    )
    required_artifacts = [
        "unified_train.csv",
        "unified_val.csv",
        "unified_test.csv",
        "unified_split_manifest.csv",
        "quarantined_records.csv",
        "dataset_version.json",
        "manifest_hashes.json",
        "class_distribution.json",
        "dataset_change_register.csv",
        "duplicate_resolution_register.csv",
        "label_conflict_register.csv",
        "quarantine_resolution_register.csv",
        "unresolved_review_register.csv",
    ]
    for fname in required_artifacts:
        assert (clean_dir / fname).exists(), f"Missing candidate artifact: {fname}"
    assert res["dataset_version"]["approved_for_training"] is False

    # Re-audit clean candidate directory -> passes governance cleanly, but Gate 7 rejects until explicitly approved
    clean_report = tmp_path / "artifacts" / "reports" / "clean_audit.json"
    clean_q_report = tmp_path / "artifacts" / "reports" / "clean_q.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "audit_dataset_governance.py",
            "--manifest-dir",
            str(clean_dir),
            "--output-json",
            str(clean_report),
            "--quarantine-report-json",
            str(clean_q_report),
        ],
    )
    assert adg.main() == 0
    clean_audit_data = json.loads(clean_report.read_text(encoding="utf-8"))
    assert clean_audit_data["integrity_gate_passed"] is True
    assert clean_audit_data["dependent_training_allowed"] is True

    with pytest.raises(GovernanceGateError, match="explicit approval required before training"):
        check_training_governance_gate(tmp_path, manifest_dir=clean_dir, audit_report_path=clean_report)

    # After explicit approval metadata update + fresh audit, Gate 7 permits training
    dv = json.loads((clean_dir / "dataset_version.json").read_text(encoding="utf-8"))
    dv["approved_for_training"] = True
    dv["approval_status"] = "APPROVED"
    (clean_dir / "dataset_version.json").write_text(json.dumps(dv, indent=2), encoding="utf-8")
    gate_pass = check_training_governance_gate(tmp_path, manifest_dir=clean_dir, audit_report_path=clean_report)
    assert gate_pass["dependent_training_allowed"] is True

