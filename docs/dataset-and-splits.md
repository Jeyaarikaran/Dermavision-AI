# DermaVision AI — Dataset Specifications & Splitting Protocol

> **⚠️ Historical V15 Reference Only:** This file describes the legacy 10,015-image HAM10000 manifest setup. The active canonical V16/V17.0 baseline uses **24,895** unified records (`HAM10000_ISIC2019_Unified`: `17,423` train / `3,731` val / `3,741` test; `633` quarantined). See [`docs/dataset-card.md`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/dataset-card.md) and [`docs/v17/V17_DATA_GOVERNANCE_REPORT.md`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/docs/v17/V17_DATA_GOVERNANCE_REPORT.md).

> **Document Version:** 1.0.0  
> **Target Dataset:** HAM10000 (*Human Against Machine with 10,000 training images*)  
> **Source Publication:** Tschandl, Rosendahl & Kittler (Scientific Data, 2018)  
> **License:** Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)

---

## 1. Dataset Overview

The primary benchmark dataset for DermaVision AI is **HAM10000**, consisting of **10,015 dermoscopic photographs** acquired from the Department of Dermatology at the Medical University of Vienna and the skin cancer practice of Cliff Rosendahl in Queensland, Australia.

### Canonical 7-Class Disease Taxonomy

| Index | Code | Full Diagnostic Name | Ground Truth Criteria | Risk Tier |
| :---: | :---: | :--- | :--- | :---: |
| **0** | `akiec` | Actinic keratoses / intraepithelial carcinoma | Histopathology | Moderate |
| **1** | `bcc` | Basal cell carcinoma | Histopathology | High |
| **2** | `bkl` | Benign keratosis-like lesions | Histopathology / Consensus | Low (Benign) |
| **3** | `df` | Dermatofibroma | Histopathology / Consensus | Low (Benign) |
| **4** | `mel` | Melanoma (invasive & in situ) | Histopathology | High Suspicion |
| **5** | `nv` | Melanocytic nevus (benign mole) | Follow-up / Consensus / Histo | Low (Benign) |
| **6** | `vasc` | Vascular lesions (angiomas, etc.) | Consensus / Confocal | Low (Benign) |

---

## 2. Directory Architecture

All datasets are maintained under `data/`:

```text
data/
├── raw/
│   ├── ham10000/
│   │   ├── HAM10000_metadata.csv           # 10,015 clinical records
│   │   ├── HAM10000_images_part_1/         # 5,000 JPEG images
│   │   └── HAM10000_images_part_2/         # 5,015 JPEG images
│   └── isic2019/                           # [Expansion] External multi-center evaluation
├── manifests/                              # Versioned partition CSVs
│   ├── train.csv                           # 7,010 images (70% lesion-stratified)
│   ├── val.csv                             # 1,502 images (15% lesion-stratified)
│   ├── test.csv                            # 1,503 images (15% lesion-stratified held-out)
│   ├── split_manifest.csv                  # Unified split index with integer label mapping
│   └── split_manifest.json                 # SHA-256 fingerprint & verification statistics
└── processed/
    └── reports/                            # Dataset validation JSON & audit reports
```

---

## 3. Zero-Leakage Lesion-Grouped Splitting Protocol

Multiple dermoscopic photographs often depict the **same physical lesion** taken from different camera angles, illuminations, or dermoscopic contact fluid states. These images share an identical `lesion_id`.

A naive random split on `image_id` would assign different angles of the same patient lesion to both train and test partitions, resulting in severe data leakage and artificially inflated benchmark metrics.

DermaVision AI strictly enforces **lesion-grouped stratified splitting**:
1. Groups metadata rows by unique `lesion_id` (7,470 unique lesions across 10,015 images).
2. Assigns each lesion group exclusively to one partition: **70% Train, 15% Validation, 15% Test**.
3. Cryptographically signs the manifest with SHA-256 hashes to ensure immutable reproducibility.
4. Asserts that $\text{Lesions}_{\text{train}} \cap \text{Lesions}_{\text{val}} = \emptyset$ and $\text{Lesions}_{\text{train}} \cap \text{Lesions}_{\text{test}} = \emptyset$.

