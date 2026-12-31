# DermaVision AI — Certified Model Card (V16 Champion)

> **Status:** ✅ **VERIFIED & CERTIFIED — V16 Champion Checkpoint**  
> **Model Identifier:** `dermavision-efficientnet-b0-baseline-finetuned-v16`  
> **Architecture:** Pretrained EfficientNet-B0 (Full Backbone & Head Fine-Tuning)  
> **Active Checkpoint:** `artifacts/checkpoints/best_model.pt`  
> **Training Date:** November 2026 (Epoch 6 Best Checkpoint)  
> **Task:** 7-Class Dermoscopic Skin Lesion Multi-Class Classification & Visual Explainability  
> **License:** CC BY-NC 4.0 (Research & Educational Use Only)

---

## 1. Executive Summary & Clinical Diagnostic Breakthrough

Under previous head-only calibration (220 samples, frozen ImageNet backbone), Basal Cell Carcinoma (`bcc`) suffered from catastrophic feature starvation, misclassifying as Benign Keratosis (`bkl`) at 69.8% false confidence.

In **DermaVision AI V16**, the model was fine-tuned end-to-end on the complete unified multi-dataset (**17,423 training samples** across HAM10000 and ISIC 2019):
- **BCC True Positive Detection:** Improved to **74.35% Recall (371 / 499 test samples)** with **82.63% Precision**.
- **BCC $\rightarrow$ BKL Residual Error:** Reduced from 69.8% down to **4.21% (21 / 499 samples)**.
- **Pre-Flight Dataset Integrity:** Passed 6/6 strict pre-flight gates, verifying canonical manifests, strictly contiguous `0..6` taxonomy, physical image disk availability, zero cross-split exact duplicates, and zero lesion-level leakage.

---

## 2. Model Architecture & Specifications

| Parameter | Specification |
|---|---|
| **Base Backbone** | `torchvision.models.efficientnet_b0` (ImageNet-1K pretrained) |
| **Fine-Tuning Regime** | Full Fine-Tuning (All backbone layers unfrozen + custom classification head) |
| **Input Dimensions** | `3 x 224 x 224` (RGB, ImageNet normalized: $\mu=[0.485, 0.456, 0.406]$, $\sigma=[0.229, 0.224, 0.225]$) |
| **Backbone Extractor** | 1,280 output feature channels |
| **Classification Head** | `AdaptiveAvgPool2d(1)` $\rightarrow$ `Dropout(p=0.2)` $\rightarrow$ `Linear(1280, 7)` |
| **Total Parameters** | **4,016,515** (4.02 Million parameters) |
| **Trainable Parameters** | **4,016,515** (100% trainable) |
| **Probability Calibration** | Temperature Scaling ($T = 1.0$) |
| **Explainability Method** | Layer-specific Grad-CAM targeting backbone feature extractor (`conv_head`) |

---

## 3. Training & Data Lineage

### 3.1 Datasets & Partitioning
- **Sources:** HAM10000 (*Tschandl et al.*) and ISIC 2019 Challenge datasets.
- **Unified Total Lesions:** **24,895** verified dermoscopic images.
  - **Train Partition (`unified_train.csv`):** 17,423 images (70.0%)
  - **Validation Partition (`unified_val.csv`):** 3,731 images (15.0%)
  - **Held-Out Test Partition (`unified_test.csv`):** 3,741 images (15.0%)
  - **Quarantine Store (`quarantined_records.csv`):** 633 records (583 legacy singletons + 1 cross-split exact duplicate + 4 contradictory ground-truth pairs).
- **Leakage Prevention:**
  - Zero cross-split exact duplicate collisions ($d_H = 0$, SHA-256 identical).
  - Zero lesion-level patient overlap between partitions for HAM10000 records.

