"""
DermaVision AI V17 — Liveness (/health) and Model Readiness (/ready) Endpoints.
Separates process liveness from true inference readiness. Never fabricates
model_loaded=True without verifying checkpoint integrity and canonical manifests.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from dermavision.engine.checkpoint import (
    CANONICAL_CLASSES,
    CheckpointIntegrityError,
    verify_checkpoint_integrity,
)

router = APIRouter()

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_DEFAULT_CKPT = _PROJECT_ROOT / "artifacts" / "checkpoints" / "best_model.pt"
_MANIFESTS_DIR = _PROJECT_ROOT / "data" / "manifests"


@router.get("/health")
def health_check() -> Dict[str, Any]:
    """Lightweight process liveness probe only (does not assert model readiness)."""
    return {
        "status": "alive",
        "service": "DermaVision AI API",
        "version": "0.17.0",
    }


def evaluate_readiness(
    checkpoint_path: Optional[Path] = None,
    manifests_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Verifies real checkpoint integrity, canonical manifest availability, and PyTorch runtime."""
    checks: Dict[str, Any] = {
        "torch_available": False,
        "checkpoint_exists": False,
        "checkpoint_valid": False,
        "checkpoint_sha256_prefix": None,
        "arch_variant": None,
        "manifests_available": False,
    }
    reasons: List[str] = []

    try:
        import torch  # noqa: F401
        checks["torch_available"] = True
    except Exception as exc:
        reasons.append(f"PyTorch unavailable: {exc}")

    ckpt_path = Path(checkpoint_path) if checkpoint_path is not None else _DEFAULT_CKPT
    m_dir = Path(manifests_dir) if manifests_dir is not None else _MANIFESTS_DIR
    checks["checkpoint_exists"] = ckpt_path.exists() and ckpt_path.is_file()
    if not checks["checkpoint_exists"]:
        reasons.append("Active champion checkpoint (artifacts/checkpoints/best_model.pt) is missing.")
    elif checks["torch_available"]:
        try:
            state = verify_checkpoint_integrity(ckpt_path, expected_classes=CANONICAL_CLASSES, device="cpu")
            checks["checkpoint_valid"] = True
            checks["checkpoint_sha256_prefix"] = str(state.get("_verified_sha256", ""))[:16]
            checks["arch_variant"] = state.get("arch_variant")
        except (CheckpointIntegrityError, RuntimeError, OSError) as exc:
            reasons.append(f"Checkpoint integrity verification failed: {exc}")

    req_manifests = ["unified_train.csv", "unified_val.csv", "unified_test.csv"]
    missing_manifests = []
    for name in req_manifests:
        p = m_dir / name
        try:
            if not p.exists() or p.stat().st_size == 0:
                missing_manifests.append(name)
        except OSError:
            missing_manifests.append(name)
    checks["manifests_available"] = len(missing_manifests) == 0
    if missing_manifests:
        reasons.append(f"Missing canonical manifests: {missing_manifests}")

    ready = (
        checks["torch_available"]
        and checks["checkpoint_exists"]
        and checks["checkpoint_valid"]
        and checks["manifests_available"]
    )
    return {
        "ready": ready,
        "status": "ready" if ready else "not_ready",
        "model_loaded": bool(checks["checkpoint_valid"]),
        "checks": checks,
        "reasons": reasons,
    }


@router.get("/ready")
def readiness_check():
    """Real model & manifest readiness probe; returns HTTP 503 when inference prerequisites fail."""
    payload = evaluate_readiness()
    code = status.HTTP_200_OK if payload["ready"] else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=code, content=payload)
