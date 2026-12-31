# DermaVision AI — Current Backend, ML & Data Feature Audit

> **Audit Type:** Read-Only Evidence-Based Inventory (`backend/`, `src/dermavision/`, `scripts/`, `configs/`, `tests/`, & Governance Artifacts)  
> **Audit Date / Timestamp:** `2026-12-02T16:26:00+05:30` *(local environment metadata)*  
> **Git Identity:** Branch `main` | HEAD `6e306ae4f18944fa9824cd8de50081e1aabeb7b9` | Working tree **dirty** *(uncommitted V17 modifications and untracked V17 files observed on disk; live `git status` shell command `NOT_EXECUTED`)*  
> **Runtime / Command Execution Status:** **`NOT_EXECUTED`** *(sandbox shell `run_command` blocked because `powershell` is unavailable on `%PATH%`; `docs/v17/V17_BASELINE_SNAPSHOT.json` and `artifacts/v17_0_4_pytest_output.txt` are cited strictly as dated historical artifacts)*

---

## 1. Executive Summary and Audit Limitations

DermaVision AI's backend and machine-learning stack comprises a FastAPI service (`backend/app/main.py` mounting 23 versioned `/api/v1` routes plus 3 root routes), a modular PyTorch package (`src/dermavision/` covering config validation, multi-dataset ingestion/splitting, 4-stage duplicate/quarantine governance, EfficientNet-B0 + optional CBAM/Transformer hybrid models, AMP training/checkpointing, Grad-CAM attribution, evaluation metrics/calibration, and CLI), 14 standalone operational/legacy utility scripts (`scripts/`), and 17 pytest modules (`71` test cases).

**Headline Architectural Strengths & Progress (V17.0.x):**
1. **Authenticity & Protected V16 Champion Baseline:** Fabricated fallback metrics (`metrics.json` / hardcoded `0.95` ROC-AUC / `0.035` ECE) were removed from `/api/v1/experiments` and `/api/v1/evaluation`, `/health` and `/ready` are separated, `EfficientNet` refuses silent random-weight fallback when `pretrained=True` fails, and `CheckpointManager` enforces `ChampionOverwriteError` protecting `artifacts/checkpoints/best_model.pt` (SHA-256 `88273cdd...15428`, backed up in `artifacts/backups/v16_baseline_backup/`).
2. **Real Auth Primitives & Path Containment:** `backend/app/core/security.py` implements salted `scrypt`, signed expiring `dv1.` HMAC-SHA256 bearer tokens, token revocation, and `viewer`/`researcher`/`admin` RBAC; `/dataset/image/{image_id}` and `/models/registry/activate` validate IDs/filenames against path traversal and restrict paths to relative paths.
3. **V17.0.4 Multi-Scale Governance Engine & Clean Candidate Preparation:** `src/dermavision/data/governance.py` (`v17.0.4-multiscale-aperture-ssim-ncc`, `DigestCache` v4) completed full verification across all `24,895` active canonical images (`0` missing, `0` unreadable, `0` leaked authentic lesions), and `scripts/prepare_v17_clean_dataset.py` generated an unapproved `24,316`-record clean candidate (`data/manifests/v17_clean_candidate/`, `approved_for_training: false`) whose standalone governance audit passes Gate 7 (`dependent_training_allowed: true`, `0` cross-split unresolved pairs, `0` unresolved quarantine overlaps).

**Headline Architectural, Clinical-Research & Security Gaps:**
1. **Severe Melanoma Recall Deficit & Uncalibrated Confidence (`BE-BUG-001` / `BE-BUG-007`):** On held-out `unified_test.csv` (`3,741` images), the active V16 champion (`efficientnet_b0`, `baseline`, Epoch 6 of 13) achieves `0.7378` accuracy and `0.6271` macro-F1, but recalls only **`32.99%`** of melanomas (`224/679`; `455` false negatives: `300 -> nv`, `110 -> bkl`) and `41.61%` of `akiec`, runs uncalibrated at `T=1.0`, and never computes `macro_roc_auc` or `expected_calibration_error` in `scripts/evaluate.py` (`null` in live `/evaluation`).
2. **Upload Validation Gaps & Unvalidated Batch Endpoint (`BE-BUG-002`):** `settings.UPLOAD_MAX_SIZE_MB = 15` is **dead config**—`image_validation.py` never checks payload size, file magic bytes, or `Image.MAX_IMAGE_PIXELS` decompression-bomb limits, allows `application/octet-stream`, and `POST /api/v1/batch-predict` skips `validate_image_upload` altogether with no file-count or byte-budget limits.
3. **Grad-CAM Hook Memory Leak & Duplicate Overlay Contract (`BE-BUG-003` / `BE-BUG-008`):** `explain_service.py` instantiates a new `GradCAM(model=predictor.model)` on every `/explain` request without ever removing forward/full_backward hooks on `model.features[-1]`, sets `retain_graph=True`, returns the exact blended heatmap image under `contour_base64`, and emits pixel `(x, y)` `lesion_center` coordinates incompatible with normalized viewer expectations on non-224x224 inputs.
4. **Governance & Auth Exposure (`BE-BUG-004` / `BE-BUG-005` / `BE-BUG-006`):** `GET /api/v1/admin/dataset/status` ignores V17.0.4 `v17_dataset_governance_audit.json` and candidate reports—falling back to legacy `duplicate_report.json` (`2026-11-03` `aHash` output); three `GET /api/v1/admin/*` routes and all inference/dataset endpoints remain unauthenticated; `model_info.py`, `scripts/evaluate.py`, and `dermavision.cli` still call raw `torch.load(..., weights_only=False)` without `verify_checkpoint_integrity`; and `.env` / `DERMAVISION_AUTH_SECRET` absence falls back to ephemeral per-process secrets.
5. **Documentation & Approval State (`BE-BUG-013`):** `v17_clean_candidate/` (`24,316` records, `patient_independence_proven: false`, `external_cohort_required: true`) remains explicitly unapproved (`PENDING_EXPLICIT_APPROVAL`). Meanwhile, `STATE.md`, `docs/v17/V17_TEST_REPORT.md`, and `docs/v17/V17_0_4_REGRESSION_REPAIR_REPORT.md` still state `IMPLEMENTED_NOT_VALIDATED`, trailing behind the completed `2026-12-02T10:39Z–10:44Z` host audit, candidate build, and snapshot (`71 passed`, `18/18` hashes verified).

**Audit Limitations:**
- Sandbox shell execution (`run_command`) failed because `powershell` is unavailable on `%PATH%`. Consequently, live API serving, `pytest`, `ruff`, checkpoint deserialization, and CLI script execution are marked **`NOT_EXECUTED`** in this audit session.
- `.env` and `artifacts/auth/users.json` were intentionally **not read** to protect local secrets/accounts; only env variable names from `.env.example` and source code are listed. Raw `.pt` binaries were never loaded.
- Historical outputs (`artifacts/v17_0_4_pytest_output.txt`, `docs/v17/V17_BASELINE_SNAPSHOT.json`, `artifacts/reports/v17_dataset_governance_audit.json`) were read directly on disk and are explicitly reported as dated historical host evidence (`2026-12-02T10:39Z–10:44Z`).

---

## 2. Technology Stack, Packaging and Environment

### 2.1 Python Runtime & Package Matrix (Declared vs. Historical Snapshot)

| Dependency | `pyproject.toml` | `requirements.txt` | `backend/requirements.txt` | Recorded `.venv` (`V17_BASELINE_SNAPSHOT.json` `10:44:28Z`) | Drift / Notes |
|---|---|---|---|---|---|
| Python | `>=3.10` | — | — | `3.11.3` (Windows 10, 12 CPUs) | Recorded in historical snapshot |
| `torch` | `>=2.0.0` | `>=2.0.0` | `>=2.0.0` | `2.15.0+cpu` (`cuda_available: false`) | CPU-only runtime |
| `torchvision` | `>=0.15.0` | `>=0.15.0` | `>=0.15.0` | `0.29.2+cpu` | Matches CPU Torch build |
| `fastapi` | `>=0.100.0` | `>=0.100.0` | `>=0.100.0` | `0.162.0` | Lower bounds only; unpinned |
| `pydantic` | `>=2.5.0` | `>=2.5.0` | **`>=2.0.0`** | `2.14.1` | Floor mismatch (`2.0` vs `2.5` using Pydantic v2 `model_validator`) |
| `uvicorn[standard]` | `>=0.23.0` | `>=0.23.0` | `>=0.23.0` | `0.54.0` | Used for ASGI serving (`backend.app.main:app`) |
| `python-multipart` | `>=0.0.6` | `>=0.0.6` | `>=0.0.6` | `0.0.32` | Required for `UploadFile` / `Form` |
| `pillow` | `>=10.0.0` | `>=10.0.0` | `>=10.0.0` | `13.0.0` | No explicit `MAX_IMAGE_PIXELS` cap set |
| `numpy` | `>=1.24.0` | `>=1.24.0` | `>=1.24.0` | `2.4.6` | Core numeric ops |
| `pandas` | `>=2.0.0` | `>=2.0.0` | — | `3.1.0` | **Missing** from `backend/requirements.txt`, yet imported by `admin.py` and `dataset_explorer.py`! |
| `pyyaml` | `>=6.0.1` | `>=6.0.1` | — | `6.0.3` | **Missing** from `backend/requirements.txt` (used via `src/dermavision/config.py`) |
| `scikit-learn` | `[ml] >=1.3.0` | Absent | Absent | **`null`** (Not installed) | `metrics.py` avoids importing it (uses NumPy rank stats) |
| `scipy` / `timm` | Absent | Absent | Absent | **`null`** (Not installed) | Absent in `.venv` |
| `pytest` / `pytest-cov` / `ruff` | `[dev]` (`7.4`/`4.1`/`0.1.8`) | Via `requirements-dev.txt` | Absent | `pytest 9.2.0` (`anyio`, `cov` plugins) | Configured in `pyproject.toml` (`pythonpath = [".", "src"]`) |
| `httpx` | Absent | Absent | Absent | Absent (inferred via `tests/asgi_client.py`) | Tests use custom `SyncASGIClient` instead of `TestClient` |

