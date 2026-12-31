"""
DermaVision AI — Production Backend Inference Service.
Connects directly to the PyTorch DermaVisionPredictor to serve authentic
neural network predictions. If no model checkpoint is loaded, raises HTTP 503
instead of defaulting to biased ABCD heuristics.
"""

import sys
import uuid
import hashlib
import logging
import threading
from pathlib import Path
import numpy as np
from PIL import Image
from typing import Dict, List, Tuple
from fastapi import HTTPException, status

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_SRC = _PROJECT_ROOT / "src"
if _SRC.exists() and str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

try:
    from dermavision.logging_config import logger
except ImportError:
    logger = logging.getLogger("dermavision")

from fastapi.concurrency import run_in_threadpool
from dermavision.evaluation.reliability import (
    CANONICAL_CLASSES,
    classify_image_domain,
    compute_reliability_signals,
    evaluate_reliability_state,
    load_ood_thresholds,
)
from backend.app.services.image_validation import validate_and_preprocess_bytes
from backend.app.schemas.prediction import (
    Prediction,
    UncertaintyInfo,
    DermoscopicFeatures,
    ImageQualityMetrics,
    DifferentialDiagnosis,
    BatchItemResult,
    BatchPredictionResponse
)

# Canonical clinical labels
CLASS_LABELS: Dict[str, str] = {
    "akiec": "Actinic keratoses / intraepithelial carcinoma",
    "bcc": "Basal cell carcinoma",
    "bkl": "Benign keratosis-like lesions",
    "df": "Dermatofibroma",
    "mel": "Melanoma (malignant)",
    "nv": "Melanocytic nevus (benign mole)",
    "vasc": "Vascular lesions"
}

HIGH_RISK_CLASSES = {"mel", "bcc"}
MODERATE_RISK_CLASSES = {"akiec"}

# Lazy global predictor holder with auto-reload on checkpoint change and shared execution guard
MODEL_EXECUTION_LOCK = threading.RLock()
_predictor_instance = None
_last_checkpoint_mtime = 0.0

def get_predictor():
    global _predictor_instance, _last_checkpoint_mtime
    with MODEL_EXECUTION_LOCK:
        best_ckpt = _PROJECT_ROOT / "artifacts" / "checkpoints" / "best_model.pt"
        current_mtime = best_ckpt.stat().st_mtime if best_ckpt.exists() else 0.0
        if current_mtime == 0.0:
            _predictor_instance = None
            _last_checkpoint_mtime = 0.0

        if _predictor_instance is None or (current_mtime > 0 and current_mtime != _last_checkpoint_mtime):
            try:
                from dermavision.inference.predictor import DermaVisionPredictor, ModelNotFoundError
                from dermavision.engine.checkpoint import CheckpointIntegrityError
                try:
                    _predictor_instance = DermaVisionPredictor(checkpoint_path=best_ckpt)
                    _last_checkpoint_mtime = current_mtime
                except ModelNotFoundError:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail=(
                            "Active model checkpoint is unavailable. "
                            "Train a model via the CLI training pipeline before requesting predictions."
                        )
                    )
                except CheckpointIntegrityError:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Active model checkpoint failed integrity verification. Predictions suspended."
                    )
                except (RuntimeError, OSError) as exc:
                    logger.exception("[InferenceService] Failed to load active checkpoint.")
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="Active model checkpoint could not be initialized on this runtime."
                    ) from exc
            except ImportError as e:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Inference engine dependencies are unavailable on this runtime."
                ) from e
        return _predictor_instance


