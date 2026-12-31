# DermaVision AI V17.0.4 — Multi-Stage Duplicate Verification Policy

> **Algorithm Version:** `v17.0.4-multiscale-aperture-ssim-ncc`  
> **Scope:** Governance auditing across `HAM10000_ISIC2019_Unified` (`24,895` active records)

---

## 1. Evidence Level Architecture

| Stage | Mechanism | Confirmation Authority | Output Statuses |
|---|---|---|---|
| **Level A** | Streaming SHA-256 byte digest across all active files | **Authoritative Exact Match** | `EXACT_DUPLICATE`, `CONFIRMED_EXACT_LABEL_CONFLICT` |
| **Level B** | Multi-signal perceptual consensus (`phash`, `phash_crop90`, `phash_crop`, `dhash`, `dhash_crop90`, `dhash_crop`) across same-scale and bounded cross-scale (`crop90`/`crop80` vs `full`) indices | **Candidate Screening Only** *(Never confirms)* | Passed to Level C (or overflow `REVIEW_REQUIRED`) |
| **Level C** | Secondary visual verification on `64x64` full, `90%`/`80%` crop, and `50%` inner-aperture (`45%`/`40%` aligned cross-scale interior) regions (`±2px` aligned patch SSIM, aligned NCC, 16-bin RGB hist cosine, RGB RMSE/L1, gradient NCC, vignette isolation, low-info guard) | **Secondary Visual Gate** | Classified by Level D policy |
| **Level D** | Deterministic decision rules & low-information guard | **Final Classification** | Confirmed / Queue / Insufficient / Rejected |

---

## 2. Exact Decision Rules

### 2.1 Level B Candidate Consensus Thresholds
A non-identical SHA-256 pair `(i, j)` enters Level B screening only if at least one holds:
- **Same-scale consensus:**
  1. `phash_dist <= 6` AND `phash_crop_dist <= 8` AND `min(dhash_dist, dhash_crop_dist) <= 10`, OR
  2. `phash_crop_dist <= 6` AND `dhash_crop_dist <= 8`, OR
  3. `min(phash_dist, phash_crop_dist) <= 2`.
- **Cross-scale consensus (`V17-FIX021`, `90%` / `80%` center crop vs `full`):**
  - `phash(scale_k, full) <= 6` AND matching-scale `dhash(scale_k, full) <= 8` in either direction `(i -> j)` or `(j -> i)` for `scale_k in {crop90, crop80}`.

### 2.2 Low-Information Collision Policy (`V17-FIX009` / `V17-FIX020`)
An image is flagged `is_low_information = True` when `center_luma_std < 6.0` and `center_rgb_std_max < 6.0` on its 80% center crop.
- **Never Auto-Confirmed:** Low-information images are NEVER classified as `CONFIRMED_NEAR_DUPLICATE` or `CONFIRMED_LABEL_CONFLICT`, and are NEVER automatically dropped.
- **Cross-Split / Conflict Cap Exemption:** Cross-split and label-conflicting low-information pairs are NEVER dropped by the within-split same-label low-info cap (`low_info_pairs_capped_cross_split == 0`).
- If `rgb_rmse_crop > 0.04` or `mean_rgb_l1_crop > 0.03` (e.g., solid red vs solid blue, or uniform intensity `80..131` vs `215`) -> **`REJECTED_SIMILARITY`**.
- Otherwise (visually indistinguishable blank/uniform frames) -> **`INSUFFICIENT_EVIDENCE`** (unresolved).

### 2.3 Normal & Aperture-Dominated Level C Confirmation Policy
- **Standard Images:** Evaluates aligned `(full, crop, inner)` same-scale pairs first; if not confirmed and directional cross-scale hashes (`crop90`/`crop80` vs `full`) satisfy `d_p <= 6` and `d_d <= 8`, evaluates aligned overlapping crops (`crop90` vs `full`, `crop80` vs `full`) and interior regions (`crop90_inner`/`crop80_inner` vs `inner`).
- **Confirmed Near-Duplicate / Label Conflict** requires ALL on the winning aligned scale:
  - *Standard non-vignette:* `(ssim_reg >= 0.90 AND best_ncc >= 0.92 AND color_hist >= 0.90 AND rmse_reg <= 0.08 AND grad_ncc >= 0.78 AND d_p <= 4 AND d_d <= 6)` OR white-balance-shifted structural lock `(ssim_reg >= 0.92 AND ssim_inner >= 0.90 AND aligned_ncc >= 0.97 AND aligned_ncc_inner >= 0.96 AND grad_ncc >= 0.80 AND color_hist >= 0.80 AND d_p <= 2 AND d_d <= 2)`.
  - *Vignette-dominated (`border_vignette_ratio >= 0.25` or `dark_frac_crop >= 0.10`):* Must agree strictly inside the aligned `50%` interior aperture (`ssim_inner >= 0.90 AND aligned_ncc_inner >= 0.92 AND color_hist_inner >= 0.88 AND rmse_inner <= 0.08 AND grad_ncc_inner >= 0.78 AND d_p <= 4 AND d_d <= 6`, or white-balance interior lock `ssim_inner >= 0.92 AND aligned_ncc_inner >= 0.97 AND grad_ncc_inner >= 0.82 AND color_hist_inner >= 0.80 AND d_p <= 2 AND d_d <= 2`).
  - Labels equal -> **`CONFIRMED_NEAR_DUPLICATE`**; labels differ -> **`CONFIRMED_LABEL_CONFLICT`**.
- **Review Queue** (fails confirmation, passes review band thresholds) -> **`POTENTIAL_LABEL_CONFLICT`** / **`REVIEW_REQUIRED`** / **`NEAR_DUPLICATE_CANDIDATE`**.
- **Rejected:** All remaining Level B pairs -> **`REJECTED_SIMILARITY`**.

---

## 3. Within-Split Representative Selection Rule (`V17-FIX011`)
For same-label duplicate components, canonical representative rank is strictly deterministic:
1. Highest split priority: `test` > `val` > `train`
2. Authentic `lesion_id` > synthetic singleton / missing
3. Provenance source priority: `HAM10000` > `ISIC2019` > other
4. Higher metadata completeness score (`age`, `sex`, `localization`, `dx_type`, authentic `lesion_id`, `patient_id`)
5. Higher image pixel resolution (`width * height`)
6. Lexicographically smallest `image_id`

**Conflicting-label duplicate groups are NEVER resolved by majority vote** and set `proposed_canonical_representative = None`.
