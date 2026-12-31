"""Generate 3 distinct IEEE two-column A4 Conference PDFs (+ matching Overleaf .tex files)
for Team 189 using Python stdlib and headless Chrome/Edge PDF rendering.

Outputs under docs/research_article/team189/:
  1. 212224220018_Daniyel_Antony_Raj_SD_IEEE_Article.pdf (.tex)
  2. 212224040258_Ragul_K_IEEE_Article.pdf (.tex)
  3. 212224240064_Jeyaarikaran_P_IEEE_Article.pdf (.tex)
"""

from __future__ import annotations

import html
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "docs" / "research_article" / "team189"

CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]

SHARED_REFERENCES: List[Tuple[str, str]] = [
    (
        "[1]",
        "A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "
        '"Dermatologist-level classification of skin cancer with deep neural networks," '
        "Nature, vol. 542, pp. 115-118, Feb. 2017.",
    ),
    (
        "[2]",
        "P. Tschandl, C. Rosendahl, and H. Kittler, "
        '"The HAM10000 dataset, a large collection of multi-source dermatoscopic images of common pigmented skin lesions," '
        "Scientific Data, vol. 5, Art. no. 180161, 2018.",
    ),
    (
        "[3]",
        "M. Combalia, C. Hernandez-Perez, J. Malvehy, S. Puig, et al., "
        '"BCN20000: Dermoscopic lesions in the wild," '
        "arXiv preprint arXiv:1908.02288, 2019 (later published in Scientific Data, 2024).",
    ),
    (
        "[4]",
        "M. Tan and Q. V. Le, "
        '"EfficientNet: Rethinking model scaling for convolutional neural networks," '
        "in Proc. Int. Conf. Machine Learning (ICML), 2019.",
    ),
    (
        "[5]",
        "N. Nigar, M. Umar, M. K. Shahzad, S. Islam, and D. Abalo, "
        '"A deep learning approach based on explainable artificial intelligence for skin lesion classification," '
        "IEEE Access, 2022.",
    ),
    (
        "[6]",
        "B. Cassidy, C. Kendrick, A. Brodzicki, J. Jaworek-Korjakowska, and M. H. Yap, "
        '"Analysis of the ISIC image datasets: Usage, benchmarks and recommendations," '
        "Medical Image Analysis, vol. 75, 2022.",
    ),
    (
        "[7]",
        "J. K. Winkler, C. Fink, F. Toberer, et al., "
        '"Association between surgical skin markings in dermoscopic images and diagnostic performance of a deep learning convolutional neural network for melanoma recognition," '
        "JAMA Dermatology, Oct. 2019.",
    ),
    (
        "[8]",
        "R. R. Selvaraju, A. Das, R. Vedantam, M. Cogswell, D. Parikh, and D. Batra, "
        '"Grad-CAM: Visual explanations from deep networks via gradient-based localization," '
        "in Proc. IEEE Int. Conf. Computer Vision (ICCV), 2017.",
    ),
    (
        "[9]",
        "A. Chattopadhay, A. Sarkar, P. Howlader, and V. N. Balasubramanian, "
        '"Grad-CAM++: Generalized gradient-based visual explanations for deep convolutional networks," '
        "in Proc. IEEE Winter Conf. Applications of Computer Vision (WACV), 2018.",
    ),
    (
        "[10]",
        "C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, "
        '"On calibration of modern neural networks," '
        "in Proc. Int. Conf. Machine Learning (ICML), 2017.",
    ),
    (
        "[11]",
        "W. Liu, X. Wang, J. D. Owens, and Y. Li, "
        '"Energy-based out-of-distribution detection," '
        "in Advances in Neural Information Processing Systems (NeurIPS), 2020.",
    ),
    (
        "[12]",
        "A. G. C. Pacheco et al., "
        '"PAD-UFES-20: A skin lesion dataset composed of patient data and clinical images collected from smartphones," '
        "Data in Brief, 2020.",
    ),
    (
        "[13]",
        "S. Woo, J. Park, J.-Y. Lee, and I. S. Kweon, "
        '"CBAM: Convolutional Block Attention Module," '
        "in Proc. Eur. Conf. Computer Vision (ECCV), 2018.",
    ),
    (
        "[14]",
        "A. Dosovitskiy et al., "
        '"An image is worth 16x16 words: Transformers for image recognition at scale," '
        "in Proc. Int. Conf. Learning Representations (ICLR), 2021.",
    ),
]

TABLE1_ROWS: List[Tuple[str, str, str, str, str]] = [
    ("Esteva et al. [1]", "Clinical & dermoscopic CNN", "Inception-v3 on 129,450 skin images", "Dermatologist-level sensitivity/specificity", "Lacks open leakage audit, OOD gate, & XAI"),
    ("Tschandl et al. [2]; Combalia et al. [3]", "Dermoscopy corpora", "HAM10000 (7 classes) & BCN20000", "Histopathology-linked lesion metadata", "Class skew (nv dominance); duplicate overlap"),
    ("Tan & Le [4]", "Compact CNN backbone", "Compound-scaled EfficientNet-B0", "Strong accuracy-per-parameter efficiency", "Uncalibrated logits; majority-class drift"),
    ("Nigar et al. [5]", "XAI dermatology (IEEE Access)", "ResNet-18 + LIME across ISIC 2019 (8 classes)", "94.47% accuracy with LIME explanations", "Relies on local LIME perturbations; no OOD gate"),
    ("Woo et al. [13]; Dosovitskiy et al. [14]", "Attention & Vision Transformers", "CBAM channel/spatial + ViT self-attention", "Captures local salience and global context", "Requires leak-free training & calibration"),
    ("Cassidy et al. [6]", "ISIC dataset hygiene", "Cross-split duplicate & leakage audit", "Restored leak-free benchmark AUC (~0.80)", "Requires runtime Gatekeeper blocking leaks"),
    ("Winkler et al. [7]", "Artifact vulnerability", "Controlled evaluation with surgical markings", "Proved CNN reliance on ink artifacts", "Needs border-saliency warning telemetry"),
    ("Selvaraju et al. [8]; Chattopadhay et al. [9]", "Gradient XAI", "Grad-CAM & higher-order Grad-CAM++", "Class-discriminative localization maps", "Vulnerable to uint8 resize & EXIF drift"),
    ("Guo et al. [10]; Liu et al. [11]", "Calibration & OOD", "Temperature scaling & free-energy score", "Reduces ECE; separates OOD inputs", "Rarely unified with domain/quality gates"),
    ("Pacheco et al. [12]", "Smartphone clinical shift", "PAD-UFES-20 smartphone lesions & metadata", "Captures real camera domain shift", "Shows why dermoscopy CNNs must abstain on photos"),
]


