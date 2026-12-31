# Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer for Robust Skin Cancer Detection (DermaVision AI)

The integration of an Attention-Enhanced Hybrid CNN-Transformer deep learning model with explainable AI, confidence calibration, and dataset-leakage governance into a full-stack web platform, aimed at improving multi-class dermoscopic skin-lesion research analysis, visual transparency, and reliability under real-world uploads.

> **Research Disclaimer:** DermaVision AI is strictly an educational and research decision-support prototype. It is **not** a certified medical device, and its outputs must **never** be used as clinical diagnoses, medical triage clearances, or biopsy replacements.

---

## About

DermaVision AI is an end-to-end dermoscopic skin-lesion classification and explainability system built on the merged HAM10000 and ISIC 2019 archives across seven diagnostic categories. Offline dermoscopy classifiers often report strong headline accuracy yet behave unreliably once exposed to a live web interface due to three recurring issues: near-duplicate lesion leakage across splits, sharply overconfident probabilities from late-epoch fine-tuning, and misaligned saliency heatmaps when EXIF orientation tags or aspect ratios are handled inconsistently.

To address these challenges, DermaVision AI pairs a deduplicated, lesion-grouped dataset pipeline (`24,316` clean images; `0` cross-split image or authentic lesion overlap) with a trained `17,407,973`-parameter **Attention-Enhanced Hybrid CNN-Transformer** (`EfficientNet-B0` stem + `CBAM` + eight-head `Vision Transformer` bridge), a unified EXIF-first image loader, thread-safe `float32` `Grad-CAM++` visualization, post-hoc temperature scaling (`T = 1.3249`), and a six-state out-of-distribution (OOD) abstention gate served through a FastAPI backend and a React 18 + TypeScript dashboard.

---

## Features

- **Attention-Enhanced Hybrid CNN-Transformer Architecture:** Combines an `EfficientNet-B0` convolutional stem (`4,007,548` params), a sequential **Convolutional Block Attention Module (CBAM)** (`204,898` params), and a 49-token eight-head **Pre-LayerNorm Vision Transformer Bridge** (`13,186,560` params) with a seven-class linear head (`8,967` params; `17,407,973` total parameters).
- **Protected V16 Champion Baseline:** Preserves the immutable, SHA-256-pinned `EfficientNet-B0` baseline (`best_model.pt`, `4,016,515` params) alongside isolated V18 training runs (`CBAM` and `Hybrid CNN-Transformer`).
- **Dataset Governance & Leakage Prevention:** Automated SHA-256 exact-duplicate and multi-scale perceptual-hash (`pHash` / `dHash` + SSIM/NCC) audits with quarantine isolation (`633` quarantined rows + `579` near-duplicate/conflicting rows removed to form the `24,316`-image clean split).
- **Canonical EXIF-First Image Preprocessing:** Shared `load_and_preprocess_image` routine across CLI, `/predict`, `/batch-predict`, and `/explain` that applies `ImageOps.exif_transpose` before RGB conversion, matching CLI and HTTP probabilities within `<= 1e-4`.
- **Explainable AI (CBAM + Float32 Grad-CAM++):** Thread-locked (`threading.RLock`), hook-leak-free `Grad-CAM++` and `CBAM` spatial attention maps upscaled in `float32` directly to the post-EXIF oriented image resolution `(W, H)`, plus outer-10% border-attention telemetry to flag vignette or ruler shortcuts.
- **Confidence Calibration & Six-State Reliability Gate:** Validation-fitted temperature scaling (`T = 1.3249`) plus Helmholtz free-energy, entropy, top-2 margin, maximum-probability, and image-quality checks resolving every upload to `PREDICTION_AVAILABLE`, `LOW_CONFIDENCE`, `OUT_OF_DISTRIBUTION`, `UNSUPPORTED_IMAGE`, `INSUFFICIENT_IMAGE_QUALITY`, or `ANALYSIS_FAILED`.
- **Structured JSON REST API & Modern Dashboard:** FastAPI backend with Pydantic v2 typed JSON schemas, scrypt password hashing, HMAC bearer tokens, RBAC, bounded `15 MB` uploads, and a 15-screen React 18 + TypeScript + Vite 6 research UI.
- **Low-Latency Serving:** Supports both CPU-only and optional CUDA GPU acceleration (`8.53 ms` GPU / `32.83 ms` CPU for V16 baseline; `16.40 ms` GPU / `170.10 ms` CPU for V18 Hybrid + 4-view dihedral TTA on local laptop hardware).

