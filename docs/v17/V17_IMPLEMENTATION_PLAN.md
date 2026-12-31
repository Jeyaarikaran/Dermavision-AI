# DermaVision AI V17 — Incremental Phased Implementation Plan

> **Version:** 1.0.0  
> **Baseline:** DermaVision AI V16 (`efficientnet_b0`, `full_finetune`, Epoch 6, `best_model.pt`)  
> **Target Maturity:** S4 — Advanced Research, Reliable AI & Independent Validation  
> **Execution Rule:** Complete and validate each phase in dependency order; preserve V16 `best_model.pt` and raw datasets at all times.

---

## 1. Experiment & Execution Governance Policy

1. **V16 Champion Immutability:** `artifacts/checkpoints/best_model.pt` and `artifacts/training_history.json` / `artifacts/evaluation_results.json` must be preserved intact as `V16_CHAMPION` under `artifacts/model_registry/`. No V17 challenger run may overwrite them.
2. **No Auto-Launched Expensive Training:** Do NOT automatically launch multi-epoch full training runs on the 17,423-image CPU pipeline (~6.4h per run). Always validate via a deterministic `--epochs 1 --max-batches 5` smoke test first and provide exact CLI commands + hardware notes to the user.
3. **Zero Hyperparameter Tuning on Test Cohort:** All loss weighting, architecture selection, threshold tuning (Melanoma Alert Engine), ensemble weights, and temperature scaling must be fitted strictly on `unified_train.csv` and `unified_val.csv`.
4. **No Unvalidated Promotion:** Challengers are promoted only through explicit manual approval after passing dataset integrity, melanoma sensitivity/precision, BCC non-regression, calibration, and runtime compatibility gates.

---

## 2. Dependency-Ordered Upgrade Roadmap (V17.0 – V17.8)

### V17.0 — Foundation, Critical Safety, Data Authenticity & Dataset Governance

#### Stage A — Baseline Verification & Backup Utility
- **Deliverables:** `docs/v17/V17_REPOSITORY_AUDIT.md`, `docs/v17/V17_IMPLEMENTATION_PLAN.md`, `docs/v17/V17_BASELINE_SNAPSHOT.json`, `docs/v17/V17_RISK_REGISTER.md`, `scripts/v17_verify_baseline.py`.
- **Gate:** Local execution of `scripts/v17_verify_baseline.py --backup --update-snapshot --run-checks` locks `best_model.pt` SHA-256 and copies immutable backup under `artifacts/backups/v16_baseline_backup/` with champion metadata at `artifacts/model_registry/v16_champion_record.json`.

#### Stage B — Critical Security & Champion Protection *(Implemented BEFORE Training)*
- **Resolves:** `V17-RC002`, `V17-RC003`, `V17-RC004`, `V17-RC011` (ID/traversal), `V17-RC014`, `V17-RC015` (`backend` containment), `V17-RC020`.
- **Implementation:**
  - `src/dermavision/engine/checkpoint.py`, `src/dermavision/engine/trainer.py`, `scripts/train_full.py`, `src/dermavision/inference/predictor.py`: Write-protect `best_model.pt` (`ChampionOverwriteError`), verify checkpoint SHA-256 and canonical 7-class metadata (`CheckpointIntegrityError`), isolate runs under `artifacts/training_runs/<experiment_id>`, fix `scaler.unscale_()` ordering, restore `best_val_f1` & `early_stopping` state on `--resume`, and enforce `seed_everything()`.
  - `backend/app/core/security.py`, `scripts/create_user.py`, `backend/app/api/routes/auth.py`, `registry.py`, `admin.py`, `dataset_explorer.py`, `backend/app/main.py`: Replace `DEMO_USER` & static token with salted `scrypt` password hashing, expiring `dv1.` HMAC-SHA256 bearer tokens, token revocation, admin RBAC, strict `image_id`/`.pt` validation, HTTP 403 V17.0 guard on direct registry activation, CORS & security headers, relative-only paths, and localhost-only dev binding (`127.0.0.1`).