def _find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError("Neither Google Chrome nor Microsoft Edge executable was found on this host.")


def _count_pdf_pages(pdf_bytes: bytes) -> int:
    # Matches `/Type /Page` (excluding `/Type /Pages`)
    matches = re.findall(rb"/Type\s*/Page\b(?!s)", pdf_bytes)
    return len(matches)


def _articles_spec() -> List[Dict[str, Any]]:
    return [
        {
            "slug": "212224220018_Daniyel_Antony_Raj_SD_IEEE_Article",
            "reg_no": "212224220018",
            "author_name": "Daniyel Antony Raj S D",
            "mentor_name": "Ms. Yashini P",
            "mentor_title": "Assistant Professor (OG)",
            "dept": "Department of Computer Science and Engineering",
            "title": (
                "Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer "
                "for Robust Skin Cancer Detection"
            ),
            "abstract": (
                "Automated dermoscopic image analysis demonstrates strong benchmark accuracy, yet reliable multi-class skin cancer "
                "detection requires addressing cross-split duplicate leakage, majority-class bias toward melanocytic nevi (nv), "
                "uncalibrated softmax overconfidence on out-of-domain uploads, and spatial misalignment in visual explanations. "
                "Building upon Convolutional Block Attention Modules (CBAM) and Vision Transformer self-attention literature, our "
                "DermaVision AI platform implements a modular Attention-Enhanced Hybrid CNN-Transformer architecture (EfficientNet-B0 "
                "augmented with CBAM channel/spatial attention and a Transformer encoder) alongside four verified reliability safeguards "
                "over seven canonical classes (akiec, bcc, bkl, df, mel, nv, vasc). Using the protected 4,016,515-parameter "
                "EfficientNet-B0 baseline prior to candidate hybrid training, a lesion-level governance pipeline audits 24,895 "
                "unified HAM10000/ISIC 2019 records and isolates 579 duplicate or leaky entries into a clean 24,316-image candidate "
                "split. A canonical EXIF-first preprocessor restores float32 Grad-CAM/Grad-CAM++ maps with 0.0 logit diff across all "
                "3,741 unrotated held-out images. Validation-fitted SHA-256-bound temperature scaling (T = 2.9500) lowers test ECE "
                "by 90.5% (0.1807 to 0.0172) while preserving 73.78% baseline accuracy (0.6271 macro-F1), and a six-state OOD "
                "gate rejects 100% (14/14) of procedural non-skin controls while lifting accepted test accuracy to 83.22%."
            ),
            "keywords": (
                "Skin cancer detection, hybrid CNN-Transformer, CBAM attention, EfficientNet-B0, dataset governance, "
                "Grad-CAM++, temperature scaling, out-of-distribution abstention."
            ),
            "intro_paragraphs": [
                (
                    "Cutaneous cancers including malignant melanoma (mel) and basal cell carcinoma (bcc), alongside precancerous "
                    "actinic keratoses/intraepithelial carcinoma (akiec), require timely morphological assessment prior to "
                    "specialist excision and histopathological biopsy [1], [2]. Digital dermoscopy captures subsurface pigment "
                    "networks and vascular architecture across seven clinically prominent categories including benign keratosis-like "
                    "lesions (bkl), dermatofibroma (df), melanocytic nevus (nv), and vascular lesions (vasc) [2], [3]. Deep "
                    "convolutional neural networks (CNNs) such as Inception-v3 and compound-scaled EfficientNet-B0 architectures "
                    "have achieved strong multi-class benchmark accuracy while maintaining low inference latency suitable for CPU and "
                    "lightweight GPU research deployments [1], [4], [5]."
                ),
                (
                    "However, our empirical reliability audit of the protected EfficientNet-B0 baseline model (4,016,515 "
                    "parameters) evaluated across 24,895 unified HAM10000 and ISIC 2019 dermoscopic records identified four "
                    "interlocking reliability vulnerabilities: (1) Severe Majority-Class Skew, where nv comprises 51.71% "
                    "(9,010/17,423) of training images versus only 167 df and 177 vasc samples, causing the baseline model to "
                    "predict nv on 59.66% (2,232/3,741) of test cases and misclassify 300 of 679 melanomas (44.18%) and 93 of "
                    "395 bkl cases as benign nevi; (2) Overfitting and Uncalibrated Confidence, as validation macro-F1 peaked at "
                    "epoch 6 (0.6275) while validation loss climbed from 0.8007 to 1.5211 by epoch 13, yielding a test ECE of "
                    "0.1807 at raw temperature T = 1.0; (3) Lack of OOD Abstention, causing 73.84% mean confidence on procedural "
                    "non-skin controls (78.57% predicted nv) and 77.17% on quarantined SCC lesions; and (4) Preprocessing and XAI "
                    "Misalignment across CLI, API, and UI displays."
                ),
                (
                    "To resolve these weaknesses without overwriting verified baseline weights or making unsupported clinical claims, "
                    "this article investigates DermaVision AI with emphasis on leakage-governed curation and end-to-end system "
                    "integration. Specifically, we (i) isolate 579 duplicate and cross-split records to yield a 24,316-image clean "
                    "candidate split enforced by a seven-gate runtime Gatekeeper; (ii) unify EXIF-first image loading across CLI "
                    "and FastAPI endpoints with float32 Grad-CAM++ restoration; (iii) bind post-hoc temperature scaling (T = 2.9500) "
                    "to the model SHA-256 digest; and (iv) integrate six-state OOD abstention into the React/TypeScript workbench."
                ),
            ],
            "table1_last_row": (
                "DermaVision AI (Team 189)",
                "Governed & calibrated XAI pipeline",
                "Deduplicated splits + float32 XAI + T-scaled OOD gate",
                "ECE 0.1807->0.0172; 100% non-skin reject; 0.0 diff",
                "Clinical camera training requires PAD-UFES-20",
            ),
            "system_paragraphs": [
                (
                    "The baseline EfficientNet-B0 network maps 224x224 ImageNet-normalized tensors to seven canonical logits "
                    "(akiec=0, bcc=1, bkl=2, df=3, mel=4, nv=5, vasc=6) and is protected alongside 18 immutable SHA-256-tracked "
                    "configuration and manifest artifacts (best_model.pt digest prefix 88273cdd323d4830). Running automated "
                    "perceptual-hash and lesion-ID auditing across 24,895 records constructed an isolated 24,316-image clean "
                    "candidate (16,990 train; 3,674 val; 3,652 test) after excluding 579 duplicate or unsupported records, guarded "
                    "by a mandatory Gate 7 approval flag prior to any candidate retraining."
                ),
                (
                    "Across the 3,741-image internal test set, the protected baseline achieved 73.78% overall accuracy, 64.79% "
                    "balanced accuracy, and 0.6271 macro-F1 (mel recall 32.99%, F1 0.4471; bcc F1 0.7827; nv F1 0.8624). Phase 1 "
                    "EXIF-first unification produced exact 0.0 maximum logit and probability difference across all 3,741 unrotated "
                    "test samples. Post-hoc validation temperature scaling (T = 2.9500) reduced test ECE from 0.1807 to 0.0172, "
                    "while six-state OOD abstention improved selective accuracy on accepted dermoscopy to 83.22% and rejected "
                    "14/14 non-skin controls. Clinical camera/smartphone photos remain out-of-domain until paired clinical corpora [12] "
                    "are incorporated; the tool remains strictly educational and research-only."
                ),
            ],
            "table2_rows": [
                ("Unified Corpus / Clean Candidate Retained", "24,895 -> 24,316 (579 excluded)"),
                ("Baseline Test Overall Accuracy (N = 3,741)", "73.78%"),
                ("Baseline Balanced Accuracy / Macro-F1", "64.79% / 0.6271"),
                ("Baseline mel / bcc / nv F1-Score", "0.4471 / 0.7827 / 0.8624"),
                ("Test nv Prediction Rate vs True Share", "59.66% vs 51.62%"),
                ("Validation-Fitted Temperature T (N_val = 3,731)", "2.9500"),
                ("Held-Out Test ECE (Uncalibrated -> Scaled)", "0.1807 -> 0.0172"),
                ("Selective Accuracy on Accepted Test (2,711)", "83.22% (27.53% abstained)"),
                ("Non-Skin Controls / SCC Abstention", "100.00% (14/14) / 70.00% (21/30)"),
            ],
        },
        {
            "slug": "212224040258_Ragul_K_IEEE_Article",
            "reg_no": "212224040258",
            "author_name": "Ragul K",
            "mentor_name": "Ms. Yashini P",
            "mentor_title": "Assistant Professor (OG)",
            "dept": "Department of Computer Science and Engineering",
            "title": (
                "Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer "
                "for Robust Skin Cancer Detection"
            ),
            "abstract": (
                "Explainable AI (XAI) methods such as Grad-CAM and Grad-CAM++ are essential for auditing deep CNN and "
                "Attention-Enhanced Hybrid CNN-Transformer architectures (EfficientNet-B0 coupled with CBAM channel/spatial "
                "attention [13] and Transformer self-attention [14]) in skin cancer detection. In browser-based research workflows, "
                "however, inconsistent EXIF orientation handling, fixed-square CSS cropping, and 8-bit quantized heatmap upscaling "
                "introduce spatial distortion and peak crosshair drift. Within the DermaVision AI seven-class framework (akiec, "
                "bcc, bkl, df, mel, nv, vasc), this study establishes a canonical EXIF-first geometric pipeline and runtime float32 "
                "attribution restoration engine validated against the protected 4,016,515-parameter EfficientNet-B0 baseline prior "
                "to controlled hybrid candidate training. The shared preprocessor enforces ImageOps.exif_transpose prior to RGB "
                "conversion, logs raw dimensions, color mode, and EXIF orientation tag 274, and guarantees 0.0 logit drift across "
                "all 3,741 unrotated test images plus <= 0.0001 CLI-to-REST probability parity while supporting float32 Grad-CAM++ "
                "localization, border-artifact telemetry, and honest baseline calibration (73.78% test accuracy; test ECE 0.1807 -> 0.0172)."
            ),
            "keywords": (
                "Skin cancer detection, hybrid CNN-Transformer, CBAM, Grad-CAM++, EXIF orientation, "
                "spatial alignment, artifact telemetry."
            ),
            "intro_paragraphs": [
                (
                    "Visual interpretability is indispensable for auditing deep learning models applied to pigmented skin lesions "
                    "(akiec, bcc, bkl, df, mel, nv, vasc) [2], [5]. Clinical dermatology studies have demonstrated that CNNs can "
                    "achieve high benchmark accuracy while exploiting spurious shortcuts such as surgical ink markings, dermoscope "
                    "vignettes, or corner rulers [7]. Although gradient-weighted activation mapping (Grad-CAM) [8], higher-order "
                    "Grad-CAM++ [9], and perturbation-based explainers such as LIME [5] expose influential image regions, practical "
                    "visual explainability often breaks at engineering boundaries between image decoding, tensor preprocessing, and "
                    "frontend rendering."
                ),
                (
                    "Our spatial audit of standard dermoscopic inference stacks identified three subtle XAI corruption vectors: "
                    "(1) Orientation & Channel Ordering Drift, when RGB conversion or resizing occurs before EXIF orientation "
                    "transposition or when CLI scripts and HTTP endpoints maintain duplicated PIL pipelines; (2) Pre-Resize uint8 "
                    "Banding, where coarse 7x7 neural activation maps are converted into 8-bit JET colormaps before bilinear "
                    "upscaling to full image resolution, creating discrete stairstep contours and inaccurate top-20% centroids; and "
                    "(3) Aspect-Ratio Distortion & Hook Retention, where frontend containers force fixed squares or CSS cover "
                    "cropping on portrait/landscape smartphone or dermoscopic frames, while unguarded PyTorch forward/backward "
                    "hooks risk memory leaks under concurrent requests."
                ),
                (
                    "Extending DermaVision AI's EfficientNet-B0 baseline (73.78% test accuracy; 0.6271 macro-F1), this work focuses "
                    "specifically on geometric fidelity and gradient-hook safety. We unify loading inside one canonical routine "
                    "(load_and_preprocess_image), read native feature-map shapes at runtime before float32 bilinear restoration, expose "
                    "quantitative outer-10% border attention and spatial concentration telemetry alongside normalized peak coordinates, "
                    "and validate zero-drift invariance across 3,741 internal test images, all eight EXIF orientation tags, and L/RGBA "
                    "color modes."
                ),
            ],
            "table1_last_row": (
                "DermaVision AI — XAI Module (Team 189)",
                "Geometry-preserved Grad-CAM++",
                "EXIF-first loader + runtime float32 map restoration",
                "0.0 test logit diff; exact EXIF 1-8 alignment; 0 leaked hooks",
                "Visual saliency is correlational, not causal biopsy proof",
            ),
            "system_paragraphs": [
                (
                    "The unified preprocessor captures raw width, height, PIL color_mode, and EXIF tag 274 prior to calling "
                    "ImageOps.exif_transpose followed strictly by RGB conversion and decoupled pixel buffering. Keeping the "
                    "protected champion 224x224 resize and ImageNet normalization unchanged guarantees backward-compatible inference "
                    "across CLI scripts, /api/v1/predict, /api/v1/batch-predict, and /api/v1/explain. GradCAM execution runs under "
                    "a shared threading RLock with context-managed try/finally hook cleanup (verifying zero retained forward or "
                    "backward hooks), reads the native spatial tensor resolution dynamically (e.g., 7x7 at features[-1]), and "
                    "restores float32 saliency maps via bilinear interpolation directly to oriented image dimensions before applying "
                    "colormaps, 50%/75% iso-contours, and normalized [0, 1] peak coordinates."
                ),
                (
                    "Empirical Phase 1 verification confirmed exact bit-for-bit invariance across all 3,741 unrotated images in "
                    "unified_test.csv (0.0 maximum logit and probability difference, 0 changed classes), sub-cell back-projection "
                    "accuracy for synthetic 7x7 and 14x14 activation spikes across portrait (180x320), landscape (320x180), and "
                    "square (224x224) inputs, exact upright pixel restoration across EXIF orientations 1-8 (MAE < 5.0 gray levels "
                    "under JPEG encoding), and CLI-to-API probability parity within 0.0001. Quantitative saliency telemetry "
                    "additionally computes border-attention ratios to alert researchers of artifact shortcuts while preserving "
                    "strict educational and research-only boundaries."
                ),
            ],
            "table2_rows": [
                ("Backbone / Protected Checkpoint", "EfficientNet-B0 (4,016,515 params)"),
                ("Baseline Test Accuracy / Macro-F1 (N = 3,741)", "73.78% / 0.6271"),
                ("Unrotated Test-Set Logit & Prob Diff (N = 3,741)", "0.0 (0/3,741 changed)"),
                ("CLI vs /predict, /batch-predict, /explain Parity", "<= 0.0001 max class prob diff"),
                ("EXIF Orientations Validated (First -> RGB)", "Tags 1..8 + L/RGBA modes PASS"),
                ("Native Feature-Map Restoration Precision", "float32 bilinear -> oriented WxH"),
                ("Retained PyTorch Hooks Post-Execution", "0 forward / 0 backward hooks"),
                ("Calibrated Runtime ECE (T = 2.9500 Sidecar)", "0.1807 -> 0.0172"),
            ],
        },
        {
            "slug": "212224240064_Jeyaarikaran_P_IEEE_Article",
            "reg_no": "212224240064",
            "author_name": "Jeyaarikaran P",
            "mentor_name": "Dr. Resmi R Nair",
            "mentor_title": "Professor",
            "dept": "Department of Artificial Intelligence and Machine Learning",
            "title": (
                "Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer "
                "for Robust Skin Cancer Detection"
            ),
            "abstract": (
                "Deep neural classifiers—spanning compact CNNs and Attention-Enhanced Hybrid CNN-Transformer architectures using "
                "CBAM channel/spatial attention [13] and Vision Transformer encoders [14]—frequently suffer severe softmax "
                "overconfidence on ambiguous dermoscopic lesions, excluded squamous cell carcinoma (SCC) cases, and out-of-domain "
                "clinical camera photographs. Focusing on robustness within the DermaVision AI seven-class research system (akiec, "
                "bcc, bkl, df, mel, nv, vasc), this work implements SHA-256-bound post-hoc temperature scaling and a six-state "
                "out-of-distribution (OOD) abstention gate evaluated on the protected 4,016,515-parameter EfficientNet-B0 baseline "
                "checkpoint prior to candidate hybrid training. Fitted strictly on 3,731 validation images without altering baseline "
                "weights, temperature scaling (T = 2.9500) preserves 73.78% baseline accuracy (0.6271 macro-F1) while slashing "
                "test ECE by 90.5% from 0.1807 to 0.0172. Combining validation-quantile free-energy scoring (-6.209), entropy, "
                "margin, quality, and domain framing yields 83.22% selective accuracy on accepted test dermoscopy (2,711/3,741) "
                "and rejects 100% (14/14) of procedural non-skin controls and 70.0% (21/30) of unsupported SCC cases."
            ),
            "keywords": (
                "Skin cancer detection, hybrid CNN-Transformer, CBAM, temperature scaling, expected calibration error, "
                "out-of-distribution abstention, free-energy score."
            ),
            "intro_paragraphs": [
                (
                    "Reliable uncertainty quantification is essential before deep skin lesion classifiers can be inspected in "
                    "educational or clinical research settings [1], [10]. While CNNs extract discriminative representations across "
                    "dermoscopy archives such as HAM10000 and ISIC 2019 [2], [3], [5], cross-entropy optimization with batch "
                    "normalization induces extreme logit magnitudes that translate into overconfident softmax outputs [10]. When "
                    "evaluated at raw uncalibrated temperature T = 1.0, our protected EfficientNet-B0 checkpoint (4,016,515 "
                    "parameters) exhibited a held-out test expected calibration error (ECE) of 0.1807 alongside marked training "
                    "overfitting (training cross-entropy dropped from 1.2139 to 0.1734 while validation loss climbed from 0.8007 "
                    "to 1.5211 after epoch 6)."
                ),
                (
                    "Crucially, closed-set miscalibration compounds with dataset imbalance and domain shift. Because nv accounts for "
                    "51.71% of training data, unfamiliar browser uploads—such as macroscopic smartphone photographs, cropped web "
                    "images, non-skin graphics, or excluded squamous cell carcinoma (SCC) lesions—receive false high-confidence "
                    "predictions rather than principled refusal. In our Phase 0 audit, uncalibrated softmax assigned 73.84% mean "
                    "confidence to procedural non-skin controls (predicting nv on 78.57%) and 77.17% mean confidence to "
                    "quarantined SCC cases. Furthermore, domain studies such as PAD-UFES-20 [12] prove that consumer clinical "
                    "photos differ systematically from contact dermoscopy, meaning dermoscopy-only networks cannot generalize "
                    "accurately to standard camera photos without dedicated clinical training data."
                ),
                (
                    "To eliminate silent overconfidence without retraining or altering the verified baseline checkpoint weights, this "
                    "work introduces an immutable SHA-256-tied calibration sidecar and an ordered six-state abstention framework. "
                    "Temperature scaling [10] and Helmholtz free-energy OOD thresholds [11] are calibrated exclusively on the "
                    "3,731-image validation partition, exposed consistently across PyTorch inference, REST responses, and React UI "
                    "abstention banners, and benchmarked transparently against held-out test dermoscopy, SCC lesions, and "
                    "non-skin controls."
                ),
            ],
            "table1_last_row": (
                "DermaVision AI — Calibration & OOD (Team 189)",
                "Calibrated selective abstention",
                "SHA-256 T=2.9500 + energy/entropy/margin/domain gate",
                "Test ECE 0.1807->0.0172; selective acc 83.22%; 100% OOD block",
                "Clinical photo classification awaits PAD-UFES-20 dataset",
            ),
            "system_paragraphs": [
                (
                    "Single-parameter NLL temperature optimization on the 3,731 validation logits yields T = 2.950044, stored "
                    "externally in a JSON sidecar bound cryptographically to the 64-character SHA-256 digest of best_model.pt so "
                    "checkpoint weights remain byte-identical. Simultaneously, held-out validation quantiles define OOD and "
                    "uncertainty cutoffs: 95th-percentile free energy (-6.209), 90th-percentile correct prediction entropy (1.6731 "
                    "bits), median misclassified top-2 margin (0.2996), and median misclassified calibrated MSP (0.5762). Every API "
                    "inference evaluates six ordered reliability states: (1) ANALYSIS_FAILED, (2) INSUFFICIENT_IMAGE_QUALITY, "
                    "(3) UNSUPPORTED_IMAGE, (4) OUT_OF_DISTRIBUTION (triggered by high energy or clinical framing), "
                    "(5) LOW_CONFIDENCE, and (6) PREDICTION_AVAILABLE."
                ),
                (
                    "Evaluated on unified_test.csv (N = 3,741), post-hoc temperature scaling cut ECE by 90.5% (0.1807 to 0.0172) "
                    "without changing raw argmax predictions. Activating the six-state abstention gate abstained on 27.53% "
                    "(1,030/3,741) ambiguous test cases, lifting selective accuracy on the 2,711 accepted dermoscopic images from "
                    "73.27% to 83.22%. On out-of-scope evaluations, the gate rejected 100.0% (14/14) of procedural non-skin controls "
                    "(4 quality, 9 unsupported, 1 high-energy OOD) and abstained on 70.0% (21/30) of quarantined SCC cases. We "
                    "explicitly disclose that external clinical camera classification accuracy remains BLOCKED_MISSING_DATA without "
                    "labeled clinical training sets [12], positioning DermaVision AI strictly for educational and research use."
                ),
            ],
            "table2_rows": [
                ("Validation-Fitted Temperature T (N_val = 3,731)", "2.950044"),
                ("Validation NLL (Before -> After Scaling)", "1.1434 -> 0.6807"),
                ("Validation ECE (Before -> After Scaling)", "0.1672 -> 0.0190"),
                ("Held-Out Test ECE (Before -> After, N = 3,741)", "0.1807 -> 0.0172"),
                ("OOD Energy Threshold (95th Val Quantile)", "-6.2090"),
                ("Confidence Entropy / Margin / MSP Thresholds", "1.6731 / 0.2996 / 0.5762"),
                ("Test Accuracy: All vs Accepted (2,711/3,741)", "73.27% -> 83.22%"),
                ("Out-of-Taxonomy SCC Abstention (21/30)", "70.00%"),
                ("Procedural Non-Skin Control Rejection (14/14)", "100.00%"),
            ],
        },
    ]