- **Critical Packaging Finding:** Deploying `backend/` cleanly from `backend/requirements.txt` alone would fail on import/runtime for `GET /api/v1/dataset/explorer` and `GET /api/v1/admin/dataset/status` because `backend/requirements.txt` omits `pandas` and `pyyaml`, and none of the requirements files pin exact tested upper bounds (`pyproject.toml` & `.txt` only declare `>=` minimum bounds, and no lockfile exists).

### 2.2 Environment Variables & Configuration Drift

- **Declared Env Variable Names (`.env.example` & `backend/app/core/security.py`; values unread):**
  - `.env.example` (14 lines): `DERMAVISION_ENV`, `DERMAVISION_CONFIG_DIR`, `DERMAVISION_DATA_DIR`, `DERMAVISION_ARTIFACTS_DIR`, `DERMAVISION_LOG_LEVEL`, `DERMAVISION_API_PORT`, `DERMAVISION_API_HOST`, `DERMAVISION_AUTH_SECRET`, `DERMAVISION_TOKEN_TTL_SECONDS`, `DERMAVISION_USERS_FILE`.
  - `backend/app/core/security.py`: additionally reads optional bootstrap vars `DERMAVISION_ADMIN_EMAIL`, `DERMAVISION_ADMIN_PASSWORD_HASH`, `DERMAVISION_ADMIN_NAME`, `DERMAVISION_INSTITUTION`.
  - Process/DLL runtime (`backend/app/main.py`, `scripts/*.py`, `src/dermavision/reproducibility.py`): `KMP_DUPLICATE_LIB_OK`, `PYTHONHASHSEED`.
- **Env Var Wiring Gap:** Out of 10 documented vars in `.env.example`, only the 3 V17 auth vars (`DERMAVISION_AUTH_SECRET`, `DERMAVISION_TOKEN_TTL_SECONDS`, `DERMAVISION_USERS_FILE`) are actually read by code (`security.py`). `DERMAVISION_CONFIG_DIR`, `DERMAVISION_DATA_DIR`, `DERMAVISION_ARTIFACTS_DIR`, `DERMAVISION_LOG_LEVEL`, `DERMAVISION_API_PORT`, `DERMAVISION_API_HOST`, and `DERMAVISION_ENV` are **unused dead config**.
- **YAML Config Files & Script Drift:**
  - `configs/data.yaml` (62 lines): `HAM10000_ISIC2019_Unified`, `classes.canonical_order` (`akiec..vasc` mapped `0..6`), `split: lesion_grouped_stratified` (`0.70 / 0.15 / 0.15`, `seed: 42`), `image_size: [224, 224]`, ImageNet mean/std.
  - `configs/model.yaml` (10 lines): `architecture: "efficientnet_b0"`, `variant: "baseline"`, `num_classes: 7`, `pretrained: true`, `dropout_rate: 0.2`, `freeze_backbone: false`.
  - `configs/train.yaml` (37 lines): `epochs: 30`, `learning_rate: 1.0e-4`, `weight_decay: 1.0e-2`, `patience: 5`, `save_dir: "artifacts/checkpoints"`.
  - **Config Drift:** `scripts/train_full.py` hardcodes CLI defaults `--backbone-lr 1e-4 --head-lr 5e-4 --patience 7 --loss cross_entropy` instead of reading `configs/train.yaml`, while `src/dermavision/cli.py:train_command` reads `configs/train.yaml` (`learning_rate: 1.0e-4`, `patience: 5`, uniform LR) and bypasses Gate 7 and isolated `artifacts/training_runs/`. `project_structure.md` also documents obsolete filenames (`events.py`, single-dataset workflow).

---

## 3. Backend and ML Directory Architecture

```text
Dermavision AI/
├── .env.example                                   # 10 documented env vars (7 unused by code)
├── pyproject.toml                                 # Package dermavision==0.1.0, CLI entry point, pytest/ruff config
├── requirements.txt / requirements-dev.txt        # Unpinned core & dev pip manifests
├── configs/
│   ├── data.yaml                                  # Dataset schema, canonical 7-class mapping 0..6, ImageNet norm
│   ├── model.yaml                                 # efficientnet_b0 baseline config
│   └── train.yaml                                 # Optimizer, scheduler, early-stopping YAML (unused by train_full.py)
│
├── backend/
│   ├── requirements.txt                           # Incomplete FastAPI requirements (omits pandas & pyyaml)
│   └── app/
│       ├── main.py                                # FastAPI 0.17.0 app, Win DLL init, CORS, security headers, root probes
│       ├── core/
│       │   ├── config.py                          # Settings (CORS_ORIGINS, UPLOAD_MAX_SIZE_MB=15 [unenforced], CLASSES)
│       │   └── security.py                        # scrypt hashing, dv1. HMAC tokens, ephemeral secret fallback, RBAC
│       ├── schemas/
│       │   ├── prediction.py                      # Prediction, DermoscopicFeatures, ImageQualityMetrics, UncertaintyInfo, Batch, Explain
│       │   └── model_info.py                      # Legacy ModelInfo schema (unused by dynamic route)
│       ├── services/
│       │   ├── image_validation.py                # Extension + MIME check only (no size/magic/pixel bomb checks)
│       │   ├── inference_service.py               # AccurateInferenceService, singleton DermaVisionPredictor, ABCD, triage/entropy
│       │   └── explain_service.py                 # Per-request GradCAM instantiation (hook leak + duplicate contour_base64)
│       └── api/
│           ├── router.py                          # Registers 11 sub-routers under /api/v1
│           └── routes/
│               ├── health.py                      # GET /health (liveness) & GET /ready (torch + checkpoint + manifests probe)
│               ├── model_info.py                  # GET /model-info (CWD relative path + raw torch.load)
│               ├── predict.py                     # POST /predict (anti-cache headers + X-Request-ID + X-Image-SHA256)
│               ├── batch_predict.py               # POST /batch-predict (no validate_image_upload or item limit)
│               ├── explain.py                     # POST /explain (sync Grad-CAM call inside async handler)
│               ├── experiments.py                 # GET /experiments, /evaluation, /training/history (real JSON reads)
│               ├── system.py                      # GET /system/monitoring (PyTorch/VRAM, host CPU/disk, 600s storage scan cache)
│               ├── registry.py                    # GET /models/registry (integrity checked), POST /models/registry/activate (403)
│               ├── dataset_explorer.py            # GET /dataset/explorer (cached DataFrame) & GET /dataset/image/{image_id}
│               ├── auth.py                        # GET /auth/status, POST /auth/login, POST /auth/logout, GET /auth/me
│               └── admin.py                       # /admin/{dataset/status, dataset/validate, training/history, training/jobs}
│
├── src/dermavision/
│   ├── cli.py                                     # `dermavision` CLI (validate-data, prepare-data, prepare-multidataset, train, evaluate)
│   ├── config.py                                  # Pydantic v2 config validators (rejects legacy manifests)
│   ├── logging_config.py                          # Console + optional file logger
│   ├── reproducibility.py                         # seed_everything & streaming SHA-256 helpers
│   ├── data/
│   │   ├── dataset.py                             # HAM10000Dataset / UnifiedDermoscopyDataset
│   │   ├── indexing.py                            # ImageIndexer & PIL verify/load checks
│   │   ├── integrity.py                           # V16/V17.0 Pre-Flight IntegrityGatekeeper (Gates 1-6) & summary generator
│   │   ├── multidataset.py                        # MultiDatasetIntegrator (HAM10000 + ISIC 2019, SCC/UNK quarantine)
│   │   ├── splits.py                              # DatasetSplitter (legacy single-dataset HAM10000 splitter helper)
│   │   ├── transforms.py                          # Train augmentation & deterministic eval preprocessing
│   │   ├── validation.py                          # DatasetValidator metadata & image existence checker
│   │   └── governance.py                          # V17.0.4 4-stage duplicate, quarantine & Gate 7 / ExternalCohortAuditor engine
│   ├── models/
│   │   ├── __init__.py                            # create_model factory & count_parameters
│   │   ├── cbam.py                                # ChannelAttention + SpatialAttention (ratio=16, kernel=7)
│   │   ├── transformer.py                         # Pre-LN TransformerBlock (saves last_attn_weights) & VisionTransformerBridge
│   │   ├── efficientnet.py                        # DermaVisionEfficientNet (fail-closed pretrained weights)
│   │   └── gradcam.py                             # PyTorch hook GradCAM (leaks hooks + retain_graph=True)
│   ├── engine/
│   │   ├── callbacks.py                           # EarlyStopping & check_gradients NaN/Inf L2 norm
│   │   ├── checkpoint.py                          # Atomic CheckpointManager, ChampionOverwriteError, verify_checkpoint_integrity
│   │   └── trainer.py                             # Trainer (AMP, unscale-before-check, FocalLoss, compute_class_weights)
│   ├── evaluation/
│   │   ├── calibration.py                         # compute_ece & L-BFGS TemperatureScaler (currently unwired)
│   │   ├── metrics.py                             # compute_full_evaluation_metrics (Top-2, weighted F1, OvR AUC, ECE - unwired)
│   │   └── confusion_matrix.py                    # Report, confusion_matrix.json, error_analysis.csv generator (unwired)
│   └── inference/
│       └── predictor.py                           # DermaVisionPredictor (verify_checkpoint_integrity + T scaling + entropy/margin)
│
├── scripts/                                       # 14 operational & legacy Python scripts (+ organize_workspace.ps1)
├── archive/legacy/v17_0/                          # Archived init_checkpoint.py
├── data/manifests/                                # Canonical V16 (24,895 active + 633 quarantine) + preserved legacy + v17_clean_candidate/
├── data/processed/reports/                        # unified_manifest_summary.{json,md}, stale dataset_audit_ham10000_isic2019.json
├── artifacts/                                     # best_model.pt (V16 champion), backup, registry, eval/history, governance reports
└── tests/                                         # 17 test modules (71 tests) + conftest.py + asgi_client.py
```