class AccurateInferenceService:
    """
    Production inference service integrating:
    1. Real PyTorch model predictions via DermaVisionPredictor
    2. Quantitative ABCD morphological feature telemetry (supplementary)
    3. Image quality and Shannon entropy uncertainty estimation
    """
    def __init__(self):
        self.class_order = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]

    def assess_image_quality(self, img_pil: Image.Image, img_np: np.ndarray) -> ImageQualityMetrics:
        """Evaluates resolution, focus sharpness, dynamic range, and illumination."""
        w, h = img_pil.size
        aspect = round(w / max(1, h), 2)

        # Grayscale representation
        gray = 0.299 * img_np[:, :, 0] + 0.587 * img_np[:, :, 1] + 0.114 * img_np[:, :, 2]

        dy = np.diff(gray, axis=0)
        dx = np.diff(gray, axis=1)
        var_dy = float(np.var(dy)) if dy.size > 0 else 0.0
        var_dx = float(np.var(dx)) if dx.size > 0 else 0.0
        sharpness = var_dy + var_dx
        sharpness_score = round(min(10.0, sharpness / 20.0), 2)

        contrast = float(np.std(gray))
        contrast_score = round(min(10.0, contrast / 12.0), 2)

        quality_status = "GOOD"
        verdict = "Excellent dermoscopic clarity"
        if sharpness_score < 2.5:
            quality_status = "WARNING"
            verdict = "Sub-optimal sharpness (potential focus blur)"
        elif contrast_score < 2.0:
            quality_status = "WARNING"
            verdict = "Low dynamic range / washed out lighting"

        return ImageQualityMetrics(
            width=w,
            height=h,
            aspect_ratio=aspect,
            sharpness_score=sharpness_score,
            contrast_score=contrast_score,
            quality_status=quality_status,
            quality_verdict=verdict
        )

    def extract_dermatological_features(self, img_np: np.ndarray) -> DermoscopicFeatures:
        """
        Extracts quantitative ABCD dermoscopy biomarkers strictly for
        supplementary clinical reporting. Does NOT modify neural network probabilities.
        """
        h, w, c = img_np.shape
        img = img_np.astype(np.float32) / 255.0

        r, g, b = img[:, :, 0], img[:, :, 1], img[:, :, 2]
        gray = 0.299 * r + 0.587 * g + 0.114 * b

        mean_lum = float(np.mean(gray))
        center_region = gray[h//4:3*h//4, w//4:3*w//4]
        center_lum = float(np.mean(center_region)) if center_region.size > 0 else mean_lum
        darkness = max(0.0, min(10.0, (1.0 - center_lum) * 10.0))

        redness_ratio = float(np.mean(r / (g + b + 1e-4)))
        vascular_signal = max(0.0, min(10.0, (redness_ratio - 0.65) * 8.0))

        r_var = float(np.var(r))
        g_var = float(np.var(g))
        b_var = float(np.var(b))
        color_entropy = max(0.0, min(10.0, (r_var + g_var + b_var) * 80.0))

        left = gray[:, :w//2]
        right = gray[:, w//2:]
        min_w = min(left.shape[1], right.shape[1])
        horizontal_asym = float(np.mean(np.abs(left[:, :min_w] - np.fliplr(right[:, :min_w]))))

        top = gray[:h//2, :]
        bottom = gray[h//2:, :]
        min_h = min(top.shape[0], bottom.shape[0])
        vertical_asym = float(np.mean(np.abs(top[:min_h, :] - np.flipud(bottom[:min_h, :]))))
        asymmetry_index = max(0.0, min(10.0, (horizontal_asym + vertical_asym) * 35.0))

        dy = np.diff(gray, axis=0)
        dx = np.diff(gray, axis=1)
        border_gradient = float(np.mean(np.abs(dy)) + np.mean(np.abs(dx))) * 40.0
        border_irregularity = max(0.0, min(10.0, border_gradient))

        blue_dominance = np.maximum(0.0, b - (r + g) / 2.0)
        blue_veil_score = max(0.0, min(10.0, float(np.mean(blue_dominance)) * 60.0))

        lesion_mask = (gray < (mean_lum - 0.08))
        lesion_area_ratio = round(float(np.mean(lesion_mask)), 3)

        return DermoscopicFeatures(
            asymmetry_index=round(asymmetry_index, 2),
            border_irregularity=round(border_irregularity, 2),
            color_entropy=round(color_entropy, 2),
            vascular_signal=round(vascular_signal, 2),
            blue_veil_score=round(blue_veil_score, 2),
            darkness=round(darkness, 2),
            lesion_area_ratio=lesion_area_ratio
        )

    def _predict_sync(self, file_bytes: bytes, filename: str) -> Prediction:
        # 1. Unique Request & Image Hashing
        request_id = f"req_{uuid.uuid4().hex[:12]}"
        image_sha256 = hashlib.sha256(file_bytes).hexdigest()

        # 2. Load, validate & preprocess image via canonical EXIF-first shared loader
        preprocessed = validate_and_preprocess_bytes(file_bytes)
        pil_img = preprocessed.image_rgb

        w, h = pil_img.size
        quality_metrics = self.assess_image_quality(pil_img, np.array(pil_img))
        features_obj = self.extract_dermatological_features(np.array(pil_img.resize((224, 224))))

        # 3. Query Genuine PyTorch Predictor under shared model execution guard
        with MODEL_EXECUTION_LOCK:
            predictor = get_predictor()
            pred_result = predictor.predict_preprocessed(preprocessed)

        predicted_code = pred_result["predicted_code"]
        display_label = pred_result["display_label"]
        probabilities = pred_result["probabilities"]
        raw_logits = pred_result.get("raw_logits", {})
        checkpoint_sha256 = pred_result.get("checkpoint_sha256", "unknown")
        top_prob = pred_result["confidence"]
        margin = pred_result["margin"]
        entropy_score = pred_result["entropy"]
        inference_ms = pred_result["inference_ms"]

        # Log safe inference diagnostics (without raw filenames or full logit dumps)
        logger.info(
            f"[INFERENCE DIAGNOSTICS] RequestID={request_id} | SHA256={image_sha256[:12]}... | "
            f"Dims={w}x{h} | CkptSHA={checkpoint_sha256} | Variant={pred_result['model_variant']} | "
            f"Predicted={predicted_code.upper()} ({top_prob*100:.1f}%) | Latency={inference_ms}ms"
        )

        # 4. Evaluate Domain, Calibration & 6-State OOD Reliability Gate
        domain_info = classify_image_domain(pil_img)
        image_domain = str(domain_info.get("image_domain", "UNKNOWN"))
        ood_thresholds = load_ood_thresholds(pred_result.get("checkpoint_sha256_full"))
        raw_temp = float(pred_result.get("temperature", 1.0))
        if isinstance(raw_logits, dict) and all(c in raw_logits for c in CANONICAL_CLASSES):
            logits_vec = np.array([float(raw_logits[c]) for c in CANONICAL_CLASSES], dtype=np.float64)
            rel_signals = compute_reliability_signals(logits_vec, temperature=raw_temp)
        else:
            rel_signals = {"finite": False}

        quality_dict = {
            "width": quality_metrics.width,
            "height": quality_metrics.height,
            "sharpness_score": quality_metrics.sharpness_score,
            "contrast_score": quality_metrics.contrast_score,
        }
        rel_state = evaluate_reliability_state(
            rel_signals,
            quality_dict,
            domain_info,
            thresholds=ood_thresholds,
        )
        reliability_status = str(rel_state.get("reliability_status", "PREDICTION_AVAILABLE"))
        abstained = bool(rel_state.get("abstained", False))
        abstention_reasons = [str(r) for r in (rel_state.get("reasons") or [])]

        if reliability_status == "UNSUPPORTED_IMAGE":
            domain_suitability_status = "UNSUPPORTED_NON_DERMOSCOPIC"
        elif reliability_status == "OUT_OF_DISTRIBUTION":
            domain_suitability_status = "OUT_OF_DISTRIBUTION_ABSTAINED"
        elif image_domain == "CLINICAL":
            domain_suitability_status = "CLINICAL_UNVALIDATED_DOMAIN"
        else:
            domain_suitability_status = "DOMAIN_SUITABILITY_UNVERIFIED"

        is_uncertain = abstained or (entropy_score > 2.15) or (margin < 0.12)
        uncertainty_info = None
        if is_uncertain:
            reason_msg = (
                "; ".join(abstention_reasons)
                if abstention_reasons
                else f"Ambiguous boundary pattern (Entropy: {entropy_score}, Margin: {margin}). Secondary specialist review recommended."
            )
            uncertainty_info = UncertaintyInfo(
                flagged=True,
                method="calibrated_energy_entropy_margin_ood",
                entropy_score=float(rel_signals.get("entropy_bits", entropy_score)) if rel_signals.get("finite") else entropy_score,
                margin_score=float(rel_signals.get("top2_margin", margin)) if rel_signals.get("finite") else margin,
                message=reason_msg,
            )

        # 5. Triage Risk Level
        if predicted_code in HIGH_RISK_CLASSES or probabilities.get("mel", 0.0) > 0.25:
            risk_level = "HIGH_SUSPICION"
        elif predicted_code in MODERATE_RISK_CLASSES or probabilities.get("bcc", 0.0) > 0.25:
            risk_level = "MODERATE"
        else:
            risk_level = "LOW"

        # 6. Differential Diagnoses List
        sorted_probs = sorted(probabilities.items(), key=lambda x: x[1], reverse=True)
        top_differential = [
            DifferentialDiagnosis(
                class_code=code,
                display_label=CLASS_LABELS.get(code, code.upper()),
                probability=round(prob, 4)
            )
            for code, prob in sorted_probs[:3]
        ]

        return Prediction(
            request_id=request_id,
            predicted_code=predicted_code,
            display_label=display_label,
            probabilities=probabilities,
            model_version=f"DermaVision PyTorch ({pred_result['model_variant']} T={pred_result['temperature']:.2f})",
            inference_ms=inference_ms,
            risk_level=risk_level,
            top_differential=top_differential,
            features=features_obj,
            quality=quality_metrics,
            uncertainty=uncertainty_info,
            image_sha256=image_sha256,
            image_dimensions=(w, h),
            checkpoint_sha256=checkpoint_sha256,
            preprocessing=preprocessed.transform.to_dict(),
            raw_logits=raw_logits,
            predicted_class=predicted_code,
            confidence=top_prob,
            model_variant=pred_result["model_variant"],
            domain_suitability_status=domain_suitability_status,
            reliability_status=reliability_status,
            abstained=abstained,
            abstention_reasons=abstention_reasons,
            image_domain=image_domain,
            calibration_status=str(pred_result.get("calibration_status", "UNCALIBRATED")),
            calibration_temperature=raw_temp,
            ood_energy_score=float(rel_signals["energy_score"]) if rel_signals.get("finite") and "energy_score" in rel_signals else None,
            ood_thresholds_source=str(rel_state.get("thresholds_source")) if rel_state.get("thresholds_source") is not None else None,
        )

    async def predict_image(self, file_bytes: bytes, filename: str) -> Prediction:
        return await run_in_threadpool(self._predict_sync, file_bytes, filename)

    async def predict_batch(self, files_data: List[Tuple[str, bytes]]) -> BatchPredictionResponse:
        results = []
        successful = 0
        failed = 0
        for name, data in files_data:
            try:
                pred = await self.predict_image(data, name)
                results.append(BatchItemResult(filename=name, prediction=pred))
                successful += 1
            except HTTPException as exc:
                if exc.status_code == status.HTTP_503_SERVICE_UNAVAILABLE:
                    raise
                results.append(BatchItemResult(filename=name, error=str(exc.detail)))
                failed += 1
            except Exception:
                logger.exception(f"[InferenceService] Unexpected error processing batch item '{name}'.")
                results.append(
                    BatchItemResult(
                        filename=name,
                        error="Image inference failed due to an internal processing error.",
                    )
                )
                failed += 1

        return BatchPredictionResponse(
            results=results,
            total_processed=len(files_data),
            successful=successful,
            failed=failed
        )


inference_service = AccurateInferenceService()
