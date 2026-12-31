---
name: medical-image-processing
description: >-
  Governs dermoscopic image ingestion, binary validation, EXIF orientation,
  aspect-ratio preservation, preprocessing consistency, corrupt-image rejection,
  heuristic image quality indicators, and domain-suitability disclosures in
  DermaVision AI. Use when modifying image validation, preprocessing, or quality checks.
---

# Medical Image Processing

## Activation Description

Use when modifying image upload validation, EXIF orientation handling, Pillow decoding, preprocessing transforms, dermoscopic quality heuristics, or domain-suitability warnings in DermaVision AI.

## Purpose and Scope

Ensures uploaded dermoscopic images are safely validated, EXIF-normalized, metadata-stripped, consistently preprocessed for EfficientNet-B0, and accompanied by honest heuristic quality and out-of-domain suitability disclosures.

## Repository-Specific Context

- **Upload & Binary Guards:** `backend/app/services/image_validation.py` (`ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "bmp", "webp"}`, `ALLOWED_MIME_TYPES`, `MAX_IMAGE_PIXELS = 40_000_000`, `UPLOAD_MAX_SIZE_MB = 15`, `MAX_BATCH_FILES = 16`, `MAX_BATCH_TOTAL_MB = 64`, `validate_image_bytes`, `read_bounded_upload_bytes`).
- **Canonical Preprocessing:** `configs/data.yaml` (`image_size: [224, 224]`, `mean: [0.485, 0.456, 0.406]`, `std: [0.229, 0.224, 0.225]`), `src/dermavision/data/transforms.py`, `src/dermavision/inference/predictor.py`.
- **Quality & Morphological Features:** `backend/app/services/inference_service.py` (sharpness, contrast, ABCD heuristic descriptors).
- **Real Dataset Characteristics:** HAM10000 and ISIC 2019 images are frequently rectangular (e.g., `600x450`, `4:3`) or high-resolution (`1024x1024+`) with circular dark dermoscope vignettes, hair, gel bubbles, or ruler markings.

## Mandatory Engineering Rules

1. **Content Verification Over Filenames:** Always enforce streaming byte caps (`read_bounded_upload_bytes` -> HTTP `413`), magic-byte signature verification (JPEG/PNG/BMP/WEBP -> HTTP `400`), `Image.MAX_IMAGE_PIXELS` bomb guard, and full `verify()` + decode via Pillow.
2. **EXIF Orientation & Metadata Stripping:** Apply `ImageOps.exif_transpose(img)` before converting to `"RGB"`, then copy pixel data into a clean decoupled `Image.new("RGB", rgb.size)` buffer to strip EXIF/IPTC/ICC metadata before computing dimensions, hashes, predictions, or overlays.
3. **Aspect-Ratio & Preprocessing Parity:** Record exact post-EXIF `(orig_width, orig_height)` and document the resize transform applied to reach `224x224` so visual overlays and coordinates map accurately back to the displayed image. Keep inference and XAI preprocessing identical.
4. **Honest Quality & Suitability Signals:** Compute image-quality metrics (resolution, sharpness, contrast, brightness, under/overexposure, low-information variance, dark border/vignette ratio) strictly from pixels using NumPy/Pillow. Explicitly label heuristics as heuristic indicators and surface `DOMAIN_SUITABILITY_UNVERIFIED` (or explicit abstention/warning for corrupted/unsuitable frames) because a 7-class dermoscopy model cannot verify whether an arbitrary photo is a genuine clinical dermoscopy image.
5. **Frontend-Backend Verdict Alignment:** Use explicit structured status enums or booleans rather than fragile prose string comparisons (avoid mismatches like comparing human-readable verdicts against `"GOOD"`).

## Implementation Workflow

1. Inspect `backend/app/services/image_validation.py`, `backend/app/services/inference_service.py`, and `src/dermavision/inference/predictor.py`.
2. Route every image-accepting endpoint (`/api/v1/predict`, `/api/v1/batch-predict`, `/api/v1/explain`) through `validate_image_upload`, `read_bounded_upload_bytes`, and `validate_image_bytes`.
3. Ensure `orig_img` used for quality scoring, ABCD heuristics, and Grad-CAM overlay resizing is the exact post-EXIF stripped RGB image.
4. Return explicit structured quality flags/warnings and unsupported-domain caveats in API schemas and UI banners.
5. Test with valid PNG/JPEG, EXIF-rotated JPEG, rectangular (`600x450`) image, corrupted bytes, disguised magic bytes, and oversized (`>15 MB`) payloads.

## Prohibited Actions

- Never trust `file.filename` extensions or `Content-Type` headers without binary magic-byte and Pillow decode verification.
- Never silently swallow Pillow decode failures or substitute blank/fallback images.
- Never claim heuristic quality scores or ABCD features constitute dermatological screening clearance or verified dermoscopic domain membership.
- Never log raw uploaded image bytes or user file paths containing potential PHI.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_inference_and_gradcam_smoke.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_data_validation.py tests/test_dataset.py -v
```

## Acceptance Criteria

- Empty, disguised-magic-byte, corrupted, and decompression-bomb files return HTTP `400`; files over `15 MB` return HTTP `413`.
- EXIF-rotated inputs orient consistently across prediction, quality metrics, and Grad-CAM outputs, with embedded EXIF stripped.
- Preprocessing constants match `configs/data.yaml` across training, evaluation, prediction, and XAI.
- Domain-suitability limitations and low-quality warnings propagate accurately to the frontend.

## Failure-Handling Procedure

1. On corrupt, unsupported, or oversized upload, abort reading immediately and return a sanitized HTTP `400` or `413` detail message.
2. Restore `Image.MAX_IMAGE_PIXELS` inside a `finally` block even when Pillow raises `DecompressionBombError`.
3. If an input is extreme low-information/blank, surface explicit warning or abstention status rather than presenting a high-confidence output unchallenged.
