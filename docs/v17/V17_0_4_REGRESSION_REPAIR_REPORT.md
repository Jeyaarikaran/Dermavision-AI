# DermaVision AI V17.0.4 — Targeted Duplicate Detection Regression Repair Report

> **Validation Status:** `VALIDATED_ON_HOST (2026-12-02)` *(All 71 pytest cases passed in `10.91s`, full `24,895`-record canonical audit completed cleanly, and `v17_clean_candidate` (`24,316` retained) built & audited cleanly; see Section 6)*  
> **Prior Host Evidence (`V17.0.3`):** `69` collected pytest items — `67 passed, 2 failed` in `14.65s`.  
> **Baseline Protected:** `artifacts/checkpoints/best_model.pt` (`88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`) untouched; no training launched; `data/manifests/v17_clean_candidate/` remains `PENDING_EXPLICIT_APPROVAL` (`approved_for_training: false`).  
> **Safety Classification:** Educational and research use only. Not a medical device.

---

## 1. `V17-FIX020` — Cross-Split Low-Information Accounting Root Cause & Complete Trace

- **Failing Test:** `tests/test_v17_dataset_governance.py::test_budget_overflow_and_low_info_cap_accounting` (`line 679: assert 0 >= 53`).
- **Complete 53-Pair Trace (`LI_VA_CONFL` vs `LI_TR_0..51` and `LI_TR_CONFL`):**

| Group / Pair Subset | Pair Count | Splits & Labels | SHA-256 Identity | `phash` / `phash_crop` / `dhash` / `dhash_crop` | `is_low_information` | Level B Eligible & Cap Behavior | Level C Metrics (`rgb_rmse_crop`, `mean_rgb_l1_crop`) | Final Level D Status & Counter Membership |
|---|---:|---|---|---|---|---|---|---|
| `LI_VA_CONFL` (215) vs `LI_TR_0..51` (80..131) | **52** | `val` (`mel`) vs `train` (`nv`) — Cross-split + label-conflict | Distinct SHA-256 per file | All `"8000000000000000"` (`pHash`) and `"0000000000000000"` (`dHash`), distance `0` | `True` (`center_luma_std = 0.0 < 6.0`) | Eligible & **kept** (`0` dropped by cap; exempt as cross-split & conflict) | `0.3294` (`|215-131|/255`) to `0.5294` (`|215-80|/255`) `> 0.03` | **`REJECTED_SIMILARITY`** (`low_information_color_mismatch`); counted in `rejected_candidate_pairs` & `cross_split_rejected_candidate_pairs` |
| `LI_VA_CONFL` (215) vs `LI_TR_CONFL` (205) | **1** | `val` (`mel`) vs `train` (`mel`) — Cross-split, same label | Distinct SHA-256 per file | All `"8000000000000000"` (`pHash`) and `"0000000000000000"` (`dHash`), distance `0` | `True` (`center_luma_std = 0.0 < 6.0`) | Eligible & **kept** (`0` dropped by cap; exempt as cross-split) | `10/255 = 0.0392 > 0.03` L1 (`0.0392 <= 0.04` RMSE) | **`REJECTED_SIMILARITY`** (`low_information_color_mismatch`); counted in `rejected_candidate_pairs` & `cross_split_rejected_candidate_pairs` |
| `LI_TR_CONFL` (205) vs `LI_TR_0..51` (80..131) | **52** | `train` (`mel`) vs `train` (`nv`) — Within-split label-conflict | Distinct | Same | `True` | Kept (label-conflict exempt) | `0.2902` to `0.4902 > 0.03` | `REJECTED_SIMILARITY` |
| `LI_TR_0..51` among themselves (`C(52, 2)`) | **1,326** | `train` (`nv`) vs `train` (`nv`) — Within-split same-label | Distinct | Same | `True` | `1,000` kept -> Level C; **`326` capped** (`budget_excluded_low_info_pairs = 326`) | `1,000` kept -> `1..51/255`: `492` `INSUFFICIENT_EVIDENCE` (`|diff| <= 7`), `508` `REJECTED_SIMILARITY` (`|diff| >= 8`) | `492` verified unresolved + `326` budget-excluded (`REVIEW_REQUIRED`) |

