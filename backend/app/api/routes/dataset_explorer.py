"""
DermaVision AI V17 — Real Dataset Explorer & Image Thumbnail Serving.
Serves paginated unified records and image files across HAM10000 and ISIC 2019
with strict image_id sanitization, path containment, vectorized indexing, and accurate MIME detection.
"""

from __future__ import annotations

import math
import re
import threading
from pathlib import Path
from typing import Any, Dict, Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query, Response, status

router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parents[4]
MANIFESTS_DIR = PROJECT_ROOT / "data" / "manifests"
RAW_DATA_ROOT = (PROJECT_ROOT / "data" / "raw").resolve()

_SAFE_IMAGE_ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_SUPPORTED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

_cache_lock = threading.Lock()
_cached_df: Optional[pd.DataFrame] = None
_cached_index: Dict[str, Path] = {}
_cached_signature: Optional[tuple] = None


def _safe_str(val: Any, default: str = "") -> str:
    if val is None or (isinstance(val, float) and pd.isna(val)) or not pd.notnull(val):
        return default
    text = str(val).strip()
    return text if text and text.lower() != "nan" else default


def _manifest_signature() -> tuple:
    sig: list = [str(MANIFESTS_DIR), str(RAW_DATA_ROOT)]
    for name in ("unified_train.csv", "unified_val.csv", "unified_test.csv", "split_manifest.csv"):
        p = MANIFESTS_DIR / name
        if p.exists():
            try:
                st = p.stat()
                sig.append((name, st.st_mtime_ns, st.st_size))
            except OSError:
                sig.append((name, None, None))
        else:
            sig.append((name, None, None))
    return tuple(sig)


def _detect_media_type(file_path: Path) -> str:
    ext = file_path.suffix.lower()
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    if ext == ".bmp":
        return "image/bmp"
    return "image/jpeg"


def get_metadata_df():
    global _cached_df, _cached_index, _cached_signature
    sig = _manifest_signature()
    with _cache_lock:
        if _cached_df is not None and sig == _cached_signature:
            return _cached_df, _cached_index

    train_csv = MANIFESTS_DIR / "unified_train.csv"
    val_csv = MANIFESTS_DIR / "unified_val.csv"
    test_csv = MANIFESTS_DIR / "unified_test.csv"

    dfs = []
    try:
        if train_csv.exists() and val_csv.exists() and test_csv.exists():
            for p, sp in [(train_csv, "train"), (val_csv, "val"), (test_csv, "test")]:
                df_part = pd.read_csv(p)
                if "split" not in df_part.columns:
                    df_part["split"] = sp
                dfs.append(df_part)
            new_df = pd.concat(dfs, ignore_index=True)
        else:
            legacy_csv = MANIFESTS_DIR / "split_manifest.csv"
            if legacy_csv.exists():
                new_df = pd.read_csv(legacy_csv)
            else:
                new_df = pd.DataFrame()
    except Exception:
        new_df = pd.DataFrame()

    # Vectorized index construction into a fresh local dict before atomic swap
    new_index: Dict[str, Path] = {}
    if not new_df.empty and "image_path" in new_df.columns and "image_id" in new_df.columns:
        ids = new_df["image_id"].fillna("").astype(str).str.strip().tolist()
        paths = new_df["image_path"].tolist()
        for img_id, img_p in zip(ids, paths):
            if img_id and img_p and pd.notnull(img_p):
                p = Path(str(img_p).strip())
                if not p.is_absolute():
                    p = PROJECT_ROOT / p
                new_index[img_id] = p
    elif RAW_DATA_ROOT.exists():
        for p in RAW_DATA_ROOT.rglob("*"):
            if p.is_file() and p.suffix.lower() in _SUPPORTED_IMAGE_SUFFIXES:
                new_index[p.stem] = p

    with _cache_lock:
        _cached_df = new_df
        _cached_index = new_index
        _cached_signature = sig
        return _cached_df, _cached_index


@router.get("/dataset/explorer")
def explore_dataset(
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=100),
    split: Optional[str] = Query(None),
    dx: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
):
    df, index = get_metadata_df()
    if df.empty:
        return {"total": 0, "page": page, "page_size": page_size, "total_pages": 0, "records": []}

    filtered = df
    split_clean = split.strip() if split else ""
    dx_clean = dx.strip() if dx else ""
    search_clean = search.strip().lower() if search else ""

    if split_clean and "split" in filtered.columns:
        filtered = filtered[filtered["split"].fillna("").astype(str).str.strip() == split_clean]
    if dx_clean and "dx" in filtered.columns:
        filtered = filtered[filtered["dx"].fillna("").astype(str).str.strip() == dx_clean]
    if search_clean:
        mask = pd.Series(False, index=filtered.index)
        for col in ("image_id", "lesion_id", "dx"):
            if col in filtered.columns:
                mask = mask | filtered[col].fillna("").astype(str).str.lower().str.contains(search_clean, regex=False)
        filtered = filtered[mask]

    total = len(filtered)
    start_idx = (page - 1) * page_size
    end_idx = min(start_idx + page_size, total)
    page_df = filtered.iloc[start_idx:end_idx]

    records = []
    for _, row in page_df.iterrows():
        img_id = _safe_str(row.get("image_id"), "")
        p = index.get(img_id)
        has_file = p.is_file() if (p and isinstance(p, Path)) else False
        dx_type_val = _safe_str(row.get("dx_type")) or _safe_str(row.get("dataset_source"))
        raw_age = row.get("age")
        age_val: Optional[float] = None
        if raw_age is not None and pd.notnull(raw_age):
            try:
                parsed_age = float(raw_age)
                if math.isfinite(parsed_age):
                    age_val = parsed_age
            except (TypeError, ValueError):
                age_val = None
        records.append({
            "image_id": img_id,
            "lesion_id": _safe_str(row.get("lesion_id"), "UNKNOWN"),
            "dx": _safe_str(row.get("dx"), "unknown"),
            "dx_type": dx_type_val,
            "age": age_val,
            "sex": _safe_str(row.get("sex"), ""),
            "localization": _safe_str(row.get("localization"), ""),
            "split": _safe_str(row.get("split"), "train"),
            "has_image_file": has_file,
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "records": records,
    }


@router.get("/dataset/image/{image_id}")
def get_dataset_image(image_id: str):
    if not _SAFE_IMAGE_ID_RE.match(image_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image_id format. Only alphanumeric, underscore, and hyphen characters are allowed.",
        )

    _, index = get_metadata_df()
    file_path = index.get(image_id)
    if file_path is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image '{image_id}' not found in verified manifest index.",
        )

    # Check containment BEFORE touching filesystem existence to prevent existence oracles
    resolved = file_path.resolve()
    try:
        resolved.relative_to(RAW_DATA_ROOT.resolve())
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Image path outside authorized raw data root.",
        )

    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image '{image_id}' not found on disk.",
        )

    try:
        image_bytes = resolved.read_bytes()
    except OSError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read verified image file '{image_id}'.",
        ) from exc
    return Response(content=image_bytes, media_type=_detect_media_type(resolved))


@router.get("/datasets/integrity")
def get_public_dataset_integrity():
    """Public read-only alias returning V17 canonical dataset & governance status."""
    from backend.app.api.routes.admin import get_dataset_status

    return get_dataset_status()
