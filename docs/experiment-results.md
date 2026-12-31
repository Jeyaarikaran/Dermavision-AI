# DermaVision AI — Benchmark Experiment Results

> **Document Version:** 2.1.0 (V16 Verified + V17.0 Foundation Preserved Baseline)  
> **Current State Notice:** See root [`STATE.md`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/STATE.md) and [`V17_FOUNDATION_REPORT.md`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_FOUNDATION_REPORT.md). While overall Acc is `73.78%` and BCC recall is `74.35%`, Melanoma recall on `unified_test.csv` is `32.99%` (`224/679`) — optimizing Melanoma sensitivity is the primary objective for V17.1.
> **Evaluation Dataset:** Canonical Unified Multi-Dataset Test Split (`data/manifests/unified_test.csv`, 3,741 images, Lesion-Grouped + 2,083 disclosed singletons)  
> **Input Resolution:** 224x224 RGB (ImageNet normalized)  
> **Active Checkpoint:** `artifacts/checkpoints/best_model.pt` (Epoch 6 champion, `full_finetune`)  
> **Evaluation Date:** 2026-11-04  

---

## 1. Overall Test Split Performance (3,741 Unseen Images)

| Metric | Score | Clinical Interpretation |
| :--- | :---: | :--- |
| **Overall Accuracy** | **73.78%** | Fraction of correct classifications across all 7 diagnostic classes |
| **Balanced Accuracy** | **64.79%** | Unweighted mean recall across all 7 classes (robust to class imbalance) |
| **Macro-Precision** | **63.39%** | Average precision across all classes |
| **Macro-Recall** | **64.79%** | Average sensitivity across all classes |
| **Macro-F1** | **62.71%** | Harmonic mean of macro-precision and macro-recall |

---

## 2. Per-Class Test Performance (Canonical 7 Classes)

Evaluated independently on `unified_test.csv` (3,741 held-out images):

| Class Code | Disease Category | Precision | Recall | F1-Score | Support |
| :---: | :--- | :---: | :---: | :---: | :---: |
| `akiec` | Actinic Keratoses | 0.3829 | 0.4161 | 0.3988 | 161 |
| `bcc` | **Basal Cell Carcinoma** | **0.8263** | **0.7435** | **0.7827** | **499** |
| `bkl` | Benign Keratosis | 0.5256 | 0.6228 | 0.5701 | 395 |
| `df` | Dermatofibroma | 0.5750 | 0.6216 | 0.5974 | 37 |
| `mel` | Melanoma | 0.6935 | 0.3299 | 0.4471 | 679 |
| `nv` | Melanocytic Nevi | 0.8042 | 0.9296 | 0.8624 | 1,931 |
| `vasc` | Vascular Lesions | 0.6296 | 0.8718 | 0.7312 | 39 |
| **Macro Avg**| — | **0.6339** | **0.6479** | **0.6271** | **3,741** |

---

## 3. Confusion Matrix ($7 \times 7$)

Saved as [`artifacts/confusion_matrix.csv`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/artifacts/confusion_matrix.csv):

| True \ Pred | `akiec` | `bcc` | `bkl` | `df` | `mel` | `nv` | `vasc` | Total |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`akiec`** | 67 | 29 | 42 | 4 | 12 | 7 | 0 | 161 |
| **`bcc`** | 59 | **371** | **21** | 7 | 8 | 23 | 10 | 499 |
| **`bkl`** | 18 | 17 | 246 | 2 | 19 | 93 | 0 | 395 |
| **`df`** | 2 | 2 | 1 | 23 | 0 | 9 | 0 | 37 |
| **`mel`** | 24 | 13 | 110 | 3 | 224 | 300 | 5 | 679 |
| **`nv`** | 5 | 17 | 48 | 1 | 60 | 1,795 | 5 | 1,931 |
| **`vasc`** | 0 | 0 | 0 | 0 | 0 | 5 | 34 | 39 |

---

## 4. Basal Cell Carcinoma (BCC) Triage Resolution

### The Originating Problem:
In the earlier baseline checkpoint, BCC images were repeatedly misclassified as BKL (Benign Keratosis) with high confidence (~69.8%) due to head-only training on a tiny 220-sample subset with an unfrozen ImageNet backbone.

### The Verified Resolution:
* **BCC Test Samples:** 499
* **BCC Correctly Identified:** **371 (74.35%)**
* **BCC Precision:** **82.63%**
* **BCC Misclassified as BKL:** **21 (4.2%)**
* **Result:** The BCC $\rightarrow$ BKL misclassification rate dropped to 4.2%, verifying that full end-to-end feature representation learning successfully resolved the diagnostic confusion.

---

*Educational and research use only. Not a medical device.*
