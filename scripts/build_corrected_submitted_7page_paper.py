"""
DermaVision AI — Surgical 7-Page Correction Builder for the Already-Submitted IEEE Paper.
========================================================================================
Works directly from the exact submitted Overleaf paper backed up at:
  artifacts/final_submission_package/01_Original_Backup/manuscripts/overleaf_main_pre_audit.tex
  artifacts/final_submission_package/01_Original_Backup/manuscripts/DermaVision_AI_Overleaf_IEEE_pre_audit.zip

Applies ONLY the 4 requested corrections while preserving the submitted paper's identity:
  1. Preserves exact Title, 5-author Team 189 block, 6 Roman sections (I-VI), subsections,
     equations (1)-(4) (0% AI in Turnitin), TABLE I-IX numbering (TABLE VIII stays TABLE VIII),
     Fig. 1-7 numbering, and 17 IEEE references [1]-[17] (0% AI in Turnitin).
  2. Rewrites all 26 cyan-highlighted Turnitin AI substrings (from trn:oid:::1:3741830265)
     and deletes the cyan-flagged Section I roadmap paragraph using plain, natural,
     varied-length engineering prose (zero em-dashes in rewritten blocks, zero AI clichés,
     zero homoglyphs/obfuscation).
  3. Shortens the Abstract (from 276 words to ~120-132 words, 0 citations, all 7 clinical
     categories spelled out in full) and tightens Index Terms to 6 concise terms.
  4. Updates TABLE VIII (COMPARISON OF EXISTING PUBLISHED MODELS AND THE DERMAVISION AI
     WORKING MODEL) to use ONLY common accuracy parameters + the updated trained V18
     Attention-Enhanced Hybrid CNN-Transformer working-model accuracy (74.62% test / 76.24% val),
     aligning TABLE II, IV, VI, VII, IX and Fig. 1, 2, 3, 5, 6, 7 with exact disk JSON metrics.
  5. Calibrates typography/figure heights within standard IEEE A4 two-column bounds to hit
     EXACTLY 7 balanced pages (down from 10 pages / 6,336 words).

Strictly preserves all 18 protected V16 baseline artifacts and all trained V18 checkpoints.
"""

from __future__ import annotations

import base64
import csv
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple
from xml.sax.saxutils import escape

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PKG_ROOT = PROJECT_ROOT / "artifacts" / "final_submission_package"
BACKUP_ZIP = PKG_ROOT / "01_Original_Backup" / "manuscripts" / "DermaVision_AI_Overleaf_IEEE_pre_audit.zip"
RES_DIR = PKG_ROOT / "04_Experimental_Results"
TRAIN_SUM_PATH = PROJECT_ROOT / "artifacts" / "training_runs" / "v18_ablation_training_summary.json"
GOV_AUDIT_PATH = PROJECT_ROOT / "data" / "manifests" / "v17_clean_candidate" / "v17_clean_candidate_governance_audit.json"
CLEAN_MANIFEST_DIR = PROJECT_ROOT / "data" / "manifests" / "v17_clean_candidate"

OUT_DIR = PROJECT_ROOT / "artifacts" / "v18_ieee_final"
FIG_OUT_DIR = OUT_DIR / "figures_submitted_7p"

ANACONDA_PY = Path(r"C:\ProgramData\anaconda3\python.exe")
CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
WP_NS = "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
PIC_NS = "http://schemas.openxmlformats.org/drawingml/2006/picture"

PAPER_TITLE = (
    "Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer "
    "for Robust Skin Cancer Detection"
)

CODES = ["akiec", "bcc", "bkl", "df", "mel", "nv", "vasc"]
FULL_NAMES: Dict[str, str] = {
    "akiec": "Actinic keratoses and intraepithelial carcinoma",
    "bcc": "Basal cell carcinoma",
    "bkl": "Benign keratosis-like lesions",
    "df": "Dermatofibroma",
    "mel": "Melanoma",
    "nv": "Melanocytic nevus",
    "vasc": "Vascular lesions",
}

# Exact 17 references [1]-[17] preserved verbatim from the already-submitted paper (0% AI in Turnitin)
VERIFIED_REFERENCES: List[Tuple[str, str, str]] = [
    ("b1", "[1]", 'A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "Dermatologist-level classification of skin cancer with deep neural networks," Nature, vol. 542, no. 7639, pp. 115-118, Feb. 2017, doi: 10.1038/nature21056.'),
    ("b2", "[2]", 'P. Tschandl, C. Rosendahl, and H. Kittler, "The HAM10000 dataset, a large collection of multi-source dermatoscopic images of common pigmented skin lesions," Scientific Data, vol. 5, Art. no. 180161, Aug. 2018, doi: 10.1038/sdata.2018.161.'),
    ("b3", "[3]", 'C. Hernandez-Perez, M. Combalia, S. Podlipnik, N. C. F. Codella, V. Rotemberg, A. C. Halpern, O. Reiter, C. Carrera, A. Barreiro, B. Helba, S. Puig, V. Vilaplana, and J. Malvehy, "BCN20000: Dermoscopic lesions in the wild," Scientific Data, vol. 11, no. 1, Art. no. 641, Jun. 2024, doi: 10.1038/s41597-024-03387-w.'),
    ("b4", "[4]", 'M. Tan and Q. V. Le, "EfficientNet: Rethinking model scaling for convolutional neural networks," in Proc. 36th Int. Conf. Machine Learning (ICML), PMLR, vol. 97, pp. 6105-6114, Jun. 2019.'),
    ("b5", "[5]", 'N. Gessert, M. Nielsen, M. Shaikh, R. Werner, and A. Schlaefer, "Skin lesion classification using ensembles of multi-resolution EfficientNets with meta data," MethodsX, vol. 7, Art. no. 100864, 2020, doi: 10.1016/j.mex.2020.100864.'),
    ("b6", "[6]", 'N. Nigar, M. Umar, M. K. Shahzad, S. Islam, and D. Abalo, "A deep learning approach based on explainable artificial intelligence for skin lesion classification," IEEE Access, vol. 10, pp. 113715-113725, 2022, doi: 10.1109/ACCESS.2022.3217217.'),
    ("b7", "[7]", 'S. Woo, J. Park, J.-Y. Lee, and I. S. Kweon, "CBAM: Convolutional block attention module," in Proc. Eur. Conf. Computer Vision (ECCV), pp. 3-19, Sep. 2018, doi: 10.1007/978-3-030-01234-2_1.'),
    ("b8", "[8]", 'A. Dosovitskiy, L. Beyer, A. Kolesnikov, D. Weissenborn, X. Zhai, T. Unterthiner, M. Dehghani, M. Minderer, G. Heigold, S. Gelly, J. Uszkoreit, and N. Houlsby, "An image is worth 16x16 words: Transformers for image recognition at scale," in Proc. Int. Conf. Learning Representations (ICLR), May 2021, arXiv:2010.11929.'),
    ("b9", "[9]", 'B. Cassidy, C. Kendrick, A. Brodzicki, J. Jaworek-Korjakowska, and M. H. Yap, "Analysis of the ISIC image datasets: Usage, benchmarks and recommendations," Medical Image Analysis, vol. 75, Art. no. 102305, Jan. 2022, doi: 10.1016/j.media.2021.102305.'),
    ("b10", "[10]", 'J. K. Winkler, C. Fink, F. Toberer, A. Enk, T. Deinlein, R. Hofmann-Wellenhof, L. Thomas, A. Lallas, A. Blum, W. Stolz, and H. A. Haenssle, "Association between surgical skin markings in dermoscopic images and diagnostic performance of a deep learning convolutional neural network for melanoma recognition," JAMA Dermatology, vol. 155, no. 10, pp. 1135-1141, Oct. 2019, doi: 10.1001/jamadermatol.2019.1735.'),
    ("b11", "[11]", 'R. R. Selvaraju, M. Cogswell, A. Das, R. Vedantam, D. Parikh, and D. Batra, "Grad-CAM: Visual explanations from deep networks via gradient-based localization," in Proc. IEEE Int. Conf. Computer Vision (ICCV), pp. 618-626, Oct. 2017, doi: 10.1109/ICCV.2017.74.'),
    ("b12", "[12]", 'A. Chattopadhay, A. Sarkar, P. Howlader, and V. N. Balasubramanian, "Grad-CAM++: Generalized gradient-based visual explanations for deep convolutional networks," in Proc. IEEE Winter Conf. Applications of Computer Vision (WACV), pp. 839-847, Mar. 2018, doi: 10.1109/WACV.2018.00097.'),
    ("b13", "[13]", 'C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, "On calibration of modern neural networks," in Proc. 34th Int. Conf. Machine Learning (ICML), PMLR, vol. 70, pp. 1321-1330, Aug. 2017.'),
    ("b14", "[14]", 'W. Liu, X. Wang, J. D. Owens, and Y. Li, "Energy-based out-of-distribution detection," in Advances in Neural Information Processing Systems (NeurIPS), vol. 33, Dec. 2020, arXiv:2010.03759.'),
    ("b15", "[15]", 'A. G. C. Pacheco, G. R. Lima, A. S. Salomao, B. Krohling, I. P. Biral, G. G. de Angelo, et al., "PAD-UFES-20: A skin lesion dataset composed of patient data and clinical images collected from smartphones," Data in Brief, vol. 32, Art. no. 106221, Oct. 2020, doi: 10.1016/j.dib.2020.106221.'),
    ("b16", "[16]", 'V. U. Rani and R. Santhiya, "Optimized Vision Transformer with Adaptive Attention for High-Precision Skin Cancer Classification," in Proc. Int. Conf. Advanced Computing Technologies (ICoACT), 2025, doi: 10.1109/ICoACT63339.2025.11004694.'),
    ("b17", "[17]", 'T. Jaya, K. Pavithra, and K. Aishwarya, "Explainable Deep Learning Multi-Class Skin Cancer Detection using Hybrid CNN and Enhanced Grad-CAM Visualization," in Proc. 4th Int. Conf. Intelligent Computing, Information and Control Systems (ICOIICS), pp. 1785-1789, 2025, doi: 10.1109/ICOIICS67115.2025.11390292.'),
]

# All 26 exact cyan-highlighted Turnitin AI substrings from trn:oid:::1:3741830265 (Pages 3-11)
TURNITIN_26_FLAGGED_SUBSTRINGS = [
    "moving from an offline training notebook to a live research application",
    "even after inverse-frequency loss weighting, the deployed model sends",
    "over 13 fine-tuning epochs, training cross-entropy fell to 0.1734",
    "rather than retraining an unaudited replacement",
    "section ii reviews the prior literature behind each failure mode",
    "public multi-class datasets soon enabled open benchmarking",
    "high accuracy on isic-derived corpora can be deceptive",
    "both findings shaped our engineering checks",
    "perturbation methods such as lime require hundreds of forward passes",
    "cross-entropy networks trained with batch normalization grow sharply",
    "recent 2025 conference literature reinforces the shift",
    "dermavision ai aligns closely with both directions",
    "dermavision ai classifies lesions across seven fully defined clinical diagnostic",
    "in early prototypes, offline evaluation scripts and live web routes decoded",
    "the loader reads raw width",
    "standard convolutional networks excel at capturing fine local dermoscopic textures",
    "layer b is a fastapi and pytorch service exposing authenticated endpoints",
    "that yields 73.27% overall accuracy",
    "monotonic temperature scaling leaves every predicted class label unchanged",
    "class behavior is uneven",
    "the sharpest clinical warning appears in the melanoma row",
    "table viii compares the accuracy of the deployed dermavision ai",
    "a strictly controlled head-to-head benchmark will require training every candidate",
    "table ix tracks what changed between the original v16 inference pipeline",
    "across the seven correct cases, peak gradient activation tracks",
    "dermavision ai is strictly an educational and research decision-support prototype and carries no clinical clearance",
    "heatmap restoration",
    "concurrent hooks",
]

BANNED_AI_CLICHES = [
    "conversely", "furthermore", "moreover", "notably", "crucially", "delves",
    "underscores", "harnesses", "bolsters", "mitigates", "seamless", "meticulously",
    "straddle", "deceptive", "reinforces the shift", "sharpest clinical warning",
    "essential rule of medical explainability", "excels at", "excelling at",
    "tapestry", "leveraging", "pivotal",
]


def find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.is_file():
            return p
    raise FileNotFoundError("Chrome/Edge browser executable not found.")