- **Root Cause Conclusion:** Pairs were **not** lost in candidate generation or capping (`cross_split_perceptual_candidates == 53`, `low_info_pairs_capped_cross_split == 0`). Under Section 2.2 of [V17_DUPLICATE_VERIFICATION_POLICY.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_DUPLICATE_VERIFICATION_POLICY.md), low-information frames whose mean RGB L1 difference exceeds `0.03` (i.e. `> 7.65` intensity levels, including `|215 - 205|/255 = 0.0392` and `|215 - 131|/255 = 0.3294`) are legitimately `REJECTED_SIMILARITY` (`low_information_color_mismatch`), whereas only visually indistinguishable uniform frames (`rmse <= 0.04` and `l1 <= 0.03`) remain `INSUFFICIENT_EVIDENCE` (unresolved). The V17.0.3 test fixture had asserted `cross_split_unresolved_candidate_pairs >= 53` on pairs that legitimately rejected by color mismatch.
- **Fixture & Counter Repair:**
  - Updated `test_budget_overflow_and_low_info_cap_accounting` to include `LI_VA_NEAR` (`206`, `nv`, `val`, `|206 - 205|/255 = 0.0039 <= 0.03` against `LI_TR_CONFL`) alongside `LI_VA_CONFL (215)`, verifying exact mathematical totals (`106` cross-split candidates -> `0` confirmed, `105` rejected, `1` `INSUFFICIENT_EVIDENCE` unresolved blocking Gate 7).
  - Added dedicated regression test `test_low_information_cross_split_unresolved_vs_rejected_accounting` isolating Case A (3 color-mismatched cross-split low-info pairs -> `3` rejected, `0` unresolved) and Case B (3 near-identical cross-split low-info pairs -> `0` rejected, `3` `INSUFFICIENT_EVIDENCE` unresolved blocking training, zero duplicate pair keys).
  - Added `cross_split_confirmed_candidate_pairs`, `cross_split_rejected_candidate_pairs`, and `cross_split_verified_unresolved_candidate_pairs` to [governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py) counters and tracked `unique_capped_low_info_images` cleanly past 10,000 capped items.

---

## 2. `V17-FIX021` — Crop-Tolerant Duplicate Detection Root Cause & Repair

- **Failing Test:** `tests/test_v17_duplicate_quality.py::test_duplicate_detection_quality_regimes_and_vignette_isolation` (`line 129: assert 20 <= 6`, observed `856f7e6168a561c6` vs `817a5e787e296865`).
- **Root Cause:** `p_orig` is `160x160` with a circular black BCN-style vignette (`radius = 60.8 px`). `r_orig["phash_crop"]` hashes `80%` (`128x128`, containing black border corners), while `p_crop90` (`90%` crop = `144x144`) has `r_crop["phash_crop"]` hashing `80%` of `144x144` = **`72%`** of the original (`115x115`). Comparing an `80%` aperture-bordered view against a `72%` zoomed interior view shifts DCT spatial frequencies and aperture corners, flipping `20/64` bits. Conventional DCT pHash is not crop/scale invariant across `crop80 <-> crop72`. Meanwhile, the pipeline lacked **cross-scale full-to-crop screening** (`phash_crop90`/`phash_crop` vs `phash`) and **aligned cross-scale Level C verification** (`crop90` vs `full`, `crop80` vs `full` and `45%`/`40%` interior aperture checks).
- **Multi-Scale Solution Implemented in [governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py):**
  1. Added `phash_crop90` and `dhash_crop90` (`90%` center crop) to `_compute_file_digest_payload()` and bumped `DigestCache.VERSION = 4`, `ALGORITHM_VERSION = "v17.0.4-multiscale-aperture-ssim-ncc"`.
  2. Added bounded blockwise `_blockwise_cross_hamming_index_pairs()` (`block_size=128`) and cross-scale Level B consensus (`d_p_cross <= 6` and aligned `d_d_cross <= 8` on `(crop90, full)` and `(crop80, full)` in both directions), retaining strict `max_hamming_phash = 6` and canonical `(idx_a, idx_b)` deduplication.
  3. Extended `_ThumbnailCache` (`max_items = 1024`) with `crop90`, `crop90_inner` (`45%`), and `crop80_inner` (`40%`), and refactored `verify_candidate_pair()` via shared `_evaluate_scale_pair()` so non-confirmed same-scale pairs with matching cross-scale hashes (`d_p_s <= 6`, `d_d_s <= 8`) are checked at aligned overlapping scales under the **same strict interior-aperture and visual thresholds**. Also added vignette-safe white-balance interior lock (`ssim_inner >= 0.92`, `aligned_ncc_inner >= 0.97`, `grad_ncc_inner >= 0.82`).
  4. Replaced the invalid fixed-distance line-129 assertion in [test_v17_duplicate_quality.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_duplicate_quality.py) with cross-scale alignment checks + direct Level C confirmation across `90%` crop, `90%` crop + JPEG Q80, `80%` crop, white-balance shift, negative controls, and a new full end-to-end `test_end_to_end_crop_and_vignette_audit_regimes` audit test.

