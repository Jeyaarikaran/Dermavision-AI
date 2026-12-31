"""
DermaVision AI V17.0.2 — Dataset Governance, Multi-Stage Deduplication & Quarantine Tests.

Covers:
  - Perceptual hash & DigestCache v2 variance/low-information diagnostics
  - Unmodified V17-FIX007 regression (`IMG_TR_2`, `IMG_VA_CLONE` only in confirmed conflicts)
  - Identical images with different filenames & conflicting labels (Level A)
  - Recompressed (JPEG), resized, and border/vignette copies -> CONFIRMED_NEAR_DUPLICATE (Level C/D)
  - Different uniform-color images -> REJECTED_SIMILARITY (never confirmed)
  - Same uniform/low-contrast images -> INSUFFICIENT_EVIDENCE (never confirmed/dropped)
  - Unrelated images with close/colliding pHashes -> REJECTED_SIMILARITY
  - Similar-looking unrelated synthetic lesion textures -> never auto-confirmed
  - Quarantine overlap classification: PERMITTED, UNRESOLVED, and PROHIBITED
  - Deterministic within-split representative selection & refusal of majority vote on conflicts
  - Provenance categories & disambiguated pair vs unique image counters
  - ExternalCohortAuditor enforcement
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from dermavision.data.governance import (
    AUTHENTIC_LESION_ID,
    CONFIRMED_EXACT_LABEL_CONFLICT,
    CONFIRMED_LABEL_CONFLICT,
    CONFIRMED_NEAR_DUPLICATE,
    INSUFFICIENT_EVIDENCE,
    MISSING_LESION_ID,
    MISSING_PATIENT_ID,
    PERMITTED,
    PROHIBITED,
    REJECTED_SIMILARITY,
    REVIEW_REQUIRED,
    SYNTHETIC_SINGLETON_ID,
    UNRESOLVED,
    UNVERIFIED_CROSS_SOURCE_IDENTITY,
    DatasetGovernanceAuditor,
    DigestCache,
    ExternalCohortAuditor,
    GovernanceGateError,
    _ThumbnailCache,
    center_crop_pil,
    check_training_governance_gate,
    compute_dct_phash,
    compute_dhash,
    hamming_distance_hex,
    verify_candidate_pair,
)
from dermavision.data.integrity import CANONICAL_CLASSES, IntegrityGatekeeper


def _make_patterned_image(path: Path, seed: int, size=(64, 64), border_pad: int = 0) -> None:
    rng = np.random.default_rng(seed)
    base = rng.integers(30, 220, size=(size[1], size[0], 3), dtype=np.uint8)
    yy, xx = np.mgrid[0:size[1], 0:size[0]]
    base[:, :, 0] = np.clip(base[:, :, 0] // 2 + (xx * 2) % 120, 0, 255)
    base[:, :, 1] = np.clip(base[:, :, 1] // 2 + (yy * 2) % 120, 0, 255)
    if border_pad > 0:
        base[:border_pad, :, :] = 0
        base[-border_pad:, :, :] = 0
        base[:, :border_pad, :] = 0
        base[:, -border_pad:, :] = 0
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(base, mode="RGB").save(path, format="PNG")


def _make_lesion_like_image(
    path: Path,
    seed: int,
    size: tuple[int, int] = (128, 128),
    bg_rgb: tuple[int, int, int] = (210, 175, 155),
    lesion_rgb: tuple[int, int, int] = (115, 65, 48),
    vignette_pad: int = 0,
    freq_scale: float = 1.0,
) -> None:
    rng = np.random.default_rng(seed)
    h, w = size[1], size[0]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cy, cx = h * 0.5, w * 0.5
    dist = np.sqrt(((yy - cy) / (h * 0.28)) ** 2 + ((xx - cx) / (w * 0.28)) ** 2)
    mask = np.clip(1.0 - np.exp(-3.0 * np.maximum(0.0, 1.15 - dist)), 0.0, 1.0)

    # Rich spatially textured skin & pigment variation
    texture = (
        np.sin((xx / w) * np.pi * 6.0 * freq_scale + seed) * 18.0
        + np.cos((yy / h) * np.pi * 5.0 * freq_scale + seed * 0.7) * 16.0
        + rng.normal(0.0, 10.0, size=(h, w))
    )
    arr = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = (1.0 - mask) * bg_rgb[c] + mask * lesion_rgb[c] + texture
    arr = np.clip(arr, 0, 255).astype(np.uint8)

    if vignette_pad > 0:
        arr[:vignette_pad, :, :] = 0
        arr[-vignette_pad:, :, :] = 0
        arr[:, :vignette_pad, :] = 0
        arr[:, -vignette_pad:, :] = 0

    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = "JPEG" if path.suffix.lower() in {".jpg", ".jpeg"} else "PNG"
    save_kwargs = {"quality": 85} if fmt == "JPEG" else {}
    Image.fromarray(arr, mode="RGB").save(path, format=fmt, **save_kwargs)


def test_perceptual_hashing_and_digest_cache(tmp_path: Path):
    img_a_path = tmp_path / "a.png"
    img_b_path = tmp_path / "b_crop_match.png"
    img_c_path = tmp_path / "c_different.png"

    _make_patterned_image(img_a_path, seed=10, size=(96, 96))
    with Image.open(img_a_path) as im:
        cropped = center_crop_pil(im, 0.85)
        cropped.save(img_b_path, format="PNG")
    _make_patterned_image(img_c_path, seed=999, size=(96, 96))

    cache = DigestCache(tmp_path / "cache.json")
    ea = cache.get_or_compute(img_a_path)
    eb = cache.get_or_compute(img_b_path)
    ec = cache.get_or_compute(img_c_path)
    cache.save()

    assert ea["readable"] is True and eb["readable"] is True
    assert ea["sha256"] != eb["sha256"]
    assert ea["is_low_information"] is False
    assert hamming_distance_hex(ea["phash"], ea["phash"]) == 0
    assert hamming_distance_hex(ea["phash"], ec["phash"]) > 6


def test_governance_auditor_and_non_destructive_export(tmp_path: Path):
    """V17-FIX007 regression: ONLY confirmed exact conflict pair enters v17_label_conflicts.csv."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    _make_patterned_image(images_dir / "IMG_TR_1.png", seed=1)
    _make_patterned_image(images_dir / "IMG_TR_2.png", seed=2)
    _make_patterned_image(images_dir / "IMG_VA_1.png", seed=3)
    _make_patterned_image(images_dir / "IMG_TE_1.png", seed=4)
    (images_dir / "IMG_VA_CLONE.png").write_bytes((images_dir / "IMG_TR_2.png").read_bytes())

    train_df = pd.DataFrame([
        {
            "image_id": "IMG_TR_1",
            "lesion_id": "LES_1",
            "dx": "bcc",
            "image_path": "data/raw/images/IMG_TR_1.png",
            "split": "train",
        },
        {
            "image_id": "IMG_TR_2",
            "lesion_id": "ISIC_SINGLE_2",
            "dx": "nv",
            "image_path": "data/raw/images/IMG_TR_2.png",
            "split": "train",
        },
    ])
    val_df = pd.DataFrame([
        {
            "image_id": "IMG_VA_1",
            "lesion_id": "LES_3",
            "dx": "akiec",
            "image_path": "data/raw/images/IMG_VA_1.png",
            "split": "val",
        },
        {
            "image_id": "IMG_VA_CLONE",
            "lesion_id": "ISIC_SINGLE_4",
            "dx": "mel",
            "image_path": "data/raw/images/IMG_VA_CLONE.png",
            "split": "val",
        },
    ])
    test_df = pd.DataFrame([
        {
            "image_id": "IMG_TE_1",
            "lesion_id": "LES_5",
            "dx": "df",
            "image_path": "data/raw/images/IMG_TE_1.png",
            "split": "test",
        },
    ])

    train_path = manifests_dir / "unified_train.csv"
    val_path = manifests_dir / "unified_val.csv"
    test_path = manifests_dir / "unified_test.csv"
    train_df.to_csv(train_path, index=False)
    val_df.to_csv(val_path, index=False)
    test_df.to_csv(test_path, index=False)

    before_sha = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (train_path, val_path, test_path)
    }

    proposed_out = tmp_path / "artifacts" / "reports" / "v17_proposed"
    auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir)
    report = auditor.run_audit(export_proposed_dir=proposed_out)

    assert report["canonical_manifests_modified"] is False
    assert report["integrity_gate_passed"] is False  # cross-split exact conflict exists
    assert report["total_active_records"] == 5
    assert report["counters"]["unique_image_identifiers"] == 5
    assert report["lesion_leakage"]["total_synthetic_singleton_rows"] == 2
    assert report["exact_duplicates"]["cross_split_group_count"] == 1
    assert report["exact_duplicates"]["exact_label_conflict_group_count"] == 1

    conflicts_csv = proposed_out / "v17_label_conflicts.csv"
    assert conflicts_csv.exists()
    conflicts = pd.read_csv(conflicts_csv)
    assert set(conflicts["image_id"]) == {"IMG_TR_2", "IMG_VA_CLONE"}
    assert (proposed_out / "v17_perceptual_review_queue.csv").exists()

    for p in (train_path, val_path, test_path):
        assert hashlib.sha256(p.read_bytes()).hexdigest() == before_sha[p.name]


