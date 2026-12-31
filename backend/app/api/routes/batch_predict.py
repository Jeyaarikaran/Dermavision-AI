import uuid
from pathlib import Path
from typing import List, Optional, Tuple
from fastapi import APIRouter, File, HTTPException, Response, UploadFile, status

from backend.app.core.config import settings
from backend.app.schemas.prediction import BatchItemResult, BatchPredictionResponse
from backend.app.services.image_validation import (
    HTTP_413_CONTENT_TOO_LARGE,
    MAX_BATCH_FILES,
    MAX_BATCH_TOTAL_MB,
    read_bounded_upload_bytes,
    validate_image_upload,
)
from backend.app.services.inference_service import inference_service

router = APIRouter()


@router.post("/batch-predict", response_model=BatchPredictionResponse)
async def batch_predict(response: Response, files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="At least one image file is required.")
    if len(files) > MAX_BATCH_FILES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Batch exceeds maximum allowed file count ({MAX_BATCH_FILES}).",
        )

    max_total_bytes = MAX_BATCH_TOTAL_MB * 1024 * 1024
    per_file_max_bytes = int(settings.UPLOAD_MAX_SIZE_MB) * 1024 * 1024
    cumulative_bytes = 0
    results_by_idx: List[Optional[BatchItemResult]] = [None] * len(files)
    valid_entries: List[Tuple[int, str, bytes]] = []
    pre_error_count = 0

    for idx, f in enumerate(files):
        raw_name = Path(f.filename or "").name
        safe_name = raw_name if raw_name not in {"", ".", ".."} else f"item_{idx + 1}.jpg"
        try:
            await validate_image_upload(f)
            remaining_budget = max_total_bytes - cumulative_bytes
            if remaining_budget <= 0:
                raise HTTPException(
                    status_code=HTTP_413_CONTENT_TOO_LARGE,
                    detail=f"Cumulative batch payload exceeds {MAX_BATCH_TOTAL_MB} MB limit.",
                )
            budget_limited = remaining_budget < per_file_max_bytes
            data = await read_bounded_upload_bytes(
                f,
                max_bytes_override=remaining_budget if budget_limited else None,
                limit_detail=(
                    f"Cumulative batch payload exceeds {MAX_BATCH_TOTAL_MB} MB limit."
                    if budget_limited
                    else None
                ),
            )
            cumulative_bytes += len(data)
            if cumulative_bytes > max_total_bytes:
                raise HTTPException(
                    status_code=HTTP_413_CONTENT_TOO_LARGE,
                    detail=f"Cumulative batch payload exceeds {MAX_BATCH_TOTAL_MB} MB limit.",
                )
            valid_entries.append((idx, safe_name, data))
        except HTTPException as exc:
            if exc.status_code == HTTP_413_CONTENT_TOO_LARGE and "Cumulative batch payload" in str(exc.detail):
                raise
            results_by_idx[idx] = BatchItemResult(filename=safe_name, error=str(exc.detail))
            pre_error_count += 1

    valid_payloads = [(name, data) for _, name, data in valid_entries]
    batch_resp = (
        await inference_service.predict_batch(valid_payloads)
        if valid_payloads
        else BatchPredictionResponse(results=[], total_processed=0, successful=0, failed=0)
    )

    for (orig_idx, _, _), item_res in zip(valid_entries, batch_resp.results):
        results_by_idx[orig_idx] = item_res

    ordered_results: List[BatchItemResult] = [
        res if res is not None else BatchItemResult(filename=f"item_{i + 1}.jpg", error="Processing skipped.")
        for i, res in enumerate(results_by_idx)
    ]

    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["X-Request-ID"] = f"batch_{uuid.uuid4().hex[:12]}"
    return BatchPredictionResponse(
        results=ordered_results,
        total_processed=len(ordered_results),
        successful=batch_resp.successful,
        failed=batch_resp.failed + pre_error_count,
    )

