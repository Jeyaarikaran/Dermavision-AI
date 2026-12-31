import io
from typing import Any, Dict, Optional, Tuple
from fastapi import HTTPException, UploadFile, status
from PIL import Image

from backend.app.core.config import settings
from dermavision.inference.geometry import PreprocessedImageResult, load_and_preprocess_image

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "bmp", "webp"}
ALLOWED_MIME_TYPES = {
    "image/jpeg",
    "image/jpg",
    "image/png",
    "image/bmp",
    "image/webp",
    "application/octet-stream",  # Some clients send binary as octet-stream
}

MAX_IMAGE_PIXELS = 40_000_000
MAX_BATCH_FILES = 16
MAX_BATCH_TOTAL_MB = 64
HTTP_413_CONTENT_TOO_LARGE = getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413)

# Set a process-wide Pillow ceiling once at import (thread-safe; avoids per-request global mutation)
if Image.MAX_IMAGE_PIXELS is None or Image.MAX_IMAGE_PIXELS > MAX_IMAGE_PIXELS:
    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS


def _has_valid_magic_bytes(raw: bytes) -> bool:
    """Checks canonical binary signatures for JPEG, PNG, BMP, and WEBP."""
    if len(raw) < 12:
        return False
    if raw.startswith(b"\xff\xd8\xff"):  # JPEG
        return True
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):  # PNG
        return True
    if raw.startswith(b"BM"):  # BMP
        return True
    if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":  # WEBP
        return True
    return False


def validate_and_preprocess_bytes(
    raw: bytes,
    max_size_mb: int = settings.UPLOAD_MAX_SIZE_MB,
    model_input_size: Tuple[int, int] = (224, 224),
) -> PreprocessedImageResult:
    """
    Validates raw uploaded image bytes against byte limit, magic signature,
    decompression bomb ceiling, and PIL integrity, then delegates EXIF-first RGB
    decoding, provenance capture, and tensor normalization to `load_and_preprocess_image`.
    """
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image file is empty.")

    max_bytes = int(max_size_mb) * 1024 * 1024
    if len(raw) > max_bytes:
        raise HTTPException(
            status_code=HTTP_413_CONTENT_TOO_LARGE,
            detail=f"Image exceeds maximum allowed size of {max_size_mb} MB.",
        )

    if not _has_valid_magic_bytes(raw):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or disguised image file signature. Expected JPEG, PNG, BMP, or WEBP binary.",
        )

    try:
        with Image.open(io.BytesIO(raw)) as verify_im:
            w, h = verify_im.size
            if w <= 0 or h <= 0 or (w * h) > MAX_IMAGE_PIXELS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Image pixel dimensions exceed safe ceiling ({MAX_IMAGE_PIXELS:,} pixels).",
                )
            verify_im.verify()
        result = load_and_preprocess_image(raw, model_input_size=model_input_size)
        post_w, post_h = result.image_rgb.size
        if post_w <= 0 or post_h <= 0 or (post_w * post_h) > MAX_IMAGE_PIXELS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image pixel dimensions exceed safe ceiling ({MAX_IMAGE_PIXELS:,} pixels).",
            )
        return result
    except Image.DecompressionBombError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image pixel dimensions exceed safe ceiling ({MAX_IMAGE_PIXELS:,} pixels).",
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupted image file: {exc}",
        ) from exc


def validate_image_bytes_with_meta(
    raw: bytes, max_size_mb: int = settings.UPLOAD_MAX_SIZE_MB
) -> Tuple[Image.Image, Dict[str, Any]]:
    """
    Validates raw uploaded image bytes and returns `(exif_stripped_rgb_pil, geometry_metadata)`.
    """
    res = validate_and_preprocess_bytes(raw, max_size_mb=max_size_mb)
    return res.image_rgb, res.transform.to_dict()


def validate_image_bytes(raw: bytes, max_size_mb: int = settings.UPLOAD_MAX_SIZE_MB) -> Image.Image:
    """Backward-compatible wrapper returning only the EXIF-stripped RGB PIL Image."""
    clean_rgb, _ = validate_image_bytes_with_meta(raw, max_size_mb=max_size_mb)
    return clean_rgb


async def validate_image_upload(file: UploadFile):
    filename = file.filename or ""
    ext = filename.split(".")[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    if file.content_type:
        mime_base = file.content_type.split(";")[0].strip().lower()
        if mime_base and mime_base not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported image MIME type '{file.content_type}'. Allowed: JPEG, PNG, BMP, WEBP.",
            )

    return True


async def read_bounded_upload_bytes(
    file: UploadFile,
    max_size_mb: int = settings.UPLOAD_MAX_SIZE_MB,
    chunk_size: int = 1024 * 1024,
    max_bytes_override: Optional[int] = None,
    limit_detail: Optional[str] = None,
) -> bytes:
    """Streams UploadFile in chunks and aborts early if size exceeds limit."""
    default_max = int(max_size_mb) * 1024 * 1024
    max_bytes = min(default_max, int(max_bytes_override)) if max_bytes_override is not None else default_max
    chunks = []
    total = 0
    while True:
        chunk = await file.read(chunk_size)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise HTTPException(
                status_code=HTTP_413_CONTENT_TOO_LARGE,
                detail=limit_detail or f"Image exceeds maximum allowed size of {max_size_mb} MB.",
            )
        chunks.append(chunk)
    return b"".join(chunks)
