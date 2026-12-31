# DermaVision AI V17 — Phase 0 Complete Read-Only Repository Audit

> **Audit Date:** 2026-12-02  
> **Baseline Version:** DermaVision AI V16 (Git `main` @ `6e306ae4f18944fa9824cd8de50081e1aabeb7b9`)  
> **Target Version:** DermaVision AI V17 (*S4 — Advanced Research, Reliable AI & Independent Validation*)  
> **Audit Mode:** Strictly Read-Only (zero modifications to existing code, manifests, weights, or datasets)

---

## 1. Audit Scope & Execution Constraints

This audit inspected the complete DermaVision AI repository across configurations (`configs/`), raw/processed metadata and manifests (`data/`), core deep learning modules (`src/dermavision/`), FastAPI backend (`backend/`), React + TypeScript frontend (`frontend/`), CLI & utility scripts (`scripts/`), checkpoints and reports (`artifacts/`), tests (`tests/`), and documentation (`docs/`).

**Environment & Sandbox Constraint Disclosure:**  
Shell command execution (`run_command`) failed in this sandbox environment with:
`exec: "c:\\IMPLEMENTAION LEVEL OF WORK\\Dermavision AI\\powershell": executable file not found in %PATH%`.  
Accordingly, all findings below are derived from **direct filesystem inspection** of source files, JSON/CSV artifacts, `.git` refs, `.venv` metadata/package files, and user-provided runtime telemetry screenshots. No command outputs, test executions, working-tree statuses, or binary checkpoint hashes were fabricated. Local PowerShell verification of `best_model.pt` SHA-256 and `git status` is explicitly marked pending.

---

## 2. Independent Verification of V16 Baseline Claims

| Baseline Claim | Verification Source Inspected | Status | Notes / Discrepancies |
|---|---|:-:|---|
| Python `3.11.3` (`.venv`) | `.venv/pyvenv.cfg:1-5` | **CONFIRMED** | Base home: `C:\ProgramData\anaconda3` |
| PyTorch `2.15.0+cpu`, CUDA unavailable | `.venv/Lib/site-packages/torch/version.py:1-10`, System Telemetry screenshot | **CONFIRMED** | `cuda = None`, `torchvision = 0.29.2+cpu` |
| Missing `scikit-learn`, `scipy`, `timm` | Direct `.venv/Lib/site-packages/` check | **CONFIRMED** | Files absent from `.venv`; `requirements.txt` omits `scikit-learn` & unpinned |
| Runtime OS Windows 10, 12 CPU cores | System Telemetry screenshot | **CONFIRMED** | UI `ProfileScreen.tsx:94` mislabels `(Windows 11)` |
| Canonical 7-class mapping | `configs/data.yaml:33-49`, `src/dermavision/data/integrity.py:27-28`, `checkpoint.py:20-22` | **CONFIRMED** | Strict index mapping is alphabetical: `akiec:0, bcc:1, bkl:2, df:3, mel:4, nv:5, vasc:6` (prompt Section 2 listed classes by frequency, not index order) |
| Champion checkpoint & training regime | `artifacts/training_history.json:1-111`, `artifacts/evaluation_results.json:1-126` | **CONFIRMED** | `efficientnet_b0` (`baseline`), `full_finetune`, 4,016,515 params, 13 epochs completed, best Epoch 6 (`val_macro_f1: 0.6275`, `val_overall_acc: 0.7604`, `val_balanced_acc: 0.6441`, `23,191.6s` ≈ `6.44h`) |
| Dataset splits `24,895` (`17,423 / 3,731 / 3,741` + `633` quarantined) | `data/processed/reports/unified_manifest_summary.json:1-116`, `artifacts/reports/duplicate_report.json:1-12` | **CONFIRMED** | Manifest SHA-256 hashes recorded in `V17_BASELINE_SNAPSHOT.json` |
| Test evaluation metrics (`3,741` images) | `artifacts/evaluation_results.json:8-125` | **CONFIRMED** | `Acc: 0.7378`, `Bal Acc: 0.6479`, `Macro Prec: 0.6339`, `Macro Rec: 0.6479`, `Macro F1: 0.6271`, `BCC rec: 0.7435`, `BCC prec: 0.8263`, `MEL rec: 0.3299` (455 FN: 300→`nv`, 110→`bkl`), `BCC→BKL: 21/499 (4.21%)` |
| Champion SHA-256 & `git status` | `artifacts/checkpoints/best_model.pt`, `.git/refs/heads/main` | **PENDING** | HEAD commit `6e306ae4f18944fa9824cd8de50081e1aabeb7b9` confirmed; binary SHA-256 & `git status` require local terminal execution |

### Documented Discrepancies Found in Existing Files
1. **Discrepancy 1 (Class Distribution Fallback Drift):** `frontend/src/screens/DashboardScreen.tsx:105-113` and `frontend/src/screens/DatasetManagerScreen.tsx:103-111` hardcode fallback totals (`nv: 12875, mel: 4522, akiec: 1072, vasc: 240`), whereas the verified canonical totals across `unified_{train,val,test}.csv` in `unified_manifest_summary.json:72-100` are `nv: 12872, mel: 4520, bcc: 3323, bkl: 2624, akiec: 1064, vasc: 253, df: 239` (sum = `24,895`). Note also that `12875+4522+3323+2624+1072+239+240 = 24895` masks individual class drift caused by mixing pre- and post-quarantine numbers.
2. **Discrepancy 2 (Training Loss & Weight Decay Misreporting):** `docs/model-card.md:54,56` and `frontend/src/screens/DashboardScreen.tsx:213` state V16 trained with "focal loss" and `weight_decay = 1e-4`, whereas `scripts/train_full.py:217,222` defaults to `--loss cross_entropy` (weighted `CrossEntropyLoss`) and `--weight-decay 1e-2`.
3. **Discrepancy 3 (Stale Multi-Dataset Audit JSON):** `data/processed/reports/dataset_audit_ham10000_isic2019.json:1-72` (timestamp `2026-11-03T11:36:59`) reflects pre-reconciliation counts (`24,900` total, `17,427` train, `3,742` test, `628` quarantined) and mismatches schema keys expected by `backend/app/api/routes/admin.py:129-131`.
4. **Discrepancy 4 (Collapsed Historical Report):** `artifacts/reports/metrics.json:1-154` (1,509 samples, `T=1.18`, `overall_accuracy: 0.11`, predicting 100% `bkl`) is a pre-V16 collapsed-model artifact still used as a live fallback in `backend/app/api/routes/experiments.py:66-90,130-155`.

---

## 3. Repository Architecture Inventory

