import uuid
from fastapi import APIRouter, File, UploadFile, Form, Response
from fastapi.concurrency import run_in_threadpool
from typing import Optional
from backend.app.schemas.prediction import ExplanationResponse
from backend.app.services.image_validation import validate_image_upload, read_bounded_upload_bytes
from backend.app.services.explain_service import generate_gradcam_heatmap

router = APIRouter()


@router.post("/explain", response_model=ExplanationResponse)
async def explain_lesion(
    response: Response,
    file: UploadFile = File(...),
    target_class: Optional[str] = Form(None),
    method: str = Form("gradcam"),
):
    await validate_image_upload(file)
    content = await read_bounded_upload_bytes(file)
    res = await run_in_threadpool(generate_gradcam_heatmap, content, target_class, method)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Request-ID"] = f"exp_{uuid.uuid4().hex[:12]}"
    return ExplanationResponse(
        target_class=res["target_class"],
        target_label=res.get("target_label"),
        predicted_class=res.get("predicted_class"),
        predicted_probability=res.get("predicted_probability"),
        target_class_probability=res.get("target_class_probability"),
        original_image_base64=res.get("original_image_base64"),
        heatmap_base64=res["heatmap_base64"],
        alpha_heatmap_base64=res.get("alpha_heatmap_base64"),
        raw_heatmap_base64=res.get("raw_heatmap_base64"),
        contour_base64=res.get("contour_base64"),
        heatmap_url=res["heatmap_url"],
        method=res["method"],
        attribution_status=res.get("attribution_status", "OK"),
        lesion_center=res.get("lesion_center"),
        lesion_center_norm=res.get("lesion_center_norm"),
        weighted_centroid=res.get("weighted_centroid"),
        weighted_centroid_norm=res.get("weighted_centroid_norm"),
        image_dimensions=res.get("image_dimensions"),
        native_map_resolution=res.get("native_map_resolution"),
        preprocessing=res.get("preprocessing"),
        saliency_metrics=res.get("saliency_metrics"),
        message=res.get("message"),
    )
