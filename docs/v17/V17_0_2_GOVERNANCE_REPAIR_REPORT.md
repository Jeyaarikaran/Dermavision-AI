# DermaVision AI V17.0.2 — Governance Repair Report

> **Milestone:** V17.0.2 — Dataset Governance Correctness, False-Positive Reduction & Foundation Gate Closure  
> **Gate Status:** `IMPLEMENTED_NOT_VALIDATED` *(Pending Local Host Verification Commands)*  
> **Safety Disclaimer:** Educational and research use only. Not a medical device.

---

## 1. Root Causes Investigated & Repaired (`V17-FIX007` – `V17-FIX016`)

### 1.1 `V17-FIX007` — Conflict Export Regression (`test_governance_auditor_and_non_destructive_export`)
- **Failure Observed:** Expected `{"IMG_TR_2", "IMG_VA_CLONE"}` in `v17_label_conflicts.csv`, but got all 5 fixture images (`IMG_TR_1`, `IMG_TR_2`, `IMG_VA_1`, `IMG_VA_CLONE`, `IMG_TE_1`).
- **Actual Root Cause:**
  1. Synthetic test fixtures shared a global smooth linear gradient `(xx*2)%120 + (yy*2)%120`, making low-frequency DCT `pHash`/`dHash` signatures cluster close together despite distinct random textures (`seed=1..4`).
  2. `_export_proposed_manifests()` in `src/dermavision/data/governance.py` unioned unconfirmed perceptual `near_pairs` directly into `_DisjointSet` alongside exact SHA-256 duplicates. That propagated conflicting diagnosis labels across all 5 images in the same connected component.
- **Exact Repair:** Separated **confirmed duplicates** (`EXACT_DUPLICATE`, `CONFIRMED_EXACT_LABEL_CONFLICT`, Level-C `CONFIRMED_NEAR_DUPLICATE`, `CONFIRMED_LABEL_CONFLICT`) from **unconfirmed perceptual candidates**. `_export_proposed_manifests()` now unions ONLY confirmed duplicate edges; all unconfirmed pairs (`NEAR_DUPLICATE_CANDIDATE`, `POTENTIAL_LABEL_CONFLICT`, `REVIEW_REQUIRED`, `INSUFFICIENT_EVIDENCE`) are routed exclusively into `v17_perceptual_review_queue.csv`.

### 1.2 `V17-FIX008` & `V17-FIX009` — Multi-Stage Duplicate Pipeline & Low-Information Collisions
- **Previous Behavior:** Single-stage perceptual OR-matching flagged `861,218` candidate pairs (`247,256` cross-split, `572,948` label conflicts) across `24,895` images without secondary visual verification or blank/low-contrast guards.
- **New Behavior:** Implemented 4 distinct verification levels (`v17.0.2-multistage-ssim-ncc`):
  - **Level A:** Streaming SHA-256 exact grouping (`EXACT_<sha[:16]>`), cross-split/within-split/label-conflict flags.
  - **Level B:** Multi-signal perceptual candidate consensus across `phash`, `phash_crop`, `dhash`, and `dhash_crop` with bounded memory and conservative low-information capping. Candidates ONLY.
  - **Level C:** Pure-NumPy secondary visual verifier computing aligned 8×8 center-crop SSIM, full-frame SSIM, aligned NCC (`±2px`), RGB histogram cosine similarity, RGB RMSE/L1, gradient-structure NCC, aspect-ratio delta, and luminance/RGB variance diagnostics.
  - **Level D:** Strict classification (`EXACT_DUPLICATE`, `CONFIRMED_EXACT_LABEL_CONFLICT`, `CONFIRMED_NEAR_DUPLICATE`, `CONFIRMED_LABEL_CONFLICT`, `POTENTIAL_LABEL_CONFLICT`, `REVIEW_REQUIRED`, `NEAR_DUPLICATE_CANDIDATE`, `INSUFFICIENT_EVIDENCE`, `REJECTED_SIMILARITY`).
  - **Offline Honesty:** Explicitly records `pretrained_embedding_verifier.available = False` (randomly initialized neural embeddings strictly prohibited).

### 1.3 `V17-FIX010` — Quarantine Overlap & Column Fixes
- **Root Cause Observed:** `quarantined_records.csv` (`633` rows) uses `original_label` and `dataset_source` columns, whereas `governance.py` checked `dx` (causing `excluded_classes: {}`) and did not distinguish cross-source `ISIC2019 SCC` exclusions (`583` `HAM10000` overlapping IDs such as `ISIC_0024329`) or SHA-256-retained duplicate representatives from prohibited leaks.
- **Exact Repair:** `_audit_quarantine_and_overlaps()` now reads `original_label` & `dataset_source`, matches by BOTH `image_id` and `sha256`, classifies overlaps into `PERMITTED`, `UNRESOLVED`, and `PROHIBITED`, and outputs `artifacts/reports/v17_quarantine_overlap_report.json`. Also fixed `_infer_source_dataset()` in `governance.py` to check `dataset_source` first (canonical column in `unified_*.csv`).

### 1.4 `V17-FIX011` – `V17-FIX016` — Within-Split, Provenance, Schema, Performance, Warnings & Verification CLI
- **Within-split exact duplicates (47 groups):** Documented deterministically in `v17_within_split_duplicates.json` without majority-voting label conflicts; canonical CSVs untouched.
- **Provenance (`V17-FIX012`):** Explicit `AUTHENTIC_LESION_ID` (`22,812`), `SYNTHETIC_SINGLETON_ID` (`2,083`), `MISSING_LESION_ID`, `AUTHENTIC_PATIENT_ID`, `MISSING_PATIENT_ID`, and `UNVERIFIED_CROSS_SOURCE_IDENTITY` counters by split and source.
- **Schema & CPU Optimization (`V17-FIX013`, `V17-FIX014`):** Versioned cache (`DigestCache VERSION = 2`), multi-threaded digest calculation (`ThreadPoolExecutor`), LRU thumbnail cache (`max_items=2048`), bounded candidate verification (`max_secondary_verify_pairs=25000`), and disambiguated pair vs unique-image counters.
- **Warnings (`V17-FIX015`):** Added `__test__ = False` to `SyncASGIClient` and `ASGIResponse` in `tests/asgi_client.py`.
- **Verification Scripts (`V17-FIX016`):** Hardened `scripts/v17_verify_baseline.py` (never overwrites existing `backup_manifest.json`, checks full 64-char SHA-256 digests, returns exit code `1` on mismatch or failed checks) and `scripts/audit_dataset_governance.py` (archives prior reports into `artifacts/reports/history/`, writes `v17_0_2_dataset_governance_audit.json` & `v17_quarantine_overlap_report.json`, returns exit code `1` when `integrity_gate_passed=False`).

---

## 2. Preserved V16 Champion Digest Verification

- **Checkpoint:** `artifacts/checkpoints/best_model.pt`
- **Trusted Complete SHA-256:** `88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428` (`48,670,565` bytes)
- **Trusted Backup:** `artifacts/backups/v16_baseline_backup/` (`18` files verified in `backup_manifest.json`)
- **Dataset Changes Applied:** **Zero** edits made to `unified_train.csv`, `unified_val.csv`, `unified_test.csv`, or `quarantined_records.csv`.