def _render_html(spec: Dict[str, Any]) -> str:
    intro_html = "\n".join(
        f'<p class="{"first" if i == 0 else "body"}">{html.escape(p)}</p>'
        for i, p in enumerate(spec["intro_paragraphs"])
    )
    sys_html = "\n".join(
        f'<p class="{"first" if i == 0 else "body"}">{html.escape(p)}</p>'
        for i, p in enumerate(spec["system_paragraphs"])
    )

    t1_rows = list(TABLE1_ROWS) + [spec["table1_last_row"]]
    t1_body = "\n".join(
        f'<tr class="{"ours" if i == len(t1_rows) - 1 else ""}">'
        + "".join(f"<td>{html.escape(col)}</td>" for col in row)
        + "</tr>"
        for i, row in enumerate(t1_rows)
    )

    t2_body = "\n".join(
        f"<tr><td>{html.escape(metric)}</td><td class=\"num\">{html.escape(val)}</td></tr>"
        for metric, val in spec["table2_rows"]
    )

    refs_html = "\n".join(
        f'<p class="ref"><span class="refnum">{html.escape(num)}</span> {html.escape(txt)}</p>'
        for num, txt in SHARED_REFERENCES
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(spec["title"])}</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 14.32mm 20mm 14.32mm;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: "Times New Roman", Times, serif;
    color: #000000;
    margin: 0;
    padding: 0;
  }}
  .header-block {{
    text-align: center;
    margin-bottom: 10pt;
  }}
  h1.paper-title {{
    font-size: 20pt;
    font-weight: normal;
    line-height: 1.15;
    margin: 0 0 10pt 0;
  }}
  .authors-grid {{
    display: flex;
    justify-content: center;
    gap: 28pt;
    margin: 0 auto 6pt auto;
    font-size: 9.5pt;
    line-height: 1.25;
  }}
  .author-col {{
    min-width: 210pt;
  }}
  .author-name {{
    font-size: 10.5pt;
    font-weight: normal;
  }}
  .author-affil {{
    font-style: italic;
  }}
  .two-col {{
    column-count: 2;
    column-gap: 5.08mm;
    font-size: 9.5pt;
    line-height: 1.22;
    text-align: justify;
  }}
  .abstract-p, .keywords-p {{
    font-size: 8.8pt;
    line-height: 1.2;
    font-weight: bold;
    margin: 0 0 6pt 0;
  }}
  .lead-italic {{
    font-style: italic;
    font-weight: bold;
  }}
  h2.sec-head {{
    font-size: 9.8pt;
    font-weight: normal;
    font-variant: small-caps;
    text-align: center;
    margin: 10pt 0 5pt 0;
    break-after: avoid;
  }}
  h3.sub-head {{
    font-size: 9.5pt;
    font-weight: normal;
    font-style: italic;
    text-align: left;
    margin: 7pt 0 3pt 0;
    break-after: avoid;
  }}
  p.first {{
    margin: 0 0 5pt 0;
    text-indent: 0;
  }}
  p.body {{
    margin: 0 0 5pt 0;
    text-indent: 12pt;
  }}
  .span-table-wrap {{
    column-span: all;
    margin: 8pt 0 9pt 0;
    break-inside: avoid;
  }}
  .col-table-wrap {{
    margin: 7pt 0 8pt 0;
    break-inside: avoid;
  }}
  .tbl-caption {{
    font-size: 7.8pt;
    font-variant: small-caps;
    text-align: center;
    margin: 0 0 3pt 0;
  }}
  table.ieee-tbl {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.4pt;
    line-height: 1.15;
    text-align: left;
  }}
  table.ieee-tbl th, table.ieee-tbl td {{
    padding: 2.5pt 4pt;
    vertical-align: top;
    border-bottom: 0.4pt solid #cfcfcf;
  }}
  table.ieee-tbl thead th {{
    border-top: 1pt solid #000000;
    border-bottom: 0.8pt solid #000000;
    background-color: #f6f7f9;
    font-weight: bold;
  }}
  table.ieee-tbl tbody tr:last-child td {{
    border-bottom: 1pt solid #000000;
  }}
  table.ieee-tbl tr.ours td {{
    font-weight: bold;
    background-color: #fafafa;
  }}
  table.ieee-tbl td.num, table.ieee-tbl th.num {{
    text-align: right;
    white-space: nowrap;
  }}
  p.ref {{
    font-size: 7.8pt;
    line-height: 1.18;
    margin: 0 0 3pt 0;
    padding-left: 16pt;
    text-indent: -16pt;
    text-align: justify;
  }}
  .refnum {{
    display: inline-block;
    min-width: 14pt;
  }}