---

## Algorithms and Methodology

### 1. Canonical 7-Class Taxonomy (`0..6`)

| Index | Code | Full Clinical Category | Train | Val | Test | Total |
| :---: | :--- | :--- | ---: | ---: | ---: | ---: |
| 0 | `akiec` | Actinic keratoses and intraepithelial carcinoma | 662 | 117 | 76 | 855 |
| 1 | `bcc` | Basal cell carcinoma | 2,273 | 494 | 498 | 3,265 |
| 2 | `bkl` | Benign keratosis-like lesions | 1,804 | 393 | 395 | 2,592 |
| 3 | `df` | Dermatofibroma | 166 | 35 | 37 | 238 |
| 4 | `mel` | Melanoma | 3,112 | 673 | 676 | 4,461 |
| 5 | `nv` | Melanocytic nevus | 8,800 | 1,925 | 1,931 | 12,656 |
| 6 | `vasc` | Vascular lesions | 173 | 37 | 39 | 249 |
| — | — | **Total Clean Deduplicated Split (Seed 42)** | **16,990** | **3,674** | **3,652** | **24,316** |

### 2. Core Algorithms Used

- **EfficientNet-B0 Backbone:** Compound-scaled 16-block MBConv convolutional stem extracting `1280 × 7 × 7` spatial feature maps from `3 × 224 × 224` ImageNet-normalized RGB inputs.
- **Convolutional Block Attention Module (CBAM):** Channel Attention (`AvgPool + MaxPool` → shared bottleneck MLP `1280 → 80 → 1280`, reduction ratio `16`, sigmoid gate) followed by Spatial Attention (channel-wise mean/max → `7 × 7` convolution, sigmoid gate).
- **Spatial Vision Transformer Bridge:** Flattens the refined `1280 × 7 × 7` feature map into `49` tokens with learnable positional embeddings and applies a Pre-LayerNorm encoder block with 8-head Multi-Head Self-Attention and a GELU feed-forward network (`1280 → 2560 → 1280`, dropout `0.1`).
- **Optimization & Regularization:** Tempered inverse-frequency class-weighted cross-entropy (`γ = 0.18`), label smoothing (`0.05`), Mixup (`α = 0.20`, `p = 0.30`), lossless dihedral (`D4`) flips/rotations, AdamW optimizer (`weight_decay = 0.01`), cosine learning-rate decay, Exponential Moving Average (`EMA = 0.995`), and 4-view dihedral test-time augmentation (`TTA4`).
- **Grad-CAM++ Explainability:** Pixel-wise second- and third-order gradient weighting over the final `7 × 7` convolutional feature map, bilinearly upscaled in `float32` to the original oriented image size `(W, H)`.
- **Post-Hoc Calibration & Energy OOD Detection:** Validation-only temperature scaling `Softmax(z / T)` (`T = 1.3249`) paired with Helmholtz free energy `E(x) = -T log Σ exp(z_c / T)` (`E_max = -4.3288`, `H_max = 1.5725`, `margin_min = 0.5873`, `p_min = 0.7204`).
- **Note on Training Regime:** Due to `2,048 MiB` laptop GPU VRAM, V18 Hybrid training warm-started and froze the `4,007,548`-parameter EfficientNet-B0 stem over cached `1280 × 7 × 7` `float16` feature maps and trained the `13,400,425` CBAM, ViT Bridge, and head parameters for `8` AMP epochs (best epoch `2` selected strictly on validation).

---

## Requirements

### Hardware Requirements

- **CPU:** 64-bit multi-core processor (Intel Core i5/i7 or AMD Ryzen 5/7 recommended)
- **RAM:** 8 GB minimum (`16 GB` recommended for dataset governance audits and training)
- **Storage:** ~5 GB free for source code, dependencies, and checkpoints (additional space required if storing raw HAM10000 / ISIC 2019 image archives locally)
- **GPU (Optional):** Works on CPU-only hosts; NVIDIA CUDA-capable GPU (`>= 2 GB` VRAM) accelerates inference and training (verified on NVIDIA GeForce MX550 `2,048 MiB` VRAM, CUDA `13.0`)

### Software Requirements

