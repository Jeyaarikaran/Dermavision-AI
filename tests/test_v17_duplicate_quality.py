"""
DermaVision AI V17.0.3 — Duplicate Detection Quality Benchmark Tests (V17-DATA006).

Evaluates Level A, Level B perceptual screening, and Level C aperture-aware secondary
verification across known positive, borderline, and negative similarity regimes:
  1. Exact byte duplicates (TP)
  2. JPEG recompressed duplicates (TP)
  3. Resized duplicates (TP)
  4. Moderately center-cropped duplicates (TP / review band)
  5. 90-degree rotated copies (documents rotation FN limitation)
  6. Heavy circular black vignette border: same lesion (TP) vs distinct BCN-style lesions (TN)
  7. Low-contrast / uniform blank frames (never auto-confirmed)
  8. Similar-looking unrelated synthetic lesion textures (TN)
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from dermavision.data.governance import (
    CONFIRMED_LABEL_CONFLICT,
    CONFIRMED_NEAR_DUPLICATE,
    INSUFFICIENT_EVIDENCE,
    REJECTED_SIMILARITY,
    DatasetGovernanceAuditor,
    _ThumbnailCache,
    _compute_image_variance_stats,
    center_crop_pil,
    compute_dct_phash,
    compute_dhash,
    hamming_distance_hex,
    verify_candidate_pair,
)


def _make_bcn_aperture_lesion(
    path: Path,
    seed: int,
    size: tuple[int, int] = (160, 160),
    inner_pattern: str = "rings",
) -> None:
    """Synthesizes a dermoscopic frame with heavy circular black aperture vignette."""
    rng = np.random.default_rng(seed)
    h, w = size[1], size[0]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy, cx = h * 0.5, w * 0.5
    rad = np.sqrt(((yy - cy) / (h * 0.38)) ** 2 + ((xx - cx) / (w * 0.38)) ** 2)
    aperture = np.clip(1.0 - np.exp(-10.0 * np.maximum(0.0, 1.0 - rad)), 0.0, 1.0)
    aperture[rad > 1.0] = 0.0

    if inner_pattern == "rings":
        tex = np.sin(rad * 20.0 + seed) * 32.0 + np.cos((xx - cx) * 0.18) * 20.0
        base = np.array([210.0, 165.0, 150.0], dtype=np.float32)
    else:
        tex = np.cos((xx - cx) * 0.24 - (yy - cy) * 0.21 + seed) * 38.0
        base = np.array([195.0, 150.0, 160.0], dtype=np.float32)

    img = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        img[:, :, c] = aperture * (base[c] + tex + rng.normal(0, 5.0, (h, w)))
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGB").save(path, format="PNG")


def _record_meta(img_path: Path, dx: str, split: str) -> dict:
    with Image.open(img_path) as im:
        rgb = im.convert("RGB")
        crop90 = center_crop_pil(rgb, 0.9)
        crop = center_crop_pil(rgb, 0.8)
        stats = _compute_image_variance_stats(rgb)
        return {
            "dx": dx,
            "split": split,
            "width": rgb.width,
            "height": rgb.height,
            "resolved_path": str(img_path),
            "phash": compute_dct_phash(rgb),
            "phash_crop90": compute_dct_phash(crop90),
            "phash_crop": compute_dct_phash(crop),
            "dhash": compute_dhash(rgb),
            "dhash_crop90": compute_dhash(crop90),
            "dhash_crop": compute_dhash(crop),
            **stats,
        }


def test_duplicate_detection_quality_regimes_and_vignette_isolation(tmp_path: Path):
    tc = _ThumbnailCache()

    # 1. Exact duplicate (SHA-256 identical)
    p_orig = tmp_path / "orig.png"
    _make_bcn_aperture_lesion(p_orig, seed=1, inner_pattern="rings")
    p_exact = tmp_path / "exact.png"
    p_exact.write_bytes(p_orig.read_bytes())
    assert hashlib.sha256(p_orig.read_bytes()).hexdigest() == hashlib.sha256(p_exact.read_bytes()).hexdigest()

    # 2. JPEG recompressed & 3. Resized duplicates
    p_jpg = tmp_path / "recomp.jpg"
    p_resized = tmp_path / "resized.png"
    with Image.open(p_orig) as im:
        im.save(p_jpg, format="JPEG", quality=80)
        im.resize((200, 200)).save(p_resized, format="PNG")

    r_orig = _record_meta(p_orig, "mel", "train")
    r_jpg = _record_meta(p_jpg, "mel", "val")
    r_res = _record_meta(p_resized, "mel", "test")

    for r_other in (r_jpg, r_res):
        meta = {
            "phash_distance": hamming_distance_hex(r_orig["phash"], r_other["phash"]),
            "phash_crop_distance": hamming_distance_hex(r_orig["phash_crop"], r_other["phash_crop"]),
            "dhash_distance": hamming_distance_hex(r_orig["dhash"], r_other["dhash"]),
            "dhash_crop_distance": hamming_distance_hex(r_orig["dhash_crop"], r_other["dhash_crop"]),
        }
        out = verify_candidate_pair(r_orig, r_other, meta, tc)
        assert out["evidence_status"] == CONFIRMED_NEAR_DUPLICATE

    # 4. Moderately cropped duplicates (V17-FIX021):
    # Conventional crop80-vs-crop80 pHash is not scale-invariant (80% vs 72% shifts DCT frequencies),
    # so V17.0.4 uses aligned cross-scale screening (crop90/crop80 vs full) + Level C inner verification.
    p_crop90 = tmp_path / "crop90.png"
    p_crop80 = tmp_path / "crop80.png"
    p_crop90_jpg = tmp_path / "crop90_recomp.jpg"
    with Image.open(p_orig) as im:
        c90 = center_crop_pil(im, 0.9)
        c90.save(p_crop90, format="PNG")
        c90.convert("RGB").save(p_crop90_jpg, format="JPEG", quality=80)
        center_crop_pil(im, 0.8).save(p_crop80, format="PNG")

    r_crop90 = _record_meta(p_crop90, "mel", "val")
    r_crop80 = _record_meta(p_crop80, "mel", "val")
    r_crop90_jpg = _record_meta(p_crop90_jpg, "mel", "val")

    assert hamming_distance_hex(r_orig["phash_crop90"], r_crop90["phash"]) <= 6
    assert hamming_distance_hex(r_orig["dhash_crop90"], r_crop90["dhash"]) <= 6

    for r_cropped, expected_scale in (
        (r_crop90, "crop90_vs_full"),
        (r_crop90_jpg, "crop90_vs_full"),
        (r_crop80, "crop80_vs_full"),
    ):
        meta_crop = {
            "phash_distance": hamming_distance_hex(r_orig["phash"], r_cropped["phash"]),
            "phash_crop_distance": hamming_distance_hex(r_orig["phash_crop"], r_cropped["phash_crop"]),
            "dhash_distance": hamming_distance_hex(r_orig["dhash"], r_cropped["dhash"]),
            "dhash_crop_distance": hamming_distance_hex(r_orig["dhash_crop"], r_cropped["dhash_crop"]),
        }
        out_crop = verify_candidate_pair(r_orig, r_cropped, meta_crop, tc)
        assert out_crop["evidence_status"] == CONFIRMED_NEAR_DUPLICATE
        assert out_crop["secondary_metrics"]["matched_scale_pair"] == expected_scale

    # 4b. White-balance shifted duplicate (preserves inner structural gradient/SSIM)
    p_wb = tmp_path / "wb_shift.png"
    with Image.open(p_orig) as im:
        wb_arr = np.asarray(im.convert("RGB"), dtype=np.float32) * np.array([1.06, 0.99, 0.93], dtype=np.float32)
        Image.fromarray(np.clip(wb_arr, 0, 255).astype(np.uint8), mode="RGB").save(p_wb, format="PNG")
    r_wb = _record_meta(p_wb, "mel", "val")
    out_wb = verify_candidate_pair(
        r_orig,
        r_wb,
        {
            "phash_distance": hamming_distance_hex(r_orig["phash"], r_wb["phash"]),
            "phash_crop_distance": hamming_distance_hex(r_orig["phash_crop"], r_wb["phash_crop"]),
            "dhash_distance": hamming_distance_hex(r_orig["dhash"], r_wb["dhash"]),
            "dhash_crop_distance": hamming_distance_hex(r_orig["dhash_crop"], r_wb["dhash_crop"]),
        },
        tc,
    )
    assert out_wb["evidence_status"] == CONFIRMED_NEAR_DUPLICATE

    # 5. 90-degree rotated lesion -> spatial pHash/SSIM is NOT rotation invariant (documented limitation)
    p_rot90 = tmp_path / "rot90.png"
    with Image.open(p_orig) as im:
        im.rotate(90).save(p_rot90, format="PNG")
    r_rot = _record_meta(p_rot90, "mel", "train")
    out_rot = verify_candidate_pair(
        r_orig,
        r_rot,
        {
            "phash_distance": hamming_distance_hex(r_orig["phash"], r_rot["phash"]),
            "phash_crop_distance": hamming_distance_hex(r_orig["phash_crop"], r_rot["phash_crop"]),
            "dhash_distance": hamming_distance_hex(r_orig["dhash"], r_rot["dhash"]),
            "dhash_crop_distance": hamming_distance_hex(r_orig["dhash_crop"], r_rot["dhash_crop"]),
        },
        tc,
    )
    assert out_rot["evidence_status"] == REJECTED_SIMILARITY

    # 6. Heavy black circular BCN-style aperture with TWO DISTINCT inner lesions -> MUST reject
    p_dist_b = tmp_path / "distinct_bcn.png"
    _make_bcn_aperture_lesion(p_dist_b, seed=99, inner_pattern="stripe")
    r_dist_b = _record_meta(p_dist_b, "nv", "val")
    out_bcn = verify_candidate_pair(
        r_orig,
        r_dist_b,
        {
            "phash_distance": 2,
            "phash_crop_distance": 4,
            "dhash_distance": 2,
            "dhash_crop_distance": 2,
        },
        tc,
    )
    assert out_bcn["secondary_metrics"]["vignette_dominant"] is True
    assert out_bcn["evidence_status"] != CONFIRMED_LABEL_CONFLICT
    assert out_bcn["evidence_status"] == REJECTED_SIMILARITY

    # 7. Low-contrast uniform images -> distinct colors REJECTED_SIMILARITY; near-identical INSUFFICIENT_EVIDENCE
    p_u1, p_u2 = tmp_path / "u1.png", tmp_path / "u2.png"
    p_red, p_blue = tmp_path / "red.png", tmp_path / "blue.png"
    Image.fromarray(np.full((64, 64, 3), 120, dtype=np.uint8)).save(p_u1)
    Image.fromarray(np.full((64, 64, 3), 121, dtype=np.uint8)).save(p_u2)
    Image.fromarray(np.full((64, 64, 3), [220, 40, 40], dtype=np.uint8)).save(p_red)
    Image.fromarray(np.full((64, 64, 3), [40, 40, 220], dtype=np.uint8)).save(p_blue)
    r_u1, r_u2 = _record_meta(p_u1, "nv", "train"), _record_meta(p_u2, "mel", "val")
    r_red, r_blue = _record_meta(p_red, "nv", "train"), _record_meta(p_blue, "mel", "val")
    assert compute_dct_phash(Image.open(p_u1)) == compute_dct_phash(Image.open(p_u2))
    out_uni = verify_candidate_pair(
        r_u1,
        r_u2,
        {"phash_distance": 0, "phash_crop_distance": 0, "dhash_distance": 0, "dhash_crop_distance": 0},
        tc,
    )
    assert out_uni["evidence_status"] == INSUFFICIENT_EVIDENCE
    out_colors = verify_candidate_pair(
        r_red,
        r_blue,
        {"phash_distance": 0, "phash_crop_distance": 0, "dhash_distance": 0, "dhash_crop_distance": 0},
        tc,
    )
    assert out_colors["evidence_status"] == REJECTED_SIMILARITY

    # 8. Unrelated patterned non-vignette lesions -> MUST reject
    p_unrel = tmp_path / "unrel_stripe.png"
    _make_bcn_aperture_lesion(p_unrel, seed=123, inner_pattern="stripe")
    r_unrel = _record_meta(p_unrel, "bcc", "test")
    out_unrel = verify_candidate_pair(
        r_orig,
        r_unrel,
        {
            "phash_distance": hamming_distance_hex(r_orig["phash"], r_unrel["phash"]),
            "phash_crop_distance": hamming_distance_hex(r_orig["phash_crop"], r_unrel["phash_crop"]),
            "dhash_distance": hamming_distance_hex(r_orig["dhash"], r_unrel["dhash"]),
            "dhash_crop_distance": hamming_distance_hex(r_orig["dhash_crop"], r_unrel["dhash_crop"]),
        },
        tc,
    )
    assert out_unrel["evidence_status"] == REJECTED_SIMILARITY


def test_end_to_end_crop_and_vignette_audit_regimes(tmp_path: Path):
    """V17-FIX021 end-to-end audit: confirms cropped/JPEG/resized/WB duplicates while rejecting negative controls."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    p_base = images_dir / "TR_BASE.png"
    _make_bcn_aperture_lesion(p_base, seed=7, inner_pattern="rings")
    (images_dir / "TR_EXACT.png").write_bytes(p_base.read_bytes())

    with Image.open(p_base) as im:
        rgb = im.convert("RGB")
        rgb.save(images_dir / "VA_JPG.jpg", format="JPEG", quality=82)
        rgb.resize((192, 192)).save(images_dir / "VA_RESIZED.png", format="PNG")
        center_crop_pil(rgb, 0.9).save(images_dir / "VA_CROP90.png", format="PNG")
        center_crop_pil(rgb, 0.8).save(images_dir / "VA_CROP80.png", format="PNG")
        wb_arr = np.asarray(rgb, dtype=np.float32) * np.array([1.06, 0.99, 0.93], dtype=np.float32)
        Image.fromarray(np.clip(wb_arr, 0, 255).astype(np.uint8), mode="RGB").save(images_dir / "VA_WB.png", format="PNG")
        rgb.rotate(90).save(images_dir / "VA_ROT90.png", format="PNG")

    _make_bcn_aperture_lesion(images_dir / "TE_BCN_NEG.png", seed=77, inner_pattern="stripe")
    Image.fromarray(np.full((64, 64, 3), 210, dtype=np.uint8), mode="RGB").save(images_dir / "TE_LOW_A.png")

    train_rows = [
        {"image_id": "TR_BASE", "lesion_id": "L_B0", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/TR_BASE.png", "split": "train"},
        {"image_id": "TR_EXACT", "lesion_id": "L_B0", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/TR_EXACT.png", "split": "train"},
    ]
    val_rows = [
        {"image_id": "VA_JPG", "lesion_id": "ISIC_SINGLE_J", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/VA_JPG.jpg", "split": "val"},
        {"image_id": "VA_RESIZED", "lesion_id": "ISIC_SINGLE_R", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/VA_RESIZED.png", "split": "val"},
        {"image_id": "VA_CROP90", "lesion_id": "ISIC_SINGLE_C90", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/VA_CROP90.png", "split": "val"},
        {"image_id": "VA_CROP80", "lesion_id": "ISIC_SINGLE_C80", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/VA_CROP80.png", "split": "val"},
        {"image_id": "VA_WB", "lesion_id": "ISIC_SINGLE_WB", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/VA_WB.png", "split": "val"},
        {"image_id": "VA_ROT90", "lesion_id": "ISIC_SINGLE_ROT", "dx": "mel", "dataset_source": "BCN20000", "image_path": "data/raw/images/VA_ROT90.png", "split": "val"},
    ]
    test_rows = [
        {"image_id": "TE_BCN_NEG", "lesion_id": "L_NEG", "dx": "nv", "dataset_source": "BCN20000", "image_path": "data/raw/images/TE_BCN_NEG.png", "split": "test"},
        {"image_id": "TE_LOW_A", "lesion_id": "ISIC_SINGLE_LA", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TE_LOW_A.png", "split": "test"},
    ]
    pd.DataFrame(train_rows).to_csv(manifests_dir / "unified_train.csv", index=False)
    pd.DataFrame(val_rows).to_csv(manifests_dir / "unified_val.csv", index=False)
    pd.DataFrame(test_rows).to_csv(manifests_dir / "unified_test.csv", index=False)

    proposed_out = tmp_path / "artifacts" / "reports" / "v17_proposed_quality"
    rep = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir).run_audit(
        export_proposed_dir=proposed_out
    )
    c = rep["counters"]
    assert c["within_split_exact_duplicate_groups"] == 1
    assert c["confirmed_label_conflicts"] == 0
    assert c["generated_candidate_pairs"] == c["verified_candidate_pairs"] + c["budget_excluded_pairs"]

    near_df = pd.read_csv(proposed_out / "v17_confirmed_near_pairs.csv")
    confirmed_ids = set(near_df["a_image_id"]) | set(near_df["b_image_id"])
    assert {"TR_BASE", "VA_JPG", "VA_RESIZED", "VA_CROP90", "VA_CROP80", "VA_WB"}.issubset(confirmed_ids)
    assert "TE_BCN_NEG" not in confirmed_ids
    assert "VA_ROT90" not in confirmed_ids
    assert "TE_LOW_A" not in confirmed_ids