---

## 3. Exact Files Modified & Cache/Algorithm Versioning

| File | Change Summary |
|---|---|
| [src/dermavision/data/governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py) | `ALGORITHM_VERSION = "v17.0.4-multiscale-aperture-ssim-ncc"`, `DigestCache.VERSION = 4`, `phash_crop90`/`dhash_crop90`, `_blockwise_cross_hamming_index_pairs`, cross-scale Level B consensus, `_ThumbnailCache(1024)` + `_evaluate_scale_pair` cross-scale & interior WB verification, full cross-split counter reconciliation |
| [tests/test_v17_dataset_governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_dataset_governance.py) | Fixed `V17-FIX020` expectation + cross-split reconciliation in `test_budget_overflow_and_low_info_cap_accounting`; added `test_low_information_cross_split_unresolved_vs_rejected_accounting` |
| [tests/test_v17_duplicate_quality.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_duplicate_quality.py) | Replaced invalid line-129 crop pHash assertion (`V17-FIX021`), added `90%`/`80%`/JPEG-crop/WB/negative regimes, added `test_end_to_end_crop_and_vignette_audit_regimes` |
| [docs/v17/V17_DUPLICATE_VERIFICATION_POLICY.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_DUPLICATE_VERIFICATION_POLICY.md) | Documented `v17.0.4-multiscale-aperture-ssim-ncc`, cross-scale Level B/C rules, and low-info policy |
| [docs/v17/V17_0_4_REGRESSION_REPAIR_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_0_4_REGRESSION_REPAIR_REPORT.md), [STATE.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/STATE.md), [docs/v17/V17_TEST_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_TEST_REPORT.md) | Recorded V17.0.3 host evidence (`67/69`), V17.0.4 fixes (`IMPLEMENTED_NOT_VALIDATED`), and ordered host commands |

---

## 4. Candidate Accounting Before vs After & Benchmark Regimes

- **Cross-Split Low-Info Counter Accounting:**
  - *Before (V17.0.3):* Counters had `cross_split_perceptual_candidates`, `cross_split_unresolved_candidate_pairs`, and `budget_excluded_cross_split_pairs`, without exposing `cross_split_confirmed_candidate_pairs`, `cross_split_rejected_candidate_pairs`, or `cross_split_verified_unresolved_candidate_pairs`.
  - *After (V17.0.4):* Every cross-split candidate satisfies `cross_split_perceptual_candidates == cross_split_confirmed_candidate_pairs + cross_split_rejected_candidate_pairs + cross_split_unresolved_candidate_pairs` and `cross_split_unresolved_candidate_pairs == cross_split_verified_unresolved_candidate_pairs + budget_excluded_cross_split_pairs`.
- **Supported Duplicate Regimes Verified by Benchmark Fixtures (Pending Host Run):**
  - Exact SHA-256 copies, JPEG recompression (`Q80`/`Q82`), image resizing (`200x200`/`192x192`), moderate center cropping (`90%`, `80%`, `90%+JPEG`), white-balance shifts (`[1.06, 0.99, 0.93]`), distinct BCN-aperture lesions (negative control -> `REJECTED_SIMILARITY`), unrelated textured lesions (negative control -> `REJECTED_SIMILARITY`), distinct uniform-color collisions (`REJECTED_SIMILARITY`), near-identical uniform frames (`INSUFFICIENT_EVIDENCE`), and `90°` rotated frames (`REJECTED_SIMILARITY`, documented limitation).