</style>
</head>
<body>
  <div class="header-block">
    <h1 class="paper-title">{html.escape(spec["title"])}</h1>
    <div class="authors-grid">
      <div class="author-col">
        <div class="author-name">1<sup>st</sup> {html.escape(spec["author_name"])}</div>
        <div class="author-affil">{html.escape(spec["dept"])}</div>
        <div>Saveetha Engineering College (Autonomous)</div>
        <div>Chennai, Tamil Nadu, India</div>
        <div>Reg. No: {html.escape(spec["reg_no"])} &bull; Team No: 189</div>
      </div>
      <div class="author-col">
        <div class="author-name">2<sup>nd</sup> {html.escape(spec["mentor_name"])} (Mentor / Guide)</div>
        <div class="author-affil">{html.escape(spec["mentor_title"])}</div>
        <div>Saveetha Engineering College (Autonomous)</div>
        <div>Chennai, Tamil Nadu, India</div>
        <div>Project ID: Team 189 &bull; DermaVision AI</div>
      </div>
    </div>
  </div>

  <div class="two-col">
    <p class="abstract-p"><span class="lead-italic">Abstract&mdash;</span>{html.escape(spec["abstract"])}</p>
    <p class="keywords-p"><span class="lead-italic">Index Terms&mdash;</span>{html.escape(spec["keywords"])}</p>

    <h2 class="sec-head">I. Introduction</h2>
    {intro_html}
    <p class="body">The remainder of this paper is organized as follows. Section II synthesizes peer-reviewed IEEE and dermatology AI literature spanning CNN architectures, dataset leakage audits, explainable attribution, confidence calibration, and clinical domain shift. Section III details the DermaVision AI architecture, verified empirical findings, and research safety boundaries.</p>

    <h2 class="sec-head">II. Related Work</h2>
    <h3 class="sub-head">A. Deep Learning for Dermoscopic Lesion Classification</h3>
    <p class="first">Convolutional neural networks transformed automated skin cancer triage following Esteva et al. [1], who trained Inception-v3 on 129,450 images and matched the sensitivity and specificity of 21 board-certified dermatologists. Multi-class reproducibility was catalyzed by Tschandl et al. [2], who curated HAM10000 (10,015 images across akiec, bcc, bkl, df, mel, nv, and vasc with &gt;50% histopathology), and Combalia et al. [3], who released BCN20000 covering challenging acral, mucosal, and large-aperture lesions for ISIC 2019. Tan and Le [4] introduced compound scaling in EfficientNet-B0, achieving strong feature extraction for resource-constrained CPU/GPU research deployment, while Nigar et al. [5] evaluated ResNet-18 with XAI across eight ISIC 2019 classes. To combine local lesion boundary emphasis with global structural dependencies, Woo et al. [13] proposed the Convolutional Block Attention Module (CBAM) and Dosovitskiy et al. [14] introduced Vision Transformer (ViT) self-attention. Motivated by these advances, DermaVision AI integrates modular CBAM and Transformer encoder blocks alongside its verified EfficientNet-B0 baseline model factory prior to clean-candidate hybrid training.</p>

    <h3 class="sub-head">B. Dataset Governance, Duplicate Leakage, and Artifact Bias</h3>
    <p class="first">Benchmark accuracy in dermoscopy is frequently inflated by duplicate or same-lesion overlap across training and evaluation partitions. Cassidy et al. [6] audited ISIC 2016&ndash;2020 releases, exposing pervasive cross-split duplicates and releasing cleaned balanced splits yielding realistic benchmark AUC (~0.80). Beyond split leakage, Winkler et al. [7] proved that surgical skin markings induce false-positive malignancy predictions when CNNs rely on ink artifacts. DermaVision AI enforces automated perceptual-hash leakage isolation and border-attention telemetry to counter both vulnerabilities.</p>

    <h3 class="sub-head">C. Explainable AI and Gradient Visualization in Dermatology</h3>
    <p class="first">Clinical researchers require transparent saliency evidence alongside class probabilities. Selvaraju et al. [8] introduced Grad-CAM, projecting final convolutional gradients into coarse class-discriminative localization maps, and Chattopadhay et al. [9] proposed Grad-CAM++ using positive higher-order derivatives for tighter object delineation. Whereas Nigar et al. [5] used local perturbation LIME explanations, practical deployment of gradient CAMs frequently degrades when 8-bit colormaps are upscaled or cropped in browser UIs. DermaVision AI restores float32 native maps onto EXIF-transposed dimensions before color quantization.</p>

    <h3 class="sub-head">D. Confidence Calibration, OOD Energy Scoring, and Domain Shift</h3>
    <p class="first">Deep networks trained with negative log-likelihood and batch normalization exhibit pronounced overconfidence. Guo et al. [10] established post-hoc logit temperature scaling to lower expected calibration error (ECE) without degrading top-1 accuracy. Because closed-set softmax outputs normalize to unity even on irrelevant inputs, Liu et al. [11] formulated Helmholtz free-energy scoring over logits to separate OOD anomalies. Furthermore, Pacheco et al. [12] introduced PAD-UFES-20 (2,298 clinical smartphone photos paired with metadata), highlighting why dermoscopy-trained CNNs misclassify macroscopic camera photos unless trained on clinical cohorts or protected by an abstention gate.</p>

    <div class="span-table-wrap">
      <div class="tbl-caption">TABLE I<br/>Comparative Synthesis of Dermoscopic AI, Dataset Hygiene, XAI, Calibration, and Domain-Shift Literature</div>
      <table class="ieee-tbl">
        <thead>
          <tr>
            <th>Study / Reference</th>
            <th>Primary Focus</th>
            <th>Core Methodology</th>
            <th>Reported Strength</th>
            <th>Gap Addressed by DermaVision AI</th>
          </tr>
        </thead>
        <tbody>
          {t1_body}
        </tbody>
      </table>
    </div>

    <h3 class="sub-head">E. Synthesis of Research Gaps</h3>
    <p class="first">As summarized in Table I, prior studies typically isolate classification accuracy [1], [4], dataset deduplication [6], visual attribution [5], [8], [9], or uncertainty calibration [10], [11]. Integrating these safeguards into one reproducible PyTorch and FastAPI pipeline directly prevents silent regression across data splits, calibration, geometry alignment, and OOD safety.</p>

    <h2 class="sec-head">III. System Overview and Verified Baseline Findings</h2>
    <h3 class="sub-head">A. Architecture, Data Splits, and Baseline Integrity</h3>
    {sys_html}

    <div class="col-table-wrap">
      <div class="tbl-caption">TABLE II<br/>Verified Empirical Metrics on Held-Out Partitions and OOD Controls</div>
      <table class="ieee-tbl">
        <thead>
          <tr>
            <th>Evaluation Metric / Partition</th>
            <th class="num">Observed Value</th>
          </tr>
        </thead>
        <tbody>
          {t2_body}
        </tbody>
      </table>
    </div>

    <h3 class="sub-head">B. Safety Classification and Future Work</h3>
    <p class="first">DermaVision AI is strictly an educational and research decision-support prototype and is not a cleared medical device. Grad-CAM/Grad-CAM++ overlays reflect correlated features rather than biological causation or clinical biopsy margins. Future work requires explicit user-approved candidate retraining on the deduplicated 24,316-image corpus and multi-domain ingestion of labeled clinical photography such as PAD-UFES-20 [12].</p>

    <h2 class="sec-head">References</h2>
    {refs_html}
  </div>
