from fastapi import APIRouter, File, UploadFile, Response
from backend.app.schemas.prediction import Prediction
from backend.app.services.image_validation import validate_image_upload, read_bounded_upload_bytes
from backend.app.services.inference_service import inference_service

router = APIRouter()


@router.post("/predict", response_model=Prediction)
async def predict_lesion(response: Response, file: UploadFile = File(...)):
    await validate_image_upload(file)
    content = await read_bounded_upload_bytes(file)
    pred = await inference_service.predict_image(content, file.filename or "uploaded.jpg")

    # Anti-caching headers & request/image provenance
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["X-Request-ID"] = pred.request_id
    response.headers["X-Image-SHA256"] = pred.image_sha256 or ""

    return pred
