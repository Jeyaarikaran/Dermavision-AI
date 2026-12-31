# DermaVision AI V17.0.3 — Engineering Repair & Root Cause Report

> **Status:** `IMPLEMENTED_NOT_VALIDATED` *(Source repairs, tests, candidate builder CLI, and documentation applied on disk; host execution required because sandbox shell `run_command` lacks `powershell` in `%PATH%`)*  
> **Baseline Protected:** `artifacts/checkpoints/best_model.pt` (`88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`, `18/18` verified in host run)  
> **Safety Classification:** Educational and research use only. Not a medical device.

---

## 1. Root Causes & Fixes Applied

### 1.1 `V17-FIX017` — Low-Information Cap Accounting Regression
- **Failing Test:** `tests/test_v17_dataset_governance.py::test_budget_overflow_and_low_info_cap_accounting` (`assert li_diag["low_info_pair_cap_applied"] is True` returned `False`).
- **Verified Root Cause:** In `compute_dct_phash()` ([governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py#L159-L176)), uniform constant-intensity images produce near-zero IEEE-754 floating-point residuals (`~1e-14`) on DCT AC coefficients whose signs flip arbitrarily with constant intensity (`80..131`), assigning random uncorrelated pHashes with Hamming distance `> 6` so zero Level-B candidate pairs formed. Additionally, the counter loop previously shared `low_info_pairs_kept` between exempt cross-split/conflicting pairs and capped within-split pairs.
- **Fix Applied:**
  1. Snapped constant/flat images (`max(|ac_coeffs|) < 1e-6`) in `compute_dct_phash()` to deterministic `8000000000000000` (or `0000000000000000` for pure black), and bumped `DigestCache.VERSION = 3` (`ALGORITHM_VERSION = "v17.0.3-aperture-aware-ssim-ncc"`) so stale v1/v2 caches invalidate cleanly.
  2. Separated `within_split_same_label_low_info_kept` from cross-split/conflicting low-info counts and added optional `max_low_info_pairs` parameter to `DatasetGovernanceAuditor.run_audit()`.
  3. Updated [test_v17_dataset_governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_dataset_governance.py#L618-L680) to assert cap application (`1,326` pairs -> `326` capped above `1,000`), non-application below limit (`max_low_info_pairs=5000`), zero capping on cross-split and label-conflicting pairs, and exact pair counter reconciliation.

### 1.2 `V17-FIX018` — Training Governance Gate (Gate 7) Regression
- **Failing Test:** `tests/test_v17_dataset_governance.py::test_training_governance_gate_blocks_unresolved_quarantine_or_leakage` (`Missing canonical manifest: unified_split_manifest.csv; manifest_sha256 mismatch`).
- **Verified Root Cause:** Two key mismatches in `check_training_governance_gate()` ([governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py#L2200-L2345)):
  1. `run_audit()` keyed `manifest_sha256` by filename (`"unified_train.csv"`, `"unified_val.csv"`, `"unified_test.csv"`), whereas `check_training_governance_gate()` keyed by split name (`"train"`, `"val"`, `"test"`, `"full"`), guaranteeing a permanent dictionary key mismatch.
  2. The fallback source-inference call `_infer_source_dataset(iid, "")` passed two strings instead of `row: pd.Series`, and `unified_split_manifest.csv` was not hashed into `run_audit()`'s `manifest_sha256` or written in the unit-test fixture.
- **Fix Applied:**
  - Standardized `manifest_sha256` keys by exact filename across ALL 4 required manifests (`unified_train.csv`, `unified_val.csv`, `unified_test.csv`, `unified_split_manifest.csv`) in both `run_audit()` and `check_training_governance_gate()`.
  - Populated `active_by_id` only from `(train, val, test)` splits, fixed `_infer_source_dataset(row)`, added trusted V16 champion hash checking, and added explicit versioned dataset checks (`dataset_version.json` `approved_for_training: true` + `manifest_hashes.json`).
  - Expanded Gate 7 unit tests to cover all 10 required pass/fail conditions plus unapproved vs approved versioned datasets.

### 1.3 `V17-FIX019` — Governance Report Path Consistency & Pytest Warning Removal
- **Verified Root Cause:** `audit_dataset_governance.py` defaulted to `v17_dataset_governance_audit.json` while also writing a duplicate `v17_0_2_dataset_governance_audit.json`, and `check_training_governance_gate()` checked `v17_0_2_*` before `v17_dataset_*`. Separately, `audit_dataset_governance.py` line 16 had `\.\venv` inside a non-raw docstring, emitting `DeprecationWarning: invalid escape sequence '\.'`.
- **Fix Applied:**
  - Defined single authoritative constants `CANONICAL_GOVERNANCE_REPORT_REL`, `CANONICAL_QUARANTINE_REPORT_REL`, `get_canonical_governance_report_path()`, and `get_canonical_quarantine_report_path()` in [governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py#L48-L69).
  - Removed duplicate root-level report copying in [audit_dataset_governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/audit_dataset_governance.py) (preserving prior reports solely in `artifacts/reports/history/`), and changed opening docstring to raw `r"""` to eliminate the `DeprecationWarning`.
  - Updated Gate 7 to check `algorithm_version == ALGORITHM_VERSION`, non-empty `config_hash`, and exact `manifest_sha256` match against the canonical path.

### 1.4 Aperture-Aware Level C Secondary Verification Upgrade (`V17-DATA001` & `V17-DATA006`)
- **Verified Empirical Finding:** Visual inspection of the actual JPEGs confirmed that all 12 V17.0.2 `CONFIRMED_LABEL_CONFLICT` pairs (`ISIC_0053484` vs `ISIC_0060085`, `ISIC_0067477` vs `ISIC_0065303`, `ISIC_0062601` vs `ISIC_0066239`, `ISIC_0063077` vs `ISIC_0064852`, etc.) are **distinct BCN20000 lesions** sharing an identical thick circular black dermoscope aperture that distorted both full-frame and 80% center-crop metrics (`ssim_full >= 0.90`, `aligned_ncc_crop >= 0.98`). Meanwhile, genuine exposure-shifted near-duplicate `ISIC_0000222` (`val`) vs `ISIC_0014846_downsampled` (`test`) had high inner structural similarity (`ssim_crop=0.9347`, `aligned_ncc_crop=0.9957`) but was downgraded only by slight white-balance histogram drift (`color_hist_corr=0.8434`).
- **Upgrade Applied:** Added a `50%` inner-aperture crop (`"inner"`) to `_ThumbnailCache` and made `verify_candidate_pair()` vignette/aperture-aware (plus exported `v17_confirmed_near_pairs.csv` and rich metrics in `v17_perceptual_review_queue.csv`).

---

## 2. Exact Files Changed or Created

- [src/dermavision/data/governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py)
- [scripts/audit_dataset_governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/audit_dataset_governance.py)
- [scripts/train_full.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/train_full.py)
- [scripts/v17_verify_baseline.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/v17_verify_baseline.py)
- [scripts/prepare_v17_clean_dataset.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/prepare_v17_clean_dataset.py) *(New)*
- [tests/test_v17_dataset_governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_dataset_governance.py)
- [tests/test_v17_verification_scripts.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_verification_scripts.py)
- [tests/test_v17_duplicate_quality.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_duplicate_quality.py) *(New)*
- [docs/v17/V17_LABEL_REVIEW_REGISTER.csv](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_LABEL_REVIEW_REGISTER.csv) *(New)*
- [docs/v17/V17_0_3_REPAIR_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_0_3_REPAIR_REPORT.md) *(New)*
- [docs/v17/V17_DATASET_CONFLICT_RESOLUTION_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_DATASET_CONFLICT_RESOLUTION_REPORT.md) *(New)*
- [docs/v17/V17_DATASET_VERSION_COMPARISON.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_DATASET_VERSION_COMPARISON.md) *(New)*
- [docs/v17/V17_TRAINING_READINESS_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_TRAINING_READINESS_REPORT.md) *(New)*
- Updated: [STATE.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/STATE.md), [docs/v17/V17_RISK_REGISTER.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_RISK_REGISTER.md), [docs/v17/V17_TEST_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_TEST_REPORT.md), [docs/v17/V17_0_2_FINAL_GATE_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_0_2_FINAL_GATE_REPORT.md), [docs/v17/V17_BASELINE_SNAPSHOT.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_BASELINE_SNAPSHOT.json), [docs/dataset-card.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/dataset-card.md).