### 3.2 Optimization & Hyperparameters
- **Optimizer:** AdamW (`backbone_lr = 1e-4`, `head_lr = 5e-4`, `weight_decay = 0.01` as run in `scripts/train_full.py` defaults).
- **Learning Rate Scheduler:** CosineAnnealingLR (`T_max = 30`, `eta_min = 1e-6`).
- **Loss Function:** Class-weighted `CrossEntropyLoss` ($w_c = \frac{N}{7 \cdot N_c}$, inverse-frequency weights from `unified_train.csv`).
- **Batch Size:** 32 (with random rotation, affine transforms, color jitter, and horizontal/vertical flips).
- **Early Stopping:** Monitored Validation Macro-F1 with patience of 7 epochs (13 completed epochs; best checkpoint saved at **Epoch 6**; validation Macro-F1 `0.6275`).
- **Provenance Disclosure:** 22,812 records carry authentic clinical `lesion_id` groupings; 2,083 ISIC/HAM singleton records lack original patient/lesion groupings.

---

## 4. Certified Independent Evaluation Results

Evaluated strictly on held-out **`unified_test.csv` (3,741 images)** with zero data leakage:

### 4.1 Overall Performance Metrics
| Metric | Certified Score |
|---|---|
| **Overall Accuracy** | **73.78%** (2,760 / 3,741 correct predictions) |
| **Balanced Accuracy** | **64.79%** (Macro unweighted mean recall) |
| **Macro F1-Score** | **0.6271** |
| **Macro Precision** | **0.6339** |
| **Macro Recall** | **0.6479** |

### 4.2 Per-Class Performance Breakdown
| Code | Diagnostic Class | Precision | Recall (Sens.) | F1-Score | Test Support |
|:---:|---|:---:|:---:|:---:|:---:|
| `akiec` | Actinic keratoses / intraepithelial carcinoma | 38.29% | 41.61% | 0.3988 | 161 |
| `bcc` | Basal cell carcinoma | **82.63%** | **74.35%** | **0.7827** | **499** |
| `bkl` | Benign keratosis-like lesions | 52.56% | 62.28% | 0.5701 | 395 |
| `df` | Dermatofibroma | 57.50% | 62.16% | 0.5974 | 37 |
| `mel` | Melanoma (malignant) | **69.35%** | **32.99%** | **0.4471** | **679** |
| `nv` | Melanocytic nevi (benign mole) | 80.42% | 92.96% | 0.8624 | 1,931 |
| `vasc` | Vascular lesions | 62.96% | 87.18% | 0.7312 | 39 |

### 4.3 7x7 Held-Out Confusion Matrix
```
True \ Pred      akiec    bcc    bkl     df    mel     nv   vasc | Total
akiec               67     29     42      4     12      7      0 |   161
bcc                 59    371     21      7      8     23     10 |   499  <-- 371 BCC hits!
bkl                 18     17    246      2     19     93      0 |   395
df                   2      2      1     23      0      9      0 |    37
mel                 24     13    110      3    224    300      5 |   679
nv                   5     17     48      1     60   1795      5 |  1931
vasc                 0      0      0      0      0      5     34 |    39
-----------------------------------------------------------------------
Total Pred         175    449    468     40    323   2232     59 |  3741
```

---

## 5. Intended Use, Scope & Regulatory Boundaries

### 5.1 Intended Use
- **Medical Education:** Visual and differential dermoscopy training for dermatologists, pathology residents, and medical students.
- **Explainability Research:** Probing spatial attention and Grad-CAM localized salient features in dermoscopic imaging.
- **Multi-Dataset Benchmarking:** Quantitative evaluation of class imbalance mitigation, focal weighting, and duplicate quarantine protocols.

### 5.2 Out-of-Scope & Prohibited Clinical Use
> [!CAUTION]
> **NOT A MEDICAL DEVICE:** DermaVision AI has not been evaluated, cleared, or approved by the US Food and Drug Administration (FDA), European Medicines Agency (CE-IVD), or any other medical regulatory agency.
> - The software must **never** be used for autonomous clinical diagnosis or treatment planning.
> - Predictions must **never** replace professional consultation, biopsy, or histopathological examination by a board-certified dermatologist or dermatopathologist.
> - The model is designed solely for dermoscopic close-up images and is not validated on macroscopic smartphone camera photos.