- **`configs/`**: `data.yaml`, `model.yaml`, `train.yaml` (Pydantic-validated in `src/dermavision/config.py`). Note `model.yaml:3` specifies `variant: "baseline"`, `dropout_rate: 0.2`, `freeze_backbone: false`.
- **`src/dermavision/`**: Core package (`cli.py`, `config.py`, `logging_config.py`, `reproducibility.py`), `data/` (`integrity.py`, `multidataset.py`, `dataset.py`, `transforms.py`), `models/` (`__init__.py`, `efficientnet.py`, `cbam.py`, `transformer.py`, `gradcam.py`), `engine/` (`trainer.py`, `checkpoint.py`, `callbacks.py`), `evaluation/` (`metrics.py`, `calibration.py`, `confusion_matrix.py`), `inference/` (`predictor.py`).
- **`backend/app/`**: FastAPI `main.py`, `core/config.py`, `schemas/prediction.py`, `services/` (`inference_service.py`, `explain_service.py`, `image_validation.py`), and `api/routes/` (`health.py`, `auth.py`, `predict.py`, `batch_predict.py`, `explain.py`, `model_info.py`, `experiments.py`, `admin.py`, `registry.py`, `dataset_explorer.py`, `system.py`).
- **`frontend/src/`**: React 18 + Vite 6 + TypeScript 5.7 UI (`App.tsx`, `api/client.ts`, `types.ts`, `components/Layout.tsx`, and 15 screens under `screens/`).
- **`scripts/`**: `train_full.py`, `evaluate.py`, `predict.py`, `detect_duplicates.py`, `resolve_manifest_anomalies.py`, `cleanup_audit.py`, `diagnose_torch.py`, plus legacy `train_classifier_head.py` and `init_checkpoint.py`.
- **`tests/`**: `test_manifest_integrity.py` (13 manifest integrity & duplicate tests only).
- **`data/manifests/`**: Canonical `unified_train.csv`, `unified_val.csv`, `unified_test.csv`, `unified_split_manifest.csv`, `quarantined_records.csv`, plus preserved read-only legacy manifests (`split_manifest.csv`, `split_manifest.json`, `train.csv`, `val.csv`, `test.csv`).
- **`artifacts/`**: `checkpoints/best_model.pt` (V16 champion), `training_history.json`, `evaluation_results.json`, `confusion_matrix.csv`, `reports/duplicate_report.json`, and stale `reports/metrics.json`.

---

## 4. Master Root Cause Catalog (`V17-RC001` – `V17-RC025`)

### P0 — Critical Findings

#### `V17-RC001` — Melanoma Recall Deficit (`32.99%`) & High Malignant-to-Benign Misclassification
- **Affected File(s) & Line Numbers:** `artifacts/evaluation_results.json:40-45,97-105`; `scripts/train_full.py:222,359,398-405`; `src/dermavision/engine/trainer.py:55-73,198`
- **Observed Behavior:** On 679 unseen test melanoma images, the V16 model recalls only 224 (**32.99%**), misclassifying **455 melanomas**—including **300 as benign `nv`** and **110 as `bkl`**. `akiec` recall is also low (**41.61%**).
- **Root Cause:** `train_full.py` defaulted to unweighted loss dynamics relative to clinical risk (uniform `N/(C*Nc)` inverse weighting normalized to mean 1.0 under standard CE, without focal/cost-sensitive emphasis or threshold calibration), combined with strong majority `nv` dominance (9,010 train samples vs 3,163 `mel`) and post-Epoch-6 overfitting.
- **Impact:** Unacceptable malignant false-negative profile (`>67%` missed melanomas in test evaluation), creating severe clinical research risk if misinterpreted.
- **Recommended Fix:** Implement configurable loss functions (Focal, Class-Balanced CE/Focal, Cost-Sensitive malignant weighting, Multi-Task mel-vs-non-mel head), controlled sampling experiments, overfitting regularization, false-negative slice analysis, and a validation-derived Melanoma Alert Engine separate from 7-class argmax.
- **Dependency Risks:** Aggressive minority weighting can collapse `mel` precision or `nv` specificity if thresholds are not co-tuned on `unified_val.csv`.
- **Validation Method:** Compare `mel` recall, `mel` precision, `bcc` recall, PR-AUC, and macro-F1 on `unified_val.csv` before locked `unified_test.csv` evaluation.

#### `V17-RC002` — Authentication Bypass, Hardcoded Static Token & Client-Side Default Credentials
- **Affected File(s) & Line Numbers:** `backend/app/api/routes/auth.py:11-49`; `frontend/src/App.tsx:84-87`; `frontend/src/screens/LoginScreen.tsx:11-12,39-43`
- **Observed Behavior:** (1) `auth.py:32-45` accepts *any* email and *any* password $\ge 4$ chars and always returns the same hardcoded bearer string `"token_dv_secure_session_research_tier"`. (2) `App.tsx:86` unconditionally sets `defaultUser` regardless of token presence (`token ? defaultUser : defaultUser`). (3) `LoginScreen.tsx:11-12` embeds default credentials (`Research#2026`) in client JS. (4) No route enforces authorization dependencies (`Depends(...)`).
- **Root Cause:** Prototype placeholder authentication shipped without password hashing, token signing/expiry, or FastAPI RBAC middleware.
- **Impact:** Any network user on `--host 0.0.0.0` (Vite) or LAN can invoke administrative endpoints, registry mutation, and dataset inspection unauthenticated.
- **Recommended Fix:** Implement salted password hashing, expiring signed session tokens (or HMAC JWT), RBAC role dependencies (`admin` vs `researcher`) protecting admin/registry mutation routes, and remove hardcoded client passwords.
- **Dependency Risks:** Existing frontend clients without tokens must handle HTTP 401 cleanly or authenticate via a documented development login flow.
- **Validation Method:** Automated API integration tests verifying 401/403 on unauthenticated/low-privilege admin & registry mutations and valid token expiration handling.

#### `V17-RC003` — Unauthenticated Path Traversal & Unchecked Overwrite of Champion Checkpoint
- **Affected File(s) & Line Numbers:** `backend/app/api/routes/registry.py:79-94`
- **Observed Behavior:** `POST /api/v1/models/registry/activate` takes an arbitrary `filename` string, constructs `CHECKPOINTS_DIR / filename` without path sanitization or `resolve()` containment check, and copies it directly over `artifacts/checkpoints/best_model.pt` without authentication, hash verification, or architecture/validation gates.
- **Root Cause:** Direct `Path / user_input` concatenation and destructive `shutil.copyfile(..., best_target)` without RBAC or safety checks.
- **Impact:** Arbitrary file overwrite/read oracle via path traversal (`../../...`), plus silent replacement of the V16 champion checkpoint with unverified or corrupted weights.
- **Recommended Fix:** Require admin RBAC authorization, strictly validate filename against `[a-zA-Z0-9._-]+` and `target.resolve().parent == CHECKPOINTS_DIR.resolve()`, validate checkpoint integrity & metadata schema, enforce champion-challenger promotion gates, and preserve versioned backups + audit trail instead of destructive overwrite.
- **Dependency Risks:** Must maintain backward-compatible response structure for `RegistryScreen.tsx` while tightening validation.
- **Validation Method:** Security unit test attempting `../` path traversal and corrupted `.pt` activation (expect HTTP 400/403/422) plus safe promotion & rollback test.

