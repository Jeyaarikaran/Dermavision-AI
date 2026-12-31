# DermaVision AI V17 — Risk Register

> **Created:** 2026-12-02  
> **Scope:** Phase 0 Baseline & V17 Upgrade Lifecycle (V17.0 – V17.8)  
> **Classification:** Clinical/Safety, Data Governance, Modeling/Generalization, Security/Privacy, Hardware/MLOps, Validation/Harness

---

## Risk Matrix Summary

| Risk ID | Category | Title | Severity | Likelihood | V17.0 Mitigation Status | Linked Root Cause(s) |
|---|---|---|:---:|:---:|---|---|
| `V17-RSK-001` | Clinical / Safety | High Melanoma False-Negative Rate (`67.01%` missed) | **P0** | High | Open (Scheduled V17.1) | `V17-RC001` |
| `V17-RSK-002` | Clinical / Safety | Confident Predictions on Non-Dermoscopic / OOD Inputs | **P1** | High | Open (Scheduled V17.4) | `V17-RC010` |
| `V17-RSK-003` | Clinical / Safety | False Certainty from Uncalibrated Softmax & `NaN%` UI Drift | **P1** | High | UI/API fakes removed (V17.0 Stage C, pending local check); Calibration V17.4 | `V17-RC005`, `V17-RC007`, `V17-RC010` |
| `V17-RSK-004` | Modeling / Generalization | Overfitting & Class-Precision Collapse Under Re-Weighting | **P1** | Medium | Open (Scheduled V17.1) | `V17-RC001`, `V17-RC006` |
| `V17-RSK-005` | Modeling / Generalization | Overwriting Protected V16 Champion Checkpoint | **P0** | High | Mitigated in V17.0 Stage A/B (pending local verification) | `V17-RC003`, `V17-RC004`, `V17-RC014` |
| `V17-RSK-006` | Modeling / Generalization | Silent Substitution of Untrained ImageNet Weights | **P1** | Medium | Mitigated in V17.0 Stage C (`efficientnet.py` + `/ready`, pending local verification) | `V17-RC013` |
| `V17-RSK-007` | Data Governance | Undetected Cross-Split / Cross-Dataset Patient Leakage & Unconfirmed Perceptual Flood | **P1** | High | V17.0.2 host audit completed (`24,895` scanned, `0` real lesion leaks, `197` `akiec`/`SCC` overlaps, `12` BCN20000 aperture conflict false positives, `236` cross-split unresolved); V17.0.3 aperture-aware Level C, clean candidate builder (`PENDING_EXPLICIT_APPROVAL`), & Gate 7 versioned checks implemented (`IMPLEMENTED_NOT_VALIDATED`); `24,895` missing `patient_id` & `2,083` singletons disclosed | `V17-RC009` |
| `V17-RSK-008` | Data Governance | Corrupting V17 Evaluation by Repeatedly Tuning on `unified_test.csv` | **P1** | Medium | Guarded by policy, `preserve_eval_partitions=True` in `v17_proposed`, & `ExternalCohortAuditor` (V17.0 / V17.7) | `V17-RC022` |
| `V17-RSK-009` | Security / Privacy | Authentication Bypass & Unauthenticated Registry Mutation | **P0** | High | Mitigated in V17.0 Stage B (scrypt, signed tokens, RBAC, localhost bind; passed in V17.0.2 pytest run) | `V17-RC002`, `V17-RC003` |
| `V17-RSK-010` | Security / Privacy | Upload DoS (Decompression Bombs / Unbounded Batch) & Path Traversal | **P1** | High | Path traversal fixed in V17.0 Stage B; Upload hardening in V17.6 | `V17-RC011`, `V17-RC015` |
| `V17-RSK-011` | Security / Privacy | Host Path Exposure & Unsafe Pickle `torch.load` | **P2** | Medium | Relative paths + SHA-256 checkpoint verification implemented in V17.0 Stage B (passed in V17.0.2 pytest run) | `V17-RC014`, `V17-RC020` |
| `V17-RSK-012` | Hardware / MLOps | CPU-Only Training Bottleneck (~6.4h/run) & Missing `sklearn`/`timm` | **P2** | High | Open (Pure-NumPy fallbacks implemented in Stage D; training blocked by Gate 7 until `v17_clean_candidate/` is validated & approved) | `V17-RC021` |
| `V17-RSK-013` | Hardware / MLOps | Grad-CAM Hook Memory Leak & Misaligned Coords in Long API Sessions | **P1** | Medium | Open (Scheduled V17.5; CPU Grad-CAM smoke test passed in V17.0.2 pytest run) | `V17-RC012` |
| `V17-RSK-014` | Validation / Harness | Sandbox Shell Execution Block & Verification Gate Discipline | **P2** | High | V17.0.2 host run had `2` failed tests (`V17-FIX017`, `V17-FIX018`) + `1` warning (`V17-FIX019`); all three repaired in V17.0.3 (`IMPLEMENTED_NOT_VALIDATED`, awaiting host execution of [V17_TRAINING_READINESS_REPORT.md](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_TRAINING_READINESS_REPORT.md) commands) | `V17-RC021`, `V17-RC025` |