---

## 4. FastAPI App Composition, Middleware, CORS and Security

### 4.1 Application Lifecycle, CORS & Headers (`backend/app/main.py`)
- **Windows Torch DLL Initialization (`main.py:6-20`):** Pre-sets `KMP_DUPLICATE_LIB_OK="TRUE"` and registers `<base_exec_prefix>/Library/bin` plus `torch/lib` via `os.add_dll_directory` before importing `torch`.
- **CORS (`main.py:44-50`):** Restricted to `settings.CORS_ORIGINS` (`http://localhost:5173`, `http://localhost:3000`, `http://127.0.0.1:5173`), `allow_credentials=True`, methods `["GET", "POST", "OPTIONS"]`, headers `["Authorization", "Content-Type", "Cache-Control", "Pragma"]`. Wildcard `*` origin bug from V16 is fixed.
- **Security Headers Middleware (`main.py:53-59`):** Injects `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Referrer-Policy: no-referrer` on every HTTP response.
- **Missing Infrastructure Safeguards:** No rate limiting (e.g. SlowAPI / sliding window on `/auth/login`, `/predict`, `/batch-predict`, `/explain`), no request-body max-content-length guard, no ASGI lifespan hook (model loads lazily on first `/predict` or `/explain`), no structured exception handler sanitizing unhandled `500` errors, and no `X-Content-Security-Policy` / HSTS headers.

