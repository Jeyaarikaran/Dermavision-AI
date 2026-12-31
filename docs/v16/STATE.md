# DermaVision AI — V16 Historical State Document

> **Notice:** This document records the completed **V16** baseline milestone (`2026-11-04`). For the active **V17.0 Foundation** status, governance reports, and security containment, see the root [`STATE.md`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/STATE.md) and [`docs/v17/`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_FOUNDATION_REPORT.md).  
> **Last updated:** 2026-11-04  
> **Stage:** S2 (Full Fine-Tuning & Evaluation Complete) → V16 Baseline Preserved Under V17.0 Containment

---

## 1. Master Issue Resolution Tracker

| ID | Severity | Root Cause Issue | Resolution & Enforcement Mechanism | Status |
|:---|:---|:---|:---|:---:|
| **RC1** | 🔴 CRITICAL | HEAD-ONLY training producing active checkpoint (backbone frozen at ImageNet weights) | Executed `scripts/train_full.py` across all 17,423 training images. Backbone unfrozen, trained with differential LR ($10^{-4}$ backbone, $5\times 10^{-4}$ head) and AMP. | **VERIFIED & RESOLVED** ✅ |
| **RC2** | 🔴 CRITICAL | Hardcoded fake metrics in `train_classifier_head.py` | Removed fabricated numbers. Real evaluation metrics generated via `scripts/evaluate.py` directly from `artifacts/evaluation_results.json`. | **VERIFIED & RESOLVED** ✅ |
| **RC3** | 🔴 CRITICAL | Admin API entirely fabricated (`backend/app/api/routes/admin.py`) | Dynamically calculates counts and class distributions directly from canonical unified CSV manifests on disk. | **VERIFIED & RESOLVED** ✅ |
| **RC4** | 🟡 MEDIUM | Arbitrary temperature $T=1.18$ embedded in checkpoint | Trained checkpoint saved with unscaled softmax $T=1.0$. Post-hoc scaling decoupled. | **VERIFIED & RESOLVED** ✅ |
| **RC5** | 🟡 MEDIUM | `system.py` added hardcoded $+2680\text{ MB}$ storage inflation | Real recursive byte scan of dataset and artifacts directories implemented. | **VERIFIED & RESOLVED** ✅ |
| **RC6** | 🟡 MEDIUM | Dual manifest inconsistency (HAM10000 legacy vs unified multi-dataset) | Canonical unified manifests established (`unified_train.csv`: 17,423; `unified_val.csv`: 3,731; `unified_test.csv`: 3,741). Pre-flight Gatekeeper strictly enforced. | **VERIFIED & RESOLVED** ✅ |
| **RC7** | 🟡 MEDIUM | Duplicate & leakage detection was ID-only | Dual-engine duplicate detector (`detect_duplicates.py`) executed across all 24,900 images. Cross-split duplicate and conflicting labels quarantined via `resolve_manifest_anomalies.py`. | **VERIFIED & RESOLVED** ✅ |
| **RC8** | 🟢 LOW | `model_info.py` returned hardcoded `"efficientnet_hybrid"` | Dynamic endpoint reading actual architecture variant, training regime (`full_finetune`), and metadata from `best_model.pt`. | **VERIFIED & RESOLVED** ✅ |

---

## 2. Model Training & Test Benchmark Results

### Full Fine-Tuning Run (`scripts/train_full.py`)
- **Regime:** `full_finetune` (EfficientNet-B0 baseline backbone + head)
- **Training Samples:** 17,423 clean unified images
- **Validation Samples:** 3,731 clean unified images
- **Epochs Completed:** 13 (Early stopping triggered; best checkpoint saved at Epoch 6)
- **Train Accuracy:** Improved from `61.7%` to `91.6%`
- **Val Macro-F1:** `0.6275` (at Epoch 6)
- **Active Checkpoint:** `artifacts/checkpoints/best_model.pt`

### Independent Test Set Evaluation (`scripts/evaluate.py` on 3,741 Unseen Images)
- **Overall Accuracy:** **73.78%**
- **Balanced Accuracy:** **64.79%**
- **Macro Precision:** **63.39%**
- **Macro Recall:** **64.79%**
- **Macro F1:** **62.71%**

#### Per-Class Performance:
| Class Code | Disease Category | Precision | Recall | F1-Score | Support |
| :---: | :--- | :---: | :---: | :---: | :---: |
| `akiec` | Actinic Keratoses | 0.3829 | 0.4161 | 0.3988 | 161 |
| `bcc` | **Basal Cell Carcinoma** | **0.8263** | **0.7435** | **0.7827** | **499** |
| `bkl` | Benign Keratosis | 0.5256 | 0.6228 | 0.5701 | 395 |
| `df` | Dermatofibroma | 0.5750 | 0.6216 | 0.5974 | 37 |
| `mel` | Melanoma | 0.6935 | 0.3299 | 0.4471 | 679 |
| `nv` | Melanocytic Nevi | 0.8042 | 0.9296 | 0.8624 | 1,931 |
| `vasc` | Vascular Lesions | 0.6296 | 0.8718 | 0.7312 | 39 |

---

## 3. Resolution of the BCC $\rightarrow$ BKL Misclassification

* **Originating Problem:** Uploading a BCC image resulted in BKL prediction with 69.8% confidence because the model was trained on a 220-sample head-only calibration with frozen ImageNet weights.
* **Verified Resolution:**
  - BCC Test Set Support: **499 images**
  - BCC Correctly Predicted: **371 images (74.35% recall, 82.63% precision)**
  - BCC Misclassified as BKL: **21 images (4.2%)**
  - **Over 95.8% of BCC images are no longer confused with BKL.**

---

## 4. Operational Commands for Live Application

### 1. Launch FastAPI Backend Server
```powershell
cd "c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
```

### 2. Launch React Frontend Interface
```powershell
cd "c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI\frontend"
npm run dev
```

---

*DermaVision AI — Educational and research use only. Not a medical device.*