#### `V17-RC004` — `train_full.py` & `CheckpointManager` Directly Overwrite Active Champion Checkpoint
- **Affected File(s) & Line Numbers:** `scripts/train_full.py:409-410,513`; `src/dermavision/engine/checkpoint.py:33-34,85-92`
- **Observed Behavior:** Every execution of `train_full.py` writes directly to `artifacts/checkpoints/best_model.pt`, `artifacts/checkpoints/last_checkpoint.pt`, and `artifacts/training_history.json`, destroying the V16 champion and its history if a challenger run is started.
- **Root Cause:** Single shared checkpoint directory and static filenames with no experiment/run scoping.
- **Impact:** Violates V17 rule prohibiting overwriting the V16 champion checkpoint or losing provenance of earlier runs.
- **Recommended Fix:** Scope each training run to `artifacts/training_runs/<exp_id>_<run_id>/checkpoints/` and archive/pin V16 `best_model.pt` under `artifacts/model_registry/` as protected immutable baseline; promote challengers only via explicit verified promotion workflow.
- **Dependency Risks:** Inference and registry services must resolve the registered active champion pointer cleanly while defaulting gracefully to V16 `best_model.pt` until explicitly promoted.
- **Validation Method:** Smoke-test challenger training run and assert V16 `best_model.pt` SHA-256 and `artifacts/training_history.json` remain byte-identical.

#### `V17-RC005` — Fabricated Metrics Served by `/experiments` & `/evaluation`, Plus Obsolete Fallback `metrics.json`
- **Affected File(s) & Line Numbers:** `backend/app/api/routes/experiments.py:13-31,55-56,66-90,114-115,129-196`; `frontend/src/screens/ExperimentsScreen.tsx:41-120`; `artifacts/reports/metrics.json:1-154`
- **Observed Behavior:**
  - `experiments.py:55-56,114-115` hardcodes `"macro_roc_auc": 0.95` and `"expected_calibration_error": 0.035` inside real `evaluation_results.json` responses even though `evaluation_results.json` never computed ROC-AUC or ECE (`"test_samples": 3742` default typo too).
  - `experiments.py:13-31,129-196` and `ExperimentsScreen.tsx:41-120` contain `FALLBACK_EXPERIMENTS` and `defaultExperiments` with fabricated metrics (`0.884` accuracy, `0.838` F1, `0.881` melanoma sens, `0.971` ROC-AUC).
  - `experiments.py:66-90` falls back to stale `artifacts/reports/metrics.json` (the collapsed `0.11` accuracy model from early testing) if `evaluation_results.json` fails or is absent.
- **Root Cause:** Incomplete cleanup of V15/V16 prototype placeholders when wiring partial evaluation artifacts.
- **Impact:** Misleads researchers with fabricated calibration and ROC-AUC scores and stale collapsed experiment records.
- **Recommended Fix:** Remove `FALLBACK_EXPERIMENTS`, `defaultExperiments`, and hardcoded `0.95`/`0.035` values; return explicit `null`/unavailable fields for uncomputed metrics; serve real registered runs or `"No verified experiment results available."` when empty; archive obsolete `artifacts/reports/metrics.json`.
- **Dependency Risks:** Frontend screens must handle `null` metrics cleanly (`"—"`) rather than assuming numeric values.
- **Validation Method:** Unit test `/api/v1/experiments` and `/api/v1/evaluation` verifying exact match against JSON artifacts and zero hardcoded `0.838`/`0.884`/`0.95`/`0.035` constants.

---

### P1 — High Severity Findings

#### `V17-RC006` — Severe Overfitting After Epoch 6 (`train_acc 91.64%`, `val_loss` Rising `0.8007 -> 1.5211`)
- **Affected File(s) & Line Numbers:** `artifacts/training_history.json:20-64`; `scripts/train_full.py:215-217,370,388-392`; `src/dermavision/data/transforms.py:31-39`
- **Observed Behavior:** `train_loss` drops from `1.2139` to `0.1734` (`train_acc` `61.7% -> 91.6%`), while `val_loss` reaches its minimum at Epoch 3 (`0.8007`), rises to `0.9357` at Epoch 6, and climbs steadily to `1.5211` by Epoch 13, while `val_balanced_acc` degrades from `0.6441` (Epoch 6) to `0.5930` (Epoch 13).
- **Root Cause:** High head LR (`5e-4`), insufficient regularization (`dropout=0.2`, no label smoothing/mixup/weight-decay sweep), and mild augmentations (missing conservative scale/crop/contrast normalization or warmup).
- **Impact:** Poor generalization to unseen melanoma and akiec lesions despite high training accuracy.
- **Recommended Fix:** Introduce LR warmup, lower differential LR (`3e-5` backbone / `3e-4` head), higher dropout (`0.3`), label smoothing experiments, and conservative dermoscopy-safe augmentations.
- **Dependency Risks:** Must preserve lesion colors/borders (no destructive hue shifts).
- **Validation Method:** Track train-vs-val loss gap and `val_balanced_acc` / `val_macro_f1` trajectory across smoke & controlled experiments.

#### `V17-RC007` — `EvaluationScreen.tsx` Property Name Mismatch Rendering `NaN%` & Disconnected `ReportsScreen.tsx`
- **Affected File(s) & Line Numbers:** `frontend/src/screens/EvaluationScreen.tsx:89-101,117-118,183-184,201-202` (vs `backend/app/api/routes/experiments.py:117` & `frontend/src/types.ts:142-147`); `frontend/src/screens/ReportsScreen.tsx:20-240`
- **Observed Behavior:**
  - In `EvaluationScreen.tsx:96-97`, `classRows` maps `apiClass.precision` / `apiClass.recall` cleanly, **however** lines `117-118` assign `bccData = data?.per_class_metrics?.bcc || defaultPerClass.bcc` (which returns `{ precision, recall, f1, support }` from the API, with no `.p` or `.r` properties), and lines `183-184` and `201-202` read `bccData.r`, `bccData.p`, `melData.p`, and `melData.r` — rendering **`NaN%`** whenever live API data is loaded!
  - `ReportsScreen.tsx` never calls `api.evaluation()` or `api.datasetStatus()`; all metrics and exports (`json`, `csv`, HTML report body) are static hardcoded strings.