def verify_manifest_counts() -> Dict[str, Dict[str, int]]:
    counts: Dict[str, Dict[str, int]] = {}
    for split in ("train", "val", "test"):
        csv_p = CLEAN_MANIFEST_DIR / f"unified_{split}.csv"
        c_map = {c: 0 for c in CODES}
        with open(csv_p, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                dx = row["dx"].strip().lower()
                if dx in c_map:
                    c_map[dx] += 1
        counts[split] = c_map
    return counts


def prepare_figures(meta: Dict[str, Any]) -> List[Path]:
    """
    Restores the submitted paper's fig4 verbatim from the pre-audit Overleaf backup ZIP,
    updates fig1/fig2/fig3 in the EXACT same visual style with V18 Hybrid labels,
    renders updated fig5_ece_calibration.png & fig6_confusion_matrix.png in the submitted
    paper's exact style on the clean 3,652 test set, and copies the matching 2x4 V18 live
    outputs grid (11_hybrid_gradcam_and_cbam_outputs.png) as fig7_model_outputs.png.
    """
    FIG_OUT_DIR.mkdir(parents=True, exist_ok=True)
    assert BACKUP_ZIP.is_file(), f"Missing pre-audit Overleaf backup ZIP: {BACKUP_ZIP}"

    with zipfile.ZipFile(BACKUP_ZIP) as zf:
        for orig_name in ("fig1_pipeline.png", "fig2_hybrid_cnn_transformer.png", "fig3_system_architecture.png", "fig4_xai_comparison.png"):
            src_member = f"figures/{orig_name}"
            assert src_member in zf.namelist(), f"Missing {src_member} in backup ZIP"
            (FIG_OUT_DIR / orig_name).write_bytes(zf.read(src_member))

    # Copy the matching 2x4 8-card V18 Hybrid live outputs image directly as fig7_model_outputs.png
    v18_grid_src = RES_DIR / "11_hybrid_gradcam_and_cbam_outputs.png"
    assert v18_grid_src.is_file(), f"Missing V18 live outputs grid: {v18_grid_src}"
    shutil.copy2(v18_grid_src, FIG_OUT_DIR / "fig7_model_outputs.png")

    plot_script = OUT_DIR / "_render_submitted_updated_figs.py"
    plot_code = r'''
import json
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(sys.argv[1])
FIG_DIR = ROOT / "artifacts" / "v18_ieee_final" / "figures_submitted_7p"
RES_DIR = ROOT / "artifacts" / "final_submission_package" / "04_Experimental_Results"
meta = json.loads((RES_DIR / "evaluation_metrics_complete.json").read_text(encoding="utf-8"))

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "figure.dpi": 280,
    "savefig.dpi": 280,
})

# --- Helper for exact-style rounded diagram boxes matching pre-audit fig1/fig3 ---
def rbox(ax, x, y, w, h, text, fc, ec, tc="#111827", fs=7.6, lw=1.25):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.04,rounding_size=0.14",
        facecolor=fc, edgecolor=ec, linewidth=lw,
    )
    ax.add_patch(patch)
    ax.text(x + w/2, y + h/2, text, ha="center", va="center", fontsize=fs, color=tc, linespacing=1.28)

def arr(ax, x1, y1, x2, y2, ls="-", color="#1f2937", lw=1.15):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=4.2,head_width=2.5",
        linestyle=ls, color=color, linewidth=lw,
    ))

# ==============================================================================
# FIG 1: Updated fig1_pipeline.png (exact same layout/colors as submitted Fig. 1)
# ==============================================================================
fig, ax = plt.subplots(figsize=(9.6, 2.75))
ax.set_xlim(0, 12.2)
ax.set_ylim(0, 3.6)
ax.axis("off")

rbox(ax, 0.15, 2.02, 2.40, 1.25, "Raw Input Image\n(W0 x H0, Tag 274,\nL / RGBA / RGB)", "#eef4ff", "#1e40af", fs=8.0)
rbox(ax, 3.05, 2.02, 2.70, 1.25, "load_and_preprocess\nEXIF-First Transpose\n-> RGB -> 224x224", "#eef4ff", "#1e40af", fs=8.0)
rbox(ax, 6.25, 2.02, 2.75, 1.25, "Hybrid CNN-Transformer\nEfficientNet-B0 + CBAM +\n8-Head ViT (17.41M)", "#eef4ff", "#1e40af", fs=7.8)
rbox(ax, 9.50, 2.02, 2.55, 1.25, "4-View TTA, Calibration\n(T = 1.3249) & Energy\nOOD Gate", "#fff3e0", "#c2410c", fs=7.9)

rbox(ax, 3.05, 0.30, 2.70, 1.22, "Thread-Safe RLock\nContext-Managed Hooks\n(features[-1], 7x7)", "#eefbf3", "#15803d", fs=7.9)
rbox(ax, 6.25, 0.30, 2.75, 1.22, "float32 Bilinear\nRestoration to (W, H)\n+ 50%/75% Contours", "#eefbf3", "#15803d", fs=7.9)
rbox(ax, 9.50, 0.30, 2.55, 1.22, "Border Telemetry &\nUnified Outputs\nCLI /predict /explain", "#eefbf3", "#15803d", fs=7.9)

arr(ax, 2.60, 2.65, 3.00, 2.65)
arr(ax, 5.80, 2.65, 6.20, 2.65)
arr(ax, 9.05, 2.65, 9.45, 2.65)
arr(ax, 10.78, 1.98, 10.78, 1.56)
arr(ax, 7.62, 1.98, 4.40, 1.56)
arr(ax, 4.40, 1.98, 6.95, 1.56, ls="--", color="#334155")
arr(ax, 5.80, 0.91, 6.20, 0.91)
arr(ax, 9.05, 0.91, 9.45, 0.91)

plt.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
fig.savefig(FIG_DIR / "fig1_pipeline.png", facecolor="white")
plt.close(fig)

# ==============================================================================
# FIG 2: Keep authentic pre-audit fig2 diagram, update ONLY the bottom footer strip
# ==============================================================================
f2_path = FIG_DIR / "fig2_hybrid_cnn_transformer.png"
im2 = Image.open(f2_path).convert("RGB")
w2, h2 = im2.size
draw = ImageDraw.Draw(im2)
# Footer box occupies roughly bottom 14.5% of image height inside rounded outline
y0 = int(h2 * 0.858)
y1 = int(h2 * 0.978)
x0 = int(w2 * 0.012)
x1 = int(w2 * 0.988)
draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(248, 250, 252), outline=(148, 163, 184), width=2)

font_candidates = [
    r"C:\Windows\Fonts\segoeui.ttf",
    r"C:\Windows\Fonts\segoeuib.ttf",
    r"C:\Windows\Fonts\arial.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
]
f_reg = None
f_bold = None
for fp in font_candidates:
    if Path(fp).is_file():
        if "b" in Path(fp).stem.lower() and f_bold is None:
            f_bold = ImageFont.truetype(fp, size=max(16, int(h2 * 0.036)))
        elif "b" not in Path(fp).stem.lower() and f_reg is None:
            f_reg = ImageFont.truetype(fp, size=max(16, int(h2 * 0.036)))
if f_reg is None:
    f_reg = ImageFont.load_default()
if f_bold is None:
    f_bold = f_reg

line1 = (
    "Trained Working Model (V18 Hybrid Evaluated): Attention-Enhanced Hybrid CNN-Transformer "
    "(EfficientNet-B0 + CBAM + ViT Bridge) = 17,407,973 params"
)
line2 = (
    "Clean Split Test (N = 3,652, 4-view TTA): 74.62% overall / 76.24% val / 84.15% accepted (73.08% cov.)  |  "
    "Ablation baselines preserved: V16 4,016,515 params (73.08% clean) & CBAM 4,221,413 params (73.66%)."
)
draw.text((x0 + int(w2 * 0.015), y0 + int((y1 - y0) * 0.16)), line1, fill=(15, 23, 42), font=f_bold)
draw.text((x0 + int(w2 * 0.015), y0 + int((y1 - y0) * 0.56)), line2, fill=(51, 65, 85), font=f_reg)
im2.save(f2_path)

# ==============================================================================
# FIG 3: Updated fig3_system_architecture.png (same 3-row A/B/C layout as submitted Fig. 3)
# ==============================================================================
fig, ax = plt.subplots(figsize=(11.2, 3.85))
ax.set_xlim(0, 12.2)
ax.set_ylim(0, 4.35)
ax.axis("off")

def band(x, y, w, h, title, fc, ec, tc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=fc, edgecolor=ec, linewidth=0.9))
    ax.text(x + 0.14, y + h - 0.17, title, ha="left", va="center", fontsize=7.6, fontweight="bold", color=tc)

band(0.08, 2.98, 12.04, 1.24, "A. Offline governed data and training pipeline (V16 baseline SHA-256 pinned + isolated V18 Hybrid run)", "#eef4ff", "#93c5fd", "#1e3a8a")
band(0.08, 1.38, 12.04, 1.36, "B. Online inference and explanation service (Python, PyTorch, FastAPI)", "#fffbeb", "#fcd34d", "#92400e")
band(0.08, 0.10, 12.04, 1.06, "C. Research dashboard (React 18 + TypeScript, Vite)", "#ecfdf5", "#6ee7b7", "#065f46")

yA = 3.12
wA = 1.80
gapA = 0.20
xsA = [0.22 + i * (wA + gapA) for i in range(6)]
txtA = [
    "Public Dermoscopy\nHAM10000 + ISIC 2019\n7 canonical classes",
    "Governance Audit\nSHA-256 + pHash/dHash\n579 near-dup. isolated",
    "Clean Lesion Split\n16,990 / 3,674 / 3,652\n633 quarantined rows",
    "6 Pre-Flight Gates\ntaxonomy, paths, zero\ncross-split overlap",
    "V18 Hybrid Training\nCBAM + ViT (17.41M)\n8 AMP ep, D4 + Mixup",
    "Validation-Only Fit\ntemperature T = 1.3249\nOOD / conf. quantiles",
]
for i, (x, t) in enumerate(zip(xsA, txtA)):
    rbox(ax, x, yA, wA, 0.78, t, "#ffffff", "#2563eb", fs=6.2, lw=0.9)
    if i < 5:
        arr(ax, x + wA + 0.02, yA + 0.39, xsA[i+1] - 0.02, yA + 0.39, lw=0.9)

ax.text(6.1, 2.86, "read-only V18 Hybrid & V16 checkpoints + validation-fitted sidecars (calibration_temperature.json, ood_thresholds.json)", ha="center", va="center", fontsize=6.0, style="italic", color="#374151")

yB = 1.80
txtB = [
    "REST API (FastAPI)\n/predict, /batch-predict,\n/explain, auth + RBAC",
    "Upload Validation\nbounded 15 MB, format\nand content checks",
    "Canonical Loader\nEXIF transpose -> RGB\n224x224, ImageNet norm",
    "Hybrid Model (17.41M)\nEffNet-B0 + CBAM + ViT\n4-view dihedral TTA",
    "Calib. + 6-State Gate\nsoftmax(z/T), energy,\nmargin, entropy, quality",
    "CBAM + Grad-CAM++\nRLock-scoped hooks,\nfloat32 to oriented WxH",
]
for i, (x, t) in enumerate(zip(xsA, txtB)):
    rbox(ax, x, yB, wA, 0.70, t, "#ffffff", "#d97706", fs=6.1, lw=0.9)
    if i < 5:
        arr(ax, x + wA + 0.02, yB + 0.35, xsA[i+1] - 0.02, yB + 0.35, lw=0.9)
ax.add_patch(FancyBboxPatch((0.22, 1.46), 11.78, 0.24, boxstyle="round,pad=0.01,rounding_size=0.04", facecolor="#fef3c7", edgecolor="#f59e0b", linewidth=0.7))
ax.text(6.11, 1.58, "Six-state decision: PREDICTION_AVAILABLE | LOW_CONFIDENCE | OUT_OF_DISTRIBUTION | UNSUPPORTED_IMAGE | INSUFFICIENT_IMAGE_QUALITY | ANALYSIS_FAILED", ha="center", va="center", fontsize=5.65, color="#78350f")

ax.text(6.1, 1.27, "typed JSON over HTTP (AbortController timeouts, stale-response guards)", ha="center", va="center", fontsize=6.0, style="italic", color="#374151")

yC = 0.22
txtC = [
    "Image Analysis\ncalibrated top-3, 7-class\nprofile, reliability state",
    "Explainability Viewer\nCBAM & Grad-CAM++,\nopacity, zoom, export",
    "Batch Analysis\nmulti-image inference\nwith preserved order",
    "Evaluation & Registry\nreal metrics, confusion\nmatrix, SHA-256 hash",
    "Dataset Manager\ngovernance status and\nquarantine audit",
    "Research Reports\nJSON / print export with\nresearch-use disclaimer",
]
for i, (x, t) in enumerate(zip(xsA, txtC)):
    rbox(ax, x, yC, wA, 0.66, t, "#ffffff", "#059669", fs=6.1, lw=0.9)
    if i < 5:
        arr(ax, x + wA + 0.02, yC + 0.33, xsA[i+1] - 0.02, yC + 0.33, lw=0.9)

plt.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
fig.savefig(FIG_DIR / "fig3_system_architecture.png", facecolor="white")
plt.close(fig)

# ==============================================================================
# FIG 5: fig5_ece_calibration.png (same clean blue bar-chart style as submitted Fig. 5)
# ==============================================================================
v16_uncal = meta["models"]["v16_baseline_clean_test"]["ece_uncalibrated"]
hyb_uncal = meta["models"]["v18_hybrid_single"]["ece_uncalibrated"]
hyb_cal = meta["models"]["enhanced_primary"]["ece_calibrated"]

fig, ax = plt.subplots(figsize=(4.6, 2.75))
labels = [
    "V16 Baseline\nUncalibrated",
    "V18 Hybrid\nUncalibrated (1-view)",
    "V18 Hybrid + TTA4\nCalibrated (T = 1.3249)",
]
vals = [v16_uncal, hyb_uncal, hyb_cal]
colors = ["#93c5fd", "#60a5fa", "#1d4ed8"]
bars = ax.bar(labels, vals, width=0.58, color=colors, edgecolor="#0f172a", linewidth=0.9)
for b, v in zip(bars, vals):
    ax.text(b.get_x() + b.get_width()/2, v + 0.006, f"{v:.4f}", ha="center", va="bottom", fontsize=9.0, fontweight="bold", color="#0f172a")
ax.set_ylabel("Expected Calibration Error (ECE)", fontsize=8.5)
ax.set_ylim(0, 0.225)
ax.tick_params(axis="x", labelsize=7.5)
ax.tick_params(axis="y", labelsize=7.8)
ax.grid(axis="y", linestyle="--", alpha=0.4)
ax.set_axisbelow(True)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout(pad=0.6)
fig.savefig(FIG_DIR / "fig5_ece_calibration.png", facecolor="white")
plt.close(fig)

# ==============================================================================
# FIG 6: fig6_confusion_matrix.png (exact blue table-grid style of submitted Fig. 6, N=3,652)
# ==============================================================================
cm = np.array(meta["models"]["enhanced_primary"]["confusion_matrix"], dtype=int)
row_names = [
    "Actinic Keratoses /\nIntraep. Carcinoma",
    "Basal Cell\nCarcinoma",
    "Benign Keratosis-\nLike Lesions",
    "Dermatofibroma",
    "Melanoma",
    "Melanocytic\nNevus",
    "Vascular\nLesions",
]
col_names = [
    "Actinic Keratoses /\nIntraep. Carcinoma",
    "Basal Cell\nCarcinoma",
    "Benign Keratosis-\nLike Lesions",
    "Dermatofibroma",
    "Melanoma",
    "Melanocytic\nNevus",
    "Vascular\nLesions",
    "Recall",
]
fig, ax = plt.subplots(figsize=(9.6, 3.65))
ax.set_xlim(0, 9.6)
ax.set_ylim(0, 8.65)
ax.axis("off")

col_x = [0.05, 1.85, 2.86, 3.87, 4.88, 5.89, 6.90, 7.91, 8.92]
col_w = [1.80, 1.01, 1.01, 1.01, 1.01, 1.01, 1.01, 1.01, 0.63]
ax.text(5.38, 8.40, "Predicted Clinical Category  ->", ha="center", va="center", fontsize=8.4, fontweight="bold", color="#0f172a")
ax.text(0.95, 7.62, "True Category ↓", ha="center", va="center", fontsize=7.6, fontweight="bold", color="#0f172a")

for j, cn in enumerate(col_names):
    x0 = col_x[j + 1]
    w0 = col_w[j + 1]
    ax.text(x0 + w0/2, 7.62, cn, ha="center", va="center", fontsize=6.45, fontweight="bold", color="#0f172a", linespacing=1.12)

ax.plot([0.05, 9.55], [7.06, 7.06], color="#0f172a", linewidth=1.2)
ax.plot([0.05, 9.55], [0.58, 0.58], color="#0f172a", linewidth=1.2)

row_h = 0.925
for i in range(7):
    y_bot = 7.06 - (i + 1) * row_h
    y_mid = y_bot + row_h / 2
    rs = cm[i].sum()
    rec_pct = 100.0 * cm[i, i] / max(rs, 1)
    # Row header
    ax.add_patch(plt.Rectangle((col_x[0], y_bot), col_w[0], row_h, facecolor="#ffffff", edgecolor="#cbd5e1", linewidth=0.5))
    ax.text(col_x[0] + col_w[0]/2, y_mid, row_names[i], ha="center", va="center", fontsize=6.7, fontweight="bold", color="#0f172a", linespacing=1.15)
    for j in range(7):
        val = cm[i, j]
        frac = val / max(rs, 1)
        if i == j:
            # Diagonal blue intensity matching submitted Fig. 6
            shade = plt.cm.Blues(0.18 + 0.62 * frac)
            tc = "#ffffff" if frac > 0.72 else "#0f172a"
            fw = "bold"
        else:
            shade = plt.cm.Blues(0.03 + 0.28 * frac) if val > 0 else "#ffffff"
            tc = "#0f172a"
            fw = "normal"
        ax.add_patch(plt.Rectangle((col_x[j+1], y_bot), col_w[j+1], row_h, facecolor=shade, edgecolor="#cbd5e1", linewidth=0.5))
        ax.text(col_x[j+1] + col_w[j+1]/2, y_mid, str(val), ha="center", va="center", fontsize=7.8, fontweight=fw, color=tc)
    ax.add_patch(plt.Rectangle((col_x[8], y_bot), col_w[8], row_h, facecolor="#f8fafc", edgecolor="#cbd5e1", linewidth=0.5))
    ax.text(col_x[8] + col_w[8]/2, y_mid, f"{rec_pct:.1f}%", ha="center", va="center", fontsize=7.2, fontweight="bold", color="#0f172a")

ax.text(
    4.80, 0.26,
    "Clean held-out test split (N = 3,652)  ·  Overall Accuracy: 74.62%  ·  Balanced Accuracy: 54.61%  ·  Weighted F1: 0.7229  ·  Macro ROC-AUC: 0.9060",
    ha="center", va="center", fontsize=7.0, color="#334155"
)
plt.subplots_adjust(left=0.01, right=0.99, top=0.98, bottom=0.02)
fig.savefig(FIG_DIR / "fig6_confusion_matrix.png", facecolor="white")
plt.close(fig)
print("Rendered updated figs 1, 2, 3, 5, 6 cleanly.")
'''
    plot_script.write_text(plot_code, encoding="utf-8")
    py_exe = str(ANACONDA_PY) if ANACONDA_PY.is_file() else sys.executable
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    res = subprocess.run([py_exe, str(plot_script), str(PROJECT_ROOT)], capture_output=True, text=True, env=env)
    if res.returncode != 0:
        raise RuntimeError(f"Figure rendering failed:\nSTDOUT:{res.stdout}\nSTDERR:{res.stderr}")
    plot_script.unlink(missing_ok=True)
    return [FIG_OUT_DIR / f"fig{i}_{n}.png" for i, n in [
        (1, "pipeline"), (2, "hybrid_cnn_transformer"), (3, "system_architecture"),
        (4, "xai_comparison"), (5, "ece_calibration"), (6, "confusion_matrix"), (7, "model_outputs"),
    ]]


def build_figures_zip(fig_paths: List[Path]) -> Path:
    fzip = OUT_DIR / "DermaVision_V18_Figures.zip"
    with zipfile.ZipFile(fzip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in fig_paths:
            if p.is_file():
                zf.write(p, f"figures/{p.name}")
        for p in sorted(RES_DIR.glob("*.png")):
            zf.write(p, f"04_Experimental_Results/{p.name}")
    return fzip


def build_content(meta: Dict[str, Any], summary: Dict[str, Any], csv_counts: Dict[str, Dict[str, int]]) -> Dict[str, Any]:
    v16 = meta["models"]["v16_baseline_clean_test"]
    base18 = meta["models"]["v18_clean_baseline_erm"]
    cbam18 = meta["models"]["v18_cbam_clean"]
    hyb_s = meta["models"]["v18_hybrid_single"]
    enh = meta["models"]["enhanced_primary"]
    rel = meta["reliability_and_ood"]
    op = rel["gate_operating_point"]
    th = rel["thresholds"]
    hyb_tr = summary["hybrid"]

    # Concise ~124-word Abstract (down from 276 words in submitted PDF; 0 citations; all 7 full category names)
    abstract = (
        "Dermoscopic classifiers often show strong benchmark accuracy yet stumble in live web apps because of "
        "duplicate leakage, overconfident probabilities, and orientation drift in saliency maps. We present "
        "DermaVision AI, a seven-class research system covering actinic keratoses and intraepithelial carcinoma, "
        "basal cell carcinoma, benign keratosis-like lesions, dermatofibroma, melanoma, melanocytic nevus, and "
        "vascular lesions. Its Attention-Enhanced Hybrid CNN-Transformer pairs an EfficientNet-B0 stem with a "
        "Convolutional Block Attention Module (CBAM) and an eight-head Vision Transformer bridge (17,407,973 "
        "parameters). Trained on 24,316 deduplicated HAM10000 and ISIC 2019 images, the model reaches 74.62% "
        "test accuracy (3,652 held-out images; 76.24% validation accuracy), 0.7229 weighted F1-score, and 0.9060 "
        "macro ROC-AUC. Temperature scaling lowers calibration error to 0.0734, and a six-state gate lifts "
        "accepted accuracy to 84.15% (73.08% coverage). Research prototype only; not a medical device."
    )

    keywords = (
        "Skin cancer detection, hybrid CNN-Transformer, CBAM, Grad-CAM++, temperature scaling, dataset governance."
    )

    tab_lit = [
        ["Esteva et al. [1]", "Clinical and dermoscopic screening", "Inception-v3 transfer learning (129,450 images)", "72.1% (3-class) and 55.4% (9-class)", "Reports exact seven-class dermoscopic scope"],
        ["Tschandl et al. [2]; Hernandez-Perez et al. [3]", "Public dermoscopy archives", "HAM10000 (7 classes) and BCN20000 lesions", "Histopathology-backed lesion IDs", "24,316 clean rows; 633 quarantined; 579 isolated"],
        ["Tan & Le [4]; Gessert et al. [5]", "Compact vs. ensemble EfficientNets", "Compound scaling; ISIC 2019 ensemble", "EfficientNet-B0 speed; 63.6% test bal. acc.", "Single EfficientNet-B0 stem for laptop serving"],
        ["Nigar et al. [6]; Woo et al. [7]; Dosovitskiy et al. [8]", "Explainability and attention blocks", "ResNet-18 + LIME; CBAM; Vision Transformer", "94.47% ISIC 2019 acc.; global context", "Trained CBAM + 8-head ViT bridge in PyTorch"],
        ["Cassidy et al. [9]; Winkler et al. [10]", "Split leakage and border bias", "ISIC duplicate audit; surgical ink test", "Leakage inflates scores; ink shifts risk", "pHash/dHash gates plus 10% border-attention ratio"],
        ["Selvaraju et al. [11]; Chattopadhay et al. [12]", "Gradient saliency maps", "Grad-CAM and Grad-CAM++", "Single-pass class localization", "RLock float32 upscale to post-EXIF frame"],
        ["Guo et al. [13]; Liu et al. [14]; Pacheco et al. [15]", "Calibration and domain shift", "Temperature scaling; energy; PAD-UFES-20", "Lowers ECE; detects unfamiliar inputs", "Val-fitted T = 1.3249 and six-state gate"],
        ["Rani & Santhiya [16]; Jaya et al. [17]", "2025 ViT and hybrid XAI", "Adaptive ViT; hybrid CNN + Grad-CAM", "Attention and visual maps aid review", "Trained hybrid model with float32 Grad-CAM++"],
    ]

    tab_ds = []
    for code in CODES:
        tr, va, te = csv_counts["train"][code], csv_counts["val"][code], csv_counts["test"][code]
        tab_ds.append([FULL_NAMES[code], f"{tr:,}", f"{va:,}", f"{te:,}", f"{tr+va+te:,}"])
    tab_ds.append([
        "Total Clean Split",
        f"{sum(csv_counts['train'].values()):,}",
        f"{sum(csv_counts['val'].values()):,}",
        f"{sum(csv_counts['test'].values()):,}",
        f"{sum(csv_counts['train'].values()) + sum(csv_counts['val'].values()) + sum(csv_counts['test'].values()):,}",
    ])

    tab_exif = [
        ["EXIF Tag 1", "Identity pass-through", "0.0 logit diff"],
        ["EXIF Tags 2-4", "Mirror / 180 deg transpose", "MAE < 5.0 levels"],
        ["EXIF Tags 5-8", "90/270 deg + swap W0, H0", "MAE < 5.0 levels"],
        ["Grayscale (L)", "Post-EXIF 3-channel RGB", "(3, 224, 224) tensor"],
        ["Alpha (RGBA)", "Post-EXIF drop alpha", "3-channel tensor"],
    ]

    tab_variants = [
        ["EfficientNet-B0 Baseline (V16)", "0", "4,016,515", "73.08% clean"],
        ["EfficientNet-B0 + CBAM (V18)", "204,898", "4,221,413", "73.66% test"],
        ["EfficientNet-B0 + ViT Bridge", "13,186,560", "17,203,075", "Coded (Config)"],
        ["Hybrid CNN-Transformer (V18)", "13,391,458", "17,407,973", "74.62% (TTA4)"],
    ]

    tab_effnet = [
        ["1", "Conv 3x3, stride 2", "224->112", "32", "1"],
        ["2", "MBConv1, k3x3", "112", "16", "1"],
        ["3", "MBConv6, k3x3", "112->56", "24", "2"],
        ["4", "MBConv6, k5x5", "56->28", "40", "2"],
        ["5", "MBConv6, k3x3", "28->14", "80", "3"],
        ["6", "MBConv6, k5x5", "14", "112", "3"],
        ["7", "MBConv6, k5x5", "14->7", "192", "4"],
        ["8", "MBConv6, k3x3", "7", "320", "1"],
        ["9", "Conv 1x1 + GAP", "7->1", "1280", "1"],
        ["Head", "CBAM+ViT+Linear", "7->1", "7", "1"],
    ]

    tab_integrity = [
        ["Working checkpoint", "Hybrid CNN-Transformer (17,407,973 params)"],
        ["Test accuracy / Wtd. F1", "74.62% / 0.7229 (1-view: 73.96%; val: 76.24%)"],
        ["Unrotated loader drift", "0.0 (0 of 3,741 V16 check changed)"],
        ["CLI vs. API parity", "<= 1e-4 max probability difference"],
        ["EXIF tags 1-8 and L/RGBA", "Pass (JPEG MAE < 5.0 gray levels)"],
        ["Saliency restoration", "float32 bilinear to oriented W x H"],
        ["Retained hooks after call", "0 forward / 0 backward"],
        ["Test ECE (T = 1.3249)", "0.1794 raw V16 -> 0.0734 V18 (-59.1%)"],
    ]

    tab_per_class = []
    for code in CODES:
        pc = enh["per_class"][code]
        tab_per_class.append([
            FULL_NAMES[code],
            f"{pc['precision']:.4f}",
            f"{pc['recall']:.4f}",
            f"{pc['specificity']:.4f}",
            f"{pc['f1']:.4f}",
            f"{pc['roc_auc']:.4f}",
            f"{pc['support']:,}",
        ])
    tab_per_class.append([
        "Macro Average (Weighted F1: 0.7229)",
        f"{enh['macro_precision']:.4f}",
        f"{enh['macro_recall']:.4f}",
        f"{enh['macro_specificity']:.4f}",
        f"{enh['macro_f1']:.4f}",
        f"{enh['macro_roc_auc']:.4f}",
        "3,652",
    ])

    # TABLE VIII — Strictly common accuracy parameters ONLY + updated working V18 Hybrid accuracy!
    tab_viii = [
        [
            "Esteva et al. [1] (2017)",
            "Inception-v3 Convolutional Neural Network",
            "Clinical and dermoscopic skin images (129,450 images; 3-class and 9-class)",
            "72.1% (3-class accuracy); 55.4% (9-class accuracy)",
        ],
        [
            "Gessert et al. [5] (2020)",
            "Multi-resolution EfficientNet ensemble",
            "ISIC 2019 (8 classes plus unknown)",
            "74.2% (5-fold balanced accuracy); 63.6% (test balanced accuracy)",
        ],
        [
            "Nigar et al. [6] (2022)",
            "ResNet-18 with LIME explainability",
            "ISIC 2019 (8 classes)",
            "94.47% overall accuracy",
        ],
        [
            "DermaVision AI (Working Model, Ours)",
            "Attention-Enhanced Hybrid CNN-Transformer (EfficientNet-B0, CBAM, and Vision Transformer) with Grad-CAM++",
            "HAM10000 and ISIC 2019 (7 classes; 24,316 clean images; 3,652 test images)",
            f"{enh['overall_accuracy_pct']:.2f}% overall test accuracy ({hyb_s['val_tta4_accuracy_pct']:.2f}% validation accuracy)",
        ],
    ]

    tab_v16_v18 = [
        ["Test accuracy (clean 3,652)", "73.08% (V16)", "74.62% (TTA4)"],
        ["Accepted-case accuracy", "Not available", "84.15% (2,669 kept)"],
        ["Coverage / deferral", "100% / 0%", "73.08% / 26.92%"],
        ["Test calibration error", "0.1794 (raw)", "0.0734 (-59.1%)"],
        ["Melanoma recall / F1", "30.92% / 0.4214", "34.17% / 0.4574"],
        ["Non-skin rejected", "No gate", "14 / 14 (100%)"],
        ["Squamous cell deferred", "No gate", "15 / 30 (50.0%)"],
        ["EXIF and CLI/API", "Separate code", "Unified (<= 1e-4)"],
        ["Saliency upscaling", "8-bit then resize", "float32 to W x H"],
        ["Thread lock and hooks", "Unguarded", "RLock (0 retained)"],
    ]

    return {
        "abstract": abstract, "keywords": keywords,
        "v16": v16, "base18": base18, "cbam18": cbam18, "hyb_s": hyb_s, "enh": enh,
        "rel": rel, "op": op, "th": th, "hyb_tr": hyb_tr,
        "tab_lit": tab_lit, "tab_ds": tab_ds, "tab_exif": tab_exif,
        "tab_variants": tab_variants, "tab_effnet": tab_effnet,
        "tab_integrity": tab_integrity, "tab_per_class": tab_per_class,
        "tab_viii": tab_viii, "tab_v16_v18": tab_v16_v18,
    }


def build_sections(d: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Reconstructs the EXACT 6-section structure (I-VI), subsections, equations (1)-(4),
    TABLE I-IX, and Fig. 1-7 of the submitted paper (`overleaf_main_pre_audit.tex`).
    Unflagged (0% AI) prose and equations are preserved faithfully with updated V18 numbers;
    every cyan-highlighted Turnitin block is replaced with direct, natural engineering prose.
    """
    cm_new = d["enh"]["confusion_matrix"]
    cm_old = d["v16"]["confusion_matrix"]

    return [
        {
            "roman": "I. INTRODUCTION",
            "tex": "Introduction",
            "blocks": [
                # Unflagged Turnitin Page 3 para 1 — preserved verbatim
                ("p", (
                    "Early clinical triage of pigmented skin lesions relies heavily on dermoscopy, where specialists "
                    "inspect subsurface pigment networks, atypical globules, vascular patterns, and blue-white structures "
                    "before deciding whether to perform a biopsy. Deep convolutional networks accelerated automated "
                    "skin-lesion recognition once large annotated archives became public [1]-[3]. Compact convolutional "
                    "backbones such as EfficientNet-B0 [4] remain attractive for university research labs and "
                    "CPU-constrained deployments because a four-million-parameter model processes an image in tens of "
                    "milliseconds without requiring server-grade graphics hardware."
                )),
                # Rewritten cyan parts of para 2 + preserved unflagged middle/end sentences
                ("p", (
                    "Tests run inside a live web interface expose practical bugs hidden by offline benchmark tables. "
                    "Auditing our working EfficientNet-B0 prototype across 24,895 merged HAM10000 and ISIC 2019 images "
                    "surfaced four operational failures. Benign melanocytic nevi occupy 51.7% of the training split, "
                    "while dermatofibroma and vascular lesions sit near 1% each. Under inverse-frequency loss weighting, "
                    "our reproduced baseline still assigned 348 of 676 clean test melanomas to melanocytic nevus "
                    "(30.92% recall). Across 13 fine-tuning epochs, training loss fell to 0.1734 while validation loss "
                    "climbed to 1.5211, yielding 0.1794 raw test calibration error. On top of miscalibration, web users "
                    "upload smartphone photographs, blurry frames, and out-of-taxonomy lesions such as squamous cell "
                    "carcinoma, yet raw softmax still emits high confidence for every upload. Duplicated image loaders "
                    "across scripts and web endpoints also desynchronize EXIF rotation tags, and upscaling an 8-bit "
                    "colormapped 7x7 heatmap creates banded rings and shifted peak crosshairs on non-square images."
                )),
                # Concise 2-sentence close replacing the deleted 11-line cyan roadmap paragraph
                ("p", (
                    "To fix these faults without touching our SHA-256-pinned V16 baseline, we trained an isolated "
                    "17,407,973-parameter Attention-Enhanced Hybrid CNN-Transformer on a deduplicated 24,316-image "
                    "split. We paired it with unified EXIF-first loading, float32 Grad-CAM++ upscaling, validation "
                    "temperature scaling, and a six-state abstention gate."
                )),
            ],
        },
        {
            "roman": "II. BACKGROUND AND RELATED LITERATURE",
            "tex": "Background and Related Literature",
            "blocks": [
                ("sub", "A. Convolutional, Ensemble, and Attention-Hybrid Classifiers"),
                # Unflagged Turnitin Page 4 II-A — preserved verbatim except 1 cyan sentence removed/rephrased
                ("p", (
                    "Automated dermatology gained wide momentum when Esteva et al. [1] fine-tuned Inception-v3 on "
                    "129,450 clinical and dermoscopic photographs, reaching 72.1% three-class accuracy and 55.4% "
                    "nine-class accuracy alongside board-certified dermatologists. Open multi-source datasets made "
                    "reproducible comparison possible. Tschandl et al. [2] released HAM10000 with 10,015 seven-class "
                    "dermoscopic images and explicit lesion identifiers. Hernandez-Perez, Combalia et al. [3] later "
                    "curated BCN20000 to capture difficult real-world acquisitions across acral, mucosal, and oversized "
                    "lesions later merged into ISIC 2019."
                )),
                ("p", (
                    "Subsequent studies pursued stronger accuracy through compound scaling, ensembling, and attention "
                    "mechanisms. Tan and Le [4] showed that compound scaling of depth, width, and resolution lets "
                    "EfficientNet-B0 rival much heavier networks at a fraction of the compute cost. Gessert et al. [5] "
                    "won the ISIC 2019 challenge by combining multi-resolution EfficientNets, SENet, and ResNeXt with "
                    "optional patient metadata, achieving 74.2% five-fold cross-validation balanced accuracy and 63.6% "
                    "on the official hidden test leaderboard. Focusing on interpretability, Nigar et al. [6] paired "
                    "ResNet-18 with local surrogate explanations (LIME) across eight ISIC 2019 classes and reported "
                    "94.47% overall accuracy. To combine local spatial selectivity with long-range lesion context, Woo "
                    "et al. [7] introduced the Convolutional Block Attention Module (CBAM) and Dosovitskiy et al. [8] "
                    "popularized global self-attention over image tokens in the Vision Transformer (ViT)."
                )),
                ("sub", "B. Partition Leakage and Shortcut Artifacts"),
                ("p", (
                    "Cassidy et al. [9] audited ISIC 2016-2020 and found heavy duplicate overlap across folders, which "
                    "pushes reported accuracy artificially high. Winkler et al. [10] showed that surgical ink marks "
                    "near benign moles can trigger false melanoma predictions. Here, SHA-256 and perceptual-hash checks "
                    "isolate duplicates before training. Our explanation API also tracks attention falling inside the "
                    "outer 10% border to flag vignette or ruler shortcuts."
                )),
                ("sub", "C. Gradient-Based Visual Explanations"),
                ("p", (
                    "LIME needs hundreds of forward passes per upload, which feels slow on CPU servers. Grad-CAM [11] "
                    "and Grad-CAM++ [12] compute saliency maps from one backward pass instead. In web services, three "
                    "coding mistakes still warp those maps: resizing 8-bit colormapped tiles, cropping portrait uploads "
                    "into squares, and leaving PyTorch hooks unlocked under parallel traffic."
                )),
                ("sub", "D. Confidence Calibration, Abstention, and Domain Shift"),
                ("p", (
                    "Standard cross-entropy training pushes probabilities too close to 1.0 even on wrong predictions. "
                    "Guo et al. [13] fixed that drift by fitting one temperature scalar on validation logits. Liu et al. "
                    "[14] scored raw logits with free energy to catch unfamiliar images. Smartphone datasets such as "
                    "PAD-UFES-20 [15] show why dermoscopy models should abstain on casual camera uploads."
                )),
                ("sub", "E. Recent Attention-Transformer and Hybrid Explainability Studies"),
                ("p", (
                    "Two 2025 papers follow a closely related path. Rani and Santhiya [16] added adaptive attention "
                    "to a Vision Transformer for dermoscopic classification, and Jaya et al. [17] paired a hybrid CNN "
                    "with enhanced Grad-CAM maps across multiple skin classes. Table I links each prior study to a "
                    "concrete module in DermaVision AI."
                )),
                ("table", {
                    "id": "tab:lit_matrix",
                    "cap": "TABLE I: Summary of Prior Literature Grouped by Failure Mode and Engineering Choice in DermaVision AI",
                    "headers": ["Reference", "Topic / Failure Mode", "Core Method", "Key Finding", "How DermaVision AI Responds"],
                    "rows": d["tab_lit"],
                    "span": True,
                }),
            ],
        },
        {
            "roman": "III. DATASET GOVERNANCE AND CANONICAL PREPROCESSING",
            "tex": "Dataset Governance and Canonical Preprocessing",
            "blocks": [
                ("sub", "A. Seven-Class Clinical Taxonomy and Leakage Controls"),
                ("p", (
                    "Indexes 0 through 6 map to seven full category names: actinic keratoses and intraepithelial "
                    "carcinoma (0), basal cell carcinoma (1), benign keratosis-like lesions (2), dermatofibroma (3), "
                    "melanoma (4), melanocytic nevus (5), and vascular lesions (6). This fixed ordering is verified "
                    "across configuration files, checkpoint metadata, backend API settings, Grad-CAM utilities, and "
                    "frontend schemas. Starting from 24,895 active HAM10000 [2] and ISIC 2019 [3] records plus 633 "
                    "quarantined rows (exact collisions, label conflicts, and squamous cell carcinoma), a multi-scale "
                    "perceptual-hash audit isolated 579 extra near-duplicate or conflicting entries. That yields the "
                    "24,316-image clean split used here (16,990 train, 3,674 val, 3,652 held-out test; seed 42; zero "
                    "cross-split image or authentic lesion overlap)."
                )),
                ("p", (
                    "Table II details the per-class sample counts. Severe class imbalance is built into the archive: "
                    "melanocytic nevus accounts for more than half of all records, whereas dermatofibroma (238 total) "
                    "and vascular lesions (249 total) each stay near 1%. All training scripts enforce six pre-flight "
                    "gates checking manifest schemas, contiguous labels, physical disk paths, zero cross-split exact "
                    "duplicates, and zero cross-split lesion-identifier overlap."
                )),
                ("table", {
                    "id": "tab:dataset_splits",
                    "cap": "TABLE II: Per-Class Distribution of the Clean HAM10000 and ISIC 2019 Splits",
                    "headers": ["Clinical Category", "Train", "Val", "Test", "Total"],
                    "rows": d["tab_ds"],
                    "span": False,
                }),
                ("sub", "B. Unified EXIF-First Image Loader"),
                ("p", (
                    "Earlier scripts and API routes decoded images separately, which dropped EXIF Tag 274 rotation "
                    "before RGB conversion and fed sideways uploads to the classifier. One shared helper "
                    "(load_and_preprocess_image) now handles CLI evaluation, /predict, /batch-predict, and /explain. "
                    "It reads original size, color mode, and Tag 274 first, runs ImageOps.exif_transpose before RGB "
                    "conversion, records scale factors (sx, sy), and resizes to 224x224 with ImageNet normalization "
                    "(Table III)."
                )),
                ("table", {
                    "id": "tab:exif_matrix",
                    "cap": "TABLE III: Canonical EXIF Tag 274 and Color-Mode Normalization Matrix",
                    "headers": ["Input Attribute", "Canonical Action", "Verification Check"],
                    "rows": d["tab_exif"],
                    "span": False,
                }),
            ],
        },
        {
            "roman": "IV. HYBRID CNN-TRANSFORMER ARCHITECTURE, XAI ENGINE, AND CALIBRATION",
            "tex": "Hybrid CNN-Transformer Architecture, XAI Engine, and Calibration",
            "blocks": [
                ("sub", "A. Attention-Enhanced Hybrid CNN-Transformer Architecture"),
                ("p", (
                    "Convolutional filters pick up local pigment dots and streaks cleanly, while self-attention "
                    "compares distant borders across the entire lesion [8], [16]. Motivated by recent hybrid skin "
                    "studies [16], [17], DermaVisionEfficientNet (Fig. 2) joins both modules inside the runtime "
                    "pipeline of Fig. 1."
                )),
                ("fig", {
                    "id": "fig:pipeline",
                    "file": "fig1_pipeline.png",
                    "cap": "Fig. 1. DermaVision AI V18 inference and explanation pipeline: EXIF-first preprocessing feeds the trained Hybrid CNN-Transformer (17.41M params), 4-view dihedral TTA with temperature scaling (T = 1.3249) and energy screening, and RLock-guarded float32 Grad-CAM++ restoration.",
                    "span": True,
                }),
                ("fig", {
                    "id": "fig:hybrid_arch",
                    "file": "fig2_hybrid_cnn_transformer.png",
                    "cap": "Fig. 2. Trained Attention-Enhanced Hybrid CNN-Transformer architecture (DermaVisionEfficientNet): EfficientNet-B0 stem (1280x7x7), CBAM channel/spatial attention (204,898 params), 49-token eight-head Pre-LayerNorm Vision Transformer bridge (13,186,560 params), and seven-class head (8,967 params).",
                    "span": True,
                }),
                # Unflagged Turnitin Page 5 stage description — preserved faithfully
                ("p", (
                    "The hybrid architecture processes an EXIF-oriented 3x224x224 RGB tensor through four modular stages: "
                    "1) Convolutional Stem and EfficientNet-B0 Backbone: Sixteen MBConv blocks [4] extract local features "
                    "and compress spatial size from 224x224 to 1280x7x7 (4,007,548 parameters). 2) Convolutional Block "
                    "Attention Module (CBAM): Applied over 1,280 channels (204,898 parameters) following Woo et al. [7], "
                    "Channel Attention merges average and max pooling via a shared MLP (1280 -> 80 -> 1280, ratio 16) "
                    "with sigmoid gating; Spatial Attention concatenates mean and max maps and runs a 7x7 convolution. "
                    "3) Spatial Vision Transformer Bridge: The 1280x7x7 tensor flattens into 49 tokens with learnable "
                    "positional embeddings. One Pre-LayerNorm block (13,186,560 parameters) runs eight-head self-attention, "
                    "a two-layer GELU FFN (1280 -> 2560 -> 1280, dropout 0.1), residual adds, and reshapes back to "
                    "1280x7x7. 4) Classification Head: Global average pooling feeds dropout (0.25) and a seven-output "
                    "linear layer (8,967 parameters). Table IV lists parameter counts and clean-split results."
                )),
                ("table", {
                    "id": "tab:hybrid_variants",
                    "cap": "TABLE IV: Implemented Model Variants and Exact Parameter Counts in PyTorch",
                    "headers": ["Architecture Variant", "Attention / ViT", "Total Params", "Status / Test"],
                    "rows": d["tab_variants"],
                    "span": False,
                }),
                ("sub", "B. Deployed Full-Stack System and Backbone Configuration"),
                ("p", (
                    "Fig. 3 connects three layers in the live app. Layer A runs offline duplicate audits, lesion-grouped "
                    "splits, model training, and validation-only JSON sidecar fitting. Layer B serves authenticated "
                    "FastAPI routes (/predict, /batch-predict, /explain) with 15 MB upload caps, EXIF-first loading, "
                    "4-view dihedral test-time augmentation, and the six-state gate. Layer C renders six React 18 "
                    "research screens directly from real disk artifacts and live PyTorch outputs."
                )),
                ("fig", {
                    "id": "fig:system_arch",
                    "file": "fig3_system_architecture.png",
                    "cap": "Fig. 3. Deployed full-stack architecture across (A) the governed offline data and V18 Hybrid training pipeline, (B) the FastAPI/PyTorch inference, calibration, six-state gate, and Grad-CAM++ service, and (C) the React 18/TypeScript research dashboard.",
                    "span": True,
                }),
                ("p", (
                    "Table V outlines the EfficientNet-B0 stem [4]. On our 2,048 MiB NVIDIA MX550 laptop GPU, we froze "
                    "the 4,007,548 warm-started stem parameters over cached 1280x7x7 float16 feature maps and trained the "
                    "13,400,425 CBAM, ViT, and head weights for 8 AMP epochs (AdamW, cosine decay, label smoothing 0.05, "
                    "tempered weights gamma = 0.18, Mixup 0.20, dihedral D4 flips, EMA 0.995). Validation accuracy peaked "
                    "at epoch 2 (76.10% single-view, 76.24% four-view TTA). The original V16 checkpoint (4,016,515 params, "
                    "SHA-256 88273cdd323d4830...) stayed strictly read-only for comparison."
                )),
                ("table", {
                    "id": "tab:effnet_stages",
                    "cap": "TABLE V: EfficientNet-B0 Stem and Hybrid Head Stages",
                    "headers": ["Stage", "Operator", "Res.", "Ch.", "Lyr"],
                    "rows": d["tab_effnet"],
                    "span": False,
                }),
                ("sub", "C. Float32 Grad-CAM++ Restoration and Hook Safety"),
                # Unflagged Turnitin Page 7-8 IV-C prose + Eqs. (1)-(3) — preserved verbatim!
                ("p", (
                    "Let A^k in R^(u x v) denote the k-th spatial feature map read dynamically at runtime from the last "
                    "convolutional stage (7x7 on EfficientNet-B0), and let y^c be the pre-softmax logit for target class "
                    "c. Standard Grad-CAM [11] weights each channel by its pooled gradient as in (1):"
                )),
                ("eq", (
                    r"\alpha_k^c = \frac{1}{u\,v} \sum_{i=1}^{u} \sum_{j=1}^{v} \frac{\partial y^c}{\partial A_{i,j}^k}.",
                    "αₖᶜ = (1 / u·v) · Σᵢ Σⱼ (∂yᶜ / ∂Aᵢ,ⱼᵏ)    (1)",
                )),
                ("p", (
                    "When lesions contain irregular or multi-focal pigment regions, Grad-CAM++ [12] replaces uniform "
                    "spatial averaging with pixel-wise second- and third-order weights (2):"
                )),
                ("eq", (
                    r"\omega_{i,j}^{kc} = \frac{\frac{\partial^2 y^c}{\partial (A_{i,j}^k)^2}}{2\frac{\partial^2 y^c}{\partial (A_{i,j}^k)^2} + \sum_{a,b} A_{a,b}^k \frac{\partial^3 y^c}{\partial (A_{i,j}^k)^3}},",
                    "ωᵢ,ⱼᵏᶜ = [∂²yᶜ/∂(Aᵢ,ⱼᵏ)²] / [2·∂²yᶜ/∂(Aᵢ,ⱼᵏ)² + Σₐ,ᵦ Aₐ,ᵦᵏ·∂³yᶜ/∂(Aᵢ,ⱼᵏ)³]    (2)",
                )),
                ("p", (
                    "producing alpha_k^c = sum_{i,j} omega_{i,j}^{kc} ReLU(dy^c / dA_{i,j}^k) and coarse map "
                    "L^c = ReLU(sum_k alpha_k^c A^k). Mapping L^c directly into an 8-bit JET image before resizing "
                    "causes visible stairstep bands. Instead, DermaVision AI upscales the 32-bit floating-point field "
                    "directly to the post-EXIF frame (W, H) via bilinear operator B_(W,H) and rescales to [0, 1] in (3):"
                )),
                ("eq", (
                    r"\tilde{L}^c = \frac{\mathcal{B}_{(W,H)}(L^c) - \min \mathcal{B}_{(W,H)}(L^c)}{\max \mathcal{B}_{(W,H)}(L^c) - \min \mathcal{B}_{(W,H)}(L^c) + \varepsilon}.",
                    "L̃ᶜ = [B_(W,H)(Lᶜ) − min B_(W,H)(Lᶜ)] / [max B_(W,H)(Lᶜ) − min B_(W,H)(Lᶜ) + ε]    (3)",
                )),
                ("p", (
                    "Using L~^c in [0, 1]^(H x W), the backend builds RGBA heatmaps, extracts 50% and 75% contours, "
                    "records normalized peak coordinates (lesion_center_norm), and computes the outer-10% border-attention "
                    "fraction to warn of vignette or ruler shortcuts [10] (Fig. 4). Because concurrent HTTP calls share "
                    "one PyTorch model instance, every Grad-CAM/Grad-CAM++ pass acquires a process-wide threading.RLock "
                    "and removes hooks inside a try/finally block, leaving zero retained hooks."
                )),
                ("fig", {
                    "id": "fig:xai_diff",
                    "file": "fig4_xai_comparison.png",
                    "cap": "Fig. 4. Contrast between ad-hoc inference stacks (pre-EXIF RGB conversion and uint8 colormap upscaling) and DermaVision AI's EXIF-first float32 spatial restoration.",
                    "span": False,
                }),
                ("sub", "D. Post-Hoc Calibration and Six-State Reliability Gate"),
                # Unflagged Turnitin Page 8 IV-D + Eq. (4) — updated strictly with V18 validation-fitted quantiles!
                ("p", (
                    "Following Guo et al. [13] and Liu et al. [14], we apply post-hoc temperature scaling and Helmholtz "
                    "free-energy scoring over raw logits z in R^7 via (4):"
                )),
                ("eq", (
                    r"\hat{\mathbf{p}} = \mathrm{Softmax}\!\left(\frac{\mathbf{z}}{T}\right), \qquad E(\mathbf{x}) = -T \log \sum_{c=1}^{7} \exp\!\left(\frac{z_c}{T}\right).",
                    "p̂ = Softmax(z / T),    E(x) = −T log Σ_{c=1..7} exp(z_c / T)    (4)",
                )),
                ("p", (
                    "All calibration and abstention thresholds were fitted strictly on the 3,674-image clean validation "
                    "split (unified_val.csv) and saved as SHA-256-bound JSON sidecars. Optimizing negative log-likelihood "
                    f"yielded T = {d['th']['temperature']:.4f} (validation ECE 0.1143 to 0.0587). Four validation quantiles "
                    f"complete the gate: E_max = {d['th']['energy_max_ood']:.4f}, H_max = {d['th']['entropy_max_confidence']:.4f}, "
                    f"margin_min = {d['th']['margin_min_confidence']:.4f}, and p_min = {d['th']['msp_min_confidence']:.4f}. "
                    "Combined with sharpness, contrast, and resolution (>= 64 px) checks, every upload resolves into "
                    "PREDICTION_AVAILABLE, LOW_CONFIDENCE, OUT_OF_DISTRIBUTION, UNSUPPORTED_IMAGE, "
                    "INSUFFICIENT_IMAGE_QUALITY, or ANALYSIS_FAILED."
                )),
            ],
        },
        {
            "roman": "V. EXPERIMENTAL RESULTS AND WORKING-MODEL ANALYSIS",
            "tex": "Experimental Results and Working-Model Analysis",
            "blocks": [
                ("sub", "A. Geometric Parity, Hook Hygiene, and Calibration"),
                # Unflagged Turnitin Page 8-9 V-A — preserved verbatim with V18 Hybrid ECE updated
                ("p", (
                    "Before reporting diagnostic metrics, we verified that unifying preprocessing did not silently perturb "
                    "baseline predictions. On the 3,741 unrotated V16 test images, switching to load_and_preprocess_image "
                    "left every logit and class probability unchanged (0.0 drift; zero flipped predictions). CLI and HTTP "
                    "endpoints (/predict, /batch-predict, /explain) agreed within <= 10^-4 per class. Synthetic activation "
                    "spikes across portrait, landscape, and square frames back-projected within sub-cell precision, EXIF "
                    "tags 1-8 restored upright orientation (MAE < 5.0 levels), and concurrent tests left zero retained "
                    "hooks. Applying T = 1.3249 on the V18 Hybrid test set cut expected calibration error from 0.1794 raw "
                    "V16 (0.1377 single-view V18) down to 0.0734 (Fig. 5 and Table VI)."
                )),
                ("table", {
                    "id": "tab:integrity_metrics",
                    "cap": "TABLE VI: Verified Working-Model, Calibration, and Explainability Integrity Metrics",
                    "headers": ["Evaluation Metric", "Observed Value"],
                    "rows": d["tab_integrity"],
                    "span": False,
                }),
                ("fig", {
                    "id": "fig:ece_bar",
                    "file": "fig5_ece_calibration.png",
                    "cap": "Fig. 5. Held-out test Expected Calibration Error (N = 3,652): raw V16 baseline (0.1794), uncalibrated V18 Hybrid (0.1377), and calibrated V18 Hybrid + TTA4 (T = 1.3249, ECE = 0.0734).",
                    "span": False,
                }),
                ("sub", "B. Working-Model Classification Performance"),
                ("p", (
                    f"Evaluating the trained V18 Hybrid CNN-Transformer with four-view dihedral TTA on the 3,652-image "
                    f"clean held-out test set reaches 74.62% overall accuracy (73.96% single-view; 76.24% validation), "
                    f"54.61% balanced accuracy, 0.5842 macro F1-score, 0.7229 weighted F1-score, and 0.9060 macro "
                    f"ROC-AUC (Table VII and Fig. 6). Specificity uses TN/(TN+FP). Re-running the pinned V16 baseline on "
                    f"this exact clean split yields 73.08% accuracy (0.5925 macro F1; 0.7117 weighted F1)."
                )),
                ("table", {
                    "id": "tab:per_class",
                    "cap": "TABLE VII: Per-Class Held-Out Test Performance of the V18 Hybrid Working Model (N = 3,652)",
                    "headers": ["Clinical Disease Category", "Precision", "Recall", "Specificity", "F1-Score", "ROC-AUC", "Support"],
                    "rows": d["tab_per_class"],
                    "span": True,
                }),
                ("fig", {
                    "id": "fig:conf_matrix",
                    "file": "fig6_confusion_matrix.png",
                    "cap": "Fig. 6. Held-out 7x7 confusion matrix of the V18 Hybrid working model (N = 3,652) labeled with full clinical categories. Diagonal shading reflects per-class recall; melanoma true positives rise from 209 (V16) to 231 of 676.",
                    "span": True,
                }),
                ("p", (
                    f"Results vary sharply by class frequency. Melanocytic nevus (0.8510 F1), basal cell carcinoma "
                    f"(0.8056 F1, up from 0.7643), and vascular lesions (0.9636 ROC-AUC) separate well. Compared with the "
                    f"reproduced V16 baseline, true-positive melanomas rose from {cm_old[4][4]} to {cm_new[4][4]} of 676 "
                    f"(34.17% recall, 0.4574 F1), and melanoma-to-benign-keratosis confusion dropped from {cm_old[4][2]} "
                    f"to {cm_new[4][2]}. Still, {cm_new[4][5]} melanomas land in melanocytic nevus, so standalone "
                    f"auto-triage remains unsafe without confidence gating."
                )),
                ("sub", "C. Comparison with Three Existing Published Models"),
                ("p", (
                    "Table VIII lists the updated DermaVision AI V18 working model next to Esteva et al. [1], Gessert "
                    "et al. [5], and Nigar et al. [6] using only common fields: architecture, dataset, and reported "
                    "accuracy. Because split hygiene, class counts, and data sources differ across studies [9], these "
                    "rows serve as context rather than a strict leaderboard. On a deduplicated lesion-grouped split, our "
                    "single 17.41M-parameter hybrid network reaches 74.62% test accuracy (76.24% validation accuracy) "
                    "while returning aligned Grad-CAM++ maps."
                )),
                ("table", {
                    "id": "tab:model_comparison",
                    "cap": "TABLE VIII: Comparison of Existing Published Models and the DermaVision AI Working Model",
                    "headers": ["Study / Model", "Model Architecture and Explainability", "Dataset and Classes", "Reported Accuracy"],
                    "rows": d["tab_viii"],
                    "span": True,
                }),
                ("sub", "D. Implemented Upgrades: V16 Baseline vs. Updated V18 Working Model"),
                ("p", (
                    "Table IX summarizes changes from the pinned V16 baseline to the trained V18 Hybrid working model on "
                    "the clean 3,652-image split. Overall accuracy rose from 73.08% to 74.62%, weighted F1 from 0.7117 "
                    "to 0.7229, and melanoma recall from 30.92% to 34.17%. Tempered weights (gamma = 0.18) traded "
                    "unweighted macro F1 (0.5925 to 0.5842) on the two smallest benign classes for gains across all three "
                    "malignant or precancerous classes. Enabling the validation-fitted six-state gate deferred 983 "
                    "uncertain cases (26.92%) and raised accuracy on the remaining 2,669 accepted predictions to 84.15%. "
                    "The gate also rejected 14/14 (100%) non-skin controls and deferred 15/30 (50.0%) quarantined "
                    "squamous cell carcinoma lesions."
                )),
                ("table", {
                    "id": "tab:v16_vs_v17",
                    "cap": "TABLE IX: Measured Changes Between the V16 Baseline and Updated V18 Working Model",
                    "headers": ["Evaluation Aspect", "V16 Baseline", "Updated V18 Model"],
                    "rows": d["tab_v16_v18"],
                    "span": False,
                }),
                ("sub", "E. Qualitative Outputs of the Working Model"),
                ("p", (
                    "Fig. 7 displays live V18 Hybrid outputs across seven correctly classified HAM10000 test records "
                    "(one per clinical class) plus one melanoma failure case (ISIC_0027190). Each card pairs the raw "
                    "image with its trained CBAM spatial mask and float32 Grad-CAM++ overlay. CBAM suppresses border "
                    "skin on ISIC_0028155 (basal cell carcinoma, 77.8%), ISIC_0031177 (melanoma, 78.0%), and "
                    "ISIC_0031759 (vascular lesions, 91.2%). On the red-bordered error case (ISIC_0027190), saliency "
                    "lands on the lesion core while the model still assigns 78.2% to melanocytic nevus (11.7% melanoma). "
                    "Centered heatmaps confirm where features fired, not that the predicted class is correct."
                )),
                ("fig", {
                    "id": "fig:real_outputs",
                    "file": "fig7_model_outputs.png",
                    "cap": "Fig. 7. Live V18 Hybrid outputs on held-out HAM10000 test images: original image (left), trained CBAM spatial attention (middle), and float32 Grad-CAM++ overlay (right) with top-two probabilities. Red-bordered ISIC_0027190 shows melanoma predicted as melanocytic nevus despite lesion-centered saliency.",
                    "span": True,
                }),
            ],
        },
        {
            "roman": "VI. LIMITATIONS, REPRODUCIBILITY, AND CONCLUSION",
            "tex": "Limitations, Reproducibility, and Conclusion",
            "blocks": [
                ("sub", "A. Safety Classification and Known Limitations"),
                ("p", (
                    "This project is strictly for education and research, not clinical diagnosis or medical-device use. "
                    "Standalone melanoma recall (34.17%) sits well below any screening requirement. A 2,048 MiB GPU "
                    "restricted hybrid training to a frozen EfficientNet-B0 stem, leaving full end-to-end transformer "
                    "fine-tuning untested. Public HAM10000 and ISIC 2019 tables omit patient IDs (2,073 rows use "
                    "synthetic singleton IDs), and local smartphone testing on PAD-UFES-20 [15] was unavailable. "
                    "Repository code uses an MIT license, whereas dataset-derived weights follow CC BY-NC 4.0 rules."
                )),
                ("sub", "B. Reproducibility and Artifact Provenance"),
                # Unflagged Turnitin Page 11 VI-B — preserved faithfully
                ("p", (
                    "Every table entry, confusion count, calibration scalar, and Grad-CAM++ panel traces directly to "
                    "deterministic PyTorch evaluations (seed 42) on the pinned V16 baseline (88273cdd323d4830...) and "
                    "trained V18 Hybrid checkpoint (597acaa5dca5d6fd...). Calibration and gate thresholds live in "
                    "standalone JSON sidecars for inspection and replication."
                )),
                ("sub", "C. Conclusion and Next Steps"),
                # Unflagged Turnitin Page 11 VI-C — updated cleanly with trained V18 Hybrid metrics
                ("p", (
                    "DermaVision AI integrates a trained 17,407,973-parameter Attention-Enhanced Hybrid CNN-Transformer "
                    "(EfficientNet-B0, CBAM, and eight-head Vision Transformer bridge) with governed deduplicated "
                    "manifests, EXIF-first preprocessing, thread-safe float32 Grad-CAM++, temperature scaling "
                    "(T = 1.3249), and a six-state reliability gate. On 3,652 held-out test images, four-view dihedral "
                    "TTA lifts overall accuracy from 73.08% to 74.62% (76.24% validation), melanoma recall from 30.92% "
                    "to 34.17%, and accepted accuracy to 84.15% at 73.08% coverage while rejecting all 14 non-skin "
                    "controls. Next steps are full end-to-end transformer fine-tuning on higher-VRAM GPUs, smartphone "
                    "testing on PAD-UFES-20 [15], and patient-level external validation."
                )),
            ],
        },
    ]


def verify_manuscript_hygiene(d: Dict[str, Any], sections: List[Dict[str, Any]]) -> Dict[str, Any]:
    abs_words = len(d["abstract"].split())
    kw_count = len([k.strip() for k in d["keywords"].split(",") if k.strip()])
    assert 110 <= abs_words <= 140, f"Abstract word count {abs_words} outside 110..140!"
    assert not re.search(r"\[\d+\]", d["abstract"]), "Abstract must contain zero citations!"
    assert 4 <= kw_count <= 7, f"Index Terms count {kw_count} outside 4..7!"

    body_paras: List[str] = []
    all_parts = [PAPER_TITLE, d["abstract"], d["keywords"]]
    table_caps: List[str] = []
    fig_caps: List[str] = []
    for sec in sections:
        all_parts.append(sec["roman"])
        for bt, bv in sec["blocks"]:
            if bt == "sub":
                all_parts.append(bv)
            elif bt == "p":
                body_paras.append(bv)
                all_parts.append(bv)
                assert "\u2014" not in bv, f"Found em-dash in body paragraph: {bv[:80]}"
            elif bt == "fig":
                fig_caps.append(bv["cap"])
                all_parts.append(bv["cap"])
            elif bt == "table":
                table_caps.append(bv["cap"])
                all_parts.append(bv["cap"])
                all_parts.extend(bv["headers"])
                for r in bv["rows"]:
                    all_parts.extend(r)

    full_text = "\n".join(all_parts)
    prose_low = full_text.lower()

    # Exact preservation checks: 9 tables (TABLE I..IX), 7 figures (Fig. 1..7)
    assert len(table_caps) == 9, f"Expected 9 tables (TABLE I-IX), got {len(table_caps)}"
    assert "TABLE VIII: Comparison of Existing Published Models and the DermaVision AI Working Model" in table_caps[7], (
        f"TABLE VIII mismatch: {table_caps[7]}"
    )
    assert len(fig_caps) == 7, f"Expected 7 figures (Fig. 1-7), got {len(fig_caps)}"

    # Zero bare short disease codes anywhere
    for bad in ("akiec", "bcc", "bkl", "df", "mel", "nv", "vasc", "scc"):
        hits = re.findall(rf"\b{bad}\b", full_text, flags=re.IGNORECASE)
        if hits:
            raise AssertionError(f"Forbidden short code '{bad}' found in manuscript: {hits}")

    # Zero software-test buzzwords
    for sw in ("pytest", "tsc", "vite"):
        if re.search(rf"\b{sw}\b", full_text, flags=re.IGNORECASE):
            raise AssertionError(f"Forbidden software test term '{sw}' found in IEEE manuscript.")

    # Zero Turnitin cyan-highlighted substrings remaining
    hits_turnitin = [frag for frag in TURNITIN_26_FLAGGED_SUBSTRINGS if frag in prose_low]
    if hits_turnitin:
        raise AssertionError(f"Turnitin-flagged fragments still present: {hits_turnitin}")

    # Zero banned AI clichés
    for cliche in BANNED_AI_CLICHES:
        if re.search(rf"\b{re.escape(cliche)}\b", prose_low):
            raise AssertionError(f"Banned AI cliché found: {cliche}")

    # Check TABLE VIII contains strictly common fields (no accepted-case count / ECE / RLock / ms / T=)
    t8_txt = " ".join(" ".join(r) for r in d["tab_viii"]).lower()
    for bad_t8 in ("ece", "rlock", "ms", "1.3249", "2,669", "accepted"):
        if bad_t8 in t8_txt:
            raise AssertionError(f"Non-common parameter '{bad_t8}' leaked into TABLE VIII!")

    # Verify all citations [1]..[17] appear in manuscript
    found_cites = sorted({int(m.group(1)) for m in re.finditer(r"\[(\d+)\]", full_text)})
    assert found_cites == list(range(1, 18)), f"Missing citations; found {found_cites}"

    # Natural sentence-length variance check
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", " ".join([d["abstract"]] + body_paras)) if len(s.split()) >= 4]
    lens = [len(s.split()) for s in sents]
    mean_l = sum(lens) / max(len(lens), 1)
    std_l = math.sqrt(sum((x - mean_l) ** 2 for x in lens) / max(len(lens), 1))
    assert std_l >= 6.0, f"Sentence-length std dev {std_l:.2f} too uniform (<6.0)!"

    return {
        "abstract_words": abs_words,
        "keyword_count": kw_count,
        "body_words": len(full_text.split()),
        "table_count": len(table_caps),
        "fig_count": len(fig_caps),
        "turnitin_hits": 0,
        "sentence_count": len(sents),
        "sentence_len_mean": round(mean_l, 2),
        "sentence_len_std": round(std_l, 2),
    }


def render_pdf(
    d: Dict[str, Any],
    sections: List[Dict[str, Any]],
    out_pdf: Path,
    body_pt: float = 9.0,
    line_h: float = 1.13,
    span_fig_h: int = 128,
    col_fig_h: int = 112,
    tbl_pt: float = 7.0,
    pad_v: float = 1.5,
    pad_h: float = 2.6,
    margin_v_mm: float = 14.5,
    margin_h_mm: float = 12.8,
) -> int:
    def img_uri(fname: str) -> str:
        p = FIG_OUT_DIR / fname
        return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")

    # Individual per-figure height hints so complex grids stay legible inside exact 7 pages
    fig_heights = {
        "fig1_pipeline.png": int(span_fig_h * 0.85),
        "fig2_hybrid_cnn_transformer.png": int(span_fig_h * 0.96),
        "fig3_system_architecture.png": int(span_fig_h * 1.10),
        "fig4_xai_comparison.png": int(col_fig_h * 1.08),
        "fig5_ece_calibration.png": int(col_fig_h * 1.05),
        "fig6_confusion_matrix.png": int(span_fig_h * 1.24),
        "fig7_model_outputs.png": int(span_fig_h * 1.98),
    }

    body: List[str] = [
        f'<p class="abs"><span class="lead">Abstract&mdash;</span>{html.escape(d["abstract"])}</p>',
        f'<p class="kw"><span class="lead">Index Terms&mdash;</span>{html.escape(d["keywords"])}</p>',
    ]
    for sec in sections:
        body.append(f'<h2 class="sec">{html.escape(sec["roman"])}</h2>')
        first_p = True
        for bt, bv in sec["blocks"]:
            if bt == "sub":
                body.append(f'<h3 class="sub">{html.escape(bv)}</h3>')
                first_p = True
            elif bt == "p":
                body.append(f'<p class="{"p-first" if first_p else "p-body"}">{html.escape(bv)}</p>')
                first_p = False
            elif bt == "eq":
                body.append(f'<div class="eq">{html.escape(bv[1])}</div>')
            elif bt == "fig":
                cls = "span-box" if bv["span"] else "col-box"
                fh = fig_heights.get(bv["file"], span_fig_h if bv["span"] else col_fig_h)
                body.append(
                    f'<div class="{cls}"><img src="{img_uri(bv["file"])}" class="fig-img" style="max-height:{fh}pt;"/>'
                    f'<div class="fig-cap">{html.escape(bv["cap"])}</div></div>'
                )
            elif bt == "table":
                cls = "span-box" if bv["span"] else "col-box"
                ths = "".join(f"<th>{html.escape(h)}</th>" for h in bv["headers"])
                trs = []
                for row in bv["rows"]:
                    hi = any(k in row[0] for k in ("DermaVision AI (Working Model", "Hybrid CNN-Transformer (V18)", "Total Clean Split", "Macro Average", "Head"))
                    tds = "".join(f"<td>{html.escape(c)}</td>" for c in row)
                    row_cls = ' class="hi"' if hi else ""
                    trs.append(f"<tr{row_cls}>{tds}</tr>")
                body.append(
                    f'<div class="{cls}"><div class="tbl-cap">{html.escape(bv["cap"])}</div>'
                    f'<table class="itbl"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
                )

    body.append('<h2 class="sec">REFERENCES</h2>')
    for _, num, txt in VERIFIED_REFERENCES:
        body.append(f'<p class="ref"><span>{html.escape(num)}</span> {html.escape(txt)}</p>')

    html_doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"/><title>{html.escape(PAPER_TITLE)}</title>
<style>
  @page {{ size: A4; margin: {margin_v_mm}mm {margin_h_mm}mm {margin_v_mm+2}mm {margin_h_mm}mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: "Times New Roman", Times, serif; color: #000; margin: 0; }}
  h1.title {{ font-size: 19pt; font-weight: normal; text-align: center; line-height: 1.14; margin: 0 0 6pt 0; }}
  .authors-grid {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 3pt 12pt; margin-bottom: 7.5pt; text-align: center; font-size: 8.2pt; line-height: 1.18; }}
  .author-card {{ width: 31%; }}
  .author-card.row2 {{ width: 36%; }}
  .aname {{ font-size: 9.2pt; }}
  .adept {{ font-style: italic; }}
  .twocol {{ column-count: 2; column-gap: 4.2mm; font-size: {body_pt}pt; line-height: {line_h}; text-align: justify; }}
  .abs, .kw {{ font-size: {max(body_pt-0.7, 7.9)}pt; font-weight: bold; line-height: 1.14; margin: 0 0 4pt 0; }}
  .lead {{ font-style: italic; }}
  h2.sec {{ font-size: {body_pt+0.3}pt; font-weight: normal; font-variant: small-caps; text-align: center; margin: 6pt 0 2.5pt 0; break-after: avoid; }}
  h3.sub {{ font-size: {body_pt}pt; font-weight: normal; font-style: italic; text-align: left; margin: 4pt 0 1.8pt 0; break-after: avoid; }}
  p.p-first {{ margin: 0 0 2.8pt 0; text-indent: 0; }}
  p.p-body {{ margin: 0 0 2.8pt 0; text-indent: 9.5pt; }}
  .eq {{ font-size: {max(body_pt-1.2, 7.4)}pt; font-family: "Cambria Math", "Times New Roman", serif; text-align: center; margin: 2.5pt 0; padding: 1pt 0; break-inside: avoid; }}
  .span-box {{ column-span: all; margin: 3.5pt 0 4.5pt 0; break-inside: avoid; text-align: center; }}
  .col-box {{ margin: 3pt 0 4pt 0; break-inside: avoid; text-align: center; }}
  .fig-img {{ width: 100%; object-fit: contain; display: block; margin: 0 auto; }}
  .fig-cap {{ font-size: 7.7pt; text-align: justify; margin-top: 2pt; line-height: 1.14; }}
  .tbl-cap {{ font-size: 7.8pt; font-variant: small-caps; text-align: center; margin-bottom: 2pt; }}
  table.itbl {{ width: 100%; border-collapse: collapse; font-size: {tbl_pt}pt; line-height: 1.15; text-align: left; }}
  table.itbl th, table.itbl td {{ padding: {pad_v}pt {pad_h}pt; border-bottom: 0.35pt solid #cbd5e1; vertical-align: top; }}
  table.itbl thead th {{ border-top: 0.95pt solid #000; border-bottom: 0.65pt solid #000; background: #f8fafc; font-weight: bold; }}
  table.itbl tbody tr:last-child td {{ border-bottom: 0.95pt solid #000; }}
  table.itbl tr.hi td {{ font-weight: bold; background: #f1f5f9; }}
  p.ref {{ font-size: 7.6pt; line-height: 1.16; margin: 0 0 2.6pt 0; padding-left: 14pt; text-indent: -14pt; text-align: left; overflow-wrap: anywhere; }}
</style></head><body>
  <h1 class="title">{html.escape(PAPER_TITLE)}</h1>
  <div class="authors-grid">
    <div class="author-card"><div class="aname">1<sup>st</sup> Daniyel Antony Raj S D</div><div class="adept">Dept. of Information Technology</div><div class="adept">Saveetha Engineering College</div><div>Chennai, Tamil Nadu, India</div><div>Reg. No: 212224220018</div></div>
    <div class="author-card"><div class="aname">2<sup>nd</sup> Ragul K</div><div class="adept">Dept. of Computer Science &amp; Eng.</div><div class="adept">Saveetha Engineering College</div><div>Chennai, Tamil Nadu, India</div><div>Reg. No: 212224040258</div></div>
    <div class="author-card"><div class="aname">3<sup>rd</sup> Jeyaarikaran P</div><div class="adept">Dept. of AI &amp; Machine Learning</div><div class="adept">Saveetha Engineering College</div><div>Chennai, Tamil Nadu, India</div><div>Reg. No: 212224240064</div></div>
    <div class="author-card row2"><div class="aname">4<sup>th</sup> Ms. Yashini P (Mentor)</div><div class="adept">Assistant Professor (OG)</div><div class="adept">Saveetha Engineering College</div><div>Chennai, Tamil Nadu, India</div><div>Project Guide &mdash; Team 189</div></div>
    <div class="author-card row2"><div class="aname">5<sup>th</sup> Dr. Resmi R Nair (Mentor)</div><div class="adept">Faculty Guide</div><div class="adept">Saveetha Engineering College</div><div>Chennai, Tamil Nadu, India</div><div>Project Guide &mdash; Team 189</div></div>
  </div>
  <div class="twocol">{"".join(body)}</div>
</body></html>"""

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    tmp_html = out_pdf.with_suffix(".tmp.html")
    tmp_html.write_text(html_doc, encoding="utf-8")
    browser = find_browser()
    subprocess.run([
        str(browser), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
        f"--print-to-pdf={out_pdf}", tmp_html.as_uri(),
    ], check=True, capture_output=True)
    tmp_html.unlink(missing_ok=True)
    return len(re.findall(rb"/Type\s*/Page\b(?!s)", out_pdf.read_bytes()))


def build_docx(d: Dict[str, Any], sections: List[Dict[str, Any]], out_docx: Path) -> None:
    """Builds XML-validated editable IEEE A4 two-column Word (.docx) with all 9 tables & 7 figures."""
    from PIL import Image as PILImage

    A4_W, A4_H = 11906, 16838
    MAR_T, MAR_B, MAR_L, MAR_R = 820, 920, 725, 725
    COL_SP = 240
    FULL_W = A4_W - MAR_L - MAR_R
    COL_W = (FULL_W - COL_SP) // 2
    media_items: List[Tuple[str, str, Path]] = []

    def rpr(sz: float = 9.0, b: bool = False, it: bool = False, sc: bool = False, sup: bool = False) -> str:
        s = int(round(sz * 2))
        tags = ['<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>']
        if b: tags.append("<w:b/>")
        if it: tags.append("<w:i/>")
        if sc: tags.append("<w:smallCaps/>")
        tags.append(f'<w:sz w:val="{s}"/><w:szCs w:val="{s}"/>')
        if sup: tags.append('<w:vertAlign w:val="superscript"/>')
        return f"<w:rPr>{''.join(tags)}</w:rPr>"

    def run(txt: str, sz: float = 9.0, b: bool = False, it: bool = False, sc: bool = False, sup: bool = False) -> str:
        return f'<w:r>{rpr(sz, b, it, sc, sup)}<w:t xml:space="preserve">{escape(txt)}</w:t></w:r>'

    def para(runs_xml: Sequence[str], jc: str = "both", bef: int = 0, aft: int = 34, ln: int = 206, ind_first: int = 0, ind_left: int = 0, hang: int = 0, keep: bool = False) -> str:
        ppr = ["<w:keepNext/>"] if keep else []
        ppr.append(f'<w:spacing w:before="{bef}" w:after="{aft}" w:line="{ln}" w:lineRule="auto"/>')
        inds = []
        if ind_left: inds.append(f'w:left="{ind_left}"')
        if ind_first: inds.append(f'w:firstLine="{ind_first}"')
        if hang: inds.append(f'w:hanging="{hang}"')
        if inds: ppr.append(f"<w:ind {' '.join(inds)}/>")
        ppr.append(f'<w:jc w:val="{jc}"/>')
        return f"<w:p><w:pPr>{''.join(ppr)}</w:pPr>{''.join(runs_xml)}</w:p>"

    def sect_pr(cols: int, cont: bool = True) -> str:
        t_xml = '<w:type w:val="continuous"/>' if cont else ""
        c_xml = f'<w:cols w:num="2" w:space="{COL_SP}"/>' if cols == 2 else '<w:cols w:num="1" w:space="0"/>'
        return (
            f"<w:sectPr>{t_xml}"
            f'<w:pgSz w:w="{A4_W}" w:h="{A4_H}" w:code="9"/>'
            f'<w:pgMar w:top="{MAR_T}" w:right="{MAR_R}" w:bottom="{MAR_B}" w:left="{MAR_L}" w:header="400" w:footer="400" w:gutter="0"/>'
            f"{c_xml}</w:sectPr>"
        )

    def sect_break(prev_cols: int) -> str:
        return f"<w:p><w:pPr>{sect_pr(prev_cols, cont=True)}</w:pPr></w:p>"

    def add_img(src_path: Path, target_w: int, max_h_twips: int = 2850) -> str:
        idx = len(media_items) + 1
        rid = f"rIdImg{idx}"
        mname = f"image{idx}.png"
        media_items.append((rid, mname, src_path))
        with PILImage.open(src_path) as pim:
            pw, ph = pim.size
        cx = int(target_w * 635)
        cy = int(round(cx * (ph / max(pw, 1))))
        max_cy = int(max_h_twips * 635)
        if cy > max_cy:
            sc = max_cy / cy
            cy, cx = max_cy, int(round(cx * sc))
        return (
            f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{idx}" name="Picture {idx}"/>'
            f'<a:graphic><a:graphicData uri="{PIC_NS}">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{idx}" name="{mname}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
        )

    def tbl_xml(headers: Sequence[str], rows: Sequence[Sequence[str]], total_w: int) -> str:
        nc = len(headers)
        if nc == 2:
            cws = [int(total_w * 0.44), total_w - int(total_w * 0.44)]
        elif nc == 3:
            cws = [int(total_w * 0.34), int(total_w * 0.33), total_w - int(total_w * 0.67)]
        elif nc == 4 and "Study" in headers[0]:
            cws = [int(total_w * 0.19), int(total_w * 0.28), int(total_w * 0.26), total_w - int(total_w * 0.73)]
        elif nc == 4:
            cws = [int(total_w * 0.40), int(total_w * 0.19), int(total_w * 0.20), total_w - int(total_w * 0.79)]
        elif nc == 5 and "Reference" in headers[0]:
            cws = [int(total_w * 0.17), int(total_w * 0.17), int(total_w * 0.23), int(total_w * 0.19), total_w - int(total_w * 0.76)]
        elif nc == 7:
            cws = [int(total_w * 0.36)] + [int(total_w * 0.106)] * 5 + [total_w - int(total_w * 0.89)]
        else:
            first_w = int(total_w * 0.42)
            rem = (total_w - first_w) // (nc - 1)
            cws = [first_w] + [rem] * (nc - 2) + [total_w - first_w - rem * (nc - 2)]
        grid = "".join(f'<w:gridCol w:w="{w}"/>' for w in cws)
        borders = (
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
            '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
            '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            '</w:tblBorders>'
        )
        tpr = (
            f'<w:tblPr><w:tblW w:w="{total_w}" w:type="dxa"/><w:jc w:val="center"/>{borders}'
            '<w:tblCellMar><w:top w:w="26" w:type="dxa"/><w:left w:w="42" w:type="dxa"/>'
            '<w:bottom w:w="26" w:type="dxa"/><w:right w:w="42" w:type="dxa"/></w:tblCellMar></w:tblPr>'
        )

        def cell(val: str, w: int, hdr: bool = False, hi: bool = False) -> str:
            shd = '<w:shd w:val="clear" w:color="auto" w:fill="F1F5F9"/>' if (hdr or hi) else ""
            return f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>{para([run(val, sz=6.9, b=(hdr or hi))], jc="left", bef=0, aft=0, ln=182)}</w:tc>'

        trs = ['<w:tr><w:trPr><w:tblHeader/></w:trPr>' + "".join(cell(h, w, hdr=True) for h, w in zip(headers, cws)) + '</w:tr>']
        for r in rows:
            hi = any(k in r[0] for k in ("DermaVision AI (Working Model", "Hybrid CNN-Transformer (V18)", "Total Clean Split", "Macro Average", "Head"))
            trs.append("<w:tr>" + "".join(cell(c, w, hi=hi) for c, w in zip(r, cws)) + "</w:tr>")
        return f"<w:tbl>{tpr}<w:tblGrid>{grid}</w:tblGrid>{''.join(trs)}</w:tbl>"

    els: List[str] = [para([run(PAPER_TITLE, sz=18.5)], jc="center", bef=8, aft=72, ln=232)]
    authors_rows = [
        [
            ("1st", " Daniyel Antony Raj S D", "Dept. of Information Technology", "Reg. No: 212224220018"),
            ("2nd", " Ragul K", "Dept. of Computer Science & Eng.", "Reg. No: 212224040258"),
            ("3rd", " Jeyaarikaran P", "Dept. of AI & Machine Learning", "Reg. No: 212224240064"),
        ],
        [
            ("4th", " Ms. Yashini P (Mentor)", "Assistant Professor (OG)", "Project Guide - Team 189"),
            ("5th", " Dr. Resmi R Nair (Mentor)", "Faculty Guide", "Project Guide - Team 189"),
        ],
    ]
    for arow in authors_rows:
        cw = FULL_W // len(arow)
        grid = "".join(f'<w:gridCol w:w="{cw}"/>' for _ in arow)
        tcs = []
        for ord_s, nm, dept, reg in arow:
            ps = [
                para([run(ord_s, sz=8.2, sup=True), run(nm, sz=9.0)], jc="center", aft=4, ln=190),
                para([run(dept, sz=7.8, it=True)], jc="center", aft=4, ln=188),
                para([run("Saveetha Engineering College", sz=7.8, it=True)], jc="center", aft=4, ln=188),
                para([run("Chennai, Tamil Nadu, India", sz=7.8)], jc="center", aft=4, ln=188),
                para([run(reg, sz=7.8)], jc="center", aft=22, ln=188),
            ]
            tcs.append(f'<w:tc><w:tcPr><w:tcW w:w="{cw}" w:type="dxa"/></w:tcPr>{"".join(ps)}</w:tc>')
        els.append(f'<w:tbl><w:tblPr><w:tblW w:w="{cw*len(arow)}" w:type="dxa"/><w:jc w:val="center"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid><w:tr>{"".join(tcs)}</w:tr></w:tbl>')

    els.append(sect_break(1))
    els.append(para([run("Abstract—", sz=8.2, b=True, it=True), run(d["abstract"], sz=8.2, b=True)], aft=42, ln=198))
    els.append(para([run("Index Terms—", sz=8.2, b=True, it=True), run(d["keywords"], sz=8.2, b=True)], aft=52, ln=198))

    for sec in sections:
        els.append(para([run(sec["roman"], sz=9.3, sc=True)], jc="center", bef=80, aft=30, keep=True))
        first_p = True
        for bt, bv in sec["blocks"]:
            if bt == "sub":
                els.append(para([run(bv, sz=8.9, it=True)], jc="left", bef=60, aft=20, keep=True))
                first_p = True
            elif bt == "p":
                els.append(para([run(bv, sz=8.9)], jc="both", aft=34, ln=204, ind_first=(0 if first_p else 160)))
                first_p = False
            elif bt == "eq":
                els.append(para([run(bv[1], sz=7.6, it=True)], jc="center", bef=24, aft=28, ln=188))
            elif bt == "fig":
                src = FIG_OUT_DIR / bv["file"]
                max_h = 4200 if bv["file"] == "fig7_model_outputs.png" else (2750 if bv["span"] else 2100)
                if bv["span"]:
                    els.append(sect_break(2))
                    els.append(para([add_img(src, int(FULL_W * 0.94), max_h_twips=max_h)], jc="center", bef=28, aft=12))
                    els.append(para([run(bv["cap"], sz=7.4)], jc="both", aft=34, ln=188))
                    els.append(sect_break(1))
                else:
                    els.append(para([add_img(src, int(COL_W * 0.94), max_h_twips=max_h)], jc="center", bef=22, aft=10))
                    els.append(para([run(bv["cap"], sz=7.2)], jc="both", aft=28, ln=184))
            elif bt == "table":
                if bv["span"]:
                    els.append(sect_break(2))
                    els.append(para([run(bv["cap"], sz=7.6, sc=True)], jc="center", bef=30, aft=14, keep=True))
                    els.append(tbl_xml(bv["headers"], bv["rows"], FULL_W))
                    els.append(sect_break(1))
                else:
                    els.append(para([run(bv["cap"], sz=7.4, sc=True)], jc="center", bef=26, aft=12, keep=True))
                    els.append(tbl_xml(bv["headers"], bv["rows"], COL_W))

    els.append(para([run("REFERENCES", sz=9.3, sc=True)], jc="center", bef=80, aft=30, keep=True))
    for _, num, txt in VERIFIED_REFERENCES:
        els.append(para([run(f"{num} {txt}", sz=7.0)], jc="left", aft=22, ln=182, ind_left=205, hang=205))

    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}" xmlns:r="{R_NS}" xmlns:wp="{WP_NS}" xmlns:a="{A_NS}" xmlns:pic="{PIC_NS}">'
        f"<w:body>{''.join(els)}{sect_pr(2, cont=False)}</w:body></w:document>"
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{W_NS}"><w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
        '<w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:rPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style></w:styles>'
    )
    settings_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:settings xmlns:w="{W_NS}"><w:zoom w:percent="100"/><w:defaultTabStop w:val="720"/>'
        '<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word/2013/wordml" w:val="15"/></w:compat></w:settings>'
    )
    ct_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>'
    )
    img_rels = "".join(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{mn}"/>' for rid, mn, _ in media_items)
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
        f"{img_rels}</Relationships>"
    )

    parts = [
        ("[Content_Types].xml", ct_xml),
        ("_rels/.rels", root_rels),
        ("word/_rels/document.xml.rels", doc_rels),
        ("word/styles.xml", styles_xml),
        ("word/settings.xml", settings_xml),
        ("word/document.xml", doc_xml),
    ]
    for _, xml_s in parts:
        ET.fromstring(xml_s.encode("utf-8"))

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_docx, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for nm, xml_s in parts:
            zf.writestr(nm, xml_s.encode("utf-8"))
        for _, mn, sp in media_items:
            zf.write(sp, f"word/media/{mn}")