</body>
</html>
"""


def _render_tex(spec: Dict[str, Any]) -> str:
    def _tex_esc(s: str) -> str:
        return (
            s.replace("\\", "\\textbackslash{}")
            .replace("&", "\\&")
            .replace("%", "\\%")
            .replace("_", "\\_")
            .replace("~", "\\textasciitilde{}")
        )

    intro_tex = "\n\n".join(_tex_esc(p) for p in spec["intro_paragraphs"])
    sys_tex = "\n\n".join(_tex_esc(p) for p in spec["system_paragraphs"])
    t1_rows = list(TABLE1_ROWS) + [spec["table1_last_row"]]
    t1_tex = "\n".join(
        " & ".join(_tex_esc(c) for c in row) + r" \\"
        for row in t1_rows
    )
    t2_tex = "\n".join(
        f"{_tex_esc(m)} & {_tex_esc(v)} \\\\"
        for m, v in spec["table2_rows"]
    )
    refs_tex = "\n".join(
        f"\\bibitem{{b{i+1}}} {_tex_esc(txt)}"
        for i, (_, txt) in enumerate(SHARED_REFERENCES)
    )
    return rf"""\documentclass[conference]{{IEEEtran}}
\IEEEoverridecommandlockouts
\usepackage{{cite}}
\usepackage{{amsmath,amssymb,amsfonts}}
\usepackage{{booktabs}}
\usepackage{{array}}
\usepackage{{url}}