---

## Detailed Risk Entries

### 1. Clinical & Patient-Safety Risks

#### `V17-RSK-001` — High Melanoma False-Negative Rate (`32.99%` Recall)
- **Severity / Likelihood:** P0 / High
- **Linked Root Causes:** `V17-RC001`
- **Impact:** 455/679 test melanomas were misclassified (300 as benign `nv`, 110 as `bkl`). Any researcher misinterpreting raw argmax output could draw dangerously false benign conclusions.
- **Mitigation:** Implement cost-sensitive/focal/multi-task melanoma optimization (Phase 4), validation-derived Melanoma Alert threshold engine independent of argmax, and clear UI/CLI warnings that low melanoma probability is not proof of benign status.
- **Detection Trigger:** Any challenger checkpoint showing `mel` recall `< 0.70` or `bcc` recall regression `< 0.75` on `unified_val.csv`.
- **Rollback / Contingency:** Retain V16 baseline as reference while visibly flagging low melanoma sensitivity; do not promote challengers failing melanoma safety gates.

#### `V17-RSK-002` — Confident Predictions on Out-of-Distribution / Non-Dermoscopic Images
- **Severity / Likelihood:** P1 / High
- **Linked Root Causes:** `V17-RC010`
- **Impact:** Standard smartphone photos, blurry frames, or non-skin images receive confident softmax predictions over the 7 dermoscopic classes.
- **Mitigation:** Implement Image Quality Gate + OOD/Uncertainty abstention layer (Phase 6) outputting explicit decision states (`UNSUPPORTED_INPUT`, `IMAGE_QUALITY_INSUFFICIENT`, `LOW_CONFIDENCE`, `SPECIALIST_REVIEW_REQUIRED`).
- **Detection Trigger:** Low sharpness/contrast, blank variance, or high predictive entropy / embedding distance above validation-calibrated thresholds.
- **Rollback / Contingency:** Force `LOW_CONFIDENCE` or abstention flag rather than returning unflagged high-risk diagnoses.

#### `V17-RSK-003` — False Certainty from Uncalibrated Probabilities, Fabricated Fallback Metrics & `NaN%` UI
- **Severity / Likelihood:** P1 / High
- **Linked Root Causes:** `V17-RC005`, `V17-RC007`, `V17-RC010`
- **Impact:** Live `EvaluationScreen` renders `NaN%` for BCC/MEL metrics due to `p`/`r` key mismatch, while `experiments.py` injects hardcoded `0.95` ROC-AUC and `0.035` ECE and `TrainingScreen` shows `0.838` F1.
- **Mitigation:** Remove all fabricated fallback metrics in Phase 1, fix UI schema contracts, and fit/verify temperature scaling strictly on `unified_val.csv` in Phase 6.
- **Detection Trigger:** CI grep test detecting forbidden fallback constants or `NaN` in rendered components.
- **Rollback / Contingency:** Return `null` / `"UNCOMPUTED"` cleanly when calibration artifacts are absent.

---

### 2. Modeling & Generalization Risks

#### `V17-RSK-004` — Overfitting & Class-Precision Collapse Under Loss Re-Weighting
- **Severity / Likelihood:** P1 / Medium
- **Linked Root Causes:** `V17-RC001`, `V17-RC006`
- **Impact:** V16 overfit after Epoch 6 (`val_loss` doubled `0.80 -> 1.52`); aggressive oversampling + class weights simultaneously can cause precision collapse (`nv -> mel` false alarms).
- **Mitigation:** Avoid stacking aggressive oversampling with heavy class weights without measuring effective distribution; apply warmup, lower backbone/head LRs, dropout `0.3`, label smoothing, and track `val_macro_f1` + `mel` PR-AUC + `nv` specificity together.
- **Detection Trigger:** `train_acc - val_acc > 0.15`, rising `val_loss` over 3 consecutive epochs, or `mel` precision `< 0.40`.
- **Rollback / Contingency:** Early stopping restores best validation checkpoint; revert to balanced loss configuration.

