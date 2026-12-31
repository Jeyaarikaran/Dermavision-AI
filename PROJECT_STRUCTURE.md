# DermaVision AI — Comprehensive Project Folder Structure & Architecture Reference

> **V17.0.5 Update Note:** Security containment ([backend/app/core/security.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/backend/app/core/security.py), [scripts/create_user.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/create_user.py)), baseline/governance verification ([scripts/v17_verify_baseline.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/v17_verify_baseline.py), [scripts/audit_dataset_governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/audit_dataset_governance.py), [scripts/prepare_v17_clean_dataset.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/prepare_v17_clean_dataset.py), [src/dermavision/data/governance.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/governance.py), [src/dermavision/data/integrity.py](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/src/dermavision/data/integrity.py)), V17 reports ([docs/v17/](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/)), scoped Grad-CAM/upload hardening, and audited V17 frontend screens live in the current workspace. See [`STATE.md`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/STATE.md).

> **Document Version:** 1.3.0  
> **Status:** Aligned with V17.0.5 Implementation  
> **Date:** December 7, 2026  
> **Project Root:** `c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI`

---

## 1. Project Overview

| Attribute | Details |
| :--- | :--- |
| **Project Name** | **DermaVision AI** |
| **Mission / Purpose** | Educational & research dermoscopic skin-lesion classification platform targeting 7 diagnostic classes |
| **Target Diagnostic Classes (7)** | `akiec` (Actinic keratoses), `bcc` (Basal cell carcinoma), `bkl` (Benign keratosis), `df` (Dermatofibroma), `mel` (Melanoma), `nv` (Melanocytic nevus), `vasc` (Vascular lesions) |
| **Dataset Targets** | HAM10000 (*Human Against Machine with 10,000 training images*) + ISIC 2019 expansion |
| **Primary Languages** | Python 3.10+ (Backend & ML Pipeline), TypeScript / JSX (Frontend UI) |
| **Core Frameworks** | FastAPI, Uvicorn, Pydantic v2, PyTorch/Torchvision, React 18, Vite 6 |
| **Component Libraries** | Lucide React |
| **Safety Notice** | Research and educational prototype only. Not intended or certified for clinical diagnosis. |

### Application Entry Points
1. **Python CLI Package Entry Point:** `dermavision` (points to `dermavision.cli:main` in [pyproject.toml](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/pyproject.toml)).
2. **FastAPI Web Server Entry Point:** `backend.app.main:app` (serves REST endpoints on port 8000).
3. **React Single Page Application Entry Point:** `frontend/index.html` &rarr; `frontend/src/main.tsx` (hosted via Vite on port 5173).

---

## 2. Target Clean Directory Tree