### 4.2 Authentication, Token Integrity & RBAC (`backend/app/core/security.py`, `auth.py`)
- **Password Hashing:** Salted `hashlib.scrypt(n=16384, r=8, p=1, dklen=32)`, enforces minimum length `8` characters (`save_user_record` / `hash_password`), verified via `hmac.compare_digest`.
- **Token Format & Lifecycle:** Custom `dv1.<payload_b64>.<sig_b64>` HMAC-SHA256 tokens carrying `jti`, `sub`, `email`, `name`, `role`, `institution`, `permissions`, `iat`, `exp` (TTL defaults to `3600`s via `DERMAVISION_TOKEN_TTL_SECONDS`). Revocation (`POST /auth/logout`) records `jti` in process-local `_REVOKED_JTIS` `set`.
- **Critical Security Findings in Auth & Authorization:**
  1. **Ephemeral Signing Secret Fallback (`security.py:27,64-68`):** If `DERMAVISION_AUTH_SECRET` is unset, `_EPHEMERAL_SECRET = secrets.token_bytes(32)` is generated per process—silently invalidating all issued tokens across server restarts or multi-worker Uvicorn processes (same loss applies to in-memory `_REVOKED_JTIS`).
  2. **Public Routes Under `/admin` Prefix & Unenforced Scopes:** `ROLE_PERMISSIONS` defines granular scopes (`inference:predict`, `inference:explain`, `read:datasets`, `dataset:audit`, `training:manage`, `registry:promote`, `users:manage`), yet routes only enforce RBAC on **3 mutating endpoints** (`POST /admin/dataset/validate`, `POST /admin/training/jobs`, `POST /models/registry/activate`) and **`GET /auth/me`**. Consequently:
     - `GET /api/v1/admin/dataset/status` (unauthenticated)
     - `GET /api/v1/admin/training/history` (unauthenticated)
     - `GET /api/v1/admin/training/jobs/{job_id}` (unauthenticated)
     - `POST /api/v1/predict`, `POST /api/v1/batch-predict`, `POST /api/v1/explain`, `GET /api/v1/dataset/explorer`, `GET /api/v1/dataset/image/{image_id}` (all unauthenticated)
     remain open to unauthenticated callers.
  3. **Inconsistent Checkpoint Verification (`torch.load(..., weights_only=False)`):**
     - `health.py:/ready`, `registry.py:/models/registry`, `inference_service.py` -> `predictor.py`, and `CheckpointManager.load()` properly call `verify_checkpoint_integrity()`, which still relies on `torch.load(p, map_location=device, weights_only=False)` (`checkpoint.py:80`) because checkpoints store Python metadata dicts alongside `model_state_dict`.
     - **Direct Bypass:** `backend/app/api/routes/model_info.py:21`, `scripts/evaluate.py:157`, and `src/dermavision/cli.py:258` call `torch.load(...)` directly **without** `verify_checkpoint_integrity()` (and `cli.py:258` doesn't even pass `weights_only`).
  4. **Path Traversal Protections:** `/dataset/image/{image_id}` enforces `^[A-Za-z0-9_-]+$` plus `RAW_DATA_ROOT` containment (`dataset_explorer.py:22,151-158`); `/models/registry/activate` enforces `^[A-Za-z0-9._-]+\.pt$` and parent equality; `/evaluation?run_id=` sanitizes via `Path(run_id).name` (`experiments.py:154`). **However**, `/model-info`, `inference_service.py:61`, and `system.py:52` resolve relative paths (`Path("artifacts/...")`, `Path(".")`) against process CWD rather than `_PROJECT_ROOT`—failing if Uvicorn is launched from `backend/`.

---

## 5. Complete HTTP API Endpoint Inventory

All **26** HTTP handlers defined across `backend/app/main.py` (`3`) and `backend/app/api/router.py` (`23`) are inventoried below. Because `run_command` is blocked in this sandbox, live runtime checks are `NOT_EXECUTED` (`0` `VERIFIED_RUNTIME`).

| # | Method & Path | Handler (`module:func`) | Auth / RBAC | Key Request / Response Contract | Current Status | Verified Evidence & Gaps |
|---:|---|---|---|---|---|---|
| 1 | `GET /` | `main:root` | Public | Returns welcome message & probe links | `IMPLEMENTED_NOT_VALIDATED` | `main.py:75-84` |
| 2 | `GET /health` | `main:root_health` -> `health:health_check` | Public | `{status:"alive", service, version:"0.17.0"}` | `IMPLEMENTED_NOT_VALIDATED` | Lightweight liveness probe (`main.py:65-67`) |
| 3 | `GET /ready` | `main:root_ready` -> `health:readiness_check` | Public | `200` ready / `503` not_ready + `checks`, `reasons` | `IMPLEMENTED_NOT_VALIDATED` | Calls `verify_checkpoint_integrity` & checks 3 unified CSVs |
| 4 | `GET /api/v1/health` | `health:health_check` | Public | `{status:"alive", service, version:"0.17.0"}` | `IMPLEMENTED_NOT_VALIDATED` | Tested in `test_v17_data_authenticity.py` (`NOT_EXECUTED` here) |
| 5 | `GET /api/v1/ready` | `health:readiness_check` | Public | `{ready, status, model_loaded, checks, reasons}` | `IMPLEMENTED_NOT_VALIDATED` | Real checkpoint SHA & canonical CSV check (`health.py:38-102`) |
| 6 | `GET /api/v1/model-info` | `model_info:get_model_info` | Public | Dynamic `variant`, `epoch`, `temperature`, `metrics_summary` | `PARTIAL` | Uses CWD-relative `Path("artifacts/checkpoints/best_model.pt")` + raw `torch.load` (`weights_only=False`) skipping integrity check |
| 7 | `POST /api/v1/predict` | `predict:predict_lesion` | Public | Multipart `file` -> `Prediction`, no-cache + `X-Request-ID`/`X-Image-SHA256` | `PARTIAL` | `validate_image_upload` never enforces 15 MB size limit, magic bytes, or pixel bomb limits; OOD/abstention missing; sync PIL+Torch on `async def`; CWD ckpt path |
| 8 | `POST /api/v1/batch-predict` | `batch_predict:batch_predict` | Public | Multipart `files[]` -> `{results, total_processed, successful, failed}` | `PARTIAL` | Completely skips `validate_image_upload`; no max file count or total byte budget; loads all files into RAM |
| 9 | `POST /api/v1/explain` | `explain:explain_lesion` | Public | Multipart `file` + `target_class` -> `ExplanationResponse` | `PARTIAL` | Instantiates new `GradCAM` per call leaking hooks + `retain_graph=True`; `contour_base64 == heatmap_base64`; pixel coords mismatch normalized UI; sync compute on async loop |
| 10 | `GET /api/v1/experiments` | `experiments:list_experiments` | Public | `{available, experiments[], message?}` | `IMPLEMENTED_NOT_VALIDATED` | Reads real `evaluation_results.json` & `training_runs/`; preserves `null` for `macro_roc_auc` / `expected_calibration_error` |
| 11 | `GET /api/v1/evaluation` | `experiments:get_evaluation` | Public | Query `?run_id=` -> `{available, metrics, per_class_metrics, confusion_matrix}` | `IMPLEMENTED_NOT_VALIDATED` | `Path(run_id).name` sanitization; falls back to root `evaluation_results.json` if `run_id` missing on disk (no 404 on unknown `run_id`) |
| 12 | `GET /api/v1/training/history` | `experiments:get_training_history` | Public | `{available, live_training_supported:false, latest_run, runs}` | `IMPLEMENTED_NOT_VALIDATED` | Reads real `artifacts/training_history.json` & `training_runs/*/training_history.json` |
| 13 | `GET /api/v1/system/monitoring` | `system:get_system_monitoring` | Public | GPU/VRAM, CPU/OS/disk, 600s storage scan, checkpoint size/mtime | `PARTIAL` | Uses CWD `Path(".")`; runs synchronous `rglob("*")` over 25k+ `data/` files on cold cache (`system.py:52-75`) |
| 14 | `GET /api/v1/models/registry` | `registry:list_registered_models` | Public | `{available, direct_activation_enabled:false, models[]}` | `IMPLEMENTED_NOT_VALIDATED` | Scans `checkpoints/*.pt` & `training_runs/*/checkpoints/*.pt` with `verify_checkpoint_integrity`; marks `corrupted` explicitly |
| 15 | `POST /api/v1/models/registry/activate` | `registry:activate_model` | `require_role("admin")` | Body `{filename}` -> validates regex/traversal, returns HTTP `403` | `PARTIAL` | Intentionally locked (`403`) in V17.0 until champion-challenger promotion gates exist |
| 16 | `GET /api/v1/dataset/explorer` | `dataset_explorer:explore_dataset` | Public | Query `page`, `page_size<=100`, `split`, `dx`, `search` | `PARTIAL` | Global `_cached_df` built once per process (stale across disk edits, falls back to legacy `split_manifest.csv`); ignores clean candidate & quarantine |
| 17 | `GET /api/v1/dataset/image/{image_id}` | `dataset_explorer:get_dataset_image` | Public | Raw image bytes (`Response`) with `image/{jpeg,png,webp,bmp}` | `IMPLEMENTED_NOT_VALIDATED` | Strict `^[A-Za-z0-9_-]+$` regex & `RAW_DATA_ROOT` containment (`dataset_explorer.py:135-161`) |
| 18 | `GET /api/v1/auth/status` | `auth:auth_status` | Public | `{auth_configured, auth_scheme, read_only_routes_available, provisioning_hint}` | `IMPLEMENTED_NOT_VALIDATED` | Does not expose user identities |
| 19 | `POST /api/v1/auth/login` | `auth:login` | Public | Body `{email, password}` -> `dv1.` bearer token + `user` profile (`400`/`401`/`503`) | `PARTIAL` | Per-process `_EPHEMERAL_SECRET` if `DERMAVISION_AUTH_SECRET` unset; no login rate limiter |
| 20 | `POST /api/v1/auth/logout` | `auth:logout` | Optional Bearer | `{status:"logged_out", token_revoked:bool}` | `PARTIAL` | Process-local `_REVOKED_JTIS` set lost on restart / across workers |
| 21 | `GET /api/v1/auth/me` | `auth:get_me` | `get_current_user` | Safe profile `{user_id, name, email, role, institution, permissions}` | `PARTIAL` | Omits `last_login` field returned by `/auth/login` & expected by frontend `UserProfile` (`client.ts` / `types.ts`) |
| 22 | `GET /api/v1/admin/dataset/status` | `admin:get_dataset_status` | **Public** | Legacy report stats + live canonical CSV row counts & hashes | `PARTIAL` | Unauthenticated under `/admin`; ignores `v17_dataset_governance_audit.json` & candidate manifests, reading missing `dataset_integrity_report.json` then stale `2026-11-03` `duplicate_report.json` |
| 23 | `POST /api/v1/admin/dataset/validate` | `admin:validate_dataset` | `require_role("admin")` | Same as `/dataset/status` + UTC `audit_timestamp` | `PARTIAL` | Does NOT execute `DatasetValidator` or `DatasetGovernanceAuditor`; just re-reads old reports |
| 24 | `GET /api/v1/admin/training/history` | `admin:get_admin_training_history` | **Public** | Identical to `/api/v1/training/history` | `PARTIAL` | Unauthenticated duplicate route under `/admin` (`admin.py:221-223`) |
| 25 | `POST /api/v1/admin/training/jobs` | `admin:start_training_job` | `require_role("admin")` | Always raises HTTP `501` instructing CLI usage | `PARTIAL` | Intentional V17.0 `501` stub rejecting in-API training (`admin.py:226-238`) |
| 26 | `GET /api/v1/admin/training/jobs/{job_id}` | `admin:get_training_job` | **Public** | Returns `latest_run` summary or `404` | `PARTIAL` | Unauthenticated under `/admin`; ignores `job_id` path parameter completely (`admin.py:241-267`) |

---

## 6. Inference, Image Validation and Explainability Pipelines

### 6.1 Upload Validation & Decompression Limits (`backend/app/services/image_validation.py`, `batch_predict.py`)
- `validate_image_upload` checks **only** filename extension (`.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp`) and optional HTTP `Content-Type` header (`ALLOWED_MIME_TYPES` includes `"application/octet-stream"`).
- **Critical Gaps:**
  - `settings.UPLOAD_MAX_SIZE_MB = 15` (`backend/app/core/config.py:11`) is **never referenced or enforced anywhere** in the backend.
  - No magic-byte header verification (renamed non-image binary reaches `Image.open`), no `Image.MAX_IMAGE_PIXELS` decompression-bomb cap, and no explicit EXIF/metadata stripping audit log (calling `.convert("RGB")` drops EXIF tags on re-encoding, though `predict` returns metadata without explicit `ImageOps.exif_transpose` orientation normalization first!).
  - `POST /api/v1/batch-predict` never calls `validate_image_upload`, imposes no max file count or aggregate payload limit, and `await f.read()` buffers every uploaded file in RAM simultaneously.

### 6.2 Inference Engine, Biomarkers & Uncertainty (`inference_service.py`, `predictor.py`)
- **Checkpoint Loading:** `get_predictor()` caches global `_predictor_instance` keyed by `stat().st_mtime` on CWD-relative `Path("artifacts/checkpoints/best_model.pt")` (fragile if process starts outside repo root). `DermaVisionPredictor` runs `verify_checkpoint_integrity()`, instantiates `efficientnet_b0` (`pretrained=False`), loads weights with `strict=True`, and applies deterministic `Resize((224, 224)) -> ToTensor -> ImageNet Normalize`.
- **Probability & Uncertainty Calculation (`predictor.py:127-170`, `inference_service.py:228-246`):**
  - Divides logits by `max(self.temperature, 1e-4)` (`T=1.0` on V16 champion — effectively uncalibrated), applies `F.softmax`, rounds per-class probabilities to 4 decimals, computes `margin = top1 - top2`, and computes Shannon entropy in base-2 (`-sum(p * log2(p + 1e-12))`, max theoretical = `log2(7) ≈ 2.807`).
  - Flags `uncertainty` when `entropy > 2.15 or margin < 0.12`.
  - Sets `risk_level`: `"HIGH_SUSPICION"` if `predicted_code in {"mel", "bcc"}` or `P("mel") > 0.25`; `"MODERATE"` if `predicted_code == "akiec"` or `P("bcc") > 0.25`; else `"LOW"`.
- **Supplementary ABCD & Quality Telemetry:** `assess_image_quality` scores grayscale finite-difference variance blur (`sharpness_score < 2.5`) and contrast std (`contrast_score < 2.0`); `extract_dermatological_features` computes luminance center darkness, red/green+blue vascular signal, channel variance entropy, left-right/top-bottom asymmetry, border gradient, blue-veil dominance, and threshold lesion area (`gray < mean_lum - 0.08`). Docstrings explicitly enforce that these biomarkers do not alter model logits.
- **Clinical & Reliability Gaps:** Zero out-of-distribution (OOD), non-dermoscopic, or uniform-canvas abstention gate exists (a solid blank JPEG receives an active class label); no image orientation handling (`ImageOps.exif_transpose`); inference/feature work runs synchronously inside `async def predict_lesion` without `run_in_threadpool`; raw filenames and full `raw_logits` dicts are emitted to the standard logger (`inference_service.py:219-225`).

### 6.3 Grad-CAM Explainability (`gradcam.py`, `explain_service.py`)
- **Hook Leak (`BE-BUG-003`):** `GradCAM._register_hooks()` (`gradcam.py:42-50`) calls `self.target_layer.register_forward_hook(...)` and `self.target_layer.register_full_backward_hook(...)` without storing handle objects or calling `.remove()`. Because `explain_service.py:42` creates a fresh `GradCAM(model=predictor.model)` per `/explain` call on the shared singleton `predictor.model`, every request permanently appends two PyTorch hooks onto `model.features[-1]` and invokes `outputs.backward(gradient=one_hot, retain_graph=True)`, leaking hook callbacks and autograd state across requests.
- **Duplicate Overlay / Misleading Contract (`BE-BUG-008`):** `GradCAM.generate_overlay()` blends `0.50 * img + 0.50 * jet` into a single image and returns it as `heatmap_base64`. `explain_service.py:45-48` then returns that exact blended image identically under `heatmap_base64`, `contour_base64`, and `heatmap_url`.
- **Coordinate Scale Bug:** `gradcam.py:138,148` computes `(x_max, y_max)` in original image pixels `(orig_w, orig_h)` without emitting image width/height or normalized `[0..1]` coords—causing shifted crosshairs in the frontend when original images are not `224x224` (cf. `V17_CURRENT_FRONTEND_AUDIT.md`).
- **Architectural & Method Coverage:** `target_layer` defaults to `model.features[-1]` (prior to `model.cbam` and `model.transformer` on `hybrid`/`cbam`/`transformer` variants). Although `TransformerBlock` saves `self.last_attn_weights` (`transformer.py:47`), Attention Rollout, Grad-CAM++, Integrated Gradients, and weight-randomization sanity checks are not yet implemented.

---

## 7. Model Architectures, Training, Evaluation and Calibration

### 7.1 Architectures (`src/dermavision/models/`)
- **`create_model` (`models/__init__.py`):** Supports `efficientnet_b0` across 4 variants: `baseline`, `cbam` (`CBAM(1280, ratio=16, kernel_size=7)`), `transformer` (`VisionTransformerBridge(1280, num_tokens=49, num_heads=8, num_layers=1)`), and `hybrid` (CBAM + Transformer). Verified parameter count for active `baseline` champion in historical baseline snapshot: `4,016,515` (`1280 * 7` linear head over EfficientNet-B0 features).
- **Pretrained Safety (`efficientnet.py:42-53`):** Fail-closed check—if `pretrained=True` fails to load ImageNet weights (`EfficientNet_B0_Weights.DEFAULT`), raises `RuntimeError` instead of silently initializing random weights.

### 7.2 Active V16 Champion & Held-Out Benchmark (`artifacts/model_registry/v16_champion_record.json`, `training_history.json`, `evaluation_results.json`)
- **Champion Checkpoint:** `artifacts/checkpoints/best_model.pt` (`48,670,565` bytes, SHA-256 `88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`), `variant="baseline"`, `training_regime="full_finetune"`, `protected: true`, `temperature: 1.0`.
- **Training Trajectory (`training_history.json`, `17,423` train / `3,731` val, `13` epochs completed in `23,191.61s`):** Best validation macro-F1 `0.6275` at **Epoch 6** (`val_overall_acc: 0.7604`, `val_balanced_acc: 0.6441`, `val_loss: 0.9357`, `train_acc: 0.8146`). Post-Epoch-6 exhibits marked overfitting (`train_acc` climbs to `91.64%` at Epoch 13 while `val_loss` deteriorates from `0.8007` at Epoch 3 -> `0.9357` -> `1.5211`, and `val_balanced_acc` falls to `0.5930`).
- **Held-Out Test Benchmark (`artifacts/evaluation_results.json` & `confusion_matrix.csv`, `3,741` samples in `unified_test.csv`):**
  - Aggregate: Overall Accuracy **`0.7378`**, Balanced Accuracy **`0.6479`**, Macro Precision **`0.6339`**, Macro Recall **`0.6479`**, Macro F1 **`0.6271`**.
  - Per-class recall / precision / F1 (support):
    - `nv` (`1,931`): R `0.9296`, P `0.8042`, F1 `0.8624`
    - `bcc` (`499`): R `0.7435`, P `0.8263`, F1 `0.7827` (`21/499 = 4.21%` misclassified as `bkl`, `59` -> `akiec`)
    - `mel` (`679`): **R `0.3299`**, P `0.6935`, F1 `0.4471` (`224` recalled; **`455` missed**: `300 -> nv`, `110 -> bkl`, `24 -> akiec`, `13 -> bcc`, `5 -> vasc`, `3 -> df`)
    - `akiec` (`161`): **R `0.4161`, P `0.3829`, F1 `0.3988`** (`42 -> bkl`, `29 -> bcc`)
    - `bkl` (`395`): R `0.6228`, P `0.5256`, F1 `0.5701` (`93 -> nv`)
    - `df` (`37`): R `0.6216`, P `0.5750`, F1 `0.5974`
    - `vasc` (`39`): R `0.8718`, P `0.6296`, F1 `0.7312`

### 7.3 Training Engine, Calibration & Evaluation Disconnects
- **Trainer & Checkpointing (`engine/trainer.py`, `checkpoint.py`, `callbacks.py`):** Properly calls `scaler.unscale_(optimizer)` before `check_gradients` and `clip_grad_norm_`, persists optimizer/scheduler/scaler/`early_stopping_state`/RNG states, preserves `initial_best_val_f1` on resume, uses atomic `tempfile.mkstemp` + `os.replace`, and blocks overwrites of `DEFAULT_PROTECTED_CHAMPION_PATH` (`allow_champion_overwrite=False`).
- **Disconnected Calibration & Metrics Suites:**
  - `src/dermavision/evaluation/calibration.py` (`TemperatureScaler` L-BFGS post-hoc optimizer + `compute_ece`) and `src/dermavision/evaluation/metrics.py` (`compute_full_evaluation_metrics` with Top-2 accuracy, weighted F1, Mann-Whitney U OvR ROC-AUC, and ECE) + `confusion_matrix.py` are **never called** by `scripts/train_full.py` or `scripts/evaluate.py`.
  - `scripts/evaluate.py:252` invokes only the lightweight `trainer.py:compute_metrics()`, omitting ROC-AUC, PR-AUC, ECE, Brier score, and reliability bins from `artifacts/evaluation_results.json`.
  - `scripts/train_full.py` saves `temperature=1.0` with no calibration fit on `unified_val.csv`.
- **Dual Training Paths Drift:** `scripts/train_full.py` enforces Gate 7 (`check_training_governance_gate`), supports `--manifest-dir`, isolates output to `artifacts/training_runs/<experiment_id>/`, and applies differential LR (`1e-4` backbone / `5e-4` head). Conversely, `src/dermavision/cli.py:train_command` calls `gatekeeper.run_preflight_checks(max_image_check=50)` (sampled paths only!), skips Gate 7 completely, uses uniform `lr` from `configs/train.yaml`, and defaults `save_dir` to `artifacts/checkpoints/`.

---

## 8. CLI Scripts and Orchestration Inventory

`pyproject.toml` exposes `dermavision = "dermavision.cli:main"` alongside **14** inspected standalone scripts in `scripts/`:

| Script / Entry Point | Purpose | Governance / Security Safety | Status / Notes |
|---|---|---|---|
| `src/dermavision/cli.py` (`dermavision`) | Subcommands `validate-data`, `prepare-data`, `prepare-multidataset`, `train`, `evaluate` | `train` skips Gate 7 & uses `max_image_check=50`; `evaluate` uses raw `torch.load` (`weights_only` default unset!) | `PARTIAL` (CLI/script drift vs `scripts/`) |
| `scripts/train_full.py` | Isolated challenger full-finetune runner (`artifacts/training_runs/<exp_id>/`) | Enforces Gates 1–6 (full) + Gate 7 + `allow_champion_overwrite=False`; supports `--manifest-dir` & `--governance-report` | `IMPLEMENTED_NOT_VALIDATED` (training not launched) |
| `scripts/evaluate.py` | Held-out test evaluator writing `artifacts/evaluation_results.json` & `confusion_matrix.csv` | Rejects legacy manifests, **but** uses raw `torch.load(..., weights_only=False)` & omits ROC-AUC/ECE/Brier | `PARTIAL` |
| `scripts/predict.py` | Single-image CLI inference + optional `--explain` Grad-CAM export | Uses `DermaVisionPredictor` (integrity checked) | `IMPLEMENTED_NOT_VALIDATED` |
| `scripts/create_user.py` | Provisions salted `scrypt` local RBAC user in `artifacts/auth/users.json` | Prompts password securely when omitted; min length 8 | `IMPLEMENTED_NOT_VALIDATED` |
| `scripts/audit_dataset_governance.py` | Runs V17.0.4 4-stage `DatasetGovernanceAuditor` + archives prior JSONs + exports `v17_proposed` | Read-only over manifests; writes canonical governance & quarantine JSONs | `IMPLEMENTED_NOT_VALIDATED` *(executed on host `10:39:28Z`)* |
| `scripts/prepare_v17_clean_dataset.py` | Non-destructive clean candidate builder (`data/manifests/v17_clean_candidate/`, 13 artifacts + review PNGs) | Never edits V16 manifests or auto-converts `SCC->akiec`; hardcodes `approved_for_training: false` | `IMPLEMENTED_NOT_VALIDATED` *(executed on host `10:39:39Z`)* |
| `scripts/v17_verify_baseline.py` | Verifies 18 baseline SHA-256 digests, protects backup, optionally runs pytest + frontend build | Refuses backup overwrite (`reused_existing_trusted_backup: true`); exits non-zero on mismatch | `IMPLEMENTED_NOT_VALIDATED` *(executed on host `10:44:28Z`)* |
| `scripts/detect_duplicates.py` | Legacy V16 SHA-256 + `8x8 aHash` duplicate scanner (caused 1.58M vignette false positives) | Still imported by `tests/test_manifest_integrity.py:50` | `DEPRECATED_LEGACY` |
| `scripts/resolve_manifest_anomalies.py` | One-off V16 reconciliation quarantining 1 exact dupe + 2 label conflict pairs | Historical mutation tool superseded by `prepare_v17_clean_dataset.py` | `HISTORICAL_ONE_OFF` |
| `scripts/train_classifier_head.py` | Frozen-backbone 220-per-class head calibrator (`head_only_calibration`) | Referenced as fallback fixture in `tests/test_prediction_distinctness.py:43` | `LEGACY_BOOTSTRAP` |
| `scripts/cleanup_audit.py` | V16 cleanup & SHA-256 duplicate workspace auditor | Preserves `data/`, `artifacts/checkpoints/`, `configs/` | `UTILITY` |
| `scripts/diagnose_torch.py` | Windows MSVC/Anaconda/OpenMP `c10.dll` diagnostic utility | Read-only host check | `UTILITY` |
| `scripts/init_checkpoint.py` | Guard stub raising `RuntimeError` | Archived original saved to `archive/legacy/v17_0/init_checkpoint.py` | `ARCHIVED_GUARD` |
| `scripts/organize_workspace.py` | One-time V15/V16 folder migrator (+ `organize_workspace.ps1` uninspected) | Historical setup helper | `HISTORICAL_ONE_OFF` |

---

## 9. Dataset Governance, Manifests and Artifact Health

### 9.1 Canonical V16 Baseline (`data/manifests/`) vs. Unapproved V17 Candidate (`data/manifests/v17_clean_candidate/`)

| Corpus / Metric | Canonical V16 Baseline (`data/manifests/`) | Clean Candidate (`data/manifests/v17_clean_candidate/`) | Delta / Policy Notes |
|---|---|---|---|
| **Source Audit** | `artifacts/reports/v17_dataset_governance_audit.json` (`2026-12-02T10:39:28Z`, `519.4s`) | `data/manifests/v17_clean_candidate/v17_clean_candidate_governance_audit.json` (`2026-12-02T10:43:57Z`, `257.6s`) | Both use `v17.0.4-multiscale-aperture-ssim-ncc`, `DigestCache` v4 |
| **Total Active Records** | **`24,895`** (`17,423` train / `3,731` val / `3,741` test) | **`24,316`** (`16,990` train / `3,674` val / `3,652` test) | `-579` excluded (`-433` train / `-57` val / `-89` test) in `dataset_change_register.csv` |
| **Class Totals** | `akiec:1064, bcc:3323, bkl:2624, df:239, mel:4520, nv:12872, vasc:253` | `akiec:855, bcc:3265, bkl:2592, df:238, mel:4461, nv:12656, vasc:249` | `akiec -209, nv -216, mel -59, bcc -58, bkl -32, vasc -4, df -1` |
| **Missing / Unreadable Files** | `0` / `0` | `0` / `0` | 100% file & decode verified |
| **Leaked Real Lesions** | `0` | `0` | Authentic lesions: `22,812` baseline (`16,799 / 3,138 / 2,875`) |
| **Synthetic Singletons / Missing `patient_id`** | `2,083` singletons (`624 / 593 / 866`); `24,895` missing `patient_id` | `2,073` singletons (`620` train / `589` val / `...`); `24,316` missing `patient_id` | `patient_independence_proven: false`, `external_cohort_required: true` |
| **Level A Exact Duplicates** | `47` within-split groups (`0` cross-split, `0` conflicts) | **`0`** (`0` within-split, `0` cross-split, `0` conflicts) | Deduplicated via deterministic rank (`test > val > train`, authentic, HAM, metadata, res, ID) |
| **Level B/C Perceptual Screening** | `5,214` generated & verified (`0` budget excluded); `285` confirmed near-dupes (`2` cross-split); `667` unresolved (`90` cross-split) | `4,155` generated & verified (`0` excluded); **`0` confirmed**; `462` within-split unresolved; **`0` cross-split unresolved** | `1,219` cross-split pairs all `REJECTED_SIMILARITY`; `14` within-split `potential_label_conflicts` remain |
| **Quarantine Overlaps** | `198` (`1` PERMITTED, **`197` UNRESOLVED** HAM `akiec` vs ISIC `SCC`, `0` PROHIBITED) | `48` (`48` PERMITTED, **`0` UNRESOLVED**, `0` PROHIBITED) | Clean candidate `quarantined_records.csv` holds `1,410` rows (`628 SCC` + exclusions) |
| **Gate 7 Training Readiness** | **`integrity_gate_passed: true`**, **`dependent_training_allowed: false`** | **`integrity_gate_passed: true`**, **`dependent_training_allowed: true`** | Canonical V16 baseline intentionally blocked from dependent V17.1 training |
| **Explicit Approval Status** | `CANONICAL_BASELINE` (frozen) | **`PENDING_EXPLICIT_APPROVAL`** (`approved_for_training: false`) | Never auto-approved; requires formal review of `dataset_change_register.csv` & `unresolved_review_register.csv` |

### 9.2 Artifact Integrity, Stale Files & Historical Drift
- **Verified Baseline Protection (`docs/v17/V17_BASELINE_SNAPSHOT.json` `2026-12-02T10:44:28Z`):** `18/18` trusted baseline files matched full 64-char SHA-256 digests (`artifacts/checkpoints/best_model.pt`, `last_checkpoint.pt`, `training_history.json`, `evaluation_results.json`, `confusion_matrix.csv`, `configs/*.yaml`, canonical + legacy manifests + `quarantined_records.csv`), with `artifacts/backups/v16_baseline_backup/` preserved.
- **Residual Stale Artifacts Still on Disk:**
  - `artifacts/reports/duplicate_report.json` (`2026-11-03T15:38:23Z` legacy `aHash` report — **actively read by `/api/v1/admin/dataset/status`** because `data/processed/reports/dataset_integrity_report.json` does not exist!).
  - `artifacts/reports/metrics.json` (obsolete collapsed-model evaluation on `1,509` samples, `overall_accuracy: 0.11`, `100% bkl`, `T=1.18` — no longer read by `experiments.py` after V17.0, but left in `artifacts/reports/`).
  - `data/processed/reports/dataset_audit_ham10000_isic2019.json` (`2026-11-03T11:36:59`, pre-reconciliation `24,900` counts).
  - Preserved legacy HAM10000 manifests (`data/manifests/split_manifest.{csv,json}`, `train.csv`, `val.csv`, `test.csv`, `10,015` images = `7,007 / 1,499 / 1,509`) remain in `data/manifests/` and act as fallback in `dataset_explorer.py` if unified CSVs are absent.
  - Documentation lag: `STATE.md`, `docs/v17/V17_TEST_REPORT.md`, and `docs/v17/V17_0_4_REGRESSION_REPAIR_REPORT.md` still carry `IMPLEMENTED_NOT_VALIDATED` headers describing V17.0.4 before the host executed steps 1–8 at `10:39Z–10:44Z`.

---

## 10. Cross-Boundary Contract Alignment (`frontend` <-> `backend` <-> `ML`)

Comparing backend handlers/schemas with `frontend/src/api/client.ts` and [V17_CURRENT_FRONTEND_AUDIT.md](V17_CURRENT_FRONTEND_AUDIT.md):

| Integration Surface | Backend Behavior (`backend/app/`) | Frontend Expectation / Usage (`frontend/src/`) | Alignment / Defect |
|---|---|---|---|
| **`/api/v1/predict` (`Prediction`)** | Returns `quality`, `uncertainty`, `features`, `top_differential`, `probabilities`, `image_sha256`, `checkpoint_sha256`, `raw_logits`, no-cache headers | `ImageAnalysisScreen` consumes probabilities/ABCD/SHA provenance; **ignores `quality` and `uncertainty`** and labels probs `"calibrated"` despite `T=1.0` | **Partial misalignment** (safety warnings dropped by UI + uncalibrated `T=1.0`) |
| **`/api/v1/explain` (`ExplanationResponse`)** | Returns identical blended image in `heatmap_base64`, `contour_base64`, `heatmap_url`; `lesion_center` in original pixels `(W, H)` | `ExplainabilityScreen` stacks all three layers and computes `centroid / 224 * 100%` | **Contract bug** (`contour_base64` duplicate + pixel vs 224 coordinate mismatch) |
| **`/api/v1/batch-predict`** | Active route lacking `validate_image_upload` & size limits | `BatchAnalysisScreen` exists as an orphan screen (not reachable from sidebar/app nav) | **Orphan / unvalidated surface** |
| **`/api/v1/admin/dataset/status` & `/validate`** | `status` is **public** and reads legacy `duplicate_report.json` (`11-03`); `validate` requires `admin` role & only adds timestamp | `DatasetManagerScreen` calls both without checking user `role`, expects modern governance/duplicate fields, and mixes hardcoded HAM10000 `(7,007 / 1,499 / 1,509)` option counts | **Governance & RBAC drift** |
| **`/api/v1/evaluation` & `/experiments`** | Real artifact reads; `?run_id=` returns matching run or silently falls back to root `evaluation_results.json`; uncomputed `macro_roc_auc`/`ece` = `null` | `ExperimentsScreen` navigates to `model-evaluation` without passing `run_id`; `EvaluationScreen` displays `"—"` when `null` | **Minor fallback risk** (missing 404 or `run_id` echo mismatch if invalid `run_id` supplied) |
| **`/api/v1/admin/training/jobs`** | `POST` returns `501` (`require_role("admin")`); `GET` ignores `job_id` | Orphan `api.startTraining` / `api.trainingJob` helpers unused in `TrainingScreen` | **Cleanly replaced** by `GET /api/v1/training/history` |
| **`/api/v1/auth/login` & `/auth/me`** | `/login` returns `user.last_login`; `/auth/me` returns profile **without `last_login`** | `UserProfile` interface declares `last_login: string`; `ProfileScreen` reads `user.last_login` | **Schema drift** (`last_login` missing on `/auth/me`) |
| **`/api/v1/models/registry/activate`** | Protected by `require_role("admin")`, validates filename, returns HTTP `403` V17.0 block | `RegistryScreen` handles confirmation modal and surfaces backend error | **Clean guard** (awaiting V17.6 multi-gate promotion) |

---

## 11. Automated Testing Coverage and Verification State

### 11.1 Complete `tests/` Inventory (`17` Test Modules, `71` Test Cases + `2` Test Utilities)

Execution status in sandbox: **`NOT_EXECUTED`**. Latest recorded host run in `artifacts/v17_0_4_pytest_output.txt` (captured by host on `pytest-9.2.0`, Python `3.11.3`) lists all **71** tests:

| Test File | Tests | Scope Covered | Historical Host Result (`artifacts/v17_0_4_pytest_output.txt`) | Gaps / Caveats |
|---|---:|---|---|---|
| `tests/test_checkpoint.py` | 1 | `CheckpointManager` atomic save & strict load roundtrip | `1 passed` (historical) | Does not test scaler/resume RNG state restoration |
| `tests/test_config.py` | 4 | YAML schema validation, split sum, canonical order | `4 passed` (historical) | Only `configs/data.yaml` (no `model.yaml`/`train.yaml` schema tests) |
| `tests/test_data_validation.py` | 4 | Clean pass, missing cols, bad labels, missing images | `4 passed` (historical) | Synthetic fixtures only |
| `tests/test_dataset.py` | 2 | `HAM10000Dataset` indexing & eval transforms | `2 passed` (historical) | Synthetic fixtures only |
| `tests/test_indexing.py` | 3 | `ImageIndexer` extension filter & corrupt byte detection | `3 passed` (historical) | — |
| `tests/test_inference.py` | 1 | Synthetic `hybrid` `DermaVisionPredictor` + `GradCAM` smoke | `1 passed` (historical) | Does not assert hook cleanup |
| `tests/test_manifest_integrity.py` | 13 | Gates 1–6, legacy rejection, SHA collisions, synthetic singletons | `13 passed` (historical) | Imports deprecated `scripts/detect_duplicates.py` |
| `tests/test_model.py` | 2 | `baseline` and `hybrid` forward shape `(2, 7)` | `2 passed` (historical) | `cbam` and `transformer`-only variants untested |
| `tests/test_prediction_distinctness.py` | 5 | Distinct logits/probs, reproducibility, normalization, anti-static-fallback, diagnostics | `5 passed` (historical) | Fallback import of `scripts/train_classifier_head.py:43` if champion missing |
| `tests/test_splits.py` | 3 | Zero lesion leakage partitioning & SHA manifest save | `3 passed` (historical) | Covers legacy `DatasetSplitter` only |
| `tests/test_training.py` | 3 | `EarlyStopping`, `compute_class_weights`, 1-epoch synthetic `Trainer` + `FocalLoss` | `3 passed` (historical) | Synthetic data; does not test `scripts/train_full.py` or AMP CUDA unscale |
| `tests/test_v17_data_authenticity.py` | 5 | `/health` vs `/ready`, missing JSONs -> no fake metrics, `null` AUC/ECE preservation, fail-closed `pretrained`, static fake-literal scan | `5 passed` (historical) | Reads real/tmp endpoints via `SyncASGIClient` |
| `tests/test_v17_dataset_governance.py` | 12 | `DigestCache` invalidation, Level A/B/C/D, low-info policy/cap accounting, quarantine tiers, Gate 7, `ExternalCohortAuditor`, historical eval split preservation | `12 passed` (historical) | Comprehensive synthetic + V17-FIX020 regression coverage |
| `tests/test_v17_duplicate_quality.py` | 2 | Exact, JPEG Q80/82, resize, 90%/80% crop, WB, BCN aperture, 90° rotation FN, end-to-end regimes | `2 passed` (historical) | Synthetic regimes; V17-FIX021 multi-scale checks |
| `tests/test_v17_inference_and_gradcam_smoke.py` | 2 | Real CPU `best_model.pt` smoke & `/predict` + `/explain` + auth ASGI smoke | `2 passed` (historical) | Single image; misses multi-call hook-leak & non-224x224 checks |
| `tests/test_v17_security_and_champion.py` | 5 | `ChampionOverwriteError`, `verify_checkpoint_integrity`, scrypt/RBAC/revocation, path traversal, relative paths | `5 passed` (historical) | Missing tests for `/admin/dataset/status` RBAC, `/batch-predict`, upload caps |
| `tests/test_v17_verification_scripts.py` | 4 | `v17_verify_baseline` tamper fail, `audit_dataset_governance` history/prohibited fail, clean candidate Gate 7 roundtrip | `4 passed` (historical) | Uses monkeypatched heavy steps for speed |
| `tests/{conftest.py, asgi_client.py}` | 0 | Shared fixtures (30 synthetic images) & zero-dependency ASGI client (`SyncASGIClient`) | Support modules | Replaces `starlette.testclient` (since `httpx` is not installed) |

### 11.2 Critical Untested Surfaces
No automated tests cover:
1. `POST /api/v1/batch-predict` (invalid items, empty batch, oversized payloads, concurrent/mixed failures).
2. Upload byte limits (`UPLOAD_MAX_SIZE_MB`), spoofed magic bytes, decompression bombs, or non-224x224 Grad-CAM `lesion_center` coordinates.
3. Grad-CAM repeated-call hook accumulation (`len(layer._forward_hooks) == 0` after generation).
4. `GET /api/v1/model-info` (integrity failure / CWD invariance) and `GET /api/v1/system/monitoring`.
5. `POST /api/v1/admin/dataset/validate`, `GET /api/v1/admin/training/jobs/{job_id}`, and unauthenticated access attempts on `GET /api/v1/admin/*`.
6. `TemperatureScaler` calibration fitting (`calibration.py`), `compute_full_evaluation_metrics` (`metrics.py`), `confusion_matrix.py`, and `scripts/evaluate.py` / `dermavision.cli`.

---

## 12. Prioritized Backend, ML & Data Gaps (`BE-BUG-*`)

| ID | Severity | Subsystem | Affected File(s) | Root Cause & Impact | Recommended Fix |
|---|---|---|---|---|---|
| **`BE-BUG-001`** | **P0** | ML / Clinical Safety | `evaluation_results.json`, `train_full.py`, `inference_service.py` | V16 champion recalls only `32.99%` of melanomas (`455` FNs) and `41.61%` of `akiec`, uses uncalibrated `T=1.0`, and has zero OOD/abstention gating. | Calibrate via `TemperatureScaler` on val logits; isolate V17 challenger training with cost-sensitive/focal objectives & regularization; add OOD/quality abstention states. |
| **`BE-BUG-002`** | **P0** | Security / API | `image_validation.py`, `core/config.py`, `batch_predict.py`, `predict.py`, `explain.py` | `UPLOAD_MAX_SIZE_MB=15` is unenforced; MIME check permits `octet-stream` with no magic-byte check or `Image.MAX_IMAGE_PIXELS` bomb cap; `/batch-predict` skips `validate_image_upload` and has no batch item/byte cap. | Enforce streaming byte limit (`15 MB`), magic-byte header check (`JPEG/PNG/WEBP/BMP`), `Image.MAX_IMAGE_PIXELS`, `ImageOps.exif_transpose`, max batch count (`<=16`) & total byte cap, and wire validation into `/batch-predict`. |
| **`BE-BUG-003`** | **P0** | XAI / Memory | `src/dermavision/models/gradcam.py:42-50,74`, `explain_service.py:42` | Every `/explain` call creates a new `GradCAM` and registers permanent forward + `full_backward` hooks on shared `predictor.model.features[-1]` + uses `retain_graph=True`, leaking memory and hooks per request. | Store hook handles (`f_handle`, `b_handle`) and remove in `try/finally` (or context manager), and drop `retain_graph=True`. |
| **`BE-BUG-004`** | **P0** | Data Governance | `admin.py:47-163`, `data/manifests/v17_clean_candidate/dataset_version.json` | `/admin/dataset/status` ignores V17.0.4 `v17_dataset_governance_audit.json` & candidate status, reading legacy `2026-11-03` `aHash` `duplicate_report.json` (`1.58M` stale stats); `v17_clean_candidate/` remains unapproved and lacks external cohort / patient-ID independence. | Point `/admin/dataset/status` to canonical `v17_dataset_governance_audit.json` + quarantine report + candidate approval status; perform explicit review of `14` potential conflicts & `197` SCC/akiec boundary records; audit external CC cohort before V17.1 training. |
| **`BE-BUG-005`** | **P1** | Auth / RBAC | `security.py`, `admin.py`, `predict.py`, `batch_predict.py`, `explain.py`, `dataset_explorer.py` | `GET /admin/{dataset/status, training/history, training/jobs/{job_id}}` and all inference/dataset endpoints bypass `get_current_user` / `require_role` despite defined `ROLE_PERMISSIONS`; empty `DERMAVISION_AUTH_SECRET` falls back to ephemeral per-process bytes; `_REVOKED_JTIS` is process-local. | Require `require_role("admin")` (or `"researcher"`) on `/admin/*` GETs, optionally toggleable RBAC enforcement on inference/explorer for deployment profiles, require persistent `DERMAVISION_AUTH_SECRET` outside test mode, and add rate limiting on `/auth/login`. |
| **`BE-BUG-006`** | **P1** | Security / Ops | `model_info.py:15,21`, `inference_service.py:61`, `system.py:52`, `evaluate.py:157`, `cli.py:258` | Raw `torch.load(..., weights_only=False)` bypasses `verify_checkpoint_integrity()` in `/model-info`, `evaluate.py`, and `cli.py`; relative `Path("...")` breaks when server/script runs outside repo root. | Standardize anchored `_PROJECT_ROOT` resolution across all routes/services and require `verify_checkpoint_integrity()` before loading any checkpoint metadata/weights. |
| **`BE-BUG-007`** | **P1** | Evaluation / Calibration | `scripts/evaluate.py`, `src/dermavision/evaluation/{calibration,metrics,confusion_matrix}.py`, `experiments.py` | Existing `TemperatureScaler`, `compute_ece`, and `compute_full_evaluation_metrics` (ROC-AUC, ECE, Top-2, weighted F1) are unwired in `scripts/evaluate.py` and `scripts/train_full.py`, causing `evaluation_results.json` & `/evaluation` to return `null` for `macro_roc_auc` and `expected_calibration_error`. | Wire `TemperatureScaler` (fitted on `unified_val.csv` logits, hash-bound artifact) and `compute_full_evaluation_metrics` + Brier/PR-AUC into evaluation scripts. |
| **`BE-BUG-008`** | **P1** | XAI Contract | `explain_service.py:45-51`, `gradcam.py:137-149` | Returns blended image as `contour_base64` duplicate, returns unnormalized pixel `lesion_center` (breaking UI `/ 224` assumption), and targets `features[-1]` before `cbam`/`transformer`. | Add normalized `lesion_center_norm` + `image_dimensions` alongside legacy `lesion_center`, separate pure heatmap from blended overlay, fix or deprecate `contour_base64`, and hook post-attention layers + add Attention Rollout/sanity checks. |
| **`BE-BUG-009`** | **P1** | ML Pipeline Parity | `src/dermavision/cli.py`, `scripts/train_full.py`, `configs/train.yaml` | `cli.py:train_command` runs sampled `max_image_check=50`, skips Gate 7, and targets `artifacts/checkpoints/`; V16 training showed strong post-Epoch-6 overfitting (`val_loss 0.80 -> 1.52`). | Update `cli.py` to enforce full Gate 7 + run isolation (`training_runs/`), reconcile `configs/train.yaml` vs `train_full.py` LR/patience settings, and add warmup/regularization controls. |
| **`BE-BUG-010`** | **P1** | Performance / Concurrency | `predict.py`, `batch_predict.py`, `explain.py`, `system.py`, `dataset_explorer.py` | Blocking CPU Torch/PIL/feature math executes inside `async def` handlers; `system.py` runs synchronous `rglob("*")` over 25k+ files in `data/`; `dataset_explorer.py` caches `_cached_df` permanently per process without invalidation or `v17_clean_candidate` selection. | Run heavy CPU/IO work via FastAPI `run_in_threadpool` (or sync `def` workers), compute storage telemetry async/bounded or cache-backed, and add cache invalidation/manifest selection to `dataset_explorer.py`. |
| **`BE-BUG-011`** | **P2** | Admin Routes | `backend/app/api/routes/admin.py` | `POST /admin/dataset/validate` only re-reads existing JSON without running validation; `GET /admin/training/jobs/{job_id}` ignores `job_id`; `/admin/training/history` duplicates `/training/history`; `POST /admin/training/jobs` is a `501` stub. | Implement id-aware run lookup cleanly, remove duplicate route alias (after frontend cleanup), and clarify/trigger light manifest integrity verify in `/dataset/validate`. |
| **`BE-BUG-012`** | **P2** | Packaging / Env Config | `backend/requirements.txt`, `requirements.txt`, `pyproject.toml`, `.env.example` | `backend/requirements.txt` omits `pandas` & `pyyaml` and drifts `pydantic` (`>=2.0.0` vs `>=2.5.0`); `.env.example` declares 7 path/port vars ignored by Python code; `scikit-learn` missing in runtime `.venv`. | Unify dependency constraints across `requirements.txt` and `backend/requirements.txt` (or shared lockfile) and wire documented `DERMAVISION_*` env overrides cleanly. |
| **`BE-BUG-013`** | **P2** | Artifact & Doc Hygiene | `STATE.md`, `V17_TEST_REPORT.md`, `V17_0_4_REGRESSION_REPAIR_REPORT.md`, `project_structure.md`, `artifacts/reports/metrics.json`, `dataset_audit_ham10000_isic2019.json` | V17 docs lag behind completed `10:39Z–10:44Z` runs (`IMPLEMENTED_NOT_VALIDATED`); obsolete `0.11`-acc `metrics.json` & pre-reconciliation `24,900` JSON remain in active report dirs; `project_structure.md` lists non-existent `events.py`. | Archive obsolete V15/pre-V16 report JSONs under `archive/legacy/`, refresh `STATE.md`/`V17_TEST_REPORT.md` from snapshot, and sync `project_structure.md`. |
| **`BE-BUG-014`** | **P2** | QA / Testing | `tests/` | No test coverage for `/batch-predict`, upload size/magic/bomb rejection, Grad-CAM hook leaks, `/model-info`, `/system/monitoring`, `TemperatureScaler` calibration, or `cli.py`. | Add pytest coverage across all endpoint failure modes, hook removal (`assert len(layer._forward_hooks) == 0`), batch bounds, and calibration NLL/ECE checks. |
| **`BE-BUG-015`** | **P3** | API Schema Consistency | `backend/app/api/routes/auth.py:85-97`, `explain.py`, `batch_predict.py` | `/auth/me` omits `last_login` field returned by `/auth/login`; `/explain` and `/batch-predict` omit `X-Request-ID` response headers; no global JSON error handler hides raw server tracebacks. | Harmonize `UserProfile` fields on `/auth/me`, attach `X-Request-ID` middleware globally, and sanitize unhandled 500 JSON responses. |
| **`BE-BUG-016`** | **P3** | Logging & Test Hygiene | `inference_service.py:219-225`, `tests/test_prediction_distinctness.py:43` | Logger records raw upload filename & logits; `test_prediction_distinctness.py` retains a fallback importing `scripts.train_classifier_head` if `best_model.pt` is absent. | Log safe sanitized filename stem/hash only and fail fast if `best_model.pt` test fixture/champion is absent rather than invoking head-only calibrator. |

---

## 13. Dependency and Compatibility Constraints for Future V17 Enhancements

Any V17.1+ modification to the backend, ML engine, or dataset layer must respect these verified repository constraints:
1. **Immutable V16 Champion & Benchmark:** Never overwrite `artifacts/checkpoints/best_model.pt` (`88273cdd...15428`), `artifacts/backups/v16_baseline_backup/`, or canonical V16 manifests (`data/manifests/unified_{train,val,test}.csv`) during training or candidate prep. Keep `data/manifests/unified_test.csv` (`3,741` records) frozen as the historical comparison benchmark.
2. **Taxonomy & Checkpoint Contract:** Preserve the canonical 7-class alphabetical mapping (`akiec: 0, bcc: 1, bkl: 2, df: 3, mel: 4, nv: 5, vasc: 6`) identically across YAML configs, `CheckpointManager`, `Prediction` responses, and `frontend/src/types.ts`.
3. **Explicit Candidate Approval & Patient Provenance Boundary:** Do not bypass `approved_for_training: false` in `data/manifests/v17_clean_candidate/dataset_version.json` or `Gate 7`. Note that patient-level independence remains unprovable internally (`24,895` / `24,316` missing `patient_id`, `2,083` / `2,073` synthetic singletons), requiring an audited external cohort (`ExternalCohortAuditor`) for S4 external validation claims.
4. **Offline / CPU Environment Constraints:** Production `.venv` runs CPU-only PyTorch (`2.15.0+cpu`, Windows 10) without `scikit-learn`, `scipy`, `timm`, or `httpx`, and offline CI/test environments cannot download pretrained ImageNet weights (`efficientnet.py` raises `RuntimeError` if `pretrained=True` fails). Tests must remain runnable offline via `SyncASGIClient`.
5. **REST API Contract Preservation:** Active frontend (`frontend/src/api/client.ts`) depends on `/api/v1/*` routes, legacy alias keys on `Prediction` (`predicted_class`, `confidence`, `model_variant`), and explicit `null` handling for uncomputed metrics.

---

## 14. Safe Non-Destructive Enhancement Roadmap (`V17.1+` Milestones)

1. **V17.0.5 — Backend Hardening, XAI Integrity & Auth/Governance Alignment (No Retraining):**
   - Fix `GradCAM` hook handle cleanup + remove `retain_graph=True` (`BE-BUG-003`), add normalized coords + clean overlay/pure-heatmap fields (`BE-BUG-008`), enforce upload size (`15 MB`), magic-byte, decompression-bomb, and `/batch-predict` bounds (`BE-BUG-002`), anchor `_PROJECT_ROOT` & enforce `verify_checkpoint_integrity` in `/model-info`, `evaluate.py`, and `cli.py` (`BE-BUG-006`), move inference/Grad-CAM/storage-scan off the async event loop (`BE-BUG-010`), connect `/admin/dataset/status` to `v17_dataset_governance_audit.json` (`BE-BUG-004`), protect `/admin/*` GET routes (`BE-BUG-005`), and archive obsolete V15 report files & update stale docs (`BE-BUG-013`).
2. **V17.1-PREP — Candidate Governance Adjudication & External Cohort Ingestion:**
   - Complete documented review of the `14` within-split `potential_label_conflicts` and cross-source `akiec`/`SCC` policy before formally toggling explicit approval on `v17_clean_candidate/` (if approved).
   - Register and validate a non-overlapping, CC-licensed dermoscopy external validation cohort via `ExternalCohortAuditor`.
3. **V17.1 — Post-Hoc Calibration, Complete Evaluation & OOD Abstention (`BE-BUG-001` / `BE-BUG-007`):**
   - Wire `TemperatureScaler` (fitted strictly on `unified_val.csv`, persisted with bound checkpoint SHA-256) and `compute_full_evaluation_metrics` (`macro_roc_auc`, PR-AUC, ECE, Brier score, reliability bins) into `scripts/evaluate.py`.
   - Add deterministic image quality + OOD/abstention gating in `inference_service.py` while keeping inference API backward compatible.
4. **V17.2+ — Isolated Melanoma-Sensitive Challenger Experiments & Multi-Gate Promotion:**
   - Launch isolated `artifacts/training_runs/<exp_id>/` experiments (differential LR + warmup, dropout/weight-decay/augmentation regularization, focal / cost-sensitive loss, validation-derived melanoma triage threshold) strictly on the approved dataset, benchmark against frozen V16 metrics and the external cohort, and implement gated promotion before enabling `POST /api/v1/models/registry/activate`.

---

## 15. Summary Counts and Unverified Items

### 15.1 Exact Calculated Inventory Counts

| Category | Exact Count | Breakdown / Scope |
|---|---:|---|
| **FastAPI HTTP Route Handlers** | **26** | `3` root (`main.py`) + `23` `/api/v1` across `11` route modules (`0` `VERIFIED_RUNTIME`, **`11`** `IMPLEMENTED_NOT_VALIDATED`, **`15`** `PARTIAL`) |
| **Backend Modules Inspected (`backend/app/`)** | **20** | `main.py`, `2` `core/` (`config`, `security`), `router.py`, `11` `routes/`, `2` `schemas/`, `3` `services/` *(excluding empty `__init__.py`)* |
| **ML & Data Package Modules (`src/dermavision/`)** | **24** | `4` top-level + `8` `data/` + `5` `models/` (incl. `models/__init__.py`) + `3` `engine/` + `3` `evaluation/` + `1` `inference/` |
| **Operational / Legacy Scripts (`scripts/`)** | **14** | Inspected `14` Python scripts (`1` also invoked via `dermavision.cli:main` entry point) |
| **Automated Test Suite (`tests/`)** | **17 modules / 71 tests** | `11` core/V16 test modules (`41` tests) + `6` V17 modules (`30` tests) + `2` utility files (`conftest.py`, `asgi_client.py`) |
| **Prioritized Gap Backlog (`BE-BUG-001..016`)** | **16** | **`4` P0 (Critical)**, **`6` P1 (High)**, **`4` P2 (Medium)**, **`2` P3 (Low)** |
| **Canonical V16 vs. Clean Candidate Dataset** | **24,895** vs. **24,316** | Baseline `17,423 / 3,731 / 3,741` (`0` missing/unreadable, `0` leaked real lesions, `dependent_training_allowed: false`); Candidate `16,990 / 3,674 / 3,652` (`579` excluded, `approved_for_training: false`, standalone `dependent_training_allowed: true`) |

### 15.2 Unverified / `NOT_EXECUTED` Items
- **Live Server & Endpoint Execution:** Running `uvicorn backend.app.main:app`, checking live HTTP status codes/CORS/headers/serialization, `/predict` + `/batch-predict` + `/explain` live inference latency, and `/admin/dataset/validate` RBAC responses (`NOT_EXECUTED`).
- **Live Test & Lint Execution:** Re-running `.venv/Scripts/python.exe -m pytest -v` and `ruff check` in the current working tree (`NOT_EXECUTED`; `artifacts/v17_0_4_pytest_output.txt` `71 passed in 10.91s` and `V17_BASELINE_SNAPSHOT.json` `71 passed in 17.18s` are historical host records from `2026-12-02T10:44Z`).
- **Live Cryptography & Binary Reads:** Direct runtime SHA-256 verification of `.pt` checkpoints, inspecting binary `.pt` keys at runtime, reading `.env` or `artifacts/auth/users.json` (excluded for secret safety), and running `git status` (`NOT_EXECUTED`).
- **Uninspected Auxiliary Files:** `scripts/organize_workspace.ps1` and individual visual PNGs inside `artifacts/reports/v17_conflict_review_panels/` or raw dataset image binaries were not opened.