- **Root Cause:** Incomplete type unification between `PerClassMetric` (`precision`/`recall`) and local `defaultPerClass` (`p`/`r`) plus un-wired `ReportsScreen`.
- **Impact:** Live Evaluation KPI cards for BCC Sensitivity and Melanoma Precision break with `NaN%` whenever connected to the running backend, and exported reports ignore updated runs.
- **Recommended Fix:** Standardize schema keys to `precision`/`recall` everywhere and bind `ReportsScreen.tsx` directly to backend `/api/v1/evaluation` and `/api/v1/reports/generate`.
- **Dependency Risks:** Ensure TypeScript `tsc -b` catches any remaining `p`/`r` property drift.
- **Validation Method:** `npm run build` (`tsc -b`) plus component/API integration verification against live `evaluation_results.json` payload.

#### `V17-RC008` — `TrainingScreen.tsx` Fabricated Telemetry, Fake Logs & `undefined` Job State
- **Affected File(s) & Line Numbers:** `frontend/src/screens/TrainingScreen.tsx:34-40,212-261,291`; `backend/app/api/routes/admin.py:156-207`
- **Observed Behavior:** Confirmed in the user's uploaded screenshot (`media_1793773971149_03b41433.jpg`): clicking Start Training invokes `POST /api/v1/admin/training/jobs`, which returns `{ status: "not_implemented", message: ... }` **without `job_id`**. `TrainingScreen.tsx` sets `activeJob` anyway, rendering `Job Telemetry: undefined`, `Progress: 3%`, `Epoch 1 / 30`, `Train Loss 0.2415`, `Val Macro-F1 0.838`, fake hardcoded startup logs referencing `(17,427 records)` and `Focal Loss`, and `new Date().toISOString()` on every render in line `291`. (Note: the uploaded screenshot shows `Status: COMPLETED` from an earlier UI build/session alongside `Job Telemetry: undefined`; current `TrainingScreen.tsx:213` renders `activeJob.status.toUpperCase()`, which would display `NOT_IMPLEMENTED` on live calls while still showing the stale `0.2415` and `0.838` defaults.)
- **Root Cause:** `TrainingScreen.tsx` expects a `TrainingJob` object with `job_id`, `epoch`, `train_loss`, `val_macro_f1`, while `admin.py` returns an unimplemented notice dict and `TrainingScreen.tsx` fills missing fields with hardcoded defaults (`'0.2415'`, `'0.838'`).
- **Impact:** Displays completely false training status and metrics to the user, directly violating V17 truth and telemetry rules.
- **Recommended Fix:** Remove all hardcoded fallbacks (`0.2415`, `0.838`, `17,427`), stop pretending CLI-only training started a live job, expose `GET /api/v1/training/history` from real `artifacts/training_history.json` & run logs, and clearly display CLI execution instructions alongside actual historical epochs.
- **Dependency Risks:** Preserve `GET /api/v1/admin/training/jobs/{job_id}` backward compatibility while adding `/api/v1/training/history`.
- **Validation Method:** Inspect live rendered `TrainingScreen.tsx` against both empty and populated backend responses and assert zero hardcoded numbers `0.2415` or `0.838`.

#### `V17-RC009` — Perceptual `aHash` False-Positive Explosion, Sampled Gate 5, Within-Split Exact Dupes & Synthetic Singletons
- **Affected File(s) & Line Numbers:** `artifacts/reports/duplicate_report.json:7-12,1238-1241,4245-4253`; `scripts/detect_duplicates.py:77-115`; `src/dermavision/data/integrity.py:290-308,400`; `scripts/train_full.py:284`
- **Observed Behavior:**
  1. `8x8 aHash` (`hamming_distance <= 6`) flagged **1,586,442** perceptual matches (**467,294** cross-split!), rendering near-duplicate human review unusable because circular dark dermoscope vignettes dominate mean luminance.
  2. `IntegrityGatekeeper.verify_no_cross_split_exact_duplicates` defaults to `sample_hash_size=500`, and `train_full.py:284` calls `max_image_check=200` — meaning Gate 4 and Gate 5 only inspect random subsets rather than the full 24,895-image corpus.
  3. **47 within-split exact SHA-256 duplicate groups** still remain inside `unified_train.csv` (weighting duplicated samples twice).
  4. **2,083 images** (`8.4%`) carry synthetic singleton IDs (`ISIC_SINGLE_*` / `HAM_SINGLE_*`), so patient/lesion independence across splits cannot be proven for those images, and HAM10000 images appear inside ISIC 2019 under different IDs or augmentations.
- **Root Cause:** Low-resolution global `aHash` without center-cropping or feature embeddings; performance-driven sampling in pre-flight checks; lack of within-split dedup policy and embedding-level cross-dataset matching.
- **Impact:** Latent near-duplicate and unverified-patient leakage risk between train, val, and test cohorts.
- **Recommended Fix:** Replace/augment `aHash` with center-cropped DCT pHash + dHash + pretrained CNN embedding cosine similarity, cache SHA-256 & perceptual hashes in the versioned governance manifest for 100% deterministic Gate 4/5 verification, explicitly report within-split duplicates and singleton limitations, and build an independent external test cohort.
- **Dependency Risks:** Computing CNN embeddings across 24,895 images on CPU takes meaningful runtime; batch & cache embeddings safely to disk.
- **Validation Method:** Automated tests on synthetic rotated/vignetted/cropped duplicates plus regenerated `duplicate_report` & `leakage_audit_report.md`.