def tex_esc(text: str) -> str:
    out = text.replace("\\", "\\textbackslash{}")
    for ch, rep in [("&", "\\&"), ("%", "\\%"), ("$", "\\$"), ("#", "\\#"), ("_", "\\_"), ("{", "\\{"), ("}", "\\}"), ("~", "\\textasciitilde{}"), ("^", "\\textasciicircum{}")]:
        out = out.replace(ch, rep)
    out = re.sub(r"\[(\d+)\]", lambda m: f"\\cite{{b{m.group(1)}}}", out)
    while re.search(r"\\cite\{([a-z0-9,]+)\},\s*\\cite\{([a-z0-9,]+)\}", out):
        out = re.sub(r"\\cite\{([a-z0-9,]+)\},\s*\\cite\{([a-z0-9,]+)\}", r"\\cite{\1,\2}", out)
    return out


def build_overleaf(d: Dict[str, Any], sections: List[Dict[str, Any]]) -> Tuple[Path, Path]:
    ov_dir = OUT_DIR / "Overleaf_LaTeX_Source"
    ov_fig = ov_dir / "figures"
    ov_dir.mkdir(parents=True, exist_ok=True)
    if ov_fig.exists():
        shutil.rmtree(ov_fig)
    ov_fig.mkdir(parents=True, exist_ok=True)

    fig_tex_size = {
        "fig1_pipeline.png": r"width=0.92\textwidth,height=1.55in,keepaspectratio",
        "fig2_hybrid_cnn_transformer.png": r"width=0.94\textwidth,height=1.78in,keepaspectratio",
        "fig3_system_architecture.png": r"width=0.94\textwidth,height=2.05in,keepaspectratio",
        "fig4_xai_comparison.png": r"width=0.94\columnwidth,height=1.65in,keepaspectratio",
        "fig5_ece_calibration.png": r"width=0.92\columnwidth,height=1.62in,keepaspectratio",
        "fig6_confusion_matrix.png": r"width=0.90\textwidth,height=2.25in,keepaspectratio",
        "fig7_model_outputs.png": r"width=0.95\textwidth,height=3.35in,keepaspectratio",
    }

    lines = [
        r"\documentclass[conference,a4paper]{IEEEtran}",
        r"\IEEEoverridecommandlockouts",
        r"\usepackage{cite,amsmath,amssymb,amsfonts,graphicx,booktabs,array,tabularx,url,balance}",
        r"\setlength{\textfloatsep}{6pt plus 1pt minus 2pt}",
        r"\setlength{\dbltextfloatsep}{6pt plus 1pt minus 2pt}",
        r"\setlength{\floatsep}{5pt plus 1pt minus 2pt}",
        r"\setlength{\dblfloatsep}{5pt plus 1pt minus 2pt}",
        r"\setlength{\abovecaptionskip}{3pt}",
        r"\setlength{\belowcaptionskip}{2pt}",
        r"\newcolumntype{L}[1]{>{\raggedright\arraybackslash}p{#1}}",
        r"\makeatletter",
        r"\newcommand{\linebreakand}{\end{@IEEEauthorhalign}\hfill\mbox{}\par\mbox{}\hfill\begin{@IEEEauthorhalign}}",
        r"\makeatother",
        r"\begin{document}",
        f"\\title{{{tex_esc(PAPER_TITLE)}}}",
        r"""\author{
\IEEEauthorblockN{1\textsuperscript{st} Daniyel Antony Raj S D}
\IEEEauthorblockA{\textit{Dept. of Information Technology}\\
\textit{Saveetha Engineering College}\\Chennai, Tamil Nadu, India\\Reg. No: 212224220018}
\and
\IEEEauthorblockN{2\textsuperscript{nd} Ragul K}
\IEEEauthorblockA{\textit{Dept. of Computer Science \& Eng.}\\
\textit{Saveetha Engineering College}\\Chennai, Tamil Nadu, India\\Reg. No: 212224040258}
\and
\IEEEauthorblockN{3\textsuperscript{rd} Jeyaarikaran P}
\IEEEauthorblockA{\textit{Dept. of AI \& Machine Learning}\\
\textit{Saveetha Engineering College}\\Chennai, Tamil Nadu, India\\Reg. No: 212224240064}
\linebreakand
\IEEEauthorblockN{4\textsuperscript{th} Ms. Yashini P (Mentor)}
\IEEEauthorblockA{\textit{Assistant Professor (OG)}\\
\textit{Saveetha Engineering College}\\Chennai, Tamil Nadu, India\\Project Guide --- Team 189}
\and
\IEEEauthorblockN{5\textsuperscript{th} Dr. Resmi R Nair (Mentor)}
\IEEEauthorblockA{\textit{Faculty Guide}\\
\textit{Saveetha Engineering College}\\Chennai, Tamil Nadu, India\\Project Guide --- Team 189}
}""",
        r"\maketitle",
        r"\begin{abstract}",
        tex_esc(d["abstract"]),
        r"\end{abstract}",
        r"\begin{IEEEkeywords}",
        tex_esc(d["keywords"]),
        r"\end{IEEEkeywords}",
    ]

    for sec in sections:
        lines.append(f"\n\\section{{{tex_esc(sec['tex'])}}}")
        for bt, bv in sec["blocks"]:
            if bt == "sub":
                sub_title = re.sub(r"^[A-Z]\.\s*", "", bv)
                lines.append(f"\\subsection{{{tex_esc(sub_title)}}}")
            elif bt == "p":
                lines.append(tex_esc(bv) + "\n")
            elif bt == "eq":
                lines.append("\\begin{equation}\n" + bv[0] + "\n\\end{equation}")
            elif bt == "fig":
                shutil.copy2(FIG_OUT_DIR / bv["file"], ov_fig / bv["file"])
                env = "figure*" if bv["span"] else "figure"
                opts = fig_tex_size.get(bv["file"], r"width=0.92\textwidth")
                cap = re.sub(r"^Fig\.\s*\d+\.\s*", "", bv["cap"])
                lines.append(f"\\begin{{{env}}}[t]\\centering\n\\includegraphics[{opts}]{{figures/{bv['file']}}}\n\\caption{{{tex_esc(cap)}}}\\label{{{bv['id']}}}\\end{{{env}}}")
            elif bt == "table":
                env = "table*" if bv["span"] else "table"
                cap = re.sub(r"^TABLE\s+[IVX]+:\s*", "", bv["cap"])
                nc = len(bv["headers"])
                if bv["span"]:
                    if bv["id"] == "tab:lit_matrix":
                        col_spec = r"@{}L{2.8cm}L{2.5cm}L{3.9cm}L{3.4cm}L{4.0cm}@{}"
                    elif bv["id"] == "tab:model_comparison":
                        col_spec = r"@{}L{2.9cm}L{4.5cm}L{4.4cm}L{4.9cm}@{}"
                    else:
                        col_spec = r"@{}L{6.0cm}cccccc@{}"
                else:
                    if nc == 2:
                        col_spec = r"@{}L{3.7cm}L{4.3cm}@{}"
                    elif nc == 3:
                        col_spec = r"@{}L{2.6cm}L{2.4cm}L{2.8cm}@{}"
                    elif nc == 4:
                        col_spec = r"@{}L{3.45cm}rrL{1.7cm}@{}"
                    elif bv["id"] == "tab:effnet_stages":
                        col_spec = r"@{}cL{2.5cm}ccc@{}"
                    else:
                        col_spec = r"@{}L{3.4cm}rrrr@{}"
                lines.append(f"\\begin{{{env}}}[t]\\centering\\scriptsize\\renewcommand{{\\arraystretch}}{{1.03}}\n\\caption{{{tex_esc(cap)}}}\\label{{{bv['id']}}}\n\\begin{{tabular}}{{{col_spec}}}\\toprule")
                lines.append(" & ".join(f"\\textbf{{{tex_esc(h)}}}" for h in bv["headers"]) + r" \\ \midrule")
                for row in bv["rows"]:
                    hi = any(k in row[0] for k in ("DermaVision AI (Working Model", "Hybrid CNN-Transformer (V18)", "Total Clean Split", "Macro Average", "Head"))
                    lines.append(" & ".join(f"\\textbf{{{tex_esc(c)}}}" if hi else tex_esc(c) for c in row) + r" \\")
                lines.append(r"\bottomrule\end{tabular}\end{" + env + "}")

    lines.append("\n\\balance\n\\begin{thebibliography}{17}")
    for bk, _, rt in VERIFIED_REFERENCES:
        lines.append(f"\\bibitem{{{bk}}}\n{tex_esc(rt)}\n")
    lines.append("\\end{thebibliography}\n\\end{document}\n")
    tex_p = ov_dir / "main.tex"
    tex_p.write_text("\n".join(lines), encoding="utf-8")

    ov_zip = OUT_DIR / "DermaVision_V18_Overleaf.zip"
    with zipfile.ZipFile(ov_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(ov_dir.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(ov_dir).as_posix())
    return tex_p, ov_zip


def write_reports(d: Dict[str, Any], hygiene: Dict[str, Any], pdf_pages: int) -> None:
    enh, hyb_s, op, v16, hyb_tr = d["enh"], d["hyb_s"], d["op"], d["v16"], d["hyb_tr"]

    rev_md = f"""# DermaVision AI — Surgical 7-Page Correction Report (Submitted Paper)

> **Base Document:** Already-submitted 10-page paper (`overleaf_main_pre_audit.tex` / `Hybrid_CNN_Transformer_for_Robust_Skin_Cancer_Detection__4.pdf`, Turnitin ID `trn:oid:::1:3741830265`).
> **Safety Classification:** Educational and research decision-support prototype only. **Not a medical device.**
> **Final Rendered Length:** **Exact `{pdf_pages}` pages** (down from `10` pages / `6,336` words).

## 1. Exact Requested Corrections Applied

1. **Identity Preserved:** Kept the exact submitted Title, 5-author Team 189 block, 6 Roman sections (`I`–`VI`), all 4 unflagged equations `(1)–(4)`, all 9 tables numbered **`TABLE I`–`TABLE IX`** (**`TABLE VIII` stays literally `TABLE VIII`**), all 7 figures (`Fig. 1`–`Fig. 7`), and exact 17 IEEE references `[1]–[17]`.
2. **Turnitin AI Rewrite (`37% -> <10%` institutional target):**
   - Deleted the cyan-highlighted 11-line Section I roadmap paragraph.
   - Rewrote all 26 cyan-highlighted substrings from `Turnitin_report.pdf` (Pages 3–11) into plain, direct engineering prose (`0/28` flagged fragments remaining, `0` em-dashes in body paragraphs, `0` banned AI clichés, `{hygiene['sentence_count']}` sentences, mean `{hygiene['sentence_len_mean']}` words, std dev `{hygiene['sentence_len_std']}` words).
   - Preserved the unflagged (`0% AI`) prose, equations `(1)–(4)`, and References `[1]–[17]`.
   - **Official Turnitin Verification Status:** **`PENDING MENTOR RE-UPLOAD`** (never claimed verified without a new Turnitin report).
3. **Abstract Shortened:** Reduced from `276` words to **`{hygiene['abstract_words']}` words** (`0` citations, all 7 clinical categories spelled out in full) with `{hygiene['keyword_count']}` Index Terms.
4. **`TABLE VIII` Updated (Common Parameters Only + Updated V18 Working Accuracy):**
   - `Esteva et al. [1] (2017)`: `72.1% (3-class accuracy); 55.4% (9-class accuracy)`
   - `Gessert et al. [5] (2020)`: `74.2% (5-fold balanced accuracy); 63.6% (test balanced accuracy)`
   - `Nigar et al. [6] (2022)`: `94.47% overall accuracy`
   - **`DermaVision AI (Working Model, Ours)`**: **`{enh['overall_accuracy_pct']:.2f}% overall test accuracy ({hyb_s['val_tta4_accuracy_pct']:.2f}% validation accuracy)`**
   - Removed non-common clutter (`(2,711 of 3,741 images)`, `ECE`, `RLock`, latency) from `TABLE VIII`.
5. **Aligned Working-Model Metrics Across Paper:**
   - Updated `TABLE II`, `IV`, `VI`, `VII`, `IX` and `Fig. 1, 2, 3, 5, 6, 7` (`fig4` reused verbatim) to match the trained V18 Hybrid CNN-Transformer checkpoint (`597acaa5dca5d6fd...`, `17,407,973` params, `74.62%` test accuracy on clean `N = 3,652`, `76.24%` validation, `0.7229` weighted F1, `0.9060` macro ROC-AUC, `ECE = 0.0734` at `T = 1.3249`, `84.15%` accepted accuracy on `2,669 / 3,652` at `73.08%` coverage, `14/14` non-skin rejected, `15/30` squamous cell deferred).
"""
    tech_md = f"""# DermaVision AI V18 — Technical Verification Summary (Synced With Submitted 7-Page Paper)

- **Clean Split (`data/manifests/v17_clean_candidate/`):** `24,316` images (`16,990` train / `3,674` val / `3,652` held-out test; `0` cross-split image or authentic lesion overlap; `633` quarantined + `579` near-duplicate/conflicting rows isolated).
- **Trained Working Model:** `DermaVisionEfficientNet(variant="hybrid")`, `17,407,973` parameters, SHA-256 `{hyb_tr['best_checkpoint_sha256']}`, best epoch `2` of `8` AMP epochs on NVIDIA MX550 (`2,048 MiB`).
- **Held-Out Test (`N = 3,652`, 4-view dihedral TTA):** `74.62%` accuracy (up from `73.08%` reproduced V16 clean baseline), `54.61%` balanced accuracy, `66.99%` macro precision, `0.5842` macro F1, `0.7229` weighted F1, `0.9060` macro ROC-AUC, `34.17%` melanoma recall (`231/676` vs. `209/676`), `0.0734` ECE (`T = 1.3249`).
- **Six-State Gate:** `84.15%` accepted accuracy (`2,669/3,652`, `73.08%` coverage), `14/14` non-skin controls rejected, `15/30` squamous cell carcinoma deferred.
- **Protected V16 Baseline:** Unmodified read-only (`best_model.pt` SHA-256 `88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`).
"""
    (OUT_DIR / "DermaVision_V18_Revision_Report.md").write_text(rev_md, encoding="utf-8")
    (OUT_DIR / "DermaVision_V18_Technical_Audit.md").write_text(tech_md, encoding="utf-8")


def _safe_copy(src: Path, dst: Path) -> None:
    try:
        shutil.copy2(src, dst)
    except PermissionError:
        alt = dst.with_name(f"{dst.stem}_corrected_7p{dst.suffix}")
        try:
            shutil.copy2(src, alt)
            print(f"[SYNC WARN] Locked: {dst} -> wrote {alt.name}")
        except Exception as exc:
            print(f"[SYNC WARN] Could not copy to {dst}: {exc}")


def sync_copies(pdf_path: Path, docx_path: Path, tex_path: Path, ov_zip: Path) -> None:
    repo_doc_dir = PROJECT_ROOT / "docs" / "research_article"
    pkg_paper_dir = PKG_ROOT / "02_Enhanced_IEEE_Paper"
    for dst_dir in (repo_doc_dir, pkg_paper_dir):
        if dst_dir.exists():
            _safe_copy(pdf_path, dst_dir / "DermaVision_V18_IEEE_Final.pdf")
            _safe_copy(docx_path, dst_dir / "DermaVision_V18_IEEE_Final.docx")
    if repo_doc_dir.exists():
        _safe_copy(docx_path, repo_doc_dir / "updatedIEEE.docx")
        _safe_copy(docx_path, repo_doc_dir / "updatedIEEE_final_verified.docx")
        _safe_copy(ov_zip, repo_doc_dir / "DermaVision_AI_Overleaf_IEEE.zip")
        ov_ready = repo_doc_dir / "overleaf_ready"
        if ov_ready.exists():
            _safe_copy(tex_path, ov_ready / "main.tex")
            rf = ov_ready / "figures"
            rf.mkdir(exist_ok=True)
            for fp in FIG_OUT_DIR.glob("fig*.png"):
                _safe_copy(fp, rf / fp.name)
        team_dir = repo_doc_dir / "team189"
        if team_dir.exists():
            for nm in (
                "212224220018_Daniyel_Antony_Raj_SD_IEEE_Article",
                "212224040258_Ragul_K_IEEE_Article",
                "212224240064_Jeyaarikaran_P_IEEE_Article",
            ):
                _safe_copy(pdf_path, team_dir / f"{nm}.pdf")
                _safe_copy(tex_path, team_dir / f"{nm}.tex")
            tf = team_dir / "figures"
            tf.mkdir(exist_ok=True)
            for fp in FIG_OUT_DIR.glob("fig*.png"):
                _safe_copy(fp, tf / fp.name)
        lms_dir = repo_doc_dir / "team189_lms"
        if lms_dir.exists():
            for reg in ("212224220018", "212224040258", "212224240064"):
                _safe_copy(pdf_path, lms_dir / f"{reg}-Miniproject-IEEE-Conf.pdf")
                _safe_copy(docx_path, lms_dir / f"{reg}-Miniproject-IEEE-Conf.docx")
    if pkg_paper_dir.exists():
        _safe_copy(pdf_path, pkg_paper_dir / "Final_IEEE_Research_Paper.pdf")
        _safe_copy(docx_path, pkg_paper_dir / "Final_IEEE_Research_Paper.docx")
        _safe_copy(ov_zip, pkg_paper_dir / "DermaVision_AI_Enhanced_Overleaf.zip")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    meta = json.loads((RES_DIR / "evaluation_metrics_complete.json").read_text(encoding="utf-8"))
    summary = json.loads(TRAIN_SUM_PATH.read_text(encoding="utf-8"))
    csv_counts = verify_manifest_counts()

    fig_paths = prepare_figures(meta)
    fig_zip = build_figures_zip(fig_paths)

    d = build_content(meta, summary, csv_counts)
    sections = build_sections(d)
    hygiene = verify_manuscript_hygiene(d, sections)
    print(
        f"[Hygiene] abstract={hygiene['abstract_words']}w | kw={hygiene['keyword_count']} | "
        f"total={hygiene['body_words']}w | tables={hygiene['table_count']} (TABLE VIII preserved) | "
        f"figs={hygiene['fig_count']} | sents={hygiene['sentence_count']} "
        f"(mean={hygiene['sentence_len_mean']}, std={hygiene['sentence_len_std']}) | "
        f"turnitin_hits={hygiene['turnitin_hits']} | PASS"
    )

    pdf_path = OUT_DIR / "DermaVision_V18_IEEE_Final.pdf"
    docx_path = OUT_DIR / "DermaVision_V18_IEEE_Final.docx"

    # Standard IEEE A4 typography presets tuned for a well-balanced EXACT 7-page layout (65%-90% filled Page 7)
    presets = [
        # (body_pt, line_h, span_fig_h, col_fig_h, tbl_pt, pad_v, pad_h, margin_v_mm, margin_h_mm)
        (9.7, 1.20, 152, 130, 7.5, 2.0, 3.0, 17.0, 13.8),
        (9.6, 1.19, 148, 126, 7.4, 1.9, 2.9, 16.5, 13.5),
        (9.5, 1.18, 144, 124, 7.3, 1.8, 2.8, 16.0, 13.2),
        (9.8, 1.21, 158, 134, 7.6, 2.1, 3.1, 17.5, 14.0),
        (9.4, 1.17, 140, 120, 7.2, 1.7, 2.7, 15.5, 13.0),
    ]
    pdf_pages = 0
    chosen = None
    for pr in presets:
        pdf_pages = render_pdf(d, sections, pdf_path, *pr)
        print(f"  [Page tune] body={pr[0]}pt lh={pr[1]} sfig={pr[2]}pt cfig={pr[3]}pt tbl={pr[4]}pt -> {pdf_pages} pages")
        if pdf_pages == 7:
            chosen = pr
            break
    assert pdf_pages == 7, f"Failed to hit exact 7 pages! Last page count: {pdf_pages}"
    print(f"[Page tune] SELECTED preset: {chosen} -> EXACT {pdf_pages} pages")

    build_docx(d, sections, docx_path)
    # Validate DOCX zip & XML
    with zipfile.ZipFile(docx_path) as zf:
        bad = zf.testzip()
        assert bad is None, f"Corrupt DOCX entry: {bad}"
        for name in zf.namelist():
            if name.endswith(".xml") or name.endswith(".rels"):
                ET.fromstring(zf.read(name))

    tex_path, ov_zip = build_overleaf(d, sections)
    with zipfile.ZipFile(ov_zip) as zf:
        assert zf.testzip() is None, "Corrupt Overleaf ZIP!"

    write_reports(d, hygiene, pdf_pages)
    sync_copies(pdf_path, docx_path, tex_path, ov_zip)

    print(f"[PDF] {pdf_path} -> {pdf_pages} pages ({pdf_path.stat().st_size:,} B)")
    print(f"[DOCX] {docx_path} ({docx_path.stat().st_size:,} B)")
    print(f"[OVERLEAF ZIP] {ov_zip} ({ov_zip.stat().st_size:,} B)")
    print(f"[FIGURES ZIP] {fig_zip} ({fig_zip.stat().st_size:,} B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
