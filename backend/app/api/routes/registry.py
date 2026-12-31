"""
DermaVision AI V17 — Model Registry & Version Management Route.
Inspects real checkpoints using verify_checkpoint_integrity(), prevents path traversal,
removes all fabricated fallback entries, and disables unsafe direct activation until
authenticated multi-gate champion-challenger promotion is implemented.
"""

from __future__ import annotations

import math
import re
import time
from pathlib import Path
from typing import Any, Dict, List

from fastapi import APIRouter, Body, Depends, HTTPException, status

from backend.app.core.security import require_role
from dermavision.engine.checkpoint import (
    CANONICAL_CLASSES,
    CheckpointIntegrityError,
    verify_checkpoint_integrity,
)

router = APIRouter()

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
CHECKPOINTS_DIR = _PROJECT_ROOT / "artifacts" / "checkpoints"
TRAINING_RUNS_DIR = _PROJECT_ROOT / "artifacts" / "training_runs"
MODEL_REGISTRY_DIR = _PROJECT_ROOT / "artifacts" / "model_registry"

_SAFE_CKPT_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.pt$")


def _rel_path(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(_PROJECT_ROOT.resolve())).replace("\\", "/")
    except Exception:
        return path.name


def _validate_checkpoint_filename(filename: str) -> Path:
    if not filename or "\x00" in filename or "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid checkpoint filename.",
        )
    if not _SAFE_CKPT_FILENAME_RE.match(filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid checkpoint filename format. Expected alphanumeric name ending in .pt.",
        )
    base_dir = CHECKPOINTS_DIR.resolve()
    candidate = (base_dir / filename).resolve()
    if candidate.parent != base_dir:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path traversal rejected.",
        )
    return candidate


def _inspect_checkpoint_entry(file_path: Path, is_active: bool, run_prefix: str = "") -> Dict[str, Any]:
    st = file_path.stat()
    size_mb = round(st.st_size / (1024 * 1024), 2)
    mtime = st.st_mtime
    formatted_date = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(mtime))
    model_id = f"{run_prefix}/{file_path.stem}" if run_prefix else file_path.stem

    try:
        ckpt = verify_checkpoint_integrity(file_path, expected_classes=CANONICAL_CLASSES, device="cpu")
        variant = str(ckpt.get("arch_variant", "unknown"))
        epoch = ckpt.get("epoch")
        metrics_dict = ckpt.get("metrics") if isinstance(ckpt.get("metrics"), dict) else {}
        config_dict = ckpt.get("config") if isinstance(ckpt.get("config"), dict) else {}
        raw_f1 = ckpt.get(
            "best_val_macro_f1",
            ckpt.get("best_metric", metrics_dict.get("val_macro_f1")),
        )
        val_macro_f1 = (
            round(float(raw_f1), 4)
            if isinstance(raw_f1, (int, float)) and not isinstance(raw_f1, bool) and math.isfinite(float(raw_f1))
            else None
        )
        classes = list(ckpt.get("classes") or CANONICAL_CLASSES)
        regime = config_dict.get("training_regime", "unknown")
        sha_full = ckpt.get("_verified_sha256", "")

        return {
            "model_id": model_id,
            "filename": file_path.name,
            "architecture": config_dict.get("architecture", "efficientnet_b0"),
            "variant": variant,
            "training_regime": regime,
            "version": f"v16.{file_path.stem}" if is_active else f"run.{model_id}",
            "epoch": int(epoch) if isinstance(epoch, int) and not isinstance(epoch, bool) else None,
            "val_macro_f1": val_macro_f1,
            "size_mb": size_mb,
            "num_classes": len(classes),
            "created_at": formatted_date,
            "is_active": is_active,
            "valid": True,
            "status": "active_champion" if is_active else "verified",
            "sha256_prefix": sha_full[:16] if sha_full else None,
            "path": _rel_path(file_path),
        }
    except (CheckpointIntegrityError, RuntimeError, OSError, TypeError, ValueError) as exc:
        err_msg = (
            f"Checkpoint integrity verification failed for '{file_path.name}'."
            if isinstance(exc, OSError)
            else str(exc)
        )
        return {
            "model_id": model_id,
            "filename": file_path.name,
            "architecture": "unknown",
            "variant": "unknown",
            "training_regime": "invalid",
            "version": "corrupted",
            "epoch": None,
            "val_macro_f1": None,
            "size_mb": size_mb,
            "num_classes": 0,
            "created_at": formatted_date,
            "is_active": False,
            "valid": False,
            "status": "corrupted",
            "error": err_msg,
            "sha256_prefix": None,
            "path": _rel_path(file_path),
        }


@router.get("/models/registry")
def list_registered_models() -> Dict[str, Any]:
    """Lists real checkpoints in artifacts/checkpoints/ and isolated artifacts/training_runs/."""
    models: List[Dict[str, Any]] = []

    if CHECKPOINTS_DIR.exists():
        for file_path in sorted(CHECKPOINTS_DIR.glob("*.pt")):
            if file_path.is_file():
                models.append(_inspect_checkpoint_entry(file_path, is_active=(file_path.name == "best_model.pt")))

    if TRAINING_RUNS_DIR.exists():
        for file_path in sorted(TRAINING_RUNS_DIR.glob("*/checkpoints/*.pt")):
            if file_path.is_file():
                run_name = file_path.parent.parent.name
                models.append(_inspect_checkpoint_entry(file_path, is_active=False, run_prefix=run_name))

    return {
        "available": len(models) > 0,
        "direct_activation_enabled": False,
        "models": models,
        "message": (
            "Verified checkpoints listed from disk."
            if models
            else "No checkpoints found on disk. Train a model using scripts/train_full.py."
        ),
    }


@router.post("/models/registry/activate")
def activate_model(
    payload: Dict[str, str] = Body(...),
    _admin: Dict[str, Any] = Depends(require_role("admin")),
) -> Dict[str, Any]:
    """
    Validates path safety and admin role, then blocks unsafe direct overwrite of
    the V16 champion until multi-gate champion-challenger promotion is implemented.
    """
    filename = str(payload.get("filename", "")).strip()
    _validate_checkpoint_filename(filename)

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=(
            "Direct checkpoint activation is disabled in V17.0 to protect the V16 champion "
            "from unvalidated replacement. Authenticated multi-gate promotion will be enabled in V17.6."
        ),
    )