#### `V17-RSK-005` — Overwriting Protected V16 Champion Checkpoint
- **Severity / Likelihood:** P0 / High
- **Linked Root Causes:** `V17-RC003`, `V17-RC004`, `V17-RC014`
- **Impact:** Running `train_full.py`, resuming a run with `best_val_f1=0.0` reset, or calling `/models/registry/activate` overwrites `artifacts/checkpoints/best_model.pt` destructively.
- **Mitigation:** Snapshot V16 `best_model.pt` into `artifacts/model_registry/v16_champion/` before any Phase 1+ training edits; isolate all new runs under `artifacts/training_runs/<exp_id>/`; restore `best_val_f1` on resume; protect registry promotion with multi-gate verification + rollback.
- **Detection Trigger:** Any hash mismatch of archived V16 `best_model.pt` or direct write into root champion path outside Promotion Service.
- **Rollback / Contingency:** Restore byte-identical V16 champion from `artifacts/model_registry/v16_champion/` via rollback CLI/API.

#### `V17-RSK-006` — Silent Substitution of Untrained ImageNet Weights or Broken `/health`
- **Severity / Likelihood:** P1 / Medium
- **Linked Root Causes:** `V17-RC013`
- **Impact:** Failed pretrained download in `efficientnet.py` silently creates random weights; `/health` reports `model_loaded: True` even when no checkpoint exists.
- **Mitigation:** Fail loudly on download failure when `pretrained=True`, split `/health` vs `/ready`, and surface HTTP 503 whenever active checkpoint is missing or unreadable.
- **Detection Trigger:** Missing/corrupt checkpoint test fixture triggers HTTP 503 on `/ready` and `/predict`.
- **Rollback / Contingency:** Block inference traffic until valid SHA-256-verified checkpoint is mounted.

---

### 3. Data Governance & Validation Leakage Risks

#### `V17-RSK-007` — Undetected Near-Duplicate & Synthetic-Singleton Leakage
- **Severity / Likelihood:** P1 / High
- **Linked Root Causes:** `V17-RC009`
- **Impact:** 8×8 `aHash` generated 467,294 cross-split false matches masking genuine near-duplicates; Gate 5 hashes only 500 sampled rows; 47 within-split exact duplicates remain; 2,083 ISIC images lack authentic `lesion_id` metadata.
- **Mitigation:** Implement center-cropped DCT pHash/dHash + CNN embedding similarity, full-dataset SHA-256 caching in manifest governance, deduplicate within-split exact copies where documented, and explicitly disclose synthetic-singleton limitations.
- **Detection Trigger:** Cross-split embedding similarity > validation threshold or Gate 5 collision across 100% of manifest rows.
- **Rollback / Contingency:** Quarantine colliding pairs into `quarantined_records.csv` and regenerate splits before challenger training.

#### `V17-RSK-008` — Test Cohort Contamination from Iterative Optimization (`unified_test.csv`)
- **Severity / Likelihood:** P1 / Medium
- **Linked Root Causes:** `V17-RC022`
- **Impact:** Because `unified_test.csv` V16 metrics informed V17 optimization goals, repeatedly selecting models/thresholds against it leaks test signal.
- **Mitigation:** Freeze `unified_test.csv` strictly as a historical benchmark only after validation selection, and establish an independent external validation module (`PH2`, `ISIC 2020`, `DDI` audit protocol) evaluated once per candidate release.
- **Detection Trigger:** Any training, calibration, or threshold script referencing `unified_test.csv`.
- **Rollback / Contingency:** Reject challenger promotion and mark final external validation `PENDING_EXTERNAL_DATA` if independent cohort is not yet supplied.

---

### 4. Security & Privacy Risks

#### `V17-RSK-009` — Authentication Bypass & Unauthenticated Registry Mutation
- **Severity / Likelihood:** P0 / High
- **Linked Root Causes:** `V17-RC002`, `V17-RC003`
- **Impact:** Static bearer string, auto-logged-in `defaultUser`, client-exposed demo password, and unauthenticated checkpoint activation allow arbitrary state tampering over LAN (`--host 0.0.0.0`).
- **Mitigation:** Implement salted password hashing, signed expiring session tokens, FastAPI RBAC guards (`admin` / `researcher`), and restrict CORS origins to `settings.CORS_ORIGINS`.
- **Detection Trigger:** Security integration test accessing admin/registry endpoints without valid signed `admin` token.
- **Rollback / Contingency:** Bind servers strictly to `127.0.0.1` until RBAC auth gates pass full test suite.