#### `V17-RC010` — Uncalibrated Probabilities (`T=1.0`), Missing ECE/AUC in `evaluate.py` & Missing OOD/Abstention Engine
- **Affected File(s) & Line Numbers:** `artifacts/evaluation_results.json:6-15`; `scripts/evaluate.py:244-262,308-323`; `src/dermavision/evaluation/calibration.py:66-95`; `backend/app/services/inference_service.py:233-252`
- **Observed Behavior:** `TemperatureScaler` exists in `calibration.py` but is **never called** anywhere in training or evaluation; `best_model.pt` uses `T=1.0`. `scripts/evaluate.py` collects `all_probs` on line 244 and then discards them, calling basic `compute_metrics()` instead of `compute_full_evaluation_metrics()`, so ECE, Brier, MCE, ROC-AUC, and PR-AUC are never written to `evaluation_results.json`. `inference_service.py` accepts any valid RGB image (including non-skin photos or blank canvases) without OOD detection or structured research abstention states.
- **Root Cause:** Disconnected `calibration.py` / `metrics.py` utilities and missing OOD / quality gating in inference.
- **Impact:** Reported confidences are uncalibrated (and likely overconfident given `val_loss=0.94..1.52`), and non-dermoscopic inputs receive lesion diagnoses.
- **Recommended Fix:** Build post-hoc validation-only temperature fitting bound to checkpoint + val manifest hashes, compute ECE/MCE/Brier/NLL/reliability diagrams, add quality + OOD abstention gates, and expose 7 explicit research decision states (`PREDICTION_AVAILABLE`, `LOW_CONFIDENCE`, `SPECIALIST_REVIEW_REQUIRED`, `UNSUPPORTED_INPUT`, `IMAGE_QUALITY_INSUFFICIENT`, `MODEL_UNAVAILABLE`, `INFERENCE_FAILED`).
- **Dependency Risks:** Calibration file must fail validation if paired with a mismatched checkpoint SHA-256.
- **Validation Method:** Unit & integration tests measuring NLL/ECE improvement on validation/test logits and OOD rejection on non-skin test fixtures.

#### `V17-RC011` — Permissive CORS, Missing Upload Size/Pixel Limits, Missing Magic-Byte Check & Unvalidated Batch Route
- **Affected File(s) & Line Numbers:** `backend/app/main.py:43-49`; `backend/app/core/config.py:6-11`; `backend/app/services/image_validation.py:1-28`; `backend/app/api/routes/batch_predict.py:8-15`; `backend/app/services/inference_service.py:201-205`
- **Observed Behavior:**
  - `main.py:44-45` configures `allow_origins=["*"]` with `allow_credentials=True` (invalid/insecure CORS combination) while ignoring `settings.CORS_ORIGINS`.
  - `image_validation.py` checks only filename extension & HTTP `Content-Type` header (`application/octet-stream` allowed) — never enforces `UPLOAD_MAX_SIZE_MB`, magic-byte header verification, or `Image.MAX_IMAGE_PIXELS` decompression-bomb checks.
  - `batch_predict.py:8-15` bypasses `validate_image_upload` completely and imposes no max file count or total payload limit.
  - Uploaded PIL metadata (EXIF/IPTC) is not explicitly stripped before downstream processing/logging.
- **Root Cause:** Minimal prototype upload handler without defense-in-depth limits or batch parity.
- **Impact:** Vulnerable to memory exhaustion (huge uploads / PNG decompression bombs), spoofed MIME types, and unrestricted cross-origin requests.
- **Recommended Fix:** Enforce `settings.CORS_ORIGINS`, check byte size & max file count, verify actual image magic signatures (`JPEG/PNG/WEBP/BMP`), cap pixel count via `Image.MAX_IMAGE_PIXELS`, strip EXIF/metadata on decode, add rate limiting & security headers, and apply identical validation to `/batch-predict`.
- **Dependency Risks:** Must keep valid JPEG/PNG dermoscopy uploads (typically `<10 MB`) working seamlessly.
- **Validation Method:** Backend security tests sending oversized buffers, invalid magic bytes disguised as `.jpg`, high-pixel bombs, and unvalidated batch items.

#### `V17-RC012` — Grad-CAM Hook Memory Leak, Misaligned Hotspot Coordinates & Double-Blended Overlay
- **Affected File(s) & Line Numbers:** `src/dermavision/models/gradcam.py:49-50,74,135-149`; `backend/app/services/explain_service.py:42-48`; `frontend/src/screens/ExplainabilityScreen.tsx:153-201`
- **Observed Behavior:**
  1. `GradCAM._register_hooks()` registers forward/backward hooks that are **never removed**, causing accumulation of retained references across requests (`retain_graph=True` on line 74 also keeps the autograd graph alive longer than necessary).
  2. `GradCAM.generate_overlay()` computes `hotspot_coords` (`x_max`, `y_max`) in **original image pixel dimensions** `(orig_w, orig_h)` (e.g., `600x450`), while `ExplainabilityScreen.tsx:193-194` divides unconditionally by `224` (`centroid.x / 224 * 100%`), placing crosshairs off-canvas or in the wrong location on non-224×224 images!
  3. `GradCAM.generate_overlay()` blends 50% image + 50% jet colormap into `heatmap_base64`, `explain_service.py:46-48` assigns that same blended image to `heatmap_base64`, `contour_base64`, AND `heatmap_url`, and `ExplainabilityScreen.tsx:154-186` renders `preview` + `heatmap` (`mixBlendMode: screen`) + `contour` (`opacity: 0.8`) all stacked on top of each other — double/triple-blending the image and falsely labeling the Grad-CAM overlay as "Lesion Contour".
- **Root Cause:** Ad-hoc coordinate and base64 field mapping between backend Grad-CAM utility and frontend viewer.
- **Impact:** Progressive memory growth under repeated XAI requests, shifted crosshair markers, inaccurate visual blending, and misleading "contour" label.
- **Recommended Fix:** Store hook handles and remove them in `try/finally`, drop `retain_graph=True`, return normalized `[0..1]` + pixel coords alongside metadata, separate pure jet heatmap from blended overlay, remove fake contour alias, and expand XAI Studio with Grad-CAM++, Integrated Gradients, Occlusion, and sanity checks.
- **Dependency Risks:** Must preserve `ExplanationResponse` compatibility for existing UI callers.
- **Validation Method:** Unit tests checking hook cleanup (`_forward_hooks` empty post-call), non-square image coordinate normalization, and sanity check (weight randomization changes attribution map).

#### `V17-RC013` — Fake `/health` Status, Silent Untrained Weight Fallback & Swallowed Registry Errors
- **Affected File(s) & Line Numbers:** `backend/app/api/routes/health.py:5-12`; `src/dermavision/models/efficientnet.py:44-47`; `backend/app/api/routes/registry.py:27-41,61-75`
- **Observed Behavior:**
  1. `/api/v1/health` returns hardcoded `"model_loaded": True` without checking whether `best_model.pt` exists or loads.
  2. `DermaVisionEfficientNet.__init__` catches any exception when loading pretrained weights and silently falls back to `weights=None` (random untrained weights) without raising or logging a warning.
  3. `registry.py:27-41` catches any `torch.load` failure (`except Exception: pass`) and silently substitutes hardcoded defaults (`variant="baseline", val_macro_f1=0.6275, epoch=6`); if no `.pt` exists, lines `61-75` return a fake `"ready_to_train_hybrid"` entry in the checkpoint list.
