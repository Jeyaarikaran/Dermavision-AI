---
name: dataset-governance
description: >-
  Enforces DermaVision AI dataset governance for exact and near-duplicates,
  conflicting labels, lesion-level leakage, quarantine isolation, manifest
  SHA-256 integrity, Gate 7 training blockers, and explicit dataset approval.
  Use when working with manifests, governance audits, or dataset status APIs.
---

# Dataset Governance & Manifest Integrity

## Activation Description

Use when modifying or reviewing dataset manifests, duplicate/near-duplicate detection, quarantine overlap auditing, lesion-leakage checks, Gate 7 training guards, clean-candidate preparation, or `/api/v1/admin/dataset/status` & `/api/v1/datasets/integrity` in DermaVision AI.

## Purpose and Scope

Maintains scientifically defensible dataset partitioning, duplicate/conflict accounting, quarantine boundary governance, and manifest immutability across HAM10000 + ISIC 2019 while preventing unapproved datasets or leaky splits from entering training.

## Repository-Specific Context

- **Core Governance Engine & Scripts:**
  - `src/dermavision/data/governance.py` (`ALGORITHM_VERSION = "v17.0.4-multiscale-aperture-ssim-ncc"`, `DigestCache.VERSION = 4`, exact SHA-256 + multiscale pHash/dHash + Level C SSIM/NCC aperture verification, quarantine classification `PERMITTED` / `UNRESOLVED` / `PROHIBITED`, `check_training_governance_gate` Gate 7).
  - `src/dermavision/data/integrity.py`, `scripts/audit_dataset_governance.py`, `scripts/prepare_v17_clean_dataset.py`, `src/dermavision/cli.py`.
  - Backend status API: `backend/app/api/routes/admin.py` (`get_dataset_status()`), `backend/app/api/routes/dataset_explorer.py` (`/datasets/integrity`).
- **Verified Canonical Baseline (`data/manifests/unified_{train,val,test}.csv` — IMMUTABLE):**
  - `24,895` active records (`17,423` train / `3,731` val / `3,741` test) + `633` rows in `quarantined_records.csv`.
  - Audited `2026-12-02T10:39:28Z` (`artifacts/reports/v17_dataset_governance_audit.json`): `0` missing/unreadable, `0` leaked real lesions (`22,812` authentic lesion rows + `2,083` synthetic singletons; `24,895` missing `patient_id`), `0` cross-split exact groups, `47` within-split exact groups, `197` `UNRESOLVED` cross-source quarantine taxonomy overlaps (`akiec` vs `SCC`), `90` cross-split unresolved perceptual pairs -> `integrity_gate_passed: true`, **`dependent_training_allowed: false`**.
- **Clean Candidate (`data/manifests/v17_clean_candidate/`):**
  - `24,316` retained (`16,990` train / `3,674` val / `3,652` test; `579` excluded), audited `2026-12-02T10:43:57Z` (`0` exact dupes, `0` cross-split unresolved, `0` unresolved/prohibited quarantine overlaps, `dependent_training_allowed: true`), **`approval_status: "PENDING_EXPLICIT_APPROVAL"`**, **`approved_for_training: false`**, `patient_independence_proven: false`, `external_cohort_required: true`.

## Mandatory Engineering Rules

1. **Preserve Historical Partitions:** Never modify `data/manifests/unified_{train,val,test}.csv`, `unified_split_manifest.csv`, `quarantined_records.csv`, or legacy manifests. Keep `unified_test.csv` (`3,741` rows) frozen as the V16 historical benchmark.
2. **Explicit Approval Gate:** Never flip `approved_for_training` from `false` to `true` in `data/manifests/v17_clean_candidate/dataset_version.json` or promote a candidate manifest without explicit user authorization.
3. **Full Accounting & Zero Silent Caps:** Preserve exact mathematical reconciliation across perceptual candidate counters (`cross_split_perceptual_candidates == confirmed + rejected + unresolved`, `budget_excluded_pairs` explicitly tracked). Never treat unverified perceptual candidates automatically as confirmed duplicates.
4. **Gate 7 Enforcement:** Block training whenever unresolved cross-split perceptual candidates/conflicts, prohibited/unresolved quarantine overlaps, leaked real lesions, or stale/malformed governance audits exist (`check_training_governance_gate`).
5. **Authentic API Contract:** `/api/v1/admin/dataset/status` and `/api/v1/datasets/integrity` must derive `governance` and `clean_candidate` exclusively from disk JSON artifacts, detect manifest SHA-256 staleness (`STALE_MANIFEST_MISMATCH`), expose `MALFORMED_ARTIFACT` / `MISSING_AUDIT_ARTIFACT` explicitly, and block training on stale/malformed/missing audits.
6. **Honest Provenance Disclosure:** Always disclose that reliable `patient_id` fields are absent across all HAM10000/ISIC 2019 records (`patient_independence_proven: false`) and that external cohort validation is required for clinical generalization claims.

## Implementation Workflow

1. Read `docs/v17/V17_DUPLICATE_VERIFICATION_POLICY.md`, `src/dermavision/data/governance.py`, and `backend/app/api/routes/admin.py` before changing governance logic or status schemas.
2. Test all governance changes on synthetic `tmp_path` manifests/images covering exact duplicates, crops/vignettes, low-info pairs, quarantine classifications, and Gate 7 blocking.
3. Bump `DigestCache.VERSION` and `ALGORITHM_VERSION` whenever perceptual hashing or verification thresholds change.
4. Run full governance and duplicate-quality pytest suites before running any full `24,895`-record audit on host.

## Prohibited Actions

- Never modify canonical V16 manifests or overwrite `v17_clean_candidate/dataset_version.json` approval flags without explicit user approval.
- Never mask malformed or stale governance JSON by falling back silently to legacy reports.
- Never claim patient-level independence is proven or treat cleaned internal splits as an untouched external cohort.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_dataset_governance.py tests/test_v17_duplicate_quality.py tests/test_v17_data_authenticity.py tests/test_v17_verification_scripts.py -v
```

## Acceptance Criteria

- All governance, duplicate-quality, authenticity, and verification-script tests pass with `0` failures.
- All 10 canonical/legacy manifest SHA-256 hashes in `V17_BASELINE_SNAPSHOT.json` remain unchanged.
- `data/manifests/v17_clean_candidate/dataset_version.json` remains `approved_for_training: false` unless explicitly authorized otherwise.

## Failure-Handling Procedure

1. If any manifest hash drifts or Gate 7 allows training on unresolved conflicts/quarantine overlaps, halt immediately and report `HOLD_VALIDATION_FAILED`.
2. If a governance JSON artifact on disk is malformed or stale, expose the exact status (`MALFORMED_ARTIFACT` / `STALE_MANIFEST_MISMATCH`) and require a fresh audited run rather than fabricating counts.
3. If host shell execution is unavailable, verify all edits by reading files directly and report `IMPLEMENTED_NOT_VALIDATED`.
