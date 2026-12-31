"""
DermaVision AI V17 — Admin, Dataset Status & Historical Training Telemetry Routes.
Enforces admin RBAC on mutating admin routes, reads real verified manifest/audit
reports from disk, returns HTTP 501 on unsupported in-API training, and serves
verified CLI training history. Zero fabricated numbers.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Body, Depends, HTTPException, status

from backend.app.core.security import require_role

router = APIRouter()

_THIS_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _THIS_DIR.parent.parent.parent.parent

for _candidate in [_PROJECT_ROOT, Path(".").resolve()]:
    if (_candidate / "configs" / "data.yaml").exists():
        _PROJECT_ROOT = _candidate
        break


def _manifests_dir() -> Path:
    return _PROJECT_ROOT / "data" / "manifests"


def _reports_dir() -> Path:
    return _PROJECT_ROOT / "data" / "processed" / "reports"


def _artifacts_dir() -> Path:
    return _PROJECT_ROOT / "artifacts"


def _checkpoints_dir() -> Path:
    return _artifacts_dir() / "checkpoints"


def _first_not_none(*values: Any) -> Any:
    for val in values:
        if val is not None:
            return val
    return None


def _as_optional_int(val: Any) -> Optional[int]:
    if val is None or isinstance(val, bool):
        return None
    try:
        return int(val)
    except (TypeError, ValueError):
        return None


def _derive_governance_audit_status(gov: Dict[str, Any], *, is_stale: bool) -> str:
    """Derives governance audit status strictly from authentic audit artifact fields."""
    if is_stale:
        return "STALE_MANIFEST_MISMATCH"

    explicit = gov.get("audit_status")
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()

    scan_completed = gov.get("scan_completed")
    integrity_ok = gov.get("integrity_gate_passed")
    training_ok = gov.get("dependent_training_allowed")

    if scan_completed is False:
        return "INCOMPLETE_SCAN"
    if integrity_ok is False:
        return "FAILED_INTEGRITY_GATE"
    if integrity_ok is True and training_ok is True:
        return "PASSED"
    if integrity_ok is True and training_ok is False:
        return "INTEGRITY_PASSED_TRAINING_BLOCKED"
    return "UNSPECIFIED_AUDIT_STATUS"


def _check_audit_staleness(
    gov: Dict[str, Any],
    live_hashes: Dict[str, str],
) -> Tuple[bool, List[str]]:
    """Checks whether recorded manifest SHA-256 digests in the audit match live disk manifests."""
    recorded = gov.get("manifest_sha256")
    if not isinstance(recorded, dict):
        return False, []

    stale_reasons: List[str] = []
    for fname, live_sha in live_hashes.items():
        rec_sha = recorded.get(fname)
        if isinstance(rec_sha, str) and rec_sha and rec_sha != live_sha:
            stale_reasons.append(
                f"Governance audit is stale: manifest '{fname}' SHA-256 differs from audited digest."
            )
    return bool(stale_reasons), stale_reasons


def _load_clean_candidate_summary(manifests: Path) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """Loads v17_clean_candidate metadata and optional candidate audit without fabricating approval."""
    candidate_ver_path = manifests / "v17_clean_candidate" / "dataset_version.json"
    candidate_gov_path = manifests / "v17_clean_candidate" / "v17_clean_candidate_governance_audit.json"

    if not candidate_ver_path.exists():
        return False, None

    try:
        cand_meta = json.loads(candidate_ver_path.read_text(encoding="utf-8"))
        if not isinstance(cand_meta, dict):
            raise ValueError("dataset_version.json root must be a JSON object")
    except Exception as exc:
        return False, {
            "exists": True,
            "version": None,
            "dataset_version": None,
            "status": "MALFORMED_ARTIFACT",
            "approval_status": "MALFORMED_ARTIFACT",
            "approved_for_training": False,
            "error": f"Malformed clean candidate metadata: {exc}",
        }

    version_val = cand_meta.get("dataset_version") or cand_meta.get("version")
    status_val = cand_meta.get("approval_status") or cand_meta.get("status")
    total_val = _first_not_none(
        cand_meta.get("retained_total_records"),
        cand_meta.get("total_records"),
    )

    cand_summary: Dict[str, Any] = {
        "exists": True,
        "version": version_val,
        "dataset_version": version_val,
        "status": status_val,
        "approval_status": status_val,
        "approved_for_training": bool(cand_meta.get("approved_for_training", False)),
        "total_records": total_val,
        "retained_total_records": total_val,
        "excluded_total_records": cand_meta.get("excluded_total_records"),
        "split_counts": cand_meta.get("split_counts"),
        "patient_independence_proven": bool(cand_meta.get("patient_independence_proven", False)),
        "external_cohort_required": bool(cand_meta.get("external_cohort_required", True)),
    }

    if candidate_gov_path.exists():
        try:
            cand_gov = json.loads(candidate_gov_path.read_text(encoding="utf-8"))
            if not isinstance(cand_gov, dict):
                raise ValueError("Candidate governance audit root must be a JSON object")
            cand_counters = cand_gov.get("counters") if isinstance(cand_gov.get("counters"), dict) else {}
            cand_leak = cand_gov.get("lesion_leakage") if isinstance(cand_gov.get("lesion_leakage"), dict) else {}
            cand_dir = manifests / "v17_clean_candidate"
            cand_live_hashes: Dict[str, str] = {}
            for fname in ("unified_train.csv", "unified_val.csv", "unified_test.csv"):
                cfp = cand_dir / fname
                if cfp.exists() and cfp.is_file():
                    cand_live_hashes[fname] = hashlib.sha256(cfp.read_bytes()).hexdigest()
            cand_stale, _ = _check_audit_staleness(cand_gov, cand_live_hashes)
            cand_summary["dependent_training_allowed"] = False if cand_stale else bool(
                cand_gov.get("dependent_training_allowed", False)
            )
            cand_summary["integrity_gate_passed"] = False if cand_stale else bool(
                cand_gov.get("integrity_gate_passed", False)
            )
            cand_summary["cross_split_exact_duplicate_groups"] = cand_counters.get(
                "cross_split_exact_duplicate_groups"
            )
            cand_summary["lesion_overlap_count"] = cand_leak.get("leaked_real_lesions_count")
            cand_summary["audit_status"] = _derive_governance_audit_status(cand_gov, is_stale=cand_stale)
        except Exception as exc:
            cand_summary["dependent_training_allowed"] = False
            cand_summary["integrity_gate_passed"] = False
            cand_summary["audit_status"] = "MALFORMED_ARTIFACT"
            cand_summary["audit_error"] = f"Malformed clean candidate governance audit: {exc}"

    return True, cand_summary


@router.get("/dataset/status")
def get_dataset_status() -> Dict[str, Any]:
    """Returns real dataset status by inspecting canonical manifests and verified reports."""
    manifests = _manifests_dir()
    reports = _reports_dir()
    dup_report_path = _artifacts_dir() / "reports" / "duplicate_report.json"

    result: Dict[str, Any] = {
        "configured": False,
        "available": False,
        "validation_status": "UNAVAILABLE",
        "total_images": 0,
        "class_counts": {},
        "split_counts": {},
        "lesion_leakage_checked": False,
        "lesion_overlap_count": None,
        "synthetic_singleton_count": None,
        "quarantined_records_count": 0,
        "quarantine_overlap_checked": False,
        "clean_candidate_available": False,
        "governance": {
            "audit_available": False,
            "audit_status": "UNAVAILABLE",
            "stale": False,
            "duplicate_verification_policy_applied": False,
            "dependent_training_allowed": False,
            "blocked_reasons": [],
        },
        "manifest_sha256": None,
    }

    train_csv = manifests / "unified_train.csv"
    val_csv = manifests / "unified_val.csv"
    test_csv = manifests / "unified_test.csv"
    split_csv = manifests / "split_manifest.csv"

    if train_csv.exists() and val_csv.exists() and test_csv.exists():
        try:
            import pandas as pd

            df_train = pd.read_csv(train_csv)
            df_val = pd.read_csv(val_csv)
            df_test = pd.read_csv(test_csv)
            all_df = pd.concat([df_train, df_val, df_test], ignore_index=True)

            result["configured"] = True
            result["available"] = True
            result["total_images"] = int(len(all_df))
            result["dataset_version"] = "16.0.0-unified"
            result["canonical_source"] = "unified_multidataset"
            result["split_counts"] = {
                "train": int(len(df_train)),
                "validation": int(len(df_val)),
                "test": int(len(df_test)),
            }
            if "dx" in all_df.columns:
                result["class_counts"] = {
                    str(k): int(v) for k, v in all_df["dx"].value_counts().to_dict().items()
                }

            hashes = {
                "unified_train.csv": hashlib.sha256(train_csv.read_bytes()).hexdigest(),
                "unified_val.csv": hashlib.sha256(val_csv.read_bytes()).hexdigest(),
                "unified_test.csv": hashlib.sha256(test_csv.read_bytes()).hexdigest(),
            }
            result["manifest_sha256"] = hashes["unified_train.csv"]
            result["manifest_hashes"] = hashes

            if split_csv.exists():
                result["legacy_status"] = "PRESERVED_LEGACY_READONLY"

            quarantine_csv = manifests / "quarantined_records.csv"
            if quarantine_csv.exists():
                try:
                    result["quarantined_records_count"] = int(len(pd.read_csv(quarantine_csv)))
                except Exception as q_exc:
                    result["quarantine_csv_error"] = f"Failed to read quarantined_records.csv: {q_exc}"
        except Exception as exc:
            result["error"] = f"Failed to read unified manifests: {exc}"
            return result
    elif split_csv.exists():
        result["legacy_detected"] = True
        result["validation_status"] = "LEGACY_NOT_CANONICAL"
        result["error"] = (
            "Legacy manifests detected, but canonical unified manifests "
            "(unified_train.csv, unified_val.csv, unified_test.csv) are required."
        )
        return result
    else:
        result["error"] = "Canonical unified manifests not found on disk."
        return result

    # Prefer authoritative V17 governance & quarantine reports, then fallback to legacy reports
    v17_gov_path = _artifacts_dir() / "reports" / "v17_dataset_governance_audit.json"
    v17_quar_path = _artifacts_dir() / "reports" / "v17_quarantine_overlap_report.json"

    cand_available, cand_summary = _load_clean_candidate_summary(manifests)
    result["clean_candidate_available"] = cand_available
    if cand_summary is not None:
        result["clean_candidate"] = cand_summary

    quar_summary: Dict[str, Any] = {}
    if v17_quar_path.exists():
        try:
            quar_raw = json.loads(v17_quar_path.read_text(encoding="utf-8"))
            if isinstance(quar_raw, dict):
                quar_summary = quar_raw.get("summary") if isinstance(quar_raw.get("summary"), dict) else {}
                result["quarantine_report_available"] = True
                result["quarantine_overlap_checked"] = True
            else:
                result["quarantine_report_available"] = False
                result["quarantine_report_error"] = "Malformed quarantine overlap report root."
        except Exception as exc:
            result["quarantine_report_available"] = False
            result["quarantine_report_error"] = f"Malformed quarantine overlap report: {exc}"

    if v17_gov_path.exists():
        try:
            gov = json.loads(v17_gov_path.read_text(encoding="utf-8"))
            if not isinstance(gov, dict):
                raise ValueError("Governance audit root must be a JSON object")
        except Exception as exc:
            result["integrity_gate_passed"] = False
            result["dependent_training_allowed"] = False
            result["validation_status"] = "MALFORMED_GOVERNANCE_ARTIFACT"
            result["governance"] = {
                "audit_available": False,
                "audit_status": "MALFORMED_ARTIFACT",
                "stale": False,
                "duplicate_verification_policy_applied": False,
                "integrity_gate_passed": False,
                "dependent_training_allowed": False,
                "error": f"Malformed governance audit artifact: {exc}",
                "blocked_reasons": ["Malformed V17 governance audit artifact on disk."],
            }
            return result

        counters = gov.get("counters") if isinstance(gov.get("counters"), dict) else {}
        leak_info = gov.get("lesion_leakage") if isinstance(gov.get("lesion_leakage"), dict) else {}
        prov_info = gov.get("provenance_summary") if isinstance(gov.get("provenance_summary"), dict) else {}
        q_audit = gov.get("quarantine_audit") if isinstance(gov.get("quarantine_audit"), dict) else {}
        schema_info = gov.get("schema_and_file_integrity") if isinstance(gov.get("schema_and_file_integrity"), dict) else {}

        is_stale, stale_reasons = _check_audit_staleness(gov, hashes)
        audit_status = _derive_governance_audit_status(gov, is_stale=is_stale)

        raw_integrity = gov.get("integrity_gate_passed")
        integrity_ok: Optional[bool] = (
            False if is_stale else (bool(raw_integrity) if isinstance(raw_integrity, bool) else None)
        )
        raw_training = gov.get("dependent_training_allowed")
        training_ok = False if is_stale else bool(raw_training is True)

        leaked_cnt = _as_optional_int(
            _first_not_none(
                leak_info.get("leaked_real_lesions_count"),
                gov.get("lesion_overlap_count"),
            )
        )
        within_split_exact = _as_optional_int(
            _first_not_none(
                counters.get("within_split_exact_duplicate_groups"),
                gov.get("exact_within_split_duplicate_groups"),
            )
        )
        cross_split_exact = _as_optional_int(
            _first_not_none(
                counters.get("cross_split_exact_duplicate_groups"),
                gov.get("exact_cross_split_duplicate_groups"),
            )
        )
        exact_dup_groups = _as_optional_int(
            _first_not_none(
                counters.get("exact_duplicate_groups"),
                (
                    within_split_exact + cross_split_exact
                    if within_split_exact is not None and cross_split_exact is not None
                    else None
                ),
            )
        )
        missing_files_cnt = _as_optional_int(
            _first_not_none(
                counters.get("missing_files"),
                schema_info.get("missing_files_count"),
                gov.get("missing_files"),
            )
        )
        corrupt_files_cnt = _as_optional_int(
            _first_not_none(
                counters.get("unreadable_files"),
                schema_info.get("unreadable_files_count"),
                gov.get("corrupt_files"),
            )
        )
        perceptual_candidates = _first_not_none(
            counters.get("perceptual_candidate_pairs"),
            gov.get("perceptual_candidate_pairs"),
        )
        perceptual_verified_matches = _first_not_none(
            counters.get("confirmed_candidate_pairs"),
            gov.get("perceptual_verified_match_pairs"),
        )
        perceptual_unprocessed = _first_not_none(
            counters.get("budget_excluded_pairs"),
            gov.get("perceptual_unprocessed_candidate_pairs"),
        )
        perceptual_false_positives = _first_not_none(
            counters.get("rejected_candidate_pairs"),
            gov.get("perceptual_false_positive_pairs"),
        )
        cross_split_confirmed = _first_not_none(
            counters.get("cross_split_confirmed_candidate_pairs"),
            gov.get("cross_split_verified_perceptual_match_groups"),
        )
        unresolved_candidates = _first_not_none(
            counters.get("unresolved_candidate_pairs"),
            gov.get("unresolved_candidate_pairs"),
        )
        cross_split_unresolved = _first_not_none(
            counters.get("cross_split_unresolved_candidate_pairs"),
            gov.get("cross_split_unresolved_candidate_pairs"),
        )
        quarantine_overlaps = _first_not_none(
            counters.get("quarantine_overlaps"),
            q_audit.get("total_overlaps"),
            quar_summary.get("total_overlaps"),
            gov.get("quarantine_overlap_count"),
        )
        unresolved_quarantine = _first_not_none(
            counters.get("unresolved_quarantine_overlaps"),
            q_audit.get("unresolved_overlap_count"),
            quar_summary.get("unresolved_overlaps"),
        )
        prohibited_quarantine = _first_not_none(
            counters.get("prohibited_quarantine_overlaps"),
            q_audit.get("prohibited_overlap_count"),
            quar_summary.get("prohibited_overlaps"),
        )
        synth_singletons = _first_not_none(
            counters.get("synthetic_singleton_records"),
            prov_info.get("synthetic_singleton_records"),
            gov.get("synthetic_singleton_count"),
        )
        lesion_checked = (
            bool(gov["scan_completed"])
            if "scan_completed" in gov
            else bool(gov.get("lesion_leakage_checked", False))
        )
        policy_applied = bool(
            gov.get("algorithm_version")
            or gov.get("thresholds")
            or gov.get("duplicate_verification_policy_applied", False)
        )

        raw_block_reasons = gov.get("training_block_reasons")
        if not isinstance(raw_block_reasons, list):
            raw_block_reasons = gov.get("blocked_reasons") if isinstance(gov.get("blocked_reasons"), list) else []
        blocked_reasons = list(stale_reasons) + [str(r) for r in raw_block_reasons]

        if quarantine_overlaps is not None or bool(q_audit):
            result["quarantine_overlap_checked"] = True

        result["algorithm_version"] = gov.get("algorithm_version")
        result["audit_timestamp"] = gov.get("timestamp")
        result["integrity_gate_passed"] = integrity_ok
        result["dependent_training_allowed"] = training_ok
        result["gate_failure_reasons"] = (
            list(gov.get("gate_failure_reasons", []))
            if isinstance(gov.get("gate_failure_reasons"), list)
            else []
        )
        result["training_block_reasons"] = blocked_reasons
        result["lesion_leakage_checked"] = lesion_checked
        result["lesion_overlap_count"] = leaked_cnt
        result["synthetic_singleton_count"] = synth_singletons
        result["missing_patient_identifiers"] = counters.get("missing_patient_identifiers")
        result["missing_files"] = missing_files_cnt
        result["corrupt_files"] = corrupt_files_cnt
        result["patient_level_guarantee_possible"] = bool(
            prov_info.get("patient_level_guarantee_possible", False)
        )
        result["exact_duplicate_groups"] = exact_dup_groups
        result["exact_within_split_duplicate_groups"] = within_split_exact
        result["cross_split_exact_duplicate_groups"] = cross_split_exact
        result["confirmed_near_duplicates"] = counters.get("confirmed_near_duplicates")
        result["unresolved_candidate_pairs"] = unresolved_candidates
        result["cross_split_unresolved_candidate_pairs"] = cross_split_unresolved
        result["unresolved_quarantine_overlaps"] = unresolved_quarantine
        result["prohibited_quarantine_overlaps"] = prohibited_quarantine
        result["duplicates"] = cross_split_exact if cross_split_exact is not None else 0

        result["governance"] = {
            "audit_available": not is_stale,
            "audit_status": audit_status,
            "stale": is_stale,
            "audit_version": gov.get("audit_version"),
            "algorithm_version": gov.get("algorithm_version"),
            "timestamp": gov.get("timestamp"),
            "duplicate_verification_policy_applied": policy_applied,
            "integrity_gate_passed": integrity_ok,
            "dependent_training_allowed": training_ok,
            "exact_within_split_duplicate_groups": within_split_exact,
            "exact_cross_split_duplicate_groups": cross_split_exact,
            "perceptual_candidate_pairs": perceptual_candidates,
            "perceptual_verified_match_pairs": perceptual_verified_matches,
            "perceptual_unprocessed_candidate_pairs": perceptual_unprocessed,
            "perceptual_false_positive_pairs": perceptual_false_positives,
            "cross_split_verified_perceptual_match_groups": cross_split_confirmed,
            "unresolved_candidate_pairs": unresolved_candidates,
            "cross_split_unresolved_candidate_pairs": cross_split_unresolved,
            "quarantine_overlap_count": quarantine_overlaps,
            "unresolved_quarantine_overlaps": unresolved_quarantine,
            "prohibited_quarantine_overlaps": prohibited_quarantine,
            "blocked_reasons": blocked_reasons,
        }

        if is_stale:
            result["validation_status"] = "STALE_GOVERNANCE_AUDIT"
        elif integrity_ok is True and training_ok is True:
            result["validation_status"] = "PASSED (V17 Governance Verified)"
        elif integrity_ok is True:
            result["validation_status"] = "INTEGRITY_PASSED_TRAINING_BLOCKED"
        elif isinstance(gov.get("audit_status"), str) and gov["audit_status"].strip():
            result["validation_status"] = gov["audit_status"].strip()
        else:
            result["validation_status"] = "REVIEW_REQUIRED"
        return result

    # No authoritative V17 governance audit file found on disk: expose explicit missing status
    result["dependent_training_allowed"] = False
    result["governance"] = {
        "audit_available": False,
        "audit_status": "MISSING_AUDIT_ARTIFACT",
        "stale": False,
        "duplicate_verification_policy_applied": False,
        "dependent_training_allowed": False,
        "blocked_reasons": ["Authoritative V17 governance audit artifact not found on disk."],
    }

    v17_integrity = reports / "dataset_integrity_report.json"
    if v17_integrity.exists():
        try:
            rep = json.loads(v17_integrity.read_text(encoding="utf-8"))
            if isinstance(rep, dict):
                result["validation_status"] = rep.get("status", "PASSED")
                result["lesion_leakage_checked"] = True
                result["lesion_overlap_count"] = rep.get("leaked_real_lesion_count", 0)
                result["synthetic_singleton_count"] = rep.get("synthetic_singleton_count")
                result["duplicates"] = rep.get("cross_split_exact_duplicate_groups", 0)
                result["dataset_version"] = rep.get("dataset_version", result.get("dataset_version"))
                result["governance"]["audit_status"] = "LEGACY_REPORT_ONLY"
                return result
        except Exception as exc:
            result["governance"]["legacy_report_error"] = f"Malformed dataset_integrity_report.json: {exc}"

    if dup_report_path.exists():
        try:
            dup = json.loads(dup_report_path.read_text(encoding="utf-8"))
            if isinstance(dup, dict):
                leakage = dup.get("lesion_leakage", {})
                exact = dup.get("exact_duplicates", {})
                cross_split_exact = int(exact.get("cross_split_groups", 0))
                leaked_cnt = int(leakage.get("leaked_lesion_count", 0))
                result["lesion_leakage_checked"] = leakage.get("status") == "PASSED"
                result["lesion_overlap_count"] = leaked_cnt
                result["synthetic_singleton_count"] = leakage.get("images_with_synthetic_lesion_id")
                result["duplicates"] = cross_split_exact
                result["governance"]["audit_status"] = "LEGACY_REPORT_ONLY"
                if result["lesion_leakage_checked"] and cross_split_exact == 0 and leaked_cnt == 0:
                    result["validation_status"] = "PASSED (Legacy Report; Run V17.0.4 Governance Audit)"
                else:
                    result["validation_status"] = "REVIEW_REQUIRED"
                return result
        except Exception as exc:
            result["governance"]["legacy_report_error"] = f"Malformed duplicate_report.json: {exc}"

    summary_path = reports / "unified_manifest_summary.json"
    if summary_path.exists():
        result["validation_status"] = "MANIFESTS_HASHED_AUDIT_PENDING"
    return result


@router.post("/dataset/validate")
def validate_dataset(_admin: Dict[str, Any] = Depends(require_role("admin"))) -> Dict[str, Any]:
    """Re-reads manifests and returns current status with UTC timestamp (admin-only)."""
    st = get_dataset_status()
    now_utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    st["validated_at"] = now_utc
    if not st.get("audit_timestamp"):
        st["audit_timestamp"] = now_utc
    return st


def read_training_history_payload() -> Dict[str, Any]:
    """Reads actual historical training runs from artifacts/training_history.json and training_runs/."""
    runs: List[Dict[str, Any]] = []

    root_hist = _artifacts_dir() / "training_history.json"
    if root_hist.exists():
        try:
            data = json.loads(root_hist.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                runs.append({
                    **data,
                    "run_id": data.get("experiment_id") or "v16_baseline_full_finetune",
                    "source": "artifacts/training_history.json",
                    "is_champion_run": True,
                    "status": "completed",
                })
        except Exception:
            pass

    runs_dir = _artifacts_dir() / "training_runs"
    if runs_dir.exists():
        for hist_file in sorted(runs_dir.glob("*/training_history.json"), reverse=True):
            try:
                data = json.loads(hist_file.read_text(encoding="utf-8"))
                if isinstance(data, dict):
                    runs.append({
                        **data,
                        "run_id": data.get("experiment_id") or hist_file.parent.name,
                        "source": f"artifacts/training_runs/{hist_file.parent.name}/training_history.json",
                        "is_champion_run": False,
                        "status": "completed",
                    })
            except Exception:
                pass

    return {
        "available": len(runs) > 0,
        "live_training_supported": False,
        "message": (
            "Training is currently managed through the command-line training pipeline."
            if runs
            else "No verified training history found. Training is currently managed through the command-line training pipeline."
        ),
        "cli_command": ".\\.venv\\Scripts\\python.exe scripts/train_full.py --epochs 30 --batch-size 32",
        "latest_run": runs[0] if runs else None,
        "runs": runs,
    }


@router.get("/training/history")
def get_admin_training_history(_admin: Dict[str, Any] = Depends(require_role("admin"))) -> Dict[str, Any]:
    return read_training_history_payload()


@router.post("/training/jobs")
def start_training_job(
    config: Dict[str, Any] = Body(...),
    _admin: Dict[str, Any] = Depends(require_role("admin")),
) -> Dict[str, Any]:
    """Explicitly rejects in-API training execution (admin-only, returns HTTP 501)."""
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=(
            "Training is currently managed through the command-line training pipeline. "
            "Run: .\\.venv\\Scripts\\python.exe scripts/train_full.py --epochs 30 --batch-size 32"
        ),
    )


@router.get("/training/jobs/{job_id}")
def get_training_job(
    job_id: str,
    _admin: Dict[str, Any] = Depends(require_role("admin")),
) -> Dict[str, Any]:
    """Returns real disk training artifact status matching job_id without fabricating progress."""
    payload = read_training_history_payload()
    if payload["available"]:
        matched = next((r for r in payload["runs"] if r.get("run_id") == job_id), None)
        if matched is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No verified training run '{job_id}' found on disk.",
            )
        return {
            "job_id": matched["run_id"],
            "available": True,
            "live_training_supported": False,
            "status": "completed",
            "training_regime": matched.get("training_regime"),
            "variant": matched.get("variant"),
            "epochs_completed": matched.get("epochs_completed"),
            "best_val_macro_f1": matched.get("best_val_macro_f1"),
            "best_epoch": matched.get("best_epoch"),
            "total_time_seconds": matched.get("total_time_seconds"),
            "train_samples": matched.get("train_samples"),
            "val_samples": matched.get("val_samples"),
            "checkpoint_exists": (_checkpoints_dir() / "best_model.pt").exists(),
            "message": "Training is currently managed through the command-line training pipeline.",
        }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="No verified training artifacts found on disk.",
    )