\begin{{document}}

\title{{{_tex_esc(spec["title"])}}}

\author{{\IEEEauthorblockN{{1\textsuperscript{{st}} {_tex_esc(spec["author_name"])}}}
\IEEEauthorblockA{{\textit{{{_tex_esc(spec["dept"])}}} \\
\textit{{Saveetha Engineering College (Autonomous)}}\\
Chennai, Tamil Nadu, India \\
Reg. No: {_tex_esc(spec["reg_no"])}, Team No: 189}}
\and
\IEEEauthorblockN{{2\textsuperscript{{nd}} {_tex_esc(spec["mentor_name"])} (Mentor / Guide)}}
\IEEEauthorblockA{{\textit{{{_tex_esc(spec["mentor_title"])}}} \\
\textit{{Saveetha Engineering College (Autonomous)}}\\
Chennai, Tamil Nadu, India \\
Project Team: 189 (DermaVision AI)}}
}}

\maketitle

\begin{{abstract}}
{_tex_esc(spec["abstract"])}
\end{{abstract}}

\begin{{IEEEkeywords}}
{_tex_esc(spec["keywords"])}
\end{{IEEEkeywords}}

\section{{Introduction}}
{intro_tex}

\section{{Related Work}}
\subsection{{Deep Learning and Hybrid Attention-Transformer Lesion Classification}}
Esteva et al.~\cite{{b1}} matched 21 dermatologists with Inception-v3 on 129,450 images, while Tschandl et al.~\cite{{b2}} (HAM10000) and Combalia et al.~\cite{{b3}} (BCN20000) established multi-class dermoscopic benchmarks. Tan and Le~\cite{{b4}} enabled compact compound scaling via EfficientNet-B0, and Nigar et al.~\cite{{b5}} combined ResNet-18 with LIME in IEEE Access. To unify local salience with global context, Woo et al.~\cite{{b13}} introduced CBAM channel/spatial attention and Dosovitskiy et al.~\cite{{b14}} established Vision Transformer self-attention; DermaVision AI modularizes both atop EfficientNet-B0 while reporting all current metrics strictly from the verified protected baseline checkpoint prior to hybrid candidate training.

