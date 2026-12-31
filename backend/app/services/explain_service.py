"""
DermaVision AI — Backend Grad-CAM & Grad-CAM++ Explainability Service.
Uses genuine PyTorch scoped hooks + autograd under the shared model execution
lock to generate pixel-aligned overlays, iso-contours, and quantitative saliency metrics.
"""

import sys
from pathlib import Path
from typing import Any, Dict, Optional
from fastapi import HTTPException, status

# Ensure <repo_root>/src is on sys.path (4 parent levels above backend/app/services/)
_PROJECT_ROOT = Path(__file__).resolve().parents[3]
_SRC = _PROJECT_ROOT / "src"
if _SRC.exists() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from backend.app.services.image_validation import validate_and_preprocess_bytes
from backend.app.services.inference_service import (
    CLASS_LABELS,
    MODEL_EXECUTION_LOCK,
    get_predictor,
)
from dermavision.models.gradcam import CANONICAL_CLASSES, SUPPORTED_METHODS, GradCAM


def generate_gradcam_heatmap(
    image_bytes: bytes,
    target_class: Optional[str] = None,
    method: str = "gradcam",
) -> Dict[str, Any]:
    """
    Computes genuine PyTorch Grad-CAM / Grad-CAM++ salience map for the lesion image
    with bounded validation, strict target-class/method validation, shared model lock,
    scoped hook cleanup, and normalized coordinates.
    """
    norm_method = (method or "gradcam").strip().lower()
    if norm_method not in SUPPORTED_METHODS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported explainability method '{method}'. Supported: {', '.join(sorted(SUPPORTED_METHODS))}.",
        )

    resolved_request_class: Optional[str] = None
    if target_class is not None and target_class.strip():
        candidate = target_class.strip().lower()
        if candidate not in CANONICAL_CLASSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Unsupported target_class '{target_class}'. "
                    f"Allowed canonical classes: {', '.join(CANONICAL_CLASSES)}."
                ),
            )
        resolved_request_class = candidate

    preprocessed = validate_and_preprocess_bytes(image_bytes)
    image = preprocessed.image_rgb

    with MODEL_EXECUTION_LOCK:
        predictor = get_predictor()
        if predictor.model is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Trained PyTorch model weights are required for Grad-CAM generation.",
            )

        gradcam = None
        try:
            gradcam = GradCAM(model=predictor.model, device=predictor.device)
            cam_result = gradcam.generate_overlay(
                image_pil=image,
                target_class=resolved_request_class,
                method=norm_method,
                temperature=float(getattr(predictor, "temperature", 1.0)),
                preprocessed=preprocessed,
            )
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        finally:
            if gradcam is not None:
                gradcam.remove_hooks()

    final_class = cam_result["target_class"]
    attr_status = cam_result.get("attribution_status", "OK")
    status_message = None
    if attr_status == "FLAT_OR_ZERO_GRADIENT":
        status_message = (
            "Target class gradients were near-zero or flat across the spatial feature map; "
            "no reliable peak hotspot is reported."
        )
    elif attr_status == "NON_FINITE":
        status_message = (
            "Non-finite activations or gradients encountered during attribution computation; "
            "saliency output suppressed."
        )

    return {
        "original_image_base64": cam_result.get("original_image_base64"),
        "heatmap_base64": cam_result["heatmap_base64"],
        "alpha_heatmap_base64": cam_result.get("alpha_heatmap_base64"),
        "raw_heatmap_base64": cam_result.get("raw_heatmap_base64"),
        "contour_base64": cam_result.get("contour_base64"),
        "heatmap_url": cam_result["heatmap_base64"],
        "target_class": final_class,
        "target_label": CLASS_LABELS.get(final_class, final_class.upper()),
        "predicted_class": cam_result.get("predicted_class"),
        "predicted_probability": cam_result.get("predicted_probability"),
        "target_class_probability": cam_result.get("target_class_probability"),
        "lesion_center": cam_result.get("hotspot_coords"),
        "lesion_center_norm": cam_result.get("hotspot_coords_norm"),
        "weighted_centroid": cam_result.get("weighted_centroid"),
        "weighted_centroid_norm": cam_result.get("weighted_centroid_norm"),
        "image_dimensions": cam_result.get("image_dimensions", image.size),
        "native_map_resolution": cam_result.get("native_map_resolution"),
        "preprocessing": cam_result.get("preprocessing", preprocessed.transform.to_dict()),
        "attribution_status": attr_status,
        "message": status_message,
        "saliency_metrics": cam_result.get("saliency_metrics"),
        "method": cam_result.get("method", "PyTorch Grad-CAM (features[-1])"),
    }