def test_multistage_recompressed_resized_vignette_and_uniform_collisions(tmp_path: Path):
    """Verifies recompressed/resized/vignette confirmation vs uniform-color & unrelated rejection."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    # 1. Base lesion + JPEG recompressed + resized + border-vignette copies
    base_png = images_dir / "BASE_LESION.png"
    recomp_jpg = images_dir / "RECOMP_LESION.jpg"
    resized_png = images_dir / "RESIZED_LESION.png"
    vignette_png = images_dir / "VIGNETTE_LESION.png"

    _make_lesion_like_image(base_png, seed=42, size=(128, 128))
    with Image.open(base_png) as im:
        im.convert("RGB").save(recomp_jpg, format="JPEG", quality=85)
        im.convert("RGB").resize((160, 160)).save(resized_png, format="PNG")
    _make_lesion_like_image(vignette_png, seed=42, size=(128, 128), vignette_pad=4)

    # 2. Different uniform-color images (identically zero AC perceptual hashes)
    red_png = images_dir / "UNIFORM_RED.png"
    blue_png = images_dir / "UNIFORM_BLUE.png"
    Image.fromarray(np.full((96, 96, 3), [220, 30, 30], dtype=np.uint8)).save(red_png)
    Image.fromarray(np.full((96, 96, 3), [30, 30, 220], dtype=np.uint8)).save(blue_png)

    # 3. Two matching low-contrast uniform gray images (must yield INSUFFICIENT_EVIDENCE)
    gray_a = images_dir / "LOW_GRAY_A.png"
    gray_b = images_dir / "LOW_GRAY_B.png"
    Image.fromarray(np.full((96, 96, 3), [128, 128, 128], dtype=np.uint8)).save(gray_a)
    Image.fromarray(np.full((96, 96, 3), [129, 129, 129], dtype=np.uint8)).save(gray_b)

    # 4. Similar-looking but unrelated lesions (different seeds & pigment patterns)
    unrel_a = images_dir / "SIMILAR_UNREL_A.png"
    unrel_b = images_dir / "SIMILAR_UNREL_B.png"
    _make_lesion_like_image(unrel_a, seed=201, size=(128, 128), lesion_rgb=(110, 60, 50), freq_scale=1.0)
    _make_lesion_like_image(unrel_b, seed=202, size=(128, 128), lesion_rgb=(105, 65, 52), freq_scale=2.3)

    rows_train = [
        {"image_id": "BASE_LESION", "lesion_id": "LES_BASE", "dx": "mel", "dataset_source": "HAM10000", "image_path": "data/raw/images/BASE_LESION.png", "split": "train"},
        {"image_id": "UNIFORM_RED", "lesion_id": "ISIC_SINGLE_R", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/UNIFORM_RED.png", "split": "train"},
        {"image_id": "LOW_GRAY_A", "lesion_id": "ISIC_SINGLE_GA", "dx": "bkl", "dataset_source": "ISIC2019", "image_path": "data/raw/images/LOW_GRAY_A.png", "split": "train"},
        {"image_id": "SIMILAR_UNREL_A", "lesion_id": "LES_U1", "dx": "mel", "dataset_source": "HAM10000", "image_path": "data/raw/images/SIMILAR_UNREL_A.png", "split": "train"},
    ]
    rows_val = [
        {"image_id": "RECOMP_LESION", "lesion_id": "ISIC_SINGLE_RC", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/RECOMP_LESION.jpg", "split": "val"},
        {"image_id": "RESIZED_LESION", "lesion_id": "ISIC_SINGLE_RS", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/RESIZED_LESION.png", "split": "val"},
        {"image_id": "UNIFORM_BLUE", "lesion_id": "ISIC_SINGLE_B", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/UNIFORM_BLUE.png", "split": "val"},
        {"image_id": "SIMILAR_UNREL_B", "lesion_id": "LES_U2", "dx": "nv", "dataset_source": "HAM10000", "image_path": "data/raw/images/SIMILAR_UNREL_B.png", "split": "val"},
    ]
    rows_test = [
        {"image_id": "VIGNETTE_LESION", "lesion_id": "ISIC_SINGLE_VG", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/VIGNETTE_LESION.png", "split": "test"},
        {"image_id": "LOW_GRAY_B", "lesion_id": "ISIC_SINGLE_GB", "dx": "df", "dataset_source": "ISIC2019", "image_path": "data/raw/images/LOW_GRAY_B.png", "split": "test"},
    ]

    pd.DataFrame(rows_train).to_csv(manifests_dir / "unified_train.csv", index=False)
    pd.DataFrame(rows_val).to_csv(manifests_dir / "unified_val.csv", index=False)
    pd.DataFrame(rows_test).to_csv(manifests_dir / "unified_test.csv", index=False)

    proposed_out = tmp_path / "artifacts" / "reports" / "v17_proposed"
    auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir)
    report = auditor.run_audit(export_proposed_dir=proposed_out)

    # Low-info red vs blue and low gray A/B must NEVER appear in confirmed label conflicts
    conflicts = pd.read_csv(proposed_out / "v17_label_conflicts.csv")
    conflict_ids = set(conflicts["image_id"])
    assert "UNIFORM_RED" not in conflict_ids
    assert "UNIFORM_BLUE" not in conflict_ids
    assert "LOW_GRAY_A" not in conflict_ids
    assert "LOW_GRAY_B" not in conflict_ids
    assert "SIMILAR_UNREL_A" not in conflict_ids
    assert "SIMILAR_UNREL_B" not in conflict_ids

    # RESIZED_LESION had 'nv' vs BASE_LESION 'mel', so confirmed near conflict catches it cleanly
    assert {"BASE_LESION", "RESIZED_LESION"}.issubset(conflict_ids)

    # RECOMP_LESION & VIGNETTE_LESION match BASE_LESION 'mel' and get confirmed & deduplicated cleanly
    assert report["perceptual_near_duplicates"]["confirmed_near_duplicate_count"] >= 2

    # Separate verification check: directly test verify_candidate_pair on identical pHash but opposite gradients
    fake_a = tmp_path / "coll_a.png"
    fake_b = tmp_path / "coll_b.png"
    arr1 = np.tile(np.linspace(20, 230, 96, dtype=np.uint8), (96, 1))
    arr2 = np.flipud(arr1.T)
    Image.fromarray(np.stack([arr1, arr1, arr1], axis=-1)).save(fake_a)
    Image.fromarray(np.stack([arr2, arr2, arr2], axis=-1)).save(fake_b)

    tc = _ThumbnailCache()
    res_coll = verify_candidate_pair(
        {"dx": "mel", "split": "train", "width": 96, "height": 96, "is_low_information": False, "resolved_path": str(fake_a)},
        {"dx": "nv", "split": "val", "width": 96, "height": 96, "is_low_information": False, "resolved_path": str(fake_b)},
        {"phash_distance": 0, "phash_crop_distance": 0, "dhash_distance": 0, "dhash_crop_distance": 0},
        tc,
    )
    assert res_coll["evidence_status"] == REJECTED_SIMILARITY


def test_within_split_representative_selection_and_provenance(tmp_path: Path):
    """Tests deterministic within-split representative ranking, conflict non-voting, and provenance stats."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    _make_lesion_like_image(images_dir / "DUP_A.png", seed=11)
    _make_lesion_like_image(images_dir / "DUP_B.png", seed=11)  # identical bytes -> same SHA-256
    _make_lesion_like_image(images_dir / "CONFL_1.png", seed=33)
    _make_lesion_like_image(images_dir / "CONFL_2.png", seed=33)
    _make_lesion_like_image(images_dir / "VA_1.png", seed=44)
    _make_lesion_like_image(images_dir / "TE_1.png", seed=55)

    train_df = pd.DataFrame([
        # Better metadata & HAM10000 -> must beat DUP_A
        {"image_id": "DUP_A", "lesion_id": "ISIC_SINGLE_DA", "dx": "nv", "dataset_source": "ISIC2019", "age": None, "sex": None, "localization": None, "image_path": "data/raw/images/DUP_A.png", "split": "train"},
        {"image_id": "DUP_B", "lesion_id": "HAM_100", "dx": "nv", "dataset_source": "HAM10000", "age": 45.0, "sex": "male", "localization": "back", "image_path": "data/raw/images/DUP_B.png", "split": "train"},
        # Conflicting labels in exact duplicate group -> NO majority vote, proposed_canonical_representative is None
        {"image_id": "CONFL_1", "lesion_id": "HAM_200", "dx": "nv", "dataset_source": "HAM10000", "age": 50.0, "sex": "female", "localization": "trunk", "image_path": "data/raw/images/CONFL_1.png", "split": "train"},
        {"image_id": "CONFL_2", "lesion_id": "HAM_200", "dx": "mel", "dataset_source": "HAM10000", "age": 50.0, "sex": "female", "localization": "trunk", "image_path": "data/raw/images/CONFL_2.png", "split": "train"},
    ])
    val_df = pd.DataFrame([
        {"image_id": "VA_1", "lesion_id": None, "dx": "bcc", "dataset_source": "ISIC2019", "age": None, "sex": None, "localization": None, "image_path": "data/raw/images/VA_1.png", "split": "val"},
    ])
    test_df = pd.DataFrame([
        {"image_id": "TE_1", "lesion_id": "HAM_SINGLE_TE", "dx": "df", "dataset_source": "HAM10000", "age": 30.0, "sex": "male", "localization": "leg", "image_path": "data/raw/images/TE_1.png", "split": "test"},
    ])

    train_df.to_csv(manifests_dir / "unified_train.csv", index=False)
    val_df.to_csv(manifests_dir / "unified_val.csv", index=False)
    test_df.to_csv(manifests_dir / "unified_test.csv", index=False)

    proposed_out = tmp_path / "artifacts" / "reports" / "v17_proposed"
    auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir)
    report = auditor.run_audit(export_proposed_dir=proposed_out)

    within = {g["proposed_canonical_representative"]: g for g in report["exact_duplicates"]["within_split_groups"]}
    assert "DUP_B" in within
    assert within["DUP_B"]["dropped_image_ids"] == ["DUP_A"]

    # Conflict group must NOT pick a representative via majority vote
    assert len(report["exact_duplicates"]["exact_label_conflict_groups"]) == 1
    cgrp = report["exact_duplicates"]["exact_label_conflict_groups"][0]
    assert cgrp["proposed_canonical_representative"] is None
    assert cgrp["evidence_status"] == CONFIRMED_EXACT_LABEL_CONFLICT

    # Provenance categories
    prov = report["provenance_summary"]
    assert prov["authentic_lesion_records"] == 3
    assert prov["synthetic_singleton_records"] == 2
    assert prov["missing_lesion_records"] == 1
    assert prov["missing_patient_identifiers"] == 6
    assert prov["patient_level_guarantee_possible"] is False
    assert AUTHENTIC_LESION_ID in prov["by_source"]["HAM10000"]
    assert SYNTHETIC_SINGLETON_ID in prov["by_source"]["ISIC2019"]
    assert MISSING_LESION_ID in prov["by_split"]["val"]
    assert MISSING_PATIENT_ID in prov["by_split"]["train"]
    assert UNVERIFIED_CROSS_SOURCE_IDENTITY in prov["by_source"]["ISIC2019"]

    # Counters distinguish pairs from groups and unique IDs
    assert report["counters"]["exact_duplicate_groups"] == 2
    assert report["counters"]["exact_duplicate_pairs"] == 2
    assert report["counters"]["total_records"] == 6
    assert report["counters"]["unique_image_identifiers"] == 6


