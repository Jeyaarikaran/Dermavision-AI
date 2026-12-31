# DermaVision AI V17.0.4 – V17.0.8 — Verification & Test Report

> **Verified Host Baseline Run (`V17.0.4`, `2026-12-02`):** `71 passed in 10.91s` ([v17_0_4_pytest_output.txt](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/v17_0_4_pytest_output.txt)), canonical `24,895`-record audit completed (`2026-12-02T10:39:28Z`), `v17_clean_candidate` generated & audited (`24,316` retained, `0` exact/cross-split unresolved/prohibited quarantine overlaps, `PENDING_EXPLICIT_APPROVAL`).  
> **Current V17.0.8 Validation Status:** **`VALIDATED`** *(Verified on Windows host `2026-12-08`: Python `3.11.3`, PyTorch `2.15.0+cpu`, `pytest-9.2.0` — targeted Grad-CAM & regression suites `14 passed in 10.92s`; `scripts/v17_verify_baseline.py --run-checks` reported `[Trusted Hash Verification] Passed: True (18/18 matched)`, `[Pytest] Passed: True` [`89/89` tests], `[Frontend Build] Passed: True` [`tsc -b && vite build`, `0` TS errors])*

---

## 1. Recorded V17.0.4 Host Evidence (`2026-12-02`)

- `pytest -v`: **`71 passed in 10.91s`** (`0` failures; [v17_0_4_pytest_output.txt](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/v17_0_4_pytest_output.txt)).
- **Canonical Baseline Governance Audit** ([v17_dataset_governance_audit.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/reports/v17_dataset_governance_audit.json), `2026-12-02T10:39:28Z`):
  - `total_active_records`: `24,895` (`0` missing/unreadable files).
  - `within_split_exact_duplicate_groups`: `47` | `cross_split_exact_duplicate_groups`: `0`.
  - `perceptual_candidate_pairs`: `5,214` (`0` budget-excluded; `cross_split_confirmed_candidate_pairs: 2`, `cross_split_verified_unresolved_candidate_pairs: 90`).
  - `unresolved_quarantine_overlaps`: `197` (`prohibited_quarantine_overlaps: 0`).
  - `dependent_training_allowed`: `false`.
- **Clean Candidate Audit** ([dataset_version.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/data/manifests/v17_clean_candidate/dataset_version.json) & [v17_clean_candidate_governance_audit.json](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/data/manifests/v17_clean_candidate/v17_clean_candidate_governance_audit.json), `2026-12-02T10:43:57Z`):
  - `retained_total_records`: `24,316` (`16,990` train / `3,674` val / `3,652` test; `579` excluded).
  - `exact_duplicate_groups`: `0`, `cross_split_unresolved_candidate_pairs`: `0`, `unresolved_quarantine_overlaps`: `0`, `prohibited_quarantine_overlaps`: `0`.
  - `dependent_training_allowed`: `true` | `approval_status`: `PENDING_EXPLICIT_APPROVAL` (`approved_for_training: false`).

---

## 2. V17.0.5 – V17.0.8 Hardening & Regression Tests Added

1. [tests/test_v17_inference_and_gradcam_smoke.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_inference_and_gradcam_smoke.py): `0`-hook leak assertions, deterministic top-class + explicit-class Grad-CAM contracts, `test_upload_validation_and_batch_predict_guards` (`400` invalid magic bytes, `413` >15MB, mixed `/batch-predict`, `MAX_BATCH_FILES=16`), and `test_gradcam_plusplus_alpha_overlay_invalid_class_and_concurrency` (`400` on invalid `target_class`/`method`, omitted `target_class` -> top predicted class, `gradcam++` RGBA transparent overlay on `320x240`, `quality_status`, and multi-threaded concurrent `/predict` + `/explain` under `MODEL_EXECUTION_LOCK`).
2. [tests/test_v17_security_and_champion.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_security_and_champion.py): `test_admin_jobs_rbac_and_model_info_integrity` (`401`/`403`/`404`/`200` RBAC + `verify_checkpoint_integrity`) and `test_all_backend_routes_resolve_true_repo_root_and_unique_registry_ids` (asserts all 8 backend route/service modules resolve true repo root + unique registry `model_id`s + `None` metrics/config resilience).
3. [tests/test_v17_data_authenticity.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_data_authenticity.py): `test_v17_governance_status_and_evaluation_unknown_run_id`, `test_v17_governance_status_real_nested_schema_and_clean_candidate`, and `test_v17_governance_status_missing_malformed_and_stale_artifacts`.
4. [tests/test_v17_audit_regressions.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_audit_regressions.py) *(10 new tests)* + [tests/test_config.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_config.py) *(1 new test)*: covers `last_checkpoint.pt` pre-write protection, `FocalLoss` unweighted `p_t` + buffer registration, tie-adjusted `compute_ovr_roc_auc` + `None` single-class + positive `TemperatureScaler`, Grad-CAM++ negative-activation stability + transformer attention `.detach()` & dynamic `pos_embed`, `/batch-predict` exact input index order + HTTP `503` propagation, `/evaluation?run_id=` path-traversal `400` rejection + valid isolated run lookup, non-ASCII Bearer token `401` + corrupt `users.json` non-wipe + admin `501`, `/dataset/explorer` NaN/age handling + `403` containment, `/admin/dataset/status` `missing_files`/`corrupt_files`/malformed counters + `validated_at`, and `/system/monitoring` + security headers.

---

## 3. Recorded V17.0.8 Host Validation Evidence (`2026-12-08`)

- **Host Environment:** Windows (`win32`), Python `3.11.3`, PyTorch `2.15.0+cpu` (`CUDA: False`), `pytest 9.2.0`, Vite `6.4.5`.
- **Targeted Grad-CAM & Audit Regression Run:** `14 passed in 10.92s` (`0` failures, `0` warnings) across [test_v17_inference_and_gradcam_smoke.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_inference_and_gradcam_smoke.py) and [test_v17_audit_regressions.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/tests/test_v17_audit_regressions.py).
- **Full Verification Runner (`scripts/v17_verify_baseline.py --run-checks`):**
  - `[Trusted Hash Verification] Passed: True (18/18 matched)` (`artifacts/checkpoints/best_model.pt` & `last_checkpoint.pt` SHA-256 `88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`)
  - `[Pytest] Passed: True` (`89/89` tests)
  - `[Frontend Build] Passed: True` (`tsc -b && vite build`, `0` TypeScript errors)

## 4. Re-Verification Commands (Windows PowerShell)

Run sequentially in PowerShell from `c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI`:

```powershell
# 1. Targeted V17 regression, path-root, XAI concurrency, security & authenticity suites
.\.venv\Scripts\python.exe -m pytest tests/test_v17_audit_regressions.py tests/test_v17_inference_and_gradcam_smoke.py tests/test_v17_security_and_champion.py tests/test_v17_data_authenticity.py -v

# 2. Complete backend/ML pytest suite (89/89 passed)
.\.venv\Scripts\python.exe -m pytest -v

# 3. Frontend strict TypeScript check & production Vite build
cd frontend
npx tsc --noEmit
npm run build
cd ..

# 4. Verify all 18 trusted V16 baseline hashes remain intact and run full checks
.\.venv\Scripts\python.exe scripts/v17_verify_baseline.py --run-checks
```
