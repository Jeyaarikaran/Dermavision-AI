# DermaVision AI V17.0.3 — Dataset Conflict Resolution Report

> **Audit Evidence Baseline:** `artifacts/reports/v17_dataset_governance_audit.json` (`2026-12-02T09:50:58Z`), `artifacts/reports/v17_quarantine_overlap_report.json`, and `artifacts/reports/v17_proposed/`  
> **Scope:** Investigation & non-destructive resolution policy across `24,895` canonical active records and `633` quarantined records  
> **Safety Classification:** Educational and research use only. Not a medical device.

---

## 1. Executive Summary of Actual Dataset Findings (V17.0.2 Host Run)

| Governance Signal | Observed Count | Verified Source Meaning |
|---|---:|---|
| Active canonical records scanned | `24,895` | `17,423` train / `3,731` val / `3,741` test (`0` missing, `0` unreadable) |
| Exact duplicate groups (Level A SHA-256) | `47` | `0` cross-split, `47` within-split (`94` rows in `47` pairs), `0` exact conflicts |
| Perceptual candidates (Level B) | `2,427` | `2,427` verified (`0` budget-excluded); `666` cross-split; `2,114` unique images |
| Algorithm-confirmed near duplicates | `259` | Mostly HAM10000/ISIC2019 multi-view dermoscopy of same lesion (`ISIC_0013109_downsampled` vs `ISIC_0013163_downsampled` etc.) |
| Algorithm-confirmed near-duplicate label conflicts | `12` | **All 12 pairs** are BCN20000 frames with large black circular aperture borders |
| Unresolved perceptual review pairs | `964` | `465` potential label conflicts (`train`+eval), `236` cross-split unresolved pairs |
| Quarantine overlaps | `198` | `1` `PERMITTED` twin (`ISIC_0012970_downsampled`), `197` `UNRESOLVED` (`HAM10000 akiec` vs `ISIC2019 SCC`), `0` `PROHIBITED` |
| Missing `patient_id` / synthetic singletons | `24,895` / `2,083` | `patient_id` absent across all records; `2,083` `ISIC_SINGLE_*` rows |

---

## 2. `V17-DATA001` — Investigation of the 12 Algorithm-Confirmed Near-Duplicate Label Conflicts

Direct inspection of [v17_label_conflicts.csv](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/reports/v17_proposed/v17_label_conflicts.csv) and the source JPEGs under `data/raw/isic2019/` revealed that all `12` V17.0.2 confirmed conflict pairs cluster into **6 `CONFLICT_*` components** (23 image rows total, including `ISIC_0060509` in `test` and `ISIC_0062090`, `ISIC_0065303`, `ISIC_0069868` in `val`):

- **Direct Visual Evidence Inspected:**
  - **`ISIC_0053484` (`bkl`, `BCN_0003908`) vs `ISIC_0060085` (`nv`, `BCN_0002997`):** Visually **completely different skin lesions** (diffuse mottled facial lentigo/BKL vs small discrete pigmented nevus with hair). Both share an identical massive circular black BCN20000 dermoscope aperture occupying ~50% of image pixels and intruding into the 80% center crop corners, driving `ssim_full = 0.9193`, `ncc_full = 0.9964`, `aligned_ncc_crop = 0.9922`, `color_hist_corr = 0.9843`, and `grad_ncc_crop = 0.9369`.
  - **`ISIC_0067477` (`bkl`, `BCN_0004139`) vs `ISIC_0065303` (`bcc`, `BCN_0004553`):** Visually **completely different lesions** (central tan BKL plaque vs pink telangiectatic BCC) with identical black aperture geometry (`ssim_full = 0.9360`, `ncc_full = 0.9965`).
  - **`ISIC_0062601` (`bcc`, `BCN_0004486`) vs `ISIC_0066239` (`df`, `BCN_0004500`):** Visually distinct lesions (telangiectatic BCC vs firm dermatofibroma nodule) inside matching circular apertures.
  - **`ISIC_0063077` (`mel`, `BCN_0001878`) vs `ISIC_0064852` (`nv`, `BCN_0004668`):** Visually distinct central lesion vs hair-covered satellite nevus.
- **Root Cause & V17.0.3 Algorithmic Resolution:** Circular BCN20000 aperture blackness caused a false high-similarity floor across distinct patients (`BCN_*` lesion IDs are distinct across every pair). V17.0.3 introduces **aperture-aware `50%` inner-circle secondary verification** (`ssim_inner`, `aligned_ncc_inner`, `grad_ncc_inner`, `color_hist_inner`) so dark-border geometry can no longer trigger duplicate confirmation.
- **Conservative Candidate Policy:** Under `scripts/prepare_v17_clean_dataset.py`, any pair still classified `CONFIRMED_LABEL_CONFLICT` or `CONFIRMED_EXACT_LABEL_CONFLICT` is never resolved by visual similarity, model predictions, or majority voting — all members are conservatively **excluded** from `v17_clean_candidate/` and logged in [V17_LABEL_REVIEW_REGISTER.csv](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_LABEL_REVIEW_REGISTER.csv).

---

## 3. `V17-DATA002` — Resolution of the 197 Cross-Source Quarantine Overlaps