#### Stage C — Eliminate Fabricated Runtime Data & Legacy Artifacts
- **Resolves:** `V17-RC005`, `V17-RC007`, `V17-RC008`, `V17-RC013`, `V17-RC018`, `V17-RC019`, `V17-RC023`, `V17-RC024`.
- **Implementation:**
  - Archive `scripts/init_checkpoint.py` and V15 `artifacts/reports/metrics.json` under `archive/legacy/v17_0/`.
  - Separate `/health` (liveness) from `/ready` (PyTorch + checkpoint SHA-256 + manifest check), remove silent `weights=None` fallback in `efficientnet.py`, remove `FALLBACK_EXPERIMENTS` and hardcoded `0.95`/`0.035`/`2685.0`/`65.0`, expose real `GET /training/history`, fix `EvaluationScreen.tsx` `NaN%` mismatch, and purge all fake metrics/defaults/logs across frontend screens.

#### Stage D — Dataset Governance, Full-Manifest Auditing & External Cohort Guard
- **Resolves:** `V17-RC009`, `V17-RC022` (data foundation).
- **Implementation:**
  - `src/dermavision/data/governance.py` & `scripts/audit_dataset_governance.py`: `DigestCache` (SHA-256 + decode integrity + full DCT pHash + 80% center-crop DCT pHash + dHash), `O(N)` band-indexed Hamming search (`<= 7`), provenance/synthetic-singleton/missing-metadata/quarantine audit, conflict-aware `v17_proposed` export under `artifacts/reports/v17_proposed/`, and `ExternalCohortAuditor`.
  - Upgrade `IntegrityGatekeeper` Gate 4 & Gate 5 defaults (`max_image_check=None`, `sample_hash_size=None`) for 100% deterministic verification.

#### Stage E & F — Documentation Reconciliation & Foundation Verification Gate
- **Deliverables:** Reconciled docs (`STATE.md`, `docs/model-card.md`, `docs/experiment-results.md`, `docs/dataset-card.md`, historical banners on legacy V15 guides), `docs/v17/V17_FOUNDATION_REPORT.md`, `V17_DATA_GOVERNANCE_REPORT.md`, `V17_SECURITY_CONTAINMENT_REPORT.md`, `V17_TEST_REPORT.md`, fixed `tests/test_config.py`, and new V17.0 tests (`test_v17_security_and_champion.py`, `test_v17_data_authenticity.py`, `test_v17_dataset_governance.py`).
- **Acceptance Gate:** Execution of `v17_verify_baseline.py --backup --update-snapshot --run-checks`, `audit_dataset_governance.py`, `pytest -v`, and `frontend` `npm run build` / `npx tsc --noEmit`. Do NOT proceed to V17.1+ optimization or full training until V17.0 passes locally.

---

### V17.1 — Melanoma Recall Optimization & Advanced Training Engine (Phases 4 & 5)

- **Resolves:** `V17-RC001`, `V17-RC004`, `V17-RC006`, `V17-RC014`.
- **Implementation:**
  - Run-scoped artifact storage under `artifacts/training_runs/<exp_id>_<run_id>/` (protecting V16 `best_model.pt`).
  - Configurable loss factory (`src/dermavision/training/losses.py`): Standard CE, Weighted CE, Focal Loss, Class-Balanced CE (effective number of samples), Class-Balanced Focal Loss, Label Smoothing, Cost-Sensitive malignant weighting, Multi-Task Loss — statistics strictly computed from `unified_train.csv`.
  - Controlled sampling module (`WeightedRandomSampler`, class-balanced batch sampling, train-only minority oversampling, hard-example mining) with guard against double-weighting explosion.
  - Unified training engine fixes: move `check_gradients` after `scaler.unscale_`, gradient accumulation, LR warmup + cosine annealing, resume `best_val_f1` + `EarlyStopping` + RNG recovery, `seed_everything()`, JSON/CSV/TensorBoard-compatible structured epoch history, conservative dermoscopy augmentations, and `--smoke-test` (`--epochs 1 --max-batches 5`).
  - Melanoma false-negative diagnostic analyzer & validation-derived **Melanoma Alert Engine** (sensitivity-specificity & PR curve thresholding preserving 7-class predictions separately from the review flag).
