# DermaVision AI V17.0.2 — Dataset Governance Report

> **Milestone:** V17.0.2 (`HAM10000_ISIC2019_Unified`)  
> **Canonical Manifests Preserved:** `True` (`unified_train.csv`, `unified_val.csv`, `unified_test.csv` untouched)  
> **Gate Status:** `IMPLEMENTED_NOT_VALIDATED` *(Pending host re-run of `audit_dataset_governance.py`)*

---

## 1. Host-Verified V17.0.1 Dataset Metrics (Prior Single-Stage Baseline)

From `artifacts/reports/v17_dataset_governance_audit.json` (run `2026-12-02T07:38:03Z`, `501.281s` initial uncached scan):
- **Active Records:** `24,895` (`17,423` train / `3,731` val / `3,741` test)
  - Train SHA-256: `445ba95e2c481c0571d89b5d69deb513aa519a201bcf931dc90ca3f8d65832dc`
  - Val SHA-256: `c11499ffafc063ab602eeb07bc09b412325f5cd83c3808eb55c7fb73a5e645ff`
  - Test SHA-256: `20d96e28769fc185fe87613aeff2b564b7adb69c95dd8679ce0ee9fb409d79b3`
- **File & Schema Integrity:** `0` missing files, `0` unreadable files, `0` unsupported classes, `0` cross-split exact SHA-256 groups.
- **Lesion Provenance:** `22,812` authentic `lesion_id` records (`0` cross-split leaks) + `2,083` synthetic singletons (`train`: `624` / `3.58%`; `val`: `593` / `15.89%`; `test`: `866` / `23.15%`). Patient-level independence **cannot** be established across those `2,083` synthetic singletons or missing `patient_id` fields (`24,895` missing `patient_id`).
- **Exact Within-Split Duplicate Groups:** `47` same-label groups identified (`0` exact label conflicts).
- **Prior Unfiltered Level-B Candidates:** `861,218` raw pairs (`247,256` cross-split, `572,948` label conflicts) — motivating V17.0.2 multi-stage filtering and secondary SSIM/NCC verification.

---

## 2. V17.0.2 Governance Upgrades

1. **Multi-Stage Pipeline (`src/dermavision/data/governance.py`, `v17.0.2-multistage-ssim-ncc`):**
   - `DigestCache` v2 adding center-cropped `dhash_crop`, luminance/RGB standard deviation diagnostics, `border_vignette_ratio`, `is_low_information` detection, and concurrent `ThreadPoolExecutor` uncached hashing.
   - Level A exact duplicate grouping (`EXACT_<sha[:16]>`) + deterministic within-split representative ranking.
   - Level B multi-signal perceptual screening outputting candidate pairs ONLY.
   - Level C pure-NumPy secondary visual verifier (`±2px` aligned 8×8 center-crop & full-frame SSIM, aligned NCC, 16-bin RGB histogram cosine, RGB RMSE/L1, gradient NCC) with strict confirmation vs review-queue vs rejection thresholds and low-information collision protection.
   - Disambiguated report schema tracking unique image counts, pair counts, group counts, provenance breakdowns (`AUTHENTIC_LESION_ID`, `SYNTHETIC_SINGLETON_ID`, `MISSING_LESION_ID`, `MISSING_PATIENT_ID`, `UNVERIFIED_CROSS_SOURCE_IDENTITY`), and secondary verification coverage limits.
   - Dedicated `artifacts/reports/v17_quarantine_overlap_report.json` (`PERMITTED` / `UNRESOLVED` / `PROHIBITED`) and non-destructive `artifacts/reports/v17_proposed/` candidate outputs keeping confirmed conflicts strictly separate from `v17_perceptual_review_queue.csv`.
2. **Gatekeeper Full Coverage (`src/dermavision/data/integrity.py`):**
   - Pre-flight Gate 4 and Gate 5 default to `100%` of manifest rows (`max_image_check=None`, `sample_hash_size=None`).