- **Operating System:** 64-bit Windows 10/11 or Ubuntu Linux 20.04+
- **Python:** Python `3.10+` (verified on Python `3.11.3`)
- **Deep Learning & Scientific Libraries:** `torch >= 2.0.0`, `torchvision >= 0.15.0`, `numpy >= 1.24.0`, `pandas >= 2.0.0`, `pillow >= 10.0.0`, `pyyaml >= 6.0.1`
- **Backend Framework:** `fastapi >= 0.100.0`, `uvicorn[standard] >= 0.23.0`, `pydantic >= 2.5.0`, `python-multipart >= 0.0.6`
- **Frontend Stack:** Node.js `18+` with `react 18.3.1`, `react-dom 18.3.1`, `typescript 5.7.2` (`strict: true`), `vite 6.0.5`, `lucide-react 0.468.0`
- **Testing & Linting:** `pytest >= 7.4.0`, `pytest-cov >= 4.1.0`, `ruff >= 0.1.8`
- **Version Control:** Git (Git LFS optional)
- **IDE:** Visual Studio Code (recommended)

---

## Setup Instructions

### 1. Fork or Clone the Repository

```powershell
git clone https://github.com/<OWNER>/<REPO>.git
cd "<REPO>"
```

### 2. Create Python Virtual Environment & Install Backend Dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