```text
c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI\
├── .env.example                                # Environment variable documentation template
├── .gitignore                                  # Git exclusion list (data, venv, caches, artifacts)
├── README.md                                   # Repository introduction and getting started
├── pyproject.toml                              # PEP 621 package metadata & dev tool config (ruff, pytest)
├── requirements.txt                            # Core runtime Python dependencies
├── requirements-dev.txt                        # Development & testing Python dependencies
├── PROJECT_STRUCTURE.md                        # Architecture and directory reference
├── CLEANUP_REPORT.md                           # Comprehensive audit & gap analysis report
│
├── configs/                                    # Strict YAML configurations validated by Pydantic
│   ├── data.yaml                               # Data directories, schema, 7 classes, 70/15/15 splits
│   ├── model.yaml                              # EfficientNet-B0 architecture, variant, hyperparameters
│   └── train.yaml                              # Optimizer (AdamW), cosine scheduler, early stopping
│
├── data/                                       # Centralized dataset repository
│   ├── raw/                                    # Immutable raw data sources (git-ignored)
│   │   ├── ham10000/
│   │   │   ├── HAM10000_metadata.csv           # 10,015 clinical ground truth records
│   │   │   ├── HAM10000_images_part_1/         # Part 1 dermoscopy images (5,000 files)
│   │   │   └── HAM10000_images_part_2/         # Part 2 dermoscopy images (5,015 files)
│   │   └── isic2019/
│   │       ├── images/                         # [Placeholder] ISIC 2019 image storage
│   │       └── metadata/                       # [Placeholder] ISIC 2019 metadata CSVs
│   ├── processed/
│   │   └── reports/                            # Data validation JSON and text reports
│   ├── manifests/                              # Versioned, reproducible dataset split partitions
│   │   ├── unified_train.csv                   # Canonical training split (17,423 records)
│   │   ├── unified_val.csv                     # Canonical validation split (3,731 records)
│   │   ├── unified_test.csv                    # Canonical held-out test benchmark (3,741 records)
│   │   ├── unified_split_manifest.csv          # Unified canonical split index (24,895 records)
│   │   ├── quarantined_records.csv             # Excluded records (633 rows)
│   │   └── v17_clean_candidate/                # Deduplicated clean candidate (PENDING_EXPLICIT_APPROVAL)
│   └── README.md                               # Data architecture documentation
│
├── src/                                        # Core Python ML source package (PEP 517/518)
│   └── dermavision/
│       ├── __init__.py                         # Package version (__version__ = "0.1.0")
│       ├── cli.py                              # CLI interface (validate-data, prepare-data, train)
│       ├── config.py                           # Pydantic v2 strict configuration loader & validators
│       ├── logging_config.py                   # Structured console + rotating file logger
│       ├── reproducibility.py                  # Seed management (PyTorch/NumPy/Python) & SHA-256 utilities
│       │
│       ├── data/                               # Data loading and preprocessing submodule
│       │   ├── __init__.py
│       │   ├── dataset.py                      # PyTorch HAM10000Dataset with split filtering
│       │   ├── governance.py                   # V17.0.4 multiscale duplicate, quarantine & Gate 7 engine
│       │   ├── indexing.py                     # Image indexer with duplicate stem & corruption guard
│       │   ├── integrity.py                    # Canonical manifest integrity & baseline verifier
│       │   ├── splits.py                       # Zero-leakage lesion-grouped stratified splitting
│       │   ├── transforms.py                   # Data augmentation & deterministic eval transforms
│       │   └── validation.py                   # Metadata schema checker & JSON/text auditor
│       │
│       ├── models/                             # Model architectures submodule
│       │   ├── __init__.py                     # Model factory (create_model)
│       │   ├── cbam.py                         # Channel & Spatial Attention Module
│       │   ├── transformer.py                  # Vision Transformer & spatial self-attention bridge
│       │   ├── efficientnet.py                 # EfficientNet-B0 + CBAM + Transformer 3-way hybrid
│       │   └── gradcam.py                      # Scoped PyTorch Grad-CAM & RGBA contour attribution
│       │
│       └── engine/                             # Training & optimization submodule
│           ├── __init__.py
│           ├── callbacks.py                    # EarlyStopping & metric monitor
│           ├── checkpoint.py                   # Atomic model saving, top-k retention, and resume
│           └── trainer.py                      # Mixed-precision (AMP) training loop & Macro-F1 eval
│
├── backend/                                    # FastAPI REST Backend Service
│   ├── requirements.txt                        # FastAPI service dependencies
│   └── app/
│       ├── __init__.py
│       ├── main.py                             # FastAPI application factory & CORS setup
│       ├── core/
│       │   ├── __init__.py
│       │   ├── config.py                       # App settings, CORS origins, class codes
│       │   └── security.py                     # Scrypt password hashing, HMAC tokens & RBAC guards
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── model_info.py                   # Model architecture metadata schema
│       │   └── prediction.py                   # Prediction, ABCD, and Grad-CAM schemas
│       ├── services/
│       │   ├── __init__.py
│       │   ├── explain_service.py              # Grad-CAM spatial heatmap & contour generator
│       │   ├── image_validation.py             # Bounded stream reads, magic bytes, EXIF strip & bomb guard
│       │   └── inference_service.py            # ABCD biomarker calculation & temperature scaling
│       └── api/
│           ├── __init__.py
│           ├── router.py                       # Central /api/v1 router
│           └── routes/
│               ├── __init__.py
│               ├── admin.py                    # V17 dataset governance status & RBAC training job routes
│               ├── auth.py                     # Scrypt authentication, token revocation & /auth/me
│               ├── batch_predict.py            # Multi-image inference endpoint (max 16 files / 64 MB)
│               ├── dataset_explorer.py         # Manifest explorer, image serving & /datasets/integrity
│               ├── events.py                   # Server-sent events / streaming
│               ├── experiments.py              # 7x7 confusion matrix & run_id-scoped evaluation metrics
│               ├── explain.py                  # Grad-CAM generation endpoint
│               ├── health.py                   # System health & GPU readiness
│               ├── model_info.py               # Verified checkpoint metadata endpoint
│               ├── predict.py                  # Single-image inference endpoint
│               ├── registry.py                 # Model registry listing & V17 activation containment
│               └── system.py                   # Host/GPU telemetry & storage monitoring
│
├── frontend/                                   # React 18 + TypeScript + Vite UI Application
│   ├── index.html                              # Web application HTML5 shell
│   ├── package.json                            # Dependencies: React 18, Vite 6, Lucide React
│   ├── tsconfig.json                           # TypeScript configuration
│   ├── vite.config.ts                          # Vite bundler configuration
│   ├── README.md                               # Frontend getting-started guide
│   └── src/
│       ├── App.tsx                             # Master screen router and state manager
│       ├── main.tsx                            # React DOM entry point
│       ├── types.ts                            # Synchronized TypeScript interfaces
│       ├── styles.css                          # Custom styles (ABCD cards, 7x7 matrix, dark UI)
│       ├── api/
│       │   └── client.ts                       # Typed REST client for all backend endpoints
│       ├── components/
│       │   ├── Layout.tsx                      # Sidebar shell, mobile nav toggle & global search
│       │   └── UI.tsx                          # Shared Cards, Notices, StatusPills & EmptyStates
│       └── screens/
│           └── index.tsx                       # Barrel export across Dashboard, Analysis, Batch, XAI, Governance, etc.
│
├── scripts/                                    # Verification, governance, CLI & user provisioning tools
│   ├── audit_dataset_governance.py             # Read-only & proposed-export V17 dataset governance auditor
│   ├── create_user.py                          # Provision local scrypt research/admin accounts
│   ├── evaluate.py                             # Held-out test evaluation using verified checkpoints
│   ├── prepare_v17_clean_dataset.py            # Candidate clean manifest generator (PENDING_EXPLICIT_APPROVAL)
│   └── v17_verify_baseline.py                  # SHA-256 baseline verifier & trusted V16 backup manager
│
├── artifacts/                                  # Checkpoints, validation outputs, and test logs
│   ├── checkpoints/                            # Saved .pt weights (best_model.pt preserved)
│   ├── backups/v16_baseline_backup/            # Cryptographically verified V16 baseline backup
│   └── reports/                                # V17 governance & quarantine JSON reports
│
├── tests/                                      # Automated PyTest Test Suite
│   ├── conftest.py                             # Synthetic dataset and metadata fixtures
│   ├── asgi_client.py                          # Zero-dependency ASGI test client
│   ├── test_v17_data_authenticity.py           # Zero synthetic data, governance telemetry & banned-literal scans
│   ├── test_v17_dataset_governance.py          # V17 duplicate accounting, quarantine overlap & Gate 7 tests
│   ├── test_v17_duplicate_quality.py           # Multiscale duplicate precision/recall & crop regime tests
│   ├── test_v17_inference_and_gradcam_smoke.py # CPU inference, scoped Grad-CAM hooks & upload guard tests
│   ├── test_v17_security_and_champion.py       # Checkpoint integrity, RBAC & path-containment tests
│   └── test_v17_verification_scripts.py        # CLI verification, Gate 7 roundtrip & candidate build tests
│
└── logs/                                       # Application and training log files
    └── dermavision.log                         # Rotating execution log file
```