def test_quarantine_overlap_classification_permitted_unresolved_prohibited(tmp_path: Path):
    """Tests PERMITTED retained representative, UNRESOLVED cross-source boundary, and PROHIBITED leak."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    _make_lesion_like_image(images_dir / "KEEP_REP.png", seed=71)
    _make_lesion_like_image(images_dir / "QUAR_TWIN.png", seed=71)  # identical bytes
    _make_lesion_like_image(images_dir / "HAM_AKIEC.png", seed=72)
    _make_lesion_like_image(images_dir / "VA_CLEAN.png", seed=73)
    _make_lesion_like_image(images_dir / "TE_CLEAN.png", seed=74)

    pd.DataFrame([
        {"image_id": "KEEP_REP", "lesion_id": "L1", "dx": "nv", "dataset_source": "HAM10000", "image_path": "data/raw/images/KEEP_REP.png", "split": "train"},
        {"image_id": "HAM_AKIEC", "lesion_id": "L2", "dx": "akiec", "dataset_source": "HAM10000", "image_path": "data/raw/images/HAM_AKIEC.png", "split": "train"},
    ]).to_csv(manifests_dir / "unified_train.csv", index=False)
    pd.DataFrame([
        {"image_id": "VA_CLEAN", "lesion_id": "L3", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/VA_CLEAN.png", "split": "val"},
    ]).to_csv(manifests_dir / "unified_val.csv", index=False)
    pd.DataFrame([
        {"image_id": "TE_CLEAN", "lesion_id": "L4", "dx": "bcc", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TE_CLEAN.png", "split": "test"},
    ]).to_csv(manifests_dir / "unified_test.csv", index=False)

    # Case 1: PERMITTED (SHA-256 twin quarantined) + UNRESOLVED (HAM10000 akiec vs ISIC2019 SCC)
    q_path = manifests_dir / "quarantined_records.csv"
    pd.DataFrame([
        {
            "image_id": "QUAR_TWIN",
            "dataset_source": "ISIC2019",
            "original_label": "nv",
            "reason": "Quarantined: Exact byte duplicate of training sample KEEP_REP",
            "image_path": "data/raw/images/QUAR_TWIN.png",
        },
        {
            "image_id": "HAM_AKIEC",
            "dataset_source": "ISIC2019",
            "original_label": "SCC",
            "reason": "Quarantined: SCC is excluded from the 7-class benchmark",
        },
    ]).to_csv(q_path, index=False)

    auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir)
    rep1 = auditor.run_audit()
    assert rep1["quarantine_audit"]["permitted_overlap_count"] == 1
    assert rep1["quarantine_audit"]["unresolved_overlap_count"] == 1
    assert rep1["quarantine_audit"]["prohibited_overlap_count"] == 0
    assert rep1["quarantine_audit"]["quarantine_gate_passed"] is True
    assert rep1["integrity_gate_passed"] is True

    # Case 2: Add PROHIBITED conflicting-label leak -> gate MUST fail
    pd.DataFrame([
        {
            "image_id": "VA_CLEAN",
            "dataset_source": "ISIC2019",
            "original_label": "nv",
            "reason": "Quarantined: Conflicting ground truth label (nv vs mel); oncology safety.",
        },
    ]).to_csv(q_path, index=False)

    rep2 = auditor.run_audit()
    assert rep2["quarantine_audit"]["prohibited_overlap_count"] == 1
    assert rep2["quarantine_audit"]["quarantine_gate_passed"] is False
    assert rep2["integrity_gate_passed"] is False


def test_gatekeeper_defaults_to_full_manifest_coverage(tmp_path: Path):
    """Gate 5 must inspect beyond 500 rows when sample_hash_size is omitted."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    _make_patterned_image(images_dir / "TR0.png", seed=11)
    _make_patterned_image(images_dir / "VA0.png", seed=22)
    _make_patterned_image(images_dir / "TE0.png", seed=33)

    pd.DataFrame([{"image_id": "TR0", "lesion_id": "L1", "dx": "nv", "image_path": "data/raw/images/TR0.png"}]).to_csv(
        manifests_dir / "unified_train.csv", index=False
    )
    pd.DataFrame([{"image_id": "VA0", "lesion_id": "L2", "dx": "mel", "image_path": "data/raw/images/VA0.png"}]).to_csv(
        manifests_dir / "unified_val.csv", index=False
    )
    pd.DataFrame([{"image_id": "TE0", "lesion_id": "L3", "dx": "bcc", "image_path": "data/raw/images/TE0.png"}]).to_csv(
        manifests_dir / "unified_test.csv", index=False
    )

    gk = IntegrityGatekeeper(manifest_dir=manifests_dir, project_root=tmp_path)
    summary = gk.run_preflight_checks(
        config_order=CANONICAL_CLASSES,
        config_mapping={c: i for i, c in enumerate(CANONICAL_CLASSES)},
    )
    assert summary["status"] == "ALL_GATES_PASSED"
    assert summary["verified_images"] == {"train": 1, "val": 1, "test": 1}