- **Verification:** Loss/sampler/trainer unit tests, resume monotonicity test, and 1-epoch smoke test (`V16` checkpoint SHA-256 unchanged).

---

### V17.2 — Attention Intelligence & Multi-Task Learning (Phase 3A)

- **Resolves:** `V17-RC016` (Models A, B, G).
- **Implementation:**
  - **Model A (`efficientnet_b0_optimized`):** Enhanced regularization (configurable dropout `0.3`, differential LRs, warmup).
  - **Model B (`cbam`):** Configurable CBAM placement, residual option, shape compatibility, verified Grad-CAM target layer hook compatibility.
  - **Model G (`multitask`):** Shared backbone with primary 7-class head + auxiliary binary `mel`-vs-non-`mel` head using configurable combined loss.
- **Verification:** Forward/backward/Grad-CAM shape & gradient tests across Models A, B, G.

---

### V17.3 — Advanced Model Laboratory & Experiment Matrix (Phase 3B & Phase 9)

- **Resolves:** `V17-RC016` (Models C–F, H) and creates Experiment Registry (`EXP-00`–`EXP-15`).
- **Implementation:**
  - **Model C (`efficientnet_b2` / `efficientnet_b3`)** & **Model D (`convnext_tiny`)**: Native `torchvision` pretrained backbones with unified 7-class heads.
  - **Model E (`vit` / `deit`):** Compatible lightweight transformer wrapper (native `torchvision` / optional `timm`) with unified 224/resolution config.
  - **Model F (`hybrid`):** Dual-branch CNN–Transformer fusion with layer normalization and 2D interpolated positional embeddings (fixing `V17-RC016` `>49` token crash).
  - **Model H (`ensemble`):** Validation-weighted ensemble verifier enforcing identical canonical class order, preprocessing compatibility, and checkpoint integrity checks.
  - **Experiment Manager (`EXP-00`–`EXP-15`):** Tracks Git commit, dataset/manifest hashes, hardware, dependency versions, duration, metrics, and strict status machine (`NOT_STARTED`, `CONFIGURED`, `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`, `CANCELLED`, `VALIDATED`, `REJECTED`).
- **Verification:** Architecture initialization, serialization, inference latency/memory benchmark & experiment state-machine unit tests.

---

### V17.4 — Calibration, Uncertainty & OOD Reliable AI (Phase 6)

- **Resolves:** `V17-RC010`.
- **Implementation:**
  - Post-hoc `calibration.py` runner fitted strictly on `unified_val.csv` logits, storing checkpoint SHA-256, val manifest SHA-256, pre/post NLL, ECE, MCE, Brier score, reliability diagram bins, and class-wise calibration; refuses mismatched checkpoint hashes.
  - Uncertainty engine: MSP, Shannon entropy, top-2 margin, MC Dropout (where dropout layers exist), ensemble disagreement, optional embedding distance.
  - Quality & OOD abstention detector for corrupted, low-sharpness, blank/low-entropy, or out-of-distribution inputs, outputting one of 7 explicit research decision states (`PREDICTION_AVAILABLE`, `LOW_CONFIDENCE`, `SPECIALIST_REVIEW_REQUIRED`, `UNSUPPORTED_INPUT`, `IMAGE_QUALITY_INSUFFICIENT`, `MODEL_UNAVAILABLE`, `INFERENCE_FAILED`).
- **Verification:** Calibration fit & mismatch rejection tests, MC-Dropout variance test, and synthetic OOD / blurry image abstention tests.

---

### V17.5 — Advanced Explainable AI Studio (Phase 7)

- **Resolves:** `V17-RC012`.
- **Implementation:**
  - Fix Grad-CAM hook leak (`try/finally` removal), drop `retain_graph=True`, return normalized `[0..1]` hotspot coordinates + pure heatmap vs overlay separately.
  - Expand `explainability/` with Grad-CAM++, Integrated Gradients, Occlusion Sensitivity, optional Score-CAM, and transformer attention rollout where compatible.
  - Add parameter-randomization sanity check and explicit disclaimer that attribution maps are not segmentation masks or medical proof.