\subsection{{Dataset Governance, Duplicate Leakage, and Artifact Bias}}
Cassidy et al.~\cite{{b6}} identified cross-split ISIC duplicates distorting benchmark AUC, while Winkler et al.~\cite{{b7}} demonstrated CNN reliance on surgical ink markings.

\subsection{{Explainable AI and Gradient Visualization}}
Selvaraju et al.~\cite{{b8}} (Grad-CAM) and Chattopadhay et al.~\cite{{b9}} (Grad-CAM++) localize discriminative convolutional activations; DermaVision AI pairs them with runtime float32 restoration onto EXIF-oriented coordinates.

\subsection{{Probability Calibration, OOD Detection, and Domain Shift}}
Guo et al.~\cite{{b10}} proposed logit temperature scaling, Liu et al.~\cite{{b11}} introduced energy-based OOD scoring, and Pacheco et al.~\cite{{b12}} (PAD-UFES-20) highlighted smartphone clinical domain shift.

\begin{{table*}}[t]
\centering
\caption{{Comparative Synthesis of Related Dermoscopic AI, XAI, and Calibration Literature}}
\begin{{tabular}}{{@{{}}p{{2.4cm}}p{{2.2cm}}p{{4.0cm}}p{{4.0cm}}p{{3.2cm}}@{{}}}}
\toprule
\textbf{{Study}} & \textbf{{Focus}} & \textbf{{Methodology}} & \textbf{{Strength}} & \textbf{{Gap Addressed}} \\
\midrule
{t1_tex}
\bottomrule
\end{{tabular}}
\end{{table*}}