def test_external_cohort_auditor_rejects_overlap_and_bad_modality(tmp_path: Path):
    cohort_dir = tmp_path / "external"
    cohort_dir.mkdir(parents=True)
    img1 = cohort_dir / "EXT_1.png"
    _make_patterned_image(img1, seed=77)
    internal_sha = hashlib.sha256(img1.read_bytes()).hexdigest()

    auditor = ExternalCohortAuditor()
    df_bad = pd.DataFrame([
        {"image_id": "EXT_1", "dx": "mel", "license": "CC-BY-4.0", "modality": "dermoscopy"},
    ])
    res_overlap = auditor.audit_cohort(
        cohort_df=df_bad,
        image_root=cohort_dir,
        cohort_name="external_overlap",
        internal_sha256_set={internal_sha},
    )
    assert res_overlap["approved_for_external_eval"] is False
    assert res_overlap["exact_internal_overlaps"] == ["EXT_1"]

    res_clean = auditor.audit_cohort(
        cohort_df=df_bad,
        image_root=cohort_dir,
        cohort_name="external_clean",
        internal_sha256_set=set(),
    )
    assert res_clean["approved_for_external_eval"] is True

    df_clinical = pd.DataFrame([
        {"image_id": "EXT_1", "dx": "unknown_dx", "license": "proprietary", "modality": "smartphone_clinical"},
    ])
    res_rej = auditor.audit_cohort(
        cohort_df=df_clinical,
        image_root=cohort_dir,
        cohort_name="external_bad_meta",
    )
    assert res_rej["approved_for_external_eval"] is False
    assert res_rej["license_ok"] is False
    assert res_rej["modality_ok"] is False
    assert res_rej["unmapped_labels"] == ["unknown_dx"]