#### `V17-RSK-010` — File Upload DoS, Path Traversal & Metadata Retention
- **Severity / Likelihood:** P1 / High
- **Linked Root Causes:** `V17-RC011`, `V17-RC015`
- **Impact:** Missing file-size cap, missing magic-byte verification, missing `MAX_IMAGE_PIXELS` bomb guard, unvalidated `/batch-predict`, and glob wildcard injection in `/dataset/image/{image_id}`.
- **Mitigation:** Enforce strict regex IDs (`^[A-Za-z0-9_-]+$`), byte size & pixel limits, magic-byte sniffing, EXIF stripping, batch validation parity, and rate limiting.
- **Detection Trigger:** Security test suite sending `../`, `*`, oversized payload, or fake `.jpg` text files.
- **Rollback / Contingency:** Reject unvalidated uploads with HTTP 400/413/415 before PIL decoding.

#### `V17-RSK-011` — Internal Filesystem Path Exposure & Unsafe Deserialization
- **Severity / Likelihood:** P2 / Medium
- **Linked Root Causes:** `V17-RC014`, `V17-RC020`
- **Impact:** Absolute host paths exposed via `/models/registry` and HTTP 503 messages; arbitrary pickle deserialization risk in unverified `torch.load` calls.
- **Mitigation:** Return relative artifact paths only, sanitize production error handlers, and verify checkpoint SHA-256 digests against registry before loading.
- **Detection Trigger:** Response payload scanner finding `C:\` or `/Users/`, or mismatched SHA-256 on load.
- **Rollback / Contingency:** Refuse loading untrusted `.pt` files and log security audit event.

---

### 5. Hardware, Runtime & MLOps Risks

#### `V17-RSK-012` — CPU-Only Training Bottleneck & Missing Optional Scientific Dependencies
- **Severity / Likelihood:** P2 / High
- **Linked Root Causes:** `V17-RC021`
- **Impact:** Local `.venv` runs `torch 2.15.0+cpu` (~6.4h per 13-epoch run) and lacks `scikit-learn`, `scipy`, and `timm`. Installing CUDA/drivers cannot be done silently inside the repo.
- **Mitigation:** Implement pure-NumPy/PyTorch fallbacks for all V17 metrics/samplers/backbones (`torchvision` native models), provide `--smoke-test` validation, pin dependencies cleanly, and document local CUDA / Colab / Kaggle workflows.
- **Detection Trigger:** Import failure on clean `.venv` or CPU training initiated without smoke-test confirmation.
- **Rollback / Contingency:** Restrict local verification to smoke tests (`--epochs 1 --max-batches 5`) and export reproducible GPU runbooks.

#### `V17-RSK-013` — Grad-CAM Hook Leak & Misaligned Spatial Coordinates
- **Severity / Likelihood:** P1 / Medium
- **Linked Root Causes:** `V17-RC012`
- **Impact:** Unremoved PyTorch forward/backward hooks accumulate across `/explain` requests; non-224×224 pixel coordinates render crosshairs off-center when divided by `224`.
- **Mitigation:** Remove hooks in `try/finally`, remove `retain_graph=True`, compute normalized `[0..1]` hotspot coordinates, and separate raw heatmap from blended overlay.
- **Detection Trigger:** Unit test asserting `len(target_layer._forward_hooks) == 0` and exact normalized coordinate projection on `600x450` images.
- **Rollback / Contingency:** Reset predictor/model hooks on error or disable multi-method XAI fallback cleanly.

#### `V17-RSK-014` — Sandbox Shell Restriction & Minimal Automated Test Coverage
- **Severity / Likelihood:** P2 / High
- **Linked Root Causes:** `V17-RC021`, `V17-RC025`
- **Impact:** Only 13 integrity tests exist today; furthermore, automated shell execution (`run_command`) is blocked in the current sandbox (`powershell` not found in PATH), preventing in-sandbox `pytest`, `npm run build`, and binary hashing.
- **Mitigation:** Build comprehensive `pytest` + frontend test suites alongside clear copy-paste local PowerShell verification commands after every phase, and never mark unexecuted tests as passed.
- **Detection Trigger:** Any phase report lacking local command verification evidence.
- **Rollback / Contingency:** Mark phases `IMPLEMENTED_NOT_VALIDATED` or `PARTIALLY_COMPLETE` until user executes local test commands and confirms outputs.