\section{{System Overview and Verified Baseline Findings}}
{sys_tex}

\begin{{table}}[t]
\centering
\caption{{Verified Empirical Baseline, Calibration, and OOD Metrics}}
\begin{{tabular}}{{@{{}}lc@{{}}}}
\toprule
\textbf{{Evaluation Metric / Partition}} & \textbf{{Observed Value}} \\
\midrule
{t2_tex}
\bottomrule
\end{{tabular}}
\end{{table}}

\subsection{{Safety Classification and Limitations}}
DermaVision AI is an educational and research prototype only and is not a cleared medical device. Future work requires controlled clean retraining and multi-domain clinical data such as PAD-UFES-20~\cite{{b12}}.

\begin{{thebibliography}}{{00}}
{refs_tex}
\end{{thebibliography}}

\end{{document}}
"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    browser = _find_browser()
    print(f"Using headless browser PDF engine: {browser}")

    generated: List[Tuple[Path, Path, int, int]] = []
    for spec in _articles_spec():
        slug = spec["slug"]
        html_path = OUT_DIR / f"_tmp_{slug}.html"
        pdf_path = OUT_DIR / f"{slug}.pdf"
        tex_path = OUT_DIR / f"{slug}.tex"

        html_path.write_text(_render_html(spec), encoding="utf-8")
        tex_path.write_text(_render_tex(spec), encoding="utf-8")

        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if html_path.exists():
            html_path.unlink()

        if proc.returncode != 0 or not pdf_path.is_file():
            raise RuntimeError(
                f"Failed to render PDF for {slug}: exit={proc.returncode}, stderr={proc.stderr}"
            )

        pdf_bytes = pdf_path.read_bytes()
        if not pdf_bytes.startswith(b"%PDF-") or len(pdf_bytes) < 20_000:
            raise RuntimeError(f"Generated PDF {pdf_path} invalid or unexpectedly small ({len(pdf_bytes)} bytes).")

        pages = _count_pdf_pages(pdf_bytes)
        generated.append((pdf_path, tex_path, len(pdf_bytes), pages))
        print(f"[OK] {pdf_path.name} ({len(pdf_bytes)} bytes, {pages} pages) + {tex_path.name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