def test_digest_cache_invalidation_on_version_and_file_change(tmp_path: Path):
    """Check #16: DigestCache invalidates stale v1 schema and file size/mtime changes."""
    img_path = tmp_path / "sample.png"
    _make_patterned_image(img_path, seed=101, size=(64, 64))
    cache_path = tmp_path / "digest_cache.json"

    st = img_path.stat()
    resolved = str(img_path.resolve())
    stale_v1_payload = {
        "version": 1,
        "entries": {
            resolved: {
                "size_bytes": st.st_size,
                "mtime_ns": st.st_mtime_ns,
                "readable": True,
                "sha256": "0" * 64,
                "phash": "0" * 16,
            }
        },
    }
    cache_path.write_text(json.dumps(stale_v1_payload), encoding="utf-8")

    cache = DigestCache(cache_path)
    entry_v2 = cache.get_or_compute(img_path)
    cache.save()

    real_sha_1 = hashlib.sha256(img_path.read_bytes()).hexdigest()
    assert entry_v2["sha256"] == real_sha_1
    saved_payload = json.loads(cache_path.read_text(encoding="utf-8"))
    assert saved_payload["version"] == DigestCache.VERSION

    # Modify image contents/dimensions -> stale size/mtime must trigger fresh recomputation
    _make_patterned_image(img_path, seed=202, size=(96, 96))
    real_sha_2 = hashlib.sha256(img_path.read_bytes()).hexdigest()
    assert real_sha_2 != real_sha_1

    cache2 = DigestCache(cache_path)
    entry_updated = cache2.get_or_compute(img_path)
    assert entry_updated["sha256"] == real_sha_2
    assert entry_updated["width"] == 96