- **Root Cause:** Defensive fallbacks designed to "always return 200" rather than surfacing real failure or readiness states.
- **Impact:** Violates V17 rule against silent untrained model substitution, fake system health, and fake registry state.
- **Recommended Fix:** Separate `/health` (liveness) from `/ready` (real checkpoint + manifest availability probe); remove silent `weights=None` fallback unless explicitly configured (`pretrained=False`); mark unreadable checkpoints as `corrupted` / `unreadable` in registry and return `[]` when no checkpoints exist.
- **Dependency Risks:** Startup health checks must remain non-blocking while `/ready` performs real verification.
- **Validation Method:** Automated API tests with missing/corrupted checkpoint fixtures verifying `/ready` returns 503 and registry never emits fabricated defaults.

#### `V17-RC014` — Training Engine Bugs: AMP `check_gradients` Before `scaler.unscale_`, Resume `best_val_f1` Reset, Partial Seeding & Unsafe `torch.load`
- **Affected File(s) & Line Numbers:** `src/dermavision/engine/trainer.py:200-214,290`; `scripts/train_full.py:233-236,450-462`; `src/dermavision/engine/checkpoint.py:132`; `src/dermavision/inference/predictor.py:85`
- **Observed Behavior:**
  1. `trainer.py:203-210` runs `check_gradients(self.model)` **before** `self.scaler.unscale_(self.optimizer)` — inspecting AMP-scaled gradients (potentially triggering false Inf overflows under FP16).
  2. `trainer.py:290` initializes `best_val_f1 = 0.0` unconditionally, and `train_full.py:451-459` never passes the resumed checkpoint's `best_val_macro_f1` or RNG states into `trainer.fit(start_epoch=...)` or restores `EarlyStopping`, meaning resuming a run can overwrite `best_model.pt` with a worse model!
  3. `train_full.py:233-236` forgets `random.seed(args.seed)` and `PYTHONHASHSEED`, unlike `reproducibility.seed_everything()`.
  4. `checkpoint.py:132` and `predictor.py:85` invoke `torch.load(...)` without `weights_only` handling or pre-load SHA-256 verification.
- **Root Cause:** Missing integration between `reproducibility.py`, `CheckpointManager`, `EarlyStopping`, and AMP scaler sequencing.
- **Impact:** Unreliable resume behavior, inaccurate AMP gradient norm checks on CUDA, non-deterministic Python `random` behavior, and unverified pickle deserialization.
- **Recommended Fix:** Unscale before finite/norm checks, restore `best_val_f1` + `EarlyStopping` + RNG state on resume, call `seed_everything()`, and wrap `torch.load` with integrity verification and safe serialization practices.
- **Dependency Risks:** `weights_only=True` cannot deserialize checkpoints containing arbitrary custom dicts unless metadata is restricted to primitive types or loaded via verified SHA-256 + `add_safe_globals`/JSON sidecar.
- **Validation Method:** Resumable 2-epoch training smoke test verifying `best_val_f1` monotonicity and deterministic loss parity.