- **Documented Methodological Limitations:**
  - Spatial perceptual hashes and SSIM/NCC are **not rotation-invariant** (`90°`/`180°` rotations reject cleanly as a known limitation rather than risking false lesion merges).
  - Pretrained CNN embedding verification remains **disabled offline** to prohibit random weights.
  - Synthetic regime coverage does **not** claim perfect real-world recall under extreme rotation, non-uniform illumination, heavy ruler occlusion, or `<80%` off-center crops.

---

## 5. Ordered Host Validation Commands (`IMPLEMENTED_NOT_VALIDATED`)

Execute sequentially in PowerShell from `c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI`. **Stop immediately if any pytest command fails.** Do NOT run the full-dataset audit until Step 4 passes `0` failures and `0` warnings:

```powershell
# 1. Run ONLY the two previously failing V17.0.3 regression tests first
.\.venv\Scripts\python.exe -m pytest tests/test_v17_dataset_governance.py::test_budget_overflow_and_low_info_cap_accounting tests/test_v17_duplicate_quality.py::test_duplicate_detection_quality_regimes_and_vignette_isolation -vv

# 2. Complete governance test suite
.\.venv\Scripts\python.exe -m pytest tests/test_v17_dataset_governance.py -v

# 3. Complete duplicate quality test suite
.\.venv\Scripts\python.exe -m pytest tests/test_v17_duplicate_quality.py -v

# 4. Complete pytest suite (expect 0 failures, 0 warnings) & capture output
.\.venv\Scripts\python.exe -m pytest -v 2>&1 | Tee-Object -FilePath artifacts\v17_0_4_pytest_output.txt

# --- ONLY AFTER STEP 4 PASSES CLEANLY ---

# 5. Full canonical dataset audit (DigestCache v4 invalidates v3 cleanly on v17.0.4)
.\.venv\Scripts\python.exe scripts/audit_dataset_governance.py --export-proposed

# 6. Prepare proposed clean V17 dataset (remains PENDING_EXPLICIT_APPROVAL)
.\.venv\Scripts\python.exe scripts/prepare_v17_clean_dataset.py --label-review-csv docs\v17\V17_LABEL_REVIEW_REGISTER.csv

# 7. Audit proposed clean dataset directory (expect 0 conflicts / 0 unresolved quarantine overlaps)
.\.venv\Scripts\python.exe scripts/audit_dataset_governance.py --manifest-dir data\manifests\v17_clean_candidate --output-json data\manifests\v17_clean_candidate\v17_clean_candidate_governance_audit.json --quarantine-report-json data\manifests\v17_clean_candidate\v17_clean_candidate_quarantine_report.json

# 8. Verify V16 trusted baseline hashes (18/18) and update snapshot
.\.venv\Scripts\python.exe scripts/v17_verify_baseline.py --backup --update-snapshot --run-checks
```

---

## 6. Recorded Host Execution Results (`2026-12-02`)

- **Full Pytest Suite ([v17_0_4_pytest_output.txt](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/v17_0_4_pytest_output.txt)):** **`71 passed in 10.91s`** (`0` failures). Both `test_budget_overflow_and_low_info_cap_accounting` and `test_duplicate_detection_quality_regimes_and_vignette_isolation` passed alongside new regression tests.
- **Canonical Full-Manifest Governance Audit ([v17_dataset_governance_audit.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/reports/v17_dataset_governance_audit.json), `2026-12-02T10:39:28Z`):** Scanned `24,895` active records in `519.42s` (`0` missing/unreadable, `0` cross-split exact duplicate groups, `47` within-split exact groups, `5,214` perceptual candidate pairs with `0` budget-excluded, `2` cross-split confirmed, `90` cross-split unresolved, `197` unresolved quarantine taxonomy overlaps; `dependent_training_allowed: false`).
- **Clean Candidate Audit ([dataset_version.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/data/manifests/v17_clean_candidate/dataset_version.json) & [v17_clean_candidate_governance_audit.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/data/manifests/v17_clean_candidate/v17_clean_candidate_governance_audit.json), `2026-12-02T10:43:57Z`):** `24,316` retained records (`579` excluded), `0` exact duplicate groups, `0` cross-split unresolved perceptual pairs, `0` unresolved/prohibited quarantine overlaps (`dependent_training_allowed: true`), remaining `PENDING_EXPLICIT_APPROVAL` (`approved_for_training: false`).