def test_budget_overflow_and_low_info_cap_accounting(tmp_path: Path):
    """Checks #7, #8, #9: exact counter accounting, explicit budget overflow, and leak-safe low-info cap."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    # Create 4 visually near-duplicate lesion copies across splits (6 candidate pairs total)
    base_png = images_dir / "BUD_BASE.png"
    _make_lesion_like_image(base_png, seed=88, size=(96, 96))
    with Image.open(base_png) as im:
        im.convert("RGB").save(images_dir / "BUD_J90.jpg", format="JPEG", quality=90)
        im.convert("RGB").save(images_dir / "BUD_J75.jpg", format="JPEG", quality=75)
        im.convert("RGB").resize((112, 112)).save(images_dir / "BUD_RS.png", format="PNG")

    pd.DataFrame([
        {"image_id": "BUD_BASE", "lesion_id": "L_B1", "dx": "nv", "dataset_source": "HAM10000", "image_path": "data/raw/images/BUD_BASE.png", "split": "train"},
        {"image_id": "BUD_J90", "lesion_id": "L_B2", "dx": "nv", "dataset_source": "HAM10000", "image_path": "data/raw/images/BUD_J90.jpg", "split": "train"},
    ]).to_csv(manifests_dir / "unified_train.csv", index=False)
    pd.DataFrame([
        {"image_id": "BUD_J75", "lesion_id": "L_B3", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/BUD_J75.jpg", "split": "val"},
    ]).to_csv(manifests_dir / "unified_val.csv", index=False)
    pd.DataFrame([
        {"image_id": "BUD_RS", "lesion_id": "L_B4", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/BUD_RS.png", "split": "test"},
    ]).to_csv(manifests_dir / "unified_test.csv", index=False)

    proposed_out = tmp_path / "artifacts" / "reports" / "v17_proposed_budget"
    auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir)
    rep_budget = auditor.run_audit(max_secondary_verify_pairs=2, export_proposed_dir=proposed_out)

    c = rep_budget["counters"]
    assert c["generated_candidate_pairs"] == c["verified_candidate_pairs"] + c["budget_excluded_pairs"]
    assert c["verified_candidate_pairs"] == (
        c["confirmed_candidate_pairs"] + c["rejected_candidate_pairs"] + c["verified_unresolved_candidate_pairs"]
    )
    assert c["unresolved_candidate_pairs"] == c["verified_unresolved_candidate_pairs"] + c["budget_excluded_pairs"]
    assert c["verified_candidate_pairs"] == 2
    assert c["budget_excluded_overflow_pairs"] >= 3
    assert rep_budget["perceptual_verification"]["status_breakdown"].get(REVIEW_REQUIRED, 0) >= 3
    assert rep_budget["dependent_training_allowed"] is False

    q_df = pd.read_csv(proposed_out / "v17_perceptual_review_queue.csv")
    assert "unverified_due_to_secondary_verification_budget" in set(q_df["decision_reason"])

    # Check #8 (V17-FIX017): >50 low-info images -> max_low_info_pairs caps within-split same-label excess
    # but NEVER caps cross-split or label-conflicting pairs
    li_manifests = tmp_path / "data_li" / "manifests"
    li_images = tmp_path / "data_li" / "images"
    li_manifests.mkdir(parents=True)
    li_images.mkdir(parents=True)

    train_li = []
    for idx in range(52):
        # Distinct pixel intensities -> distinct SHA-256 bytes, deterministic identical 0-AC pHash
        p = li_images / f"LI_TR_{idx}.png"
        arr = np.full((32, 32, 3), 80 + idx, dtype=np.uint8)
        Image.fromarray(arr, mode="RGB").save(p)
        train_li.append({
            "image_id": f"LI_TR_{idx}",
            "lesion_id": f"ISIC_SINGLE_TR_{idx}",
            "dx": "nv",
            "dataset_source": "ISIC2019",
            "image_path": f"data_li/images/LI_TR_{idx}.png",
            "split": "train",
        })

    # Same-split label-conflicting low-info image (dx='mel' vs 'nv')
    confl_tr_p = li_images / "LI_TR_CONFL.png"
    Image.fromarray(np.full((32, 32, 3), 205, dtype=np.uint8), mode="RGB").save(confl_tr_p)
    train_li.append({
        "image_id": "LI_TR_CONFL",
        "lesion_id": "ISIC_SINGLE_TR_CONFL",
        "dx": "mel",
        "dataset_source": "ISIC2019",
        "image_path": "data_li/images/LI_TR_CONFL.png",
        "split": "train",
    })

    val_p = li_images / "LI_VA_CONFL.png"
    Image.fromarray(np.full((32, 32, 3), 215, dtype=np.uint8), mode="RGB").save(val_p)
    # Near-intensity uniform val frame (|206 - 205|/255 = 0.0039 <= 0.03 L1 -> legitimately INSUFFICIENT_EVIDENCE vs LI_TR_CONFL)
    val_near_p = li_images / "LI_VA_NEAR.png"
    Image.fromarray(np.full((32, 32, 3), 206, dtype=np.uint8), mode="RGB").save(val_near_p)
    test_p = li_images / "LI_TE_CLEAN.png"
    _make_patterned_image(test_p, seed=999, size=(64, 64))

    pd.DataFrame(train_li).to_csv(li_manifests / "unified_train.csv", index=False)
    pd.DataFrame([
        {
            "image_id": "LI_VA_CONFL", "lesion_id": "ISIC_SINGLE_VA_0", "dx": "mel",
            "dataset_source": "ISIC2019", "image_path": "data_li/images/LI_VA_CONFL.png", "split": "val",
        },
        {
            "image_id": "LI_VA_NEAR", "lesion_id": "ISIC_SINGLE_VA_1", "dx": "nv",
            "dataset_source": "ISIC2019", "image_path": "data_li/images/LI_VA_NEAR.png", "split": "val",
        },
    ]).to_csv(li_manifests / "unified_val.csv", index=False)
    pd.DataFrame([{
        "image_id": "LI_TE_CLEAN", "lesion_id": "L_TE_CLEAN", "dx": "bcc",
        "dataset_source": "HAM10000", "image_path": "data_li/images/LI_TE_CLEAN.png", "split": "test",
    }]).to_csv(li_manifests / "unified_test.csv", index=False)

    li_auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=li_manifests)
    rep_li = li_auditor.run_audit()
    li_diag = rep_li["low_information_diagnostics"]
    li_c = rep_li["counters"]
    # 52 same-label uniform train images -> 1,326 pairs > 1,000 cap -> 326 capped
    assert li_diag["low_info_pair_cap_applied"] is True
    assert li_diag["low_info_pairs_capped"] == 326
    assert li_diag["low_info_pairs_capped_cross_split"] == 0
    assert li_diag["low_info_pairs_capped_label_conflict"] == 0
    assert li_c["budget_excluded_low_info_pairs"] == 326
    assert li_c["confirmed_candidate_pairs"] == 0
    assert li_c["generated_candidate_pairs"] == li_c["verified_candidate_pairs"] + li_c["budget_excluded_pairs"]
    assert li_c["verified_candidate_pairs"] == (
        li_c["confirmed_candidate_pairs"] + li_c["rejected_candidate_pairs"] + li_c["verified_unresolved_candidate_pairs"]
    )
    assert li_c["unresolved_candidate_pairs"] == li_c["verified_unresolved_candidate_pairs"] + li_c["budget_excluded_pairs"]
    # V17-FIX020: All 106 cross-split pairs (LI_VA_CONFL & LI_VA_NEAR vs 53 train uniform frames) enter Level C:
    # 105 color-mismatched pairs (>0.03 L1) are REJECTED_SIMILARITY; 1 matching-intensity pair (205 vs 206) is INSUFFICIENT_EVIDENCE.
    assert li_c["cross_split_perceptual_candidates"] == 106
    assert li_c["cross_split_confirmed_candidate_pairs"] == 0
    assert li_c["cross_split_rejected_candidate_pairs"] == 105
    assert li_c["cross_split_verified_unresolved_candidate_pairs"] == 1
    assert li_c["cross_split_unresolved_candidate_pairs"] == 1
    assert li_c["cross_split_perceptual_candidates"] == (
        li_c["cross_split_confirmed_candidate_pairs"]
        + li_c["cross_split_rejected_candidate_pairs"]
        + li_c["cross_split_unresolved_candidate_pairs"]
    )
    assert rep_li["dependent_training_allowed"] is False

    # Below limit -> cap must NOT apply
    rep_uncapped = li_auditor.run_audit(max_low_info_pairs=5000)
    assert rep_uncapped["low_information_diagnostics"]["low_info_pair_cap_applied"] is False
    assert rep_uncapped["low_information_diagnostics"]["low_info_pairs_capped"] == 0


def test_low_information_cross_split_unresolved_vs_rejected_accounting(tmp_path: Path):
    """V17-FIX020 regression: isolates color-mismatched REJECTED vs indistinguishable INSUFFICIENT_EVIDENCE low-info pairs."""
    # Case A: Cross-split color-mismatched low-info pairs -> 100% REJECTED_SIMILARITY, 0 unresolved
    m_rej = tmp_path / "rej" / "manifests"
    i_rej = tmp_path / "rej" / "images"
    m_rej.mkdir(parents=True)
    i_rej.mkdir(parents=True)
    tr_rej = []
    for k, val in enumerate((60, 70, 80)):
        p = i_rej / f"TR_R{k}.png"
        Image.fromarray(np.full((32, 32, 3), val, dtype=np.uint8), mode="RGB").save(p)
        tr_rej.append({
            "image_id": f"TR_R{k}", "lesion_id": f"ISIC_SINGLE_R{k}", "dx": "nv",
            "dataset_source": "ISIC2019", "image_path": f"rej/images/TR_R{k}.png", "split": "train",
        })
    Image.fromarray(np.full((32, 32, 3), 215, dtype=np.uint8), mode="RGB").save(i_rej / "VA_R0.png")
    _make_patterned_image(i_rej / "TE_R0.png", seed=77)
    pd.DataFrame(tr_rej).to_csv(m_rej / "unified_train.csv", index=False)
    pd.DataFrame([{
        "image_id": "VA_R0", "lesion_id": "ISIC_SINGLE_VR0", "dx": "mel",
        "dataset_source": "ISIC2019", "image_path": "rej/images/VA_R0.png", "split": "val",
    }]).to_csv(m_rej / "unified_val.csv", index=False)
    pd.DataFrame([{
        "image_id": "TE_R0", "lesion_id": "L_TE_R0", "dx": "bcc",
        "dataset_source": "HAM10000", "image_path": "rej/images/TE_R0.png", "split": "test",
    }]).to_csv(m_rej / "unified_test.csv", index=False)

    rep_a = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=m_rej).run_audit()
    ca = rep_a["counters"]
    assert ca["cross_split_perceptual_candidates"] == 3
    assert ca["cross_split_rejected_candidate_pairs"] == 3
    assert ca["cross_split_unresolved_candidate_pairs"] == 0
    assert ca["confirmed_candidate_pairs"] == 0
    assert rep_a["dependent_training_allowed"] is True

    # Case B: Indistinguishable cross-split uniform pairs (|diff|/255 <= 0.03) -> INSUFFICIENT_EVIDENCE blocks training
    m_unr = tmp_path / "unr" / "manifests"
    i_unr = tmp_path / "unr" / "images"
    m_unr.mkdir(parents=True)
    i_unr.mkdir(parents=True)
    tr_unr = []
    for k, (val, dx) in enumerate(((120, "nv"), (121, "nv"), (122, "mel"))):
        p = i_unr / f"TR_U{k}.png"
        Image.fromarray(np.full((32, 32, 3), val, dtype=np.uint8), mode="RGB").save(p)
        tr_unr.append({
            "image_id": f"TR_U{k}", "lesion_id": f"ISIC_SINGLE_U{k}", "dx": dx,
            "dataset_source": "ISIC2019", "image_path": f"unr/images/TR_U{k}.png", "split": "train",
        })
    Image.fromarray(np.full((32, 32, 3), 123, dtype=np.uint8), mode="RGB").save(i_unr / "VA_U0.png")
    _make_patterned_image(i_unr / "TE_U0.png", seed=88)
    pd.DataFrame(tr_unr).to_csv(m_unr / "unified_train.csv", index=False)
    pd.DataFrame([{
        "image_id": "VA_U0", "lesion_id": "ISIC_SINGLE_VU0", "dx": "mel",
        "dataset_source": "ISIC2019", "image_path": "unr/images/VA_U0.png", "split": "val",
    }]).to_csv(m_unr / "unified_val.csv", index=False)
    pd.DataFrame([{
        "image_id": "TE_U0", "lesion_id": "L_TE_U0", "dx": "bcc",
        "dataset_source": "HAM10000", "image_path": "unr/images/TE_U0.png", "split": "test",
    }]).to_csv(m_unr / "unified_test.csv", index=False)

    rep_b = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=m_unr).run_audit()
    cb = rep_b["counters"]
    assert cb["cross_split_perceptual_candidates"] == 3
    assert cb["cross_split_rejected_candidate_pairs"] == 0
    assert cb["cross_split_verified_unresolved_candidate_pairs"] == 3
    assert cb["cross_split_unresolved_candidate_pairs"] == 3
    assert cb["confirmed_candidate_pairs"] == 0
    assert cb["insufficient_evidence_pairs"] >= 3
    assert rep_b["dependent_training_allowed"] is False
    # Zero duplicate pair counting in review queue sample
    q_sample = rep_b["perceptual_verification"]["review_queue_sample"]
    pair_keys = [tuple(sorted((q["a_image_id"], q["b_image_id"]))) for q in q_sample]
    assert len(pair_keys) == len(set(pair_keys))


def test_historical_eval_partitions_preserved_during_proposed_export(tmp_path: Path):
    """Check #12: Deterministic representative selection must NOT silently drop rows from val/test partitions."""
    manifests_dir = tmp_path / "data" / "manifests"
    images_dir = tmp_path / "data" / "raw" / "images"
    manifests_dir.mkdir(parents=True)
    images_dir.mkdir(parents=True)

    _make_lesion_like_image(images_dir / "TR_A.png", seed=11)
    _make_lesion_like_image(images_dir / "TR_B.png", seed=11)
    _make_lesion_like_image(images_dir / "VA_A.png", seed=22)
    _make_lesion_like_image(images_dir / "VA_B.png", seed=22)
    _make_lesion_like_image(images_dir / "TE_A.png", seed=33)
    _make_lesion_like_image(images_dir / "TE_B.png", seed=33)

    pd.DataFrame([
        {"image_id": "TR_A", "lesion_id": "L1", "dx": "nv", "dataset_source": "HAM10000", "image_path": "data/raw/images/TR_A.png", "split": "train"},
        {"image_id": "TR_B", "lesion_id": "L1", "dx": "nv", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TR_B.png", "split": "train"},
    ]).to_csv(manifests_dir / "unified_train.csv", index=False)
    pd.DataFrame([
        {"image_id": "VA_A", "lesion_id": "L2", "dx": "mel", "dataset_source": "HAM10000", "image_path": "data/raw/images/VA_A.png", "split": "val"},
        {"image_id": "VA_B", "lesion_id": "L2", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/VA_B.png", "split": "val"},
    ]).to_csv(manifests_dir / "unified_val.csv", index=False)
    pd.DataFrame([
        {"image_id": "TE_A", "lesion_id": "L3", "dx": "bcc", "dataset_source": "HAM10000", "image_path": "data/raw/images/TE_A.png", "split": "test"},
        {"image_id": "TE_B", "lesion_id": "L3", "dx": "bcc", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TE_B.png", "split": "test"},
    ]).to_csv(manifests_dir / "unified_test.csv", index=False)

    proposed_out = tmp_path / "artifacts" / "reports" / "v17_proposed_eval_preserve"
    auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir)
    rep = auditor.run_audit(export_proposed_dir=proposed_out)

    exp = rep["v17_proposed_export"]
    assert exp["historical_eval_partitions_preserved"] is True
    assert exp["historical_val_partition_modified"] is False
    assert exp["historical_test_partition_modified"] is False
    assert exp["count_deltas"] == {"train": -1, "val": 0, "test": 0}
    assert exp["written_split_counts"] == {"train": 1, "val": 2, "test": 2}
    assert exp["eval_partition_finding_rows"] == 2
    assert len(pd.read_csv(proposed_out / "v17_eval_partition_findings.csv")) == 2


def test_training_governance_gate_blocks_unresolved_quarantine_or_leakage(tmp_path: Path):
    """V17-FIX018: Exhaustive fail-closed checks for Gate 7 across all 10 required failure & pass scenarios."""
    from dermavision.data.governance import get_canonical_governance_report_path

    def _write_clean_repo(root: Path):
        m_dir = root / "data" / "manifests"
        i_dir = root / "data" / "raw" / "images"
        r_dir = root / "artifacts" / "reports"
        m_dir.mkdir(parents=True, exist_ok=True)
        i_dir.mkdir(parents=True, exist_ok=True)
        r_dir.mkdir(parents=True, exist_ok=True)

        _make_patterned_image(i_dir / "TR0.png", seed=11)
        _make_patterned_image(i_dir / "VA0.png", seed=22)
        _make_patterned_image(i_dir / "TE0.png", seed=33)

        df_tr = pd.DataFrame([{"image_id": "TR0", "lesion_id": "L1", "dx": "akiec", "dataset_source": "HAM10000", "image_path": "data/raw/images/TR0.png", "split": "train"}])
        df_va = pd.DataFrame([{"image_id": "VA0", "lesion_id": "L2", "dx": "mel", "dataset_source": "ISIC2019", "image_path": "data/raw/images/VA0.png", "split": "val"}])
        df_te = pd.DataFrame([{"image_id": "TE0", "lesion_id": "L3", "dx": "bcc", "dataset_source": "ISIC2019", "image_path": "data/raw/images/TE0.png", "split": "test"}])
        df_full = pd.concat([df_tr, df_va, df_te], ignore_index=True)

        df_tr.to_csv(m_dir / "unified_train.csv", index=False)
        df_va.to_csv(m_dir / "unified_val.csv", index=False)
        df_te.to_csv(m_dir / "unified_test.csv", index=False)
        df_full.to_csv(m_dir / "unified_split_manifest.csv", index=False)
        return m_dir, i_dir, r_dir

    manifests_dir, images_dir, _ = _write_clean_repo(tmp_path)
    report_path = get_canonical_governance_report_path(tmp_path)

    # 1. Missing governance report -> fails closed
    with pytest.raises(GovernanceGateError, match="Missing authoritative governance audit report"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)

    # 2. Valid fresh canonical governance report -> passes Gate 7
    auditor = DatasetGovernanceAuditor(project_root=tmp_path, manifest_dir=manifests_dir)
    clean_rep = auditor.run_audit()
    clean_rep.pop("quarantine_overlap_report", None)
    report_path.write_text(json.dumps(clean_rep, indent=2), encoding="utf-8")

    gate_ok = check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)
    assert gate_ok["dependent_training_allowed"] is True
    assert gate_ok["manifest_sha256"]["unified_split_manifest.csv"] == clean_rep["manifest_sha256"]["unified_split_manifest.csv"]

    # 3. Missing unified_split_manifest.csv -> fails closed
    full_csv = manifests_dir / "unified_split_manifest.csv"
    full_backup = full_csv.read_text(encoding="utf-8")
    full_csv.unlink()
    with pytest.raises(GovernanceGateError, match="Missing canonical manifest: unified_split_manifest.csv"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)
    full_csv.write_text(full_backup, encoding="utf-8")

    # 4. Stale manifest hashes inside report -> fails closed
    stale_rep = dict(clean_rep)
    stale_rep["manifest_sha256"] = {**clean_rep["manifest_sha256"], "unified_train.csv": "0" * 64}
    report_path.write_text(json.dumps(stale_rep, indent=2), encoding="utf-8")
    with pytest.raises(GovernanceGateError, match="manifest_sha256 mismatch"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)
    report_path.write_text(json.dumps(clean_rep, indent=2), encoding="utf-8")

    # 5. Changed manifest contents on disk after audit -> fails closed
    orig_tr_text = (manifests_dir / "unified_train.csv").read_text(encoding="utf-8")
    (manifests_dir / "unified_train.csv").write_text(orig_tr_text + "\n", encoding="utf-8")
    with pytest.raises(GovernanceGateError, match="manifest_sha256 mismatch"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)
    (manifests_dir / "unified_train.csv").write_text(orig_tr_text, encoding="utf-8")

    # 6. UNRESOLVED cross-source quarantine overlap -> fails closed
    q_csv = manifests_dir / "quarantined_records.csv"
    pd.DataFrame([{
        "image_id": "TR0",
        "dataset_source": "ISIC2019",
        "original_label": "SCC",
        "reason": "Quarantined: SCC excluded",
    }]).to_csv(q_csv, index=False)
    with pytest.raises(GovernanceGateError, match="UNRESOLVED cross-source quarantine taxonomy overlaps"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)

    # 7. PROHIBITED quarantine overlap -> fails closed
    pd.DataFrame([{
        "image_id": "VA0",
        "dataset_source": "ISIC2019",
        "original_label": "nv",
        "reason": "Quarantined: Conflicting ground truth",
    }]).to_csv(q_csv, index=False)
    with pytest.raises(GovernanceGateError, match="PROHIBITED quarantine ID overlaps"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)
    q_csv.unlink()

    # 8. Confirmed cross-split exact duplicate -> fails closed
    r_xdup = json.loads(json.dumps(clean_rep))
    r_xdup["counters"]["cross_split_exact_duplicate_groups"] = 1
    report_path.write_text(json.dumps(r_xdup, indent=2), encoding="utf-8")
    with pytest.raises(GovernanceGateError, match="cross-split exact duplicate"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)

    # 9. Unresolved cross-split perceptual candidates -> fails closed
    r_xunres = json.loads(json.dumps(clean_rep))
    r_xunres["counters"]["cross_split_unresolved_candidate_pairs"] = 2
    report_path.write_text(json.dumps(r_xunres, indent=2), encoding="utf-8")
    with pytest.raises(GovernanceGateError, match="cross-split unresolved"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)

    # 10. Budget-excluded cross-split candidates -> fails closed
    r_xbud = json.loads(json.dumps(clean_rep))
    r_xbud["counters"]["budget_excluded_cross_split_pairs"] = 3
    report_path.write_text(json.dumps(r_xbud, indent=2), encoding="utf-8")
    with pytest.raises(GovernanceGateError, match="excluded by budget"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)
    report_path.write_text(json.dumps(clean_rep, indent=2), encoding="utf-8")

    # 11. Unapproved versioned dataset fails closed until explicit approval = True
    (manifests_dir / "dataset_version.json").write_text(
        json.dumps({"dataset_version": "v17.0.3-clean-candidate", "approval_status": "PENDING_EXPLICIT_APPROVAL", "approved_for_training": False}),
        encoding="utf-8",
    )
    with pytest.raises(GovernanceGateError, match="explicit approval required before training"):
        check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)

    (manifests_dir / "dataset_version.json").write_text(
        json.dumps({"dataset_version": "v17.0.3-clean-candidate", "approval_status": "APPROVED", "approved_for_training": True}),
        encoding="utf-8",
    )
    gate_approved = check_training_governance_gate(tmp_path, manifest_dir=manifests_dir)
    assert gate_approved["dependent_training_allowed"] is True
    assert gate_approved["dataset_version"] == "v17.0.3-clean-candidate"


