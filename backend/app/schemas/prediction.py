from pydantic import BaseModel, Field
from typing import Dict, Optional, List, Any, Tuple

class UncertaintyInfo(BaseModel):
    flagged: bool = False
    method: str = "shannon_entropy_and_margin"
    entropy_score: Optional[float] = None
    margin_score: Optional[float] = None
    message: Optional[str] = None

class DermoscopicFeatures(BaseModel):
    asymmetry_index: float = Field(..., description="Quadrant asymmetry score (0.0 to 10.0)")
    border_irregularity: float = Field(..., description="High-frequency gradient along border (0.0 to 10.0)")
    color_entropy: float = Field(..., description="Color channel variance (0.0 to 10.0)")
    vascular_signal: float = Field(..., description="Erythematous vascular dominance score")
    blue_veil_score: float = Field(..., description="Blue-white veil presence (key melanoma marker)")
    darkness: float = Field(..., description="Central melanin pigmentation index")
    lesion_area_ratio: float = Field(..., description="Estimated percentage of frame covered by lesion")

class ImageQualityMetrics(BaseModel):
    width: int
    height: int
    aspect_ratio: float
    sharpness_score: float
    contrast_score: float
    quality_status: str = "GOOD"  # "GOOD" or "WARNING"
    quality_verdict: str = "Acceptable for dermoscopy analysis"

class DifferentialDiagnosis(BaseModel):
    class_code: str
    display_label: str
    probability: float

class Prediction(BaseModel):
    request_id: str = Field(..., description="Unique UUID per inference request")
    predicted_code: str
    display_label: str
    probabilities: Dict[str, float]
    model_version: str
    inference_ms: float
    risk_level: str = "MODERATE"  # "LOW", "MODERATE", "HIGH_SUSPICION"
    top_differential: List[DifferentialDiagnosis] = []
    features: Optional[DermoscopicFeatures] = None
    quality: Optional[ImageQualityMetrics] = None
    uncertainty: Optional[UncertaintyInfo] = None

    # Diagnostics and audit verification fields
    image_sha256: Optional[str] = None
    image_dimensions: Optional[Tuple[int, int]] = None
    checkpoint_sha256: Optional[str] = None
    preprocessing_version: str = "v1-224x224-imagenet-norm"
    preprocessing: Optional[Dict[str, Any]] = None
    raw_logits: Optional[Dict[str, float]] = None

    # Backward compatibility fields
    predicted_class: Optional[str] = None
    confidence: Optional[float] = None
    model_variant: Optional[str] = None
    domain_suitability_status: str = "DOMAIN_SUITABILITY_UNVERIFIED"
    reliability_status: str = "PREDICTION_AVAILABLE"
    abstained: bool = False
    abstention_reasons: List[str] = Field(default_factory=list)
    image_domain: str = "UNKNOWN"
    calibration_status: str = "UNCALIBRATED"
    calibration_temperature: float = 1.0
    ood_energy_score: Optional[float] = None
    ood_thresholds_source: Optional[str] = None
    disclaimer: str = "Research & educational prototype only. Not for clinical diagnosis."

class BatchItemResult(BaseModel):
    filename: str
    prediction: Optional[Prediction] = None
    error: Optional[str] = None

class BatchPredictionResponse(BaseModel):
    results: List[BatchItemResult]
    total_processed: int = 0
    successful: int = 0
    failed: int = 0

class ExplanationResponse(BaseModel):
    target_class: str
    target_label: Optional[str] = None
    predicted_class: Optional[str] = None
    predicted_probability: Optional[float] = None
    target_class_probability: Optional[float] = None
    original_image_base64: Optional[str] = None
    heatmap_base64: Optional[str] = None
    alpha_heatmap_base64: Optional[str] = None
    raw_heatmap_base64: Optional[str] = None
    contour_base64: Optional[str] = None
    heatmap_url: Optional[str] = None
    method: str = "Grad-CAM (features[-1] convolutional activation)"
    attribution_status: str = "OK"
    lesion_center: Optional[Dict[str, int]] = None
    lesion_center_norm: Optional[Dict[str, float]] = None
    weighted_centroid: Optional[Dict[str, int]] = None
    weighted_centroid_norm: Optional[Dict[str, float]] = None
    image_dimensions: Optional[Tuple[int, int]] = None
    native_map_resolution: Optional[Tuple[int, int]] = None
    preprocessing: Optional[Dict[str, Any]] = None
    saliency_metrics: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