- **Verification:** Hook cleanup verification, non-224×224 coordinate alignment tests, multi-method API tests, and sanity check test.

---

### V17.6 — Backend Enhancement, Security & Modern V17 Frontend (Phases 10, 11, 12, 13)

- **Resolves:** `V17-RC002`, `V17-RC003`, `V17-RC011`, `V17-RC015`, `V17-RC020`.
- **Implementation:**
  - **Security:** PBKDF2/Argon2 password hashing, signed expiring session tokens, RBAC (`admin` vs `researcher`), upload size/pixel/magic-byte/EXIF-stripping guards, batch upload parity, CORS lock (`settings.CORS_ORIGINS`), rate limiting, security headers, relative-only API paths, production error sanitization, audit logging.
  - **Model Registry (Phase 10):** Versioned registry under `artifacts/model_registry/` preserving V16 champion, multi-gate challenger promotion validation, manual approval, rollback, and immutable promotion audit log.
  - **Backend API (Phase 11):** Modular services + backward-compatible `/api/v1/` routes including `/predict`, `/predict/batch` (alias `/batch-predict`), `/image/quality`, `/explain`, `/models`, `/models/compare`, `/evaluation`, `/evaluation/calibration`, `/evaluation/melanoma`, `/evaluation/fairness`, `/experiments`, `/training/history`, `/datasets/integrity`, `/system/resources`, `/health`, `/ready`, `/reports/generate`.
  - **Frontend V17 Redesign (Phase 12):** Modern "DermaVision AI V17 — Advanced Dermatological Intelligence" workstation with React `ErrorBoundary`, dark/light deep-navy research aesthetic, accessibility/reduced-motion support, and all 20 required views (preserving existing routes cleanly and surfacing zero fabricated data).
- **Verification:** API security & integration tests (`TestClient`), TypeScript `tsc -b`, Vite `npm run build`, and frontend static audit.

---

### V17.7 — Independent Research Validation & Evaluation Analytics (Phases 8 & 17)

- **Resolves:** `V17-RC017`, `V17-RC022`.
- **Implementation:**
  - Tie-aware ROC-AUC, PR-AUC, Specificity, MCC, Cohen's Kappa, MCE, Brier, selective risk-coverage, lesion-grouped bootstrap 95% CIs, model parameter/latency/peak-memory profiling.
  - Dedicated Melanoma Research Analytics module & Robustness evaluator (Gaussian blur, brightness/exposure, JPEG compression, resize, modest rotation, source shift — kept separate from clean test benchmark).
  - Subgroup fairness module gated on metadata sufficiency; external validation runner (`PENDING_EXTERNAL_DATA` if cohort absent).
- **Verification:** Statistical metric unit tests, robustness smoke run on validation sample, and reproducible evaluation report generation.

---

### V17.8 — Hardware Acceleration, MLOps, Testing & Final Release Qualification (Phases 14–16)

- **Resolves:** `V17-RC021`, `V17-RC025`.
- **Implementation:**
  - Environment validator, CPU/CUDA/Colab/Kaggle guides, optional ONNX export + parity test, pinned `requirements-lock.txt`, CI workflow, `Dockerfile`, and full documentation suite (`README.md`, `STATE.md`, `CHANGELOG.md`, `V17_ARCHITECTURE.md`, `V17_SECURITY_REPORT.md`, `V17_TEST_REPORT.md`, `V17_PERFORMANCE_REPORT.md`, `V17_FINAL_STATUS_REPORT.md`, `calibration-report.md`, `external-validation-report.md`, `deployment-guide.md`, `API-documentation.md`, `research-limitations.md`).
  - Complete automated `pytest` (dataset, model, calibration/uncertainty, inference, backend security/API, regression) + `frontend` build/check suite.
  - Final S4 qualification gate check against Section 25 criteria — reporting pending external validation honestly if external cohort data is not supplied locally.
