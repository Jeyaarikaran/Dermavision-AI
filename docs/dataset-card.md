# DermaVision AI — Dataset Card (`HAM10000_ISIC2019_Unified`)

> **Version:** V17.0.3 Dataset Governance & Conflict Disclosure  
> **Scope:** Educational and research use only. Not a medical device.  
> **Canonical Manifests Directory:** `data/manifests/` (Read-Only Preserved Baseline) | **Candidate Directory:** `data/manifests/v17_clean_candidate/` (`PENDING_EXPLICIT_APPROVAL`)

---

## 1. Dataset Overview

| Property | Verified Baseline Value |
|---|---|
| Dataset Identifier | `HAM10000_ISIC2019_Unified` |
| Active Annotated Records | **24,895** |
| Train Partition (`unified_train.csv`) | **17,423** |
| Validation Partition (`unified_val.csv`) | **3,731** |
| Historical Test Partition (`unified_test.csv`) | **3,741** |
| Quarantined Records | **633** (non-canonical / isolated diagnoses such as `scc` / `unk` / malformed entries) |
| Canonical 7-Class Taxonomy (`0..6`) | `0: akiec`, `1: bcc`, `2: bkl`, `3: df`, `4: mel`, `5: nv`, `6: vasc` |

---

## 2. Canonical Class Distribution (Total Active: 24,895)

| Class Index | Code | Diagnostic Entity | Total Count | Share |
|:---:|---|---|---:|---:|
| `0` | `akiec` | Actinic Keratoses / Intraepithelial Carcinoma | 1,064 | 4.27% |
| `1` | `bcc` | Basal Cell Carcinoma | 3,323 | 13.35% |
| `2` | `bkl` | Benign Keratosis-like Lesions | 2,624 | 10.54% |
| `3` | `df` | Dermatofibroma | 239 | 0.96% |
| `4` | `mel` | Melanoma | 4,520 | 18.16% |
| `5` | `nv` | Melanocytic Nevi | 12,872 | 51.71% |
| `6` | `vasc` | Vascular Lesions | 253 | 1.02% |

---

## 3. Provenance, Lesion Grouping & Conflict Disclosures

1. **Missing `patient_id` & Synthetic Singleton IDs:** Across `24,895` active records, **all `24,895` records lack a populated `patient_id` column**. **22,812** contain authentic lesion identifiers (`0` leaked lesion IDs across splits), while **2,083** images (`train`: `624`, `val`: `593`, `test`: `866`) carry synthetic singleton IDs (`ISIC_SINGLE_*` / `HAM_SINGLE_*`) where patient-level non-overlap cannot be guaranteed without clinical metadata or external cohorts.
2. **Duplicate Audit Status (`v17.0.3-aperture-aware-ssim-ncc`):** Level-A exact SHA-256 verification identified **0** cross-split collisions and **47** within-split exact duplicate groups (`94` rows in `train`). Level B uses cached (`DigestCache v3`) `64`-bit DCT pHash + `64`-bit dHash, feeding aperture-aware Level-C secondary verification (including a `50%` inner-aperture crop to prevent BCN20000 circular black borders from causing false conflict matches across distinct patients). Note that hashing/SSIM/NCC is not `90°`/`180°` rotation-invariant.
3. **Quarantine Policy & `197` Cross-Source Boundary Overlaps:** `633` quarantined records (`SCC: 628, nv: 3, mel: 2`) are excluded from active splits. V17.0.2/V17.0.3 audit identified **1** `PERMITTED` SHA-256 twin representative (`ISIC_0012970_downsampled` vs `ISIC_0012127_downsampled`), **0** `PROHIBITED` label-conflict leaks, and **197** `UNRESOLVED` cross-source overlaps (`ISIC_0024329`–`ISIC_0033869`) labeled `akiec` in active `HAM10000` splits and `SCC` in quarantine (`ISIC2019`), which remain flagged for exclusion in the V17 candidate dataset.
4. **Canonical Immutability & V17 Candidate Dataset:** `data/manifests/unified_{train,val,test}.csv` and `unified_split_manifest.csv` remain frozen and untouched. Proposed duplicate/conflict exports are written under `artifacts/reports/v17_proposed/`, and the versioned V17 clean candidate dataset is generated non-destructively into `data/manifests/v17_clean_candidate/` (`PENDING_EXPLICIT_APPROVAL`) via `scripts/prepare_v17_clean_dataset.py`.