Inspection of [v17_quarantine_overlap_report.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/reports/v17_quarantine_overlap_report.json) (`633` quarantined rows, `excluded_classes = {"SCC": 628, "nv": 3, "mel": 2}`) confirmed:
1. **1 `PERMITTED` Representative:** `ISIC_0012970_downsampled` (`train`, `ISIC2019`, `nv`) is retained cleanly because its byte-identical twin `ISIC_0012127_downsampled` (`nv`, SHA-256 `7675fa6a...`) was deduplicated into quarantine (`VERIFIED_LEGITIMATE_CANONICAL_REPRESENTATIVE`).
2. **0 `PROHIBITED` Overlaps:** None of the `4` conflicting ground-truth rows (`mel` vs `nv`) leak into active splits.
3. **197 `UNRESOLVED` Cross-Source Overlaps (`ISIC_0024329`–`ISIC_0033869`):** All `197` are active `HAM10000` records labeled `akiec` (historically grouped by HAM10000 under *Actinic keratoses and intraepithelial carcinoma / Bowen's disease*) whose identical `image_id` was later quarantined from `ISIC2019` under `original_label=SCC` (*Squamous Cell Carcinoma*, excluded from the 7-class benchmark).
   - **Clinical Taxonomy Policy:** In dermatopathology, Bowen's disease (`akiec`, carcinoma *in situ*) vs invasive `SCC` reflect overlapping curation boundaries between HAM10000 and BCN/ISIC2019. V17.0.3 **never** auto-converts `SCC` to `akiec` and does **not** extend the 7-class taxonomy.
   - **Candidate Resolution:** Keep `197` flagged `UNRESOLVED` on frozen V16 baseline (preserving historical comparability) and classify as `INCOMPATIBLE_TAXONOMY` / **exclude** from `data/manifests/v17_clean_candidate/` (`quarantine_resolution_register.csv`) so Gate 7 passes with zero unresolved cross-source label ambiguity.

---

## 4. `V17-DATA003` — Cross-Split Duplicate & Unresolved Candidate Resolution

- **259 Confirmed Near-Duplicates:** Inspection of [v17_eval_partition_findings.csv](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/reports/v17_proposed/v17_eval_partition_findings.csv) and [v17_dedup_dropped.csv](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/reports/v17_proposed/v17_dedup_dropped.csv) shows cross-split confirmed near-duplicates already caught (e.g., `ISIC_0013109_downsampled` (`test`) vs `ISIC_0013163_downsampled` (`train`); `ISIC_0015986_downsampled` (`val`) vs `ISIC_0015987_downsampled` (`train`) — visually verified identical dermoscopic ruler/ink markings), plus additional confirmed within-split `val` (`ISIC_0030387`, `ISIC_0067061`, `ISIC_0069524`, etc.) and `test` pairs (`ISIC_0015124_downsampled`, `ISIC_0012290_downsampled`, `ISIC_0012989_downsampled`, etc.).
- **236 Cross-Split Unresolved Candidates:** Visual check of `ISIC_0000222` (`val`, `nv`) vs `ISIC_0014846_downsampled` (`test`, `nv`, both tagged `ISIC_SINGLE_*`) proved they are the **same pigmented nevus** with slight white-balance/crop shift (`ssim_crop=0.9347`, `aligned_ncc_crop=0.9957`, `grad_ncc_crop=0.8004`, `color_hist_corr=0.8434`) — undetected by strict color histogram thresholds in V17.0.2 and now promoted to confirmed near-duplicate under V17.0.3. Meanwhile, BCN20000 aperture-border pairs across splits (`ISIC_0054137` vs `ISIC_0062090`) will be filtered cleanly by aperture-aware Level C.
- **Conservative V17 Clean Candidate Policy:** Any confirmed cross-split duplicate retains the highest-priority split copy (`test > val > train`) and excludes lower splits. Any remaining cross-split unresolved pair conservatively excludes the lower-priority split record (`train` vs `val`/`test`; `val` vs `test`) rather than claiming unproven split independence (`unresolved_review_register.csv`).

---

## 5. `V17-DATA004` — Within-Split Duplicate Resolution (47 Exact Groups + Confirmed Near Pairs)

- All `47` exact SHA-256 duplicate groups (`94` rows in `train`, same labels, `0` exact conflicts) are resolved deterministically using `split > authentic lesion_id > dx_type=='histo' > HAM10000 > metadata completeness > lexicographic image_id` (`47` representatives kept, `47` exact copies excluded in `v17_clean_candidate/`).
- In `v17_within_split_duplicates.json`, V17.0.2 proposed export removed `299` `train` duplicate/conflict rows while keeping `val=3,731` and `test=3,741` untouched (`count_deltas={"train": -299, "val": 0, "test": 0}`).

---

## 6. `V17-DATA006` — Duplicate Detection Quality & Methodological Limitations

- Systematic benchmark suite added in [tests/test_v17_duplicate_quality.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_duplicate_quality.py).
- **Documented Limitations:**
  1. `pHash`/`dHash`/`SSIM`/`NCC` are **not 90°/180° rotation-invariant** (rotated follow-up captures require clinical metadata grouping or pretrained rotation-robust embeddings).
  2. Pretrained CNN embedding verification remains **disabled offline** to prohibit random-weight substitution (`available: false`).
  3. Lower candidate counts must never be misread as proof of complete patient separation: **all 24,895 active records lack `patient_id`**, and **2,083 carry `ISIC_SINGLE_*`**, so clinical patient independence requires external validation cohorts.
