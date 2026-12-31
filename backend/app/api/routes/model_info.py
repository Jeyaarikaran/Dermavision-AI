"""
DermaVision AI — Dynamic Model Information Endpoint.
Reads variant, metrics, and metadata from the active checkpoint.
"""

import math
from fastapi import APIRouter
from typing import Dict, Any
from pathlib import Path

from dermavision.engine.checkpoint import (
    CANONICAL_CLASSES,
    CheckpointIntegrityError,
    verify_checkpoint_integrity,
)
from dermavision.evaluation.reliability import load_external_calibration

router = APIRouter()

_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_DEFAULT_CKPT = _PROJECT_ROOT / "artifacts" / "checkpoints" / "best_model.pt"


def _read_checkpoint_metadata(ckpt_path: Path | None = None) -> Dict[str, Any]:
    """Reads verified metadata from the active best_model.pt checkpoint."""
    target_path = Path(ckpt_path) if ckpt_path is not None else _DEFAULT_CKPT
    if not target_path.exists():
        return {"available": False, "message": "Active checkpoint not found on disk."}

    try:
        ckpt = verify_checkpoint_integrity(
            target_path,
            expected_classes=CANONICAL_CLASSES,
            device="cpu",
        )

        variant = str(ckpt.get("arch_variant") or "unknown")
        raw_temp = ckpt.get("temperature", 1.0)
        try:
            temp_val = float(raw_temp) if raw_temp is not None else 1.0
        except (TypeError, ValueError):
            temp_val = 1.0
        checkpoint_temperature = temp_val if (math.isfinite(temp_val) and temp_val > 0) else 1.0
        raw_epoch = ckpt.get("epoch", 0)
        epoch = int(raw_epoch) if isinstance(raw_epoch, int) and not isinstance(raw_epoch, bool) else 0
        metrics = ckpt.get("metrics") if isinstance(ckpt.get("metrics"), dict) else {}
        config = ckpt.get("config") if isinstance(ckpt.get("config"), dict) else {}
        preprocessing = ckpt.get("preprocessing_config") if isinstance(ckpt.get("preprocessing_config"), dict) else {}
        classes = list(ckpt.get("classes") or CANONICAL_CLASSES)
        training_regime = str(config.get("training_regime") or "unknown")
        verified_sha = str(ckpt.get("_verified_sha256", ""))
        ext_cal = load_external_calibration(verified_sha)
        if abs(checkpoint_temperature - 1.0) < 1e-4 and ext_cal["calibration_status"] == "POST_HOC_TEMPERATURE_SCALED":
            temperature = float(ext_cal["temperature"])
            calibration_status = str(ext_cal["calibration_status"])
            calibration_source = ext_cal.get("calibration_source")
        else:
            temperature = checkpoint_temperature
            calibration_status = "CHECKPOINT_CALIBRATED" if abs(temperature - 1.0) >= 1e-4 else "UNCALIBRATED"
            calibration_source = "checkpoint" if abs(temperature - 1.0) >= 1e-4 else None

        variant_names = {
            "baseline": "EfficientNet-B0 Baseline",
            "cbam": "EfficientNet-B0 + CBAM",
            "transformer": "EfficientNet-B0 + Transformer",
            "hybrid": "EfficientNet-B0 + CBAM + Transformer (Hybrid)",
        }
        model_name = f"DermaVision ({variant_names.get(variant, variant)})"

        safe_metrics_summary: Dict[str, Any] = {}
        for k, v in metrics.items():
            if isinstance(v, str):
                safe_metrics_summary[k] = v
            elif isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v)):
                safe_metrics_summary[k] = v

        return {
            "available": True,
            "name": model_name,
            "variant": variant,
            "training_regime": training_regime,
            "epoch": epoch,
            "temperature": temperature,
            "checkpoint_temperature": checkpoint_temperature,
            "calibration_status": calibration_status,
            "calibration_source": calibration_source,
            "checkpoint_sha256_prefix": verified_sha[:16] if verified_sha else None,
            "class_codes": classes,
            "preprocessing": preprocessing,
            "metrics_summary": safe_metrics_summary,
            "message": "Verified checkpoint metadata loaded from artifacts/checkpoints/best_model.pt",
            "disclaimer": "Educational and research use only. Not a medical device.",
        }
    except CheckpointIntegrityError as exc:
        return {
            "available": False,
            "error": str(exc),
            "message": "Checkpoint integrity verification failed.",
        }
    except Exception:
        return {
            "available": False,
            "error": "Checkpoint metadata could not be deserialized.",
            "message": "Failed to load checkpoint metadata.",
        }


@router.get("/model-info")
def get_model_info() -> Dict[str, Any]:
    """Returns dynamic model information from the active checkpoint."""
    return _read_checkpoint_metadata()