#### `V17-RC015` — `dataset_explorer.py` Unsanitized `rglob` Wildcard Injection, Startup `iterrows()` & Hardcoded MIME
- **Affected File(s) & Line Numbers:** `backend/app/api/routes/dataset_explorer.py:43-51,116-129`
- **Observed Behavior:**
  1. `get_dataset_image(image_id)` falls back to `(PROJECT_ROOT / "data" / "raw").rglob(f"{image_id}.*")` without sanitizing `image_id` against glob characters (`*`, `?`, `**`) or path separators (`/`, `\`).
  2. `_cached_df` initialization iterates 24,895 rows with slow `df.iterrows()`.
  3. Always responds with `media_type="image/jpeg"` even if a PNG file is served.
- **Root Cause:** Direct f-string glob construction and unindexed startup scan.
- **Impact:** Potential directory traversal / glob DoS on disk scan, slow initial explorer request, and mismatched MIME header for PNGs.
- **Recommended Fix:** Validate `image_id` against strict `^[A-Za-z0-9_-]+$`, vectorize index building (`zip`), and detect MIME type from file suffix.
- **Dependency Risks:** Keep all valid `ISIC_*` image IDs working cleanly.
- **Validation Method:** API test sending `../../etc/passwd` or `*` to `/api/v1/dataset/image/{id}` (expect 400/404) and valid ID `ISIC_0024454` (expect 200).

---

### P2 — Medium Severity Findings

#### `V17-RC016` — Model Factory Restricted to `efficientnet_b0` & `VisionTransformerBridge` Crash on Non-49 Tokens
- **Affected File(s) & Line Numbers:** `src/dermavision/models/__init__.py:22-51`; `src/dermavision/models/transformer.py:84-88`; `configs/model.yaml:1-10`
- **Observed Behavior:** `create_model()` rejects every backbone except `"efficientnet_b0"`. Moreover, `VisionTransformerBridge.forward()` slices `self.pos_embed[:, :tokens.shape[1], :]`, which raises a shape-mismatch `RuntimeError` if `input_size > 224` produces `tokens.shape[1] > 49` (e.g., `260x260` -> 64+ tokens).
- **Root Cause:** Hardcoded single backbone and static `num_tokens=49` positional embedding without bicubic/bilinear interpolation.
- **Impact:** Blocks V17 Phase 3 challenger architectures (`EfficientNet-B2/B3`, `ConvNeXt-Tiny`, `ViT/DeiT`, Multi-Task, Ensemble) and higher-resolution inputs.
- **Recommended Fix:** Expand model factory cleanly for Models A–H (`efficientnet_b0`, `cbam`, `efficientnet_b2/b3`, `convnext_tiny`, `vit`/`deit`, `hybrid`, `multitask`, `ensemble`) and add 2D positional embedding interpolation in `VisionTransformerBridge`.
- **Dependency Risks:** Guard optional `timm` usage behind graceful `torchvision` native models (`convnext_tiny`, `vit_b_16`, `efficientnet_b2/b3`) since `timm` is not currently installed.
- **Validation Method:** Shape/forward/backward/Grad-CAM unit tests across all supported model variants at `224x224` and `288x288`.

#### `V17-RC017` — Mann-Whitney ROC-AUC Tie-Handling Bias & Missing V17 Research Evaluation Metrics
- **Affected File(s) & Line Numbers:** `src/dermavision/evaluation/metrics.py:30-48`; `scripts/evaluate.py:252`
- **Observed Behavior:** `compute_ovr_roc_auc()` uses `np.argsort(np.argsort(y_score)) + 1`, which assigns arbitrary sequential ranks to tied probability scores instead of average ranks (unlike standard Mann-Whitney / `sklearn.metrics.roc_auc_score`). Furthermore, `evaluate.py` lacks Specificity, PR-AUC, MCC, Cohen's Kappa, MCE, Brier score, risk-coverage curves, bootstrap CIs, latency/memory benchmarks, and robustness evaluation.
- **Root Cause:** Custom rank shortcut introduced when `scikit-learn` was absent from `requirements.txt`.
- **Impact:** Inaccurate ROC-AUC when predictions saturate or tie; insufficient clinical analytics to assess melanoma tradeoffs.
- **Recommended Fix:** Implement exact tie-averaged trapezoidal/Mann-Whitney ROC-AUC, PR-AUC, per-class specificity, MCC, Kappa, MCE, Brier score, lesion-grouped bootstrap CIs, selective risk-coverage, and melanoma-specific + robustness evaluation suites.
- **Dependency Risks:** Pure NumPy implementations keep `.venv` functional even without `scikit-learn`, with optional verification against `sklearn` when present.
- **Validation Method:** Unit tests comparing tie-rich ROC-AUC & PR-AUC against analytical reference values.

#### `V17-RC018` — Stale `dataset_audit_ham10000_isic2019.json` & Broken Key Lookup in `admin.py`
- **Affected File(s) & Line Numbers:** `backend/app/api/routes/admin.py:124-133`; `data/processed/reports/dataset_audit_ham10000_isic2019.json:1-72`
- **Observed Behavior:** `admin.py:129-131` looks up top-level keys `validation_status`, `leakage_verified`, and `overlapping_lesions` in `dataset_audit_ham10000_isic2019.json`, none of which exist at top level (`split_verification.status` and `audit.overlapping_images_deduplicated` are nested instead), causing `validation_status` to return `"UNKNOWN"` and `lesion_leakage_checked` to return `False` despite 6 passing integrity gates! Plus the JSON holds stale pre-reconciliation counts (`24,900`).
- **Root Cause:** Schema mismatch between `multidataset.py` writer and `admin.py` reader, plus `resolve_manifest_anomalies.py` not updating `dataset_audit_ham10000_isic2019.json`.
- **Impact:** `DatasetManagerScreen.tsx` displays `UNKNOWN` status even on a validated dataset.
- **Recommended Fix:** Regenerate unified dataset governance artifacts in Phase 2 and read verified integrity reports accurately in `admin.py`.
- **Dependency Risks:** Keep backward compatibility for existing UI `DatasetStatus` fields.
- **Validation Method:** API integration test asserting `/api/v1/admin/dataset/status` returns `24,895` (`17,423 / 3,731 / 3,741`) and verified integrity status.

#### `V17-RC019` — Cross-Screen UI Inconsistencies, Key Drift & Stale Settings Paths
- **Affected File(s) & Line Numbers:** `frontend/src/screens/DashboardScreen.tsx:105-113,213`; `frontend/src/screens/DatasetManagerScreen.tsx:103-111`; `frontend/src/screens/ExperimentsScreen.tsx:202,215-218`; `frontend/src/screens/SettingsScreen.tsx:145-156`; `frontend/src/screens/SystemMonitoringScreen.tsx:164,168,172,206,210`; `frontend/src/screens/ProfileScreen.tsx:22,94`
- **Observed Behavior:**
  1. `ExperimentsScreen.tsx:215-218` reads `r.metrics?.accuracy` and `r.metrics?.roc_auc`, whereas `/api/v1/experiments` (`experiments.py:48-55`) returns `overall_accuracy` and `macro_roc_auc` — rendering `"—"` in Accuracy & ROC-AUC columns! Line `202` also hardcodes the `"Champion"` badge to `r.model_variant === 'hybrid'` instead of the active baseline model.
  2. `SettingsScreen.tsx:145-156` shows hardcoded legacy `data/manifests/split_manifest.csv` (`10,015 images`) and stores threshold settings only in `localStorage` without backend binding.
  3. `DashboardScreen.tsx:105-113` and `DatasetManagerScreen.tsx:103-111` contain drifted fallback class counts (`akiec: 1072, mel: 4522, nv: 12875, vasc: 240`) vs canonical counts (`1064, 4520, 12872, 253`), and `DashboardScreen.tsx:213` claims focal loss when weighted CE ran.
  4. `SystemMonitoringScreen.tsx` screenshot (`media_1793773677550_3330f45b.jpg`) shows missing spacing between labels and values (`Allocated VRAM0 MB`, `HAM10000 Raw Dataset12000.89 MB`) and mislabels the combined 12 GB HAM10000+ISIC2019 footprint as `"HAM10000 Raw Dataset"`.
  5. `ProfileScreen.tsx:94` hardcodes `Windows 11` despite host kernel reporting Windows 10.
- **Root Cause:** Incremental V15/V16 edits without end-to-end schema contract checks across frontend components.
- **Impact:** Broken table columns (`—`), contradictory metrics, and visual formatting glitches.
- **Recommended Fix:** Resolve all key mismatches (`overall_accuracy`/`accuracy`) and fallback drifts in Phase 1 & Phase 12 UI upgrades.
- **Dependency Risks:** Keep `ExperimentsScreen` compatible with both legacy & V17 experiment DTOs.
- **Validation Method:** TypeScript compilation + automated frontend rendering tests with real backend fixture JSON.

#### `V17-RC020` — Exposure of Absolute Internal Filesystem Paths in Public API Responses
- **Affected File(s) & Line Numbers:** `backend/app/api/routes/registry.py:57`; `backend/app/services/inference_service.py:75`; `artifacts/evaluation_results.json:2`
- **Observed Behavior:** `/api/v1/models/registry` returns `"path": str(file_path.resolve())` (exposing `C:\IMPLEMENTAION LEVEL OF WORK\...`), and HTTP 503 messages reveal full resolved paths.
- **Root Cause:** Returning `.resolve()` strings directly in JSON responses.
- **Impact:** Leaks host directory layout and username/environment details over HTTP.
- **Recommended Fix:** Return repository-relative paths (`artifacts/checkpoints/...`) in all public API responses and error messages.
- **Dependency Risks:** Verify frontend `RegistryScreen` displays relative paths cleanly.
- **Validation Method:** API integration tests asserting zero drive letters (`C:\`, `/Users/`) appear in HTTP payloads.

#### `V17-RC021` — CPU-Only Runtime Bottleneck (`2.15.0+cpu`), Missing `scikit-learn`/`scipy`, & Unpinned Dependencies
- **Affected File(s) & Line Numbers:** `.venv/Lib/site-packages/torch/version.py:4`; `requirements.txt:1-10`; `pyproject.toml:27-31`
- **Observed Behavior:** PyTorch is `2.15.0+cpu` (`cuda=None`), making a 13-epoch full fine-tune take ~6.44 hours (`23,191.6s`). `requirements.txt` uses loose `>=` bounds and omits `scikit-learn`, `scipy`, and `pytest`.
- **Root Cause:** CPU PyTorch wheel installed and minimal dependency specification.
- **Impact:** Slow multi-architecture experimentation locally; potential environment drift without locked dependency manifests.
- **Recommended Fix:** Produce pinned lockfile/environment validation scripts, provide Colab/Kaggle GPU + local CUDA setup instructions, support gradient accumulation + smoke-test flags, and make all V17 scientific metrics work cleanly on both CPU and GPU without external breakage.
- **Dependency Risks:** Sandbox lacks GPU hardware; expensive multi-epoch challenger runs must remain explicitly user-authorized.
- **Validation Method:** Environment validator script verifying packages, device capabilities, and deterministic 1-epoch smoke tests.

#### `V17-RC022` — Lack of Untouched External Validation Cohort, Subgroup Fairness & Robustness Benchmarks
- **Affected File(s) & Line Numbers:** `data/` directory; `src/dermavision/evaluation/`
- **Observed Behavior:** All V16 evaluation rests on `unified_test.csv` (already inspected and influenced V17 target selection), with no external validation cohort (e.g., PH2, ISIC 2020, DDI), no source-stratified/age/sex/anatomic-site fairness breakdown, and no perturbation robustness suite.
- **Root Cause:** Single combined HAM10000+ISIC2019 pipeline without external holdout or robustness tooling.
- **Impact:** Risk of optimistic validation bias from optimizing against shared HAM10000/ISIC2019 distribution and unknown degradation under blur/exposure/compression shifts.
- **Recommended Fix:** Build reusable external validation loader/auditor (with overlap, licensing, and modality-mismatch guards), robustness evaluator, and metadata-gated fairness module; mark external validation cleanly as `PENDING_EXTERNAL_DATA` if raw external datasets are absent locally.
- **Dependency Risks:** Do not silently download large datasets or merge clinical vs dermoscopic photos without modality controls.
- **Validation Method:** Automated unit tests using synthetic/local fixtures plus explicit audit reports documenting cohort availability.

---

### P3 — Low Severity Findings

#### `V17-RC023` — Dead Legacy `scripts/init_checkpoint.py` Containing Hardcoded Fake Metrics & Obsolete `metrics.json`
- **Affected File(s) & Line Numbers:** `scripts/init_checkpoint.py:1-51`; `artifacts/reports/metrics.json:1-154`
- **Observed Behavior:** `init_checkpoint.py` (which falls back to saving an untrained baseline with fake metrics `val_macro_f1: 0.85, accuracy: 0.87, temperature: 1.18`) has zero active Python imports after its call in `inference_service.py` was removed. `artifacts/reports/metrics.json` holds stale collapsed metrics.
- **Root Cause:** Leftover bootstrap/smoke artifacts from V15/V16.
- **Impact:** Clutters repository with misleading fabricated metrics and traps future readers.
- **Recommended Fix:** Archive `scripts/init_checkpoint.py` to `scripts/archive/` (preserving `train_classifier_head.py` documentation baseline) and archive `artifacts/reports/metrics.json` in Phase 1 after verifying no tests import them.
- **Dependency Risks:** Confirm `tests/` and `cleanup_audit.py` references before moving.
- **Validation Method:** Grep verification + full test suite run after archiving.

#### `V17-RC024` — Minor Backend Wiring Bugs: `backend/__init__.py` Path, Dead `exp_svc._gradcam_instance`, & Hardcoded Initial Cache
- **Affected File(s) & Line Numbers:** `backend/__init__.py:5-6`; `backend/app/api/routes/registry.py:102-106`; `backend/app/api/routes/system.py:17-21`
- **Observed Behavior:**
  1. `backend/__init__.py` sets `PROJECT_ROOT = Path(__file__).resolve().parent`, resolving to `backend/` instead of repo root (`backend/app/main.py` compensates by using `.parent.parent.parent`).
  2. `registry.py:104` clears `exp_svc._gradcam_instance`, an attribute that does not exist on `explain_service.py`.
  3. `system.py:17-21` initializes `_storage_cache` with hardcoded `"data_size_mb": 2685.0, "artifacts_size_mb": 65.0` until `last_scanned` triggers (`0.0` triggers first scan immediately, which is fine, though non-zero initial constants are misleading).
- **Root Cause:** Refactor residue.
- **Impact:** Benign today but confusing and fragile if `backend` package root is imported directly.
- **Recommended Fix:** Fix `PROJECT_ROOT` in `backend/__init__.py`, remove dead `_gradcam_instance` assignment, and initialize `_storage_cache` sizes to `None`/`0.0`.
- **Dependency Risks:** Minimal.
- **Validation Method:** Import `backend` directly and run backend unit tests.

#### `V17-RC025` — Minimal Automated Test Coverage & Missing Frontend Error Boundaries
- **Affected File(s) & Line Numbers:** `tests/test_manifest_integrity.py:1-406`; `frontend/src/App.tsx:294-306`
- **Observed Behavior:** Only 13 unit tests exist across the entire repo (strictly covering `integrity.py` and `detect_duplicates.py`). Zero automated tests cover models, trainer, calibration, inference, FastAPI endpoints, security controls, or React UI builds/rendering. No React `ErrorBoundary` wraps routed screens.
- **Root Cause:** Test effort focused solely on RC6/RC7 manifest integrity in V16.
- **Impact:** Regressions in training, inference, API schemas, security, or UI rendering go undetected.
- **Recommended Fix:** Add comprehensive `tests/` coverage across dataset, model, calibration/uncertainty, inference, API security/integration, and frontend TypeScript/UI checks, plus wrap `App.tsx` in a React `ErrorBoundary`.
- **Dependency Risks:** Tests must run cleanly without needing CUDA or mutating real `data/` / `artifacts/`.
- **Validation Method:** Execute `pytest` across all test files and `npm run build` in `frontend/`.

---

## 5. Legacy Script Reference Audit (Phase 1 Preparation)

- **`scripts/init_checkpoint.py`**: No longer imported or invoked by `backend/app/services/inference_service.py`, `src/dermavision/`, or `tests/`. Referenced only in documentation (`PROJECT_CLEANUP_REPORT.md` / state notes). **Decision:** Safe to archive in Phase 1 (`scripts/archive/init_checkpoint.py`) with documentation note.
- **`scripts/train_classifier_head.py`**: Historical baseline referenced in `docs/v16/STATE.md` and `docs/PROJECT_CLEANUP_REPORT.md` explaining the 220-sample head-only RC1 root cause. **Decision:** Keep preserved (do not delete) clearly labeled as non-production historical reference.