*(For optional GPU acceleration, install the matching CUDA wheel of `torch` and `torchvision` from [pytorch.org](https://pytorch.org/get-started/locally/).)*

### 3. Install Frontend Dependencies

```powershell
cd frontend
npm install
cd ..
```

### 4. Configure Environment & Optional Admin Account

```powershell
Copy-Item .env.example .env
# Optional: provision a local researcher/admin account for protected routes
.\.venv\Scripts\python.exe scripts/create_user.py --email admin@institution.org --role admin --name "Lead Researcher"
```

### 5. Run the Backend & Frontend

**Terminal 1 — FastAPI Backend (`http://127.0.0.1:8000`):**

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

*OpenAPI docs: `http://127.0.0.1:8000/docs` • Health: `http://127.0.0.1:8000/api/v1/health` • Readiness: `http://127.0.0.1:8000/api/v1/ready`*

**Terminal 2 — React 18 Frontend (`http://127.0.0.1:5173`):**

```powershell
cd frontend
npm run dev
```

### 6. Run Tests, Type Checks & Baseline Verification

```powershell
# Python unit, API, XAI, security & governance test suite
.\.venv\Scripts\python.exe -m pytest -v

# Frontend strict TypeScript check & production build
cd frontend
npx tsc --noEmit
npm run build
cd ..

# Verify protected V16 baseline SHA-256 digests (requires local baseline artifacts)
.\.venv\Scripts\python.exe scripts/v17_verify_baseline.py
```

---

## System Architecture

### Full-Stack System Pipeline (Offline Governance, FastAPI Service & React Dashboard)

![DermaVision AI Full-Stack System Architecture](docs/assets/system_architecture.png)

### Attention-Enhanced Hybrid CNN-Transformer Architecture (`17,407,973` Parameters)

![Attention-Enhanced Hybrid CNN-Transformer Architecture](docs/assets/hybrid_cnn_transformer.png)

---

## Output

### Output 1 — Live V18 Hybrid Explainability (Original, CBAM Spatial Attention & Float32 Grad-CAM++)

Held-out HAM10000 test predictions across all seven clinical categories, plus one honest red-bordered failure case (`ISIC_0027190`: true melanoma predicted as melanocytic nevus despite lesion-centered saliency).

![Live V18 Hybrid CBAM and Grad-CAM++ Outputs](docs/assets/model_outputs_gradcam_cbam.png)

### Output 2 — Clean Held-Out Test `7 × 7` Confusion Matrix (`N = 3,652`)

![V18 Hybrid Clean Held-Out Test Confusion Matrix](docs/assets/confusion_matrix.png)

### Output 3 — Confidence Calibration Error Reduction (`T = 1.3249`)

![Held-Out Test Expected Calibration Error Comparison](docs/assets/ece_calibration.png)

### Verified Performance Summary (Clean Held-Out Test Split, `N = 3,652`)

| Model Variant | Parameters | Overall Test Accuracy | Weighted F1 | Macro F1 | Macro ROC-AUC | Test ECE |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| V16 Baseline (`EfficientNet-B0`, reproduced on clean split) | 4,016,515 | 73.08% | 0.7117 | 0.5925 | 0.9323 | 0.1794 (raw) |
| V18 Clean Baseline (`EfficientNet-B0`, ERM + Mixup + EMA) | 4,016,515 | 73.52% | 0.7067 | 0.5975 | 0.9159 | 0.0487 |
| V18 `EfficientNet-B0 + CBAM` | 4,221,413 | 73.66% | 0.7037 | 0.5827 | 0.9135 | 0.0505 |
| V18 Hybrid CNN-Transformer (single-view) | 17,407,973 | 73.96% | 0.7164 | 0.5837 | 0.8969 | 0.0619 |
| **V18 Hybrid CNN-Transformer + 4-View TTA (Primary)** | **17,407,973** | **74.62%** (`76.24%` val) | **0.7229** | **0.5842** | **0.9060** | **0.0734** |
| **V18 Hybrid + Six-State Reliability Gate (accepted cases)** | **17,407,973** | **84.15%** (`2,669 / 3,652`, `73.08%` cov.) | — | — | — | — |

- **Melanoma Recall Gain:** `30.92%` (`209 / 676`) in V16 baseline → **`34.17%` (`231 / 676`)** in V18 Hybrid (`F1: 0.4214 → 0.4574`).
- **OOD & Quality Screening:** **`14 / 14` (`100%`)** procedural non-skin controls rejected; **`15 / 30` (`50.0%`)** quarantined squamous cell carcinoma images deferred.
- **Note:** *Trained `.pt` model weights and raw HAM10000/ISIC 2019 datasets are excluded from Git via `.gitignore` due to size and non-commercial CC BY-NC 4.0 dataset licensing.*

---

## Results and Impact

DermaVision AI demonstrates how an academic dermatology classifier can move beyond offline accuracy reporting toward safer, reproducible research engineering. Combining perceptual-hash duplicate removal, EXIF-first spatial restoration, thread-safe `float32` `Grad-CAM++`, trained `CBAM` attention, post-hoc temperature scaling, and selective abstention improves both predictive accuracy (`73.08% → 74.62%` overall; `84.15%` on accepted predictions) and error transparency.

**Known Limitations (Educational & Research Scope):**
- Standalone melanoma recall (`34.17%`) remains below any clinical screening threshold, underscoring the need for research-only framing and abstention.
- Public HAM10000 and ISIC 2019 metadata lack patient identifiers (`2,073` records use synthetic singleton IDs), so strict patient-level split independence cannot be guaranteed from source tables alone.
- Smartphone clinical image generalization (e.g., PAD-UFES-20) was not evaluated locally.
- Future work includes full end-to-end transformer fine-tuning on higher-VRAM GPUs, external smartphone testing, and supervised lesion segmentation.

---

## Repository Structure

```text
Dermavision AI/
├── AGENTS.md                      # Mandatory workspace safety & baseline protection rules
├── .agents/skills/                # 15 project-specific engineering skills
├── configs/                       # data.yaml, model.yaml, train.yaml
├── data/manifests/                # Unified splits, quarantine & v17_clean_candidate/ manifests
├── backend/                       # FastAPI REST API, auth/RBAC, EXIF loader, XAI & OOD gate
├── frontend/                      # React 18 + TypeScript + Vite 6 dashboard (15 screens)
├── src/dermavision/               # Core PyTorch package (models, vision, inference, governance)
├── scripts/                       # Training, evaluation, governance, verification & paper builders
├── tests/                         # Offline pytest suite (zero-dependency ASGI client)
└── docs/
    ├── assets/                    # README architecture & verified output figures
    ├── v17/                       # Governance, audit, risk & skill registry documentation
    └── research_article/          # Final corrected 7-page IEEE paper & Overleaf source
```

---

## Contributors (Team 189 — Saveetha Engineering College)

- **Daniyel Antony Raj S D** — Dept. of Information Technology (`212224220018`)
- **Ragul K** — Dept. of Computer Science & Engineering (`212224040258`)
- **Jeyaarikaran P** — Dept. of AI & Machine Learning (`212224240064`)
- **Faculty Guides (Mentors):** Ms. Yashini P (Assistant Professor OG), Dr. Resmi R Nair

---

## Articles Prepared / References

**Project Research Manuscript:**
- *Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer for Robust Skin Cancer Detection* (IEEE Conference Format, 7 pages — see `docs/research_article/DermaVision_V18_IEEE_Final.pdf` and `docs/research_article/overleaf_ready/main.tex`).

**Key Peer-Reviewed References:**
1. A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "Dermatologist-level classification of skin cancer with deep neural networks," *Nature*, vol. 542, no. 7639, pp. 115–118, Feb. 2017, doi: `10.1038/nature21056`.
2. P. Tschandl, C. Rosendahl, and H. Kittler, "The HAM10000 dataset, a large collection of multi-source dermatoscopic images of common pigmented skin lesions," *Scientific Data*, vol. 5, Art. no. 180161, Aug. 2018, doi: `10.1038/sdata.2018.161`.
3. C. Hernández-Pérez, M. Combalia, S. Podlipnik, et al., "BCN20000: Dermoscopic lesions in the wild," *Scientific Data*, vol. 11, no. 1, Art. no. 641, Jun. 2024, doi: `10.1038/s41597-024-03387-w`.
4. M. Tan and Q. V. Le, "EfficientNet: Rethinking model scaling for convolutional neural networks," in *Proc. 36th Int. Conf. Machine Learning (ICML)*, PMLR, vol. 97, pp. 6105–6114, Jun. 2019.
5. N. Gessert, M. Nielsen, M. Shaikh, R. Werner, and A. Schlaefer, "Skin lesion classification using ensembles of multi-resolution EfficientNets with meta data," *MethodsX*, vol. 7, Art. no. 100864, 2020, doi: `10.1016/j.mex.2020.100864`.
6. N. Nigar, M. Umar, M. K. Shahzad, S. Islam, and D. Abalo, "A deep learning approach based on explainable artificial intelligence for skin lesion classification," *IEEE Access*, vol. 10, pp. 113715–113725, 2022, doi: `10.1109/ACCESS.2022.3217217`.
7. S. Woo, J. Park, J.-Y. Lee, and I. S. Kweon, "CBAM: Convolutional block attention module," in *Proc. Eur. Conf. Computer Vision (ECCV)*, pp. 3–19, Sep. 2018, doi: `10.1007/978-3-030-01234-2_1`.
8. A. Dosovitskiy, L. Beyer, A. Kolesnikov, et al., "An image is worth 16x16 words: Transformers for image recognition at scale," in *Proc. ICLR*, May 2021, `arXiv:2010.11929`.
9. B. Cassidy, C. Kendrick, A. Brodzicki, J. Jaworek-Korjakowska, and M. H. Yap, "Analysis of the ISIC image datasets: Usage, benchmarks and recommendations," *Medical Image Analysis*, vol. 75, Art. no. 102305, Jan. 2022, doi: `10.1016/j.media.2021.102305`.
10. R. R. Selvaraju, M. Cogswell, A. Das, R. Vedantam, D. Parikh, and D. Batra, "Grad-CAM: Visual explanations from deep networks via gradient-based localization," in *Proc. IEEE ICCV*, pp. 618–626, Oct. 2017, doi: `10.1109/ICCV.2017.74`.
11. A. Chattopadhay, A. Sarkar, P. Howlader, and V. N. Balasubramanian, "Grad-CAM++: Generalized gradient-based visual explanations for deep convolutional networks," in *Proc. IEEE WACV*, pp. 839–847, Mar. 2018, doi: `10.1109/WACV.2018.00097`.
12. C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, "On calibration of modern neural networks," in *Proc. 34th Int. Conf. Machine Learning (ICML)*, PMLR, vol. 70, pp. 1321–1330, Aug. 2017.
13. W. Liu, X. Wang, J. D. Owens, and Y. Li, "Energy-based out-of-distribution detection," in *NeurIPS*, vol. 33, Dec. 2020, `arXiv:2010.03759`.
14. V. U. Rani and R. Santhiya, "Optimized Vision Transformer with Adaptive Attention for High-Precision Skin Cancer Classification," in *Proc. Int. Conf. Advanced Computing Technologies (ICoACT)*, 2025, doi: `10.1109/ICoACT63339.2025.11004694`.
15. T. Jaya, K. Pavithra, and K. Aishwarya, "Explainable Deep Learning Multi-Class Skin Cancer Detection using Hybrid CNN and Enhanced Grad-CAM Visualization," in *Proc. 4th Int. Conf. Intelligent Computing, Information and Control Systems (ICOIICS)*, pp. 1785–1789, 2025, doi: `10.1109/ICOIICS67115.2025.11390292`.

---

## License

- **Repository Source Code:** MIT License.
- **Datasets & Derived Model Weights:** HAM10000 and ISIC 2019 derivatives are subject to non-commercial `CC BY-NC 4.0` restrictions.

*DermaVision AI — Educational and research use only. Not a medical device.*
