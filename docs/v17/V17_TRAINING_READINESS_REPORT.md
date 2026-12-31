# DermaVision AI V17.0.3 — Training Readiness & Gate 7 Report

> **Gate Status:** **`IMPLEMENTED_NOT_VALIDATED`** *(All V17.0.3 fixes, Gate 7 versioned checks, candidate builder CLI, and unit/quality tests implemented on disk; awaiting host-side execution and explicit dataset approval before any V17.1 training)*  
> **Safety Classification:** Educational and research use only. Not a medical device.

---

## 1. Gate 7 Enforcement Contract ([governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py#L2200-L2345), [train_full.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/train_full.py#L312-L325))

`scripts/train_full.py --manifest-dir <dir>` enforces **Gates 1–6** (`IntegrityGatekeeper`) followed immediately by fail-closed **Gate 7** (`check_training_governance_gate`), halting training (`sys.exit(1)`) unless ALL conditions hold:
1. All 4 required manifests (`unified_train.csv`, `unified_val.csv`, `unified_test.csv`, `unified_split_manifest.csv`) exist.
2. If `dataset_version.json` is present, `approval_status == "APPROVED"` and `approved_for_training is True` (unapproved `v17_clean_candidate/` fails closed).
3. If `manifest_hashes.json` is present, every listed manifest matches its recorded 64-char SHA-256 on disk.
4. Zero `PROHIBITED` and zero `UNRESOLVED` quarantine overlaps remain in active splits.
5. Single authoritative governance report (`artifacts/reports/v17_dataset_governance_audit.json` or explicitly passed `--governance-report`) exists, matches live `ALGORITHM_VERSION` (`v17.0.3-aperture-aware-ssim-ncc`), has valid `config_hash`, and matches live `manifest_sha256` across all 4 files.
6. `integrity_gate_passed is True`, `dependent_training_allowed is True`, `missing_files == 0`, `unreadable_files == 0`, `confirmed_label_conflicts == 0`, `cross_split_exact_duplicate_groups == 0`, `cross_split_unresolved_candidate_pairs == 0`, and `budget_excluded_cross_split_pairs == 0`.
7. Protected V16 champion `artifacts/checkpoints/best_model.pt` matches `artifacts/model_registry/v16_champion_record.json` (`88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`).

---

## 2. Host Validation & Candidate Approval Sequence

Execute sequentially in PowerShell from `c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI`:

```powershell
# 1. Re-run the two previously failing tests first
.\.venv\Scripts\python.exe -m pytest tests/test_v17_dataset_governance.py::test_budget_overflow_and_low_info_cap_accounting tests/test_v17_dataset_governance.py::test_training_governance_gate_blocks_unresolved_quarantine_or_leakage -vv

# 2. Run governance, duplicate quality, manifest integrity, and verification script tests
.\.venv\Scripts\python.exe -m pytest tests/test_v17_dataset_governance.py tests/test_v17_duplicate_quality.py tests/test_manifest_integrity.py tests/test_v17_verification_scripts.py -v

# 3. Run full pytest suite (expect 0 failures, 0 warnings) & capture transcript
.\.venv\Scripts\python.exe -m pytest -v 2>&1 | Tee-Object -FilePath artifacts\v17_0_3_pytest_output.txt

# 4. Run frontend TypeScript check & production build
cd frontend
npm.cmd run build
npx tsc --noEmit
cd ..

# 5. Re-run full-manifest V17.0.3 aperture-aware governance audit on canonical V16 manifests (~6 min CPU)
.\.venv\Scripts\python.exe scripts/audit_dataset_governance.py --export-proposed

# 6. Prepare non-destructive V17.0.3 clean candidate dataset & review panels (remains PENDING_EXPLICIT_APPROVAL)
.\.venv\Scripts\python.exe scripts/prepare_v17_clean_dataset.py --label-review-csv docs\v17\V17_LABEL_REVIEW_REGISTER.csv

# 7. Audit the clean candidate dataset itself to verify zero conflicts/leakage/quarantine overlaps
.\.venv\Scripts\python.exe scripts/audit_dataset_governance.py --manifest-dir data\manifests\v17_clean_candidate --output-json data\manifests\v17_clean_candidate\v17_clean_candidate_governance_audit.json --quarantine-report-json data\manifests\v17_clean_candidate\v17_clean_candidate_quarantine_report.json

# 8. Verify V16 trusted baseline hashes (18/18) and update V17_BASELINE_SNAPSHOT.json
.\.venv\Scripts\python.exe scripts/v17_verify_baseline.py --backup --update-snapshot --run-checks
```

Do NOT train a challenger model until you inspect `data/manifests/v17_clean_candidate/class_distribution.json`, `dataset_version.json`, and `v17_clean_candidate_governance_audit.json`, and explicitly approve `v17_clean_candidate/` for V17.1.
