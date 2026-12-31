"""
DermaVision AI V17 — Experiments, Training History & Evaluation Endpoints.
Serves ONLY real verified artifacts from artifacts/evaluation_results.json,
artifacts/training_history.json, and isolated artifacts/training_runs/.
Zero synthetic fallback experiments, zero hardcoded ROC-AUC/ECE, and zero obsolete v15 metrics.json reads.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status

from backend.app.api.routes.admin import read_training_history_payload

router = APIRouter()

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
ARTIFACTS_DIR = _PROJECT_ROOT / "artifacts"
CLASS_CODES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
_SAFE_RUN_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")


def _load_eval_json(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists() or not path.is_file():
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
        return parsed if isinstance(parsed, dict) else None
    except Exception:
        return None


def _format_evaluation_payload(data: Dict[str, Any], eval_file: Path) -> Dict[str, Any]:
    m = data.get("metrics") if isinstance(data.get("metrics"), dict) else {}
    cm = data.get("confusion_matrix", [])
    per_class = m.get("per_class") if isinstance(m.get("per_class"), dict) else {}
    computed_ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(eval_file.stat().st_mtime))

    return {
        "available": True,
        "status": "verified",
        "run_id": data.get("experiment_id") or f"v16_epoch_{data.get('epoch', 'unknown')}",
        "model_variant": str(data.get("variant") or "unknown"),
        "training_regime": str(data.get("training_regime") or "unknown"),
        "dataset": "HAM10000 + ISIC 2019 (Unified)",
        "split_id": str(data.get("split_id") or "unified_test.csv"),
        "test_samples": data.get("test_samples"),
        "best_epoch": data.get("epoch"),
        "computed_at": computed_ts,
        "metrics": {
            "accuracy": m.get("overall_accuracy"),
            "overall_accuracy": m.get("overall_accuracy"),
            "balanced_accuracy": m.get("balanced_accuracy"),
            "macro_f1": m.get("macro_f1"),
            "macro_precision": m.get("macro_precision"),
            "macro_recall": m.get("macro_recall"),
            "macro_roc_auc": m.get("macro_roc_auc"),
            "expected_calibration_error": m.get("expected_calibration_error"),
        },
        "per_class_metrics": per_class,
        "confusion_matrix": {
            "classes": CLASS_CODES,
            "matrix": cm if isinstance(cm, list) else [],
        },
        "roc_auc_method": "One-vs-Rest Macro Average (null if not computed)" if m.get("macro_roc_auc") is None else "One-vs-Rest Macro Average",
        "calibration_temperature": data.get("temperature"),
        "disclaimer": data.get("disclaimer", "Educational and research use only. Not a medical device."),
    }


@router.get("/experiments")
def list_experiments() -> Dict[str, Any]:
    experiments: List[Dict[str, Any]] = []

    eval_path = ARTIFACTS_DIR / "evaluation_results.json"
    eval_data = _load_eval_json(eval_path)
    if eval_data:
        m = eval_data.get("metrics") if isinstance(eval_data.get("metrics"), dict) else {}
        per_class = m.get("per_class") if isinstance(m.get("per_class"), dict) else {}
        bcc_stats = per_class.get("bcc") if isinstance(per_class.get("bcc"), dict) else {}
        mel_stats = per_class.get("mel") if isinstance(per_class.get("mel"), dict) else {}
        created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(eval_path.stat().st_mtime))
        experiments.append({
            "run_id": eval_data.get("experiment_id") or f"v16_full_finetune_epoch_{eval_data.get('epoch', 'unknown')}",
            "model_variant": str(eval_data.get("variant") or "baseline"),
            "training_regime": str(eval_data.get("training_regime") or "full_finetune"),
            "dataset": "HAM10000 + ISIC 2019 (Unified)",
            "split_id": str(eval_data.get("split_id") or "unified_test.csv"),
            "status": "completed",
            "is_champion": True,
            "created_at": created_at,
            "metrics": {
                "overall_accuracy": m.get("overall_accuracy"),
                "balanced_accuracy": m.get("balanced_accuracy"),
                "macro_f1": m.get("macro_f1"),
                "macro_precision": m.get("macro_precision"),
                "macro_recall": m.get("macro_recall"),
                "bcc_recall": bcc_stats.get("recall"),
                "melanoma_sensitivity": mel_stats.get("recall"),
                "macro_roc_auc": m.get("macro_roc_auc"),
                "expected_calibration_error": m.get("expected_calibration_error"),
                "latency_ms": m.get("latency_ms"),
            },
        })

    runs_dir = ARTIFACTS_DIR / "training_runs"
    if runs_dir.exists():
        for run_eval in sorted(runs_dir.glob("*/evaluation_results.json"), reverse=True):
            d = _load_eval_json(run_eval)
            if not d:
                continue
            m = d.get("metrics") if isinstance(d.get("metrics"), dict) else {}
            per_class = m.get("per_class") if isinstance(m.get("per_class"), dict) else {}
            bcc_stats = per_class.get("bcc") if isinstance(per_class.get("bcc"), dict) else {}
            mel_stats = per_class.get("mel") if isinstance(per_class.get("mel"), dict) else {}
            created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(run_eval.stat().st_mtime))
            experiments.append({
                "run_id": d.get("experiment_id") or run_eval.parent.name,
                "model_variant": str(d.get("variant") or "unknown"),
                "training_regime": str(d.get("training_regime") or "full_finetune"),
                "dataset": "HAM10000 + ISIC 2019 (Unified)",
                "split_id": str(d.get("split_id") or "unified_val.csv"),
                "status": "completed",
                "is_champion": False,
                "created_at": created_at,
                "metrics": {
                    "overall_accuracy": m.get("overall_accuracy"),
                    "balanced_accuracy": m.get("balanced_accuracy"),
                    "macro_f1": m.get("macro_f1"),
                    "macro_precision": m.get("macro_precision"),
                    "macro_recall": m.get("macro_recall"),
                    "bcc_recall": bcc_stats.get("recall"),
                    "melanoma_sensitivity": mel_stats.get("recall"),
                    "macro_roc_auc": m.get("macro_roc_auc"),
                    "expected_calibration_error": m.get("expected_calibration_error"),
                    "latency_ms": m.get("latency_ms"),
                },
            })

    if not experiments:
        return {
            "available": False,
            "experiments": [],
            "message": "No verified experiment results available.",
        }

    return {
        "available": True,
        "experiments": experiments,
    }


@router.get("/evaluation")
def get_evaluation(run_id: Optional[str] = None) -> Dict[str, Any]:
    eval_path = ARTIFACTS_DIR / "evaluation_results.json"
    eval_data = _load_eval_json(eval_path)

    if run_id is not None and run_id.strip():
        safe_run_id = run_id.strip()
        if (
            safe_run_id in {".", ".."}
            or "/" in safe_run_id
            or "\\" in safe_run_id
            or ".." in safe_run_id
            or not _SAFE_RUN_ID_RE.match(safe_run_id)
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid run_id format. Only alphanumeric, dot, underscore, and hyphen characters are allowed.",
            )

        runs_base = (ARTIFACTS_DIR / "training_runs").resolve()
        candidate = (runs_base / safe_run_id / "evaluation_results.json").resolve()
        try:
            candidate.relative_to(runs_base)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid run_id path.",
            )

        run_data = _load_eval_json(candidate)
        if run_data:
            return _format_evaluation_payload(run_data, candidate)

        if runs_base.exists():
            for run_eval in sorted(runs_base.glob("*/evaluation_results.json"), reverse=True):
                d = _load_eval_json(run_eval)
                if d and str(d.get("experiment_id") or "") == safe_run_id:
                    return _format_evaluation_payload(d, run_eval)

        if eval_data:
            root_run_id = eval_data.get("experiment_id") or f"v16_epoch_{eval_data.get('epoch', 'unknown')}"
            root_full_id = eval_data.get("experiment_id") or f"v16_full_finetune_epoch_{eval_data.get('epoch', 'unknown')}"
            if safe_run_id in {root_run_id, root_full_id}:
                return _format_evaluation_payload(eval_data, eval_path)
        return {
            "available": False,
            "status": "not_found",
            "run_id": safe_run_id,
            "message": f"No verified evaluation artifact found for run '{safe_run_id}'.",
            "metrics": None,
            "per_class_metrics": None,
            "confusion_matrix": None,
        }

    if eval_data:
        return _format_evaluation_payload(eval_data, eval_path)

    return {
        "available": False,
        "status": "unavailable",
        "message": "No verified evaluation available.",
        "metrics": None,
        "per_class_metrics": None,
        "confusion_matrix": None,
    }


@router.get("/training/history")
def get_training_history() -> Dict[str, Any]:
    """Read-only training history endpoint backed by real CLI training artifacts."""
    return read_training_history_payload()
