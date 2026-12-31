"""Generate an IEEE A4 two-column conference Word (.docx) manuscript using Python stdlib only.

Output: docs/research_article/DermaVision_AI_IEEE_Conference.docx
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple
from xml.sax.saxutils import escape

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DOCX = PROJECT_ROOT / "docs" / "research_article" / "DermaVision_AI_IEEE_Conference.docx"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

# IEEE A4 dimensions & margins (in twips: 1 mm = 56.6929 twips)
A4_W = 11906
A4_H = 16838
MAR_TOP = 1077     # 19 mm
MAR_BOTTOM = 2438  # 43 mm
MAR_LEFT = 812     # 14.32 mm
MAR_RIGHT = 812    # 14.32 mm
COL_SPACE = 288    # 0.2 in (~5.08 mm) gutter
FULL_TEXT_W = A4_W - MAR_LEFT - MAR_RIGHT  # 10282 twips
SINGLE_COL_W = (FULL_TEXT_W - COL_SPACE) // 2  # ~4997 twips


def _rpr(
    size_pt: float = 10.0,
    bold: bool = False,
    italic: bool = False,
    small_caps: bool = False,
    font: str = "Times New Roman",
    super_script: bool = False,
) -> str:
    sz = int(round(size_pt * 2))
    parts = [
        f'<w:rFonts w:ascii="{escape(font)}" w:hAnsi="{escape(font)}" w:cs="{escape(font)}"/>'
    ]
    if bold:
        parts.append("<w:b/>")
    if italic:
        parts.append("<w:i/>")
    if small_caps:
        parts.append("<w:smallCaps/>")
    parts.append(f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>')
    if super_script:
        parts.append('<w:vertAlign w:val="superscript"/>')
    return f"<w:rPr>{''.join(parts)}</w:rPr>"


def _run(
    text: str,
    size_pt: float = 10.0,
    bold: bool = False,
    italic: bool = False,
    small_caps: bool = False,
    font: str = "Times New Roman",
    super_script: bool = False,
) -> str:
    rpr = _rpr(
        size_pt=size_pt,
        bold=bold,
        italic=italic,
        small_caps=small_caps,
        font=font,
        super_script=super_script,
    )
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def _p(
    runs: Sequence[str],
    align: str = "both",
    space_before: int = 0,
    space_after: int = 60,
    line: int = 240,
    first_line: int = 0,
    left_indent: int = 0,
    hanging: int = 0,
    keep_next: bool = False,
) -> str:
    ppr_parts: List[str] = []
    if keep_next:
        ppr_parts.append("<w:keepNext/>")
    ppr_parts.append(f'<w:spacing w:before="{space_before}" w:after="{space_after}" w:line="{line}" w:lineRule="auto"/>')
    ind_attrs: List[str] = []
    if left_indent:
        ind_attrs.append(f'w:left="{left_indent}"')
    if first_line:
        ind_attrs.append(f'w:firstLine="{first_line}"')
    if hanging:
        ind_attrs.append(f'w:hanging="{hanging}"')
    if ind_attrs:
        ppr_parts.append(f"<w:ind {' '.join(ind_attrs)}/>")
    ppr_parts.append(f'<w:jc w:val="{align}"/>')
    return f"<w:p><w:pPr>{''.join(ppr_parts)}</w:pPr>{''.join(runs)}</w:p>"


def _sect_pr(cols: int = 2, continuous: bool = False) -> str:
    type_xml = '<w:type w:val="continuous"/>' if continuous else ""
    cols_xml = (
        f'<w:cols w:num="2" w:space="{COL_SPACE}"/>' if cols == 2 else '<w:cols w:num="1" w:space="0"/>'
    )
    return (
        f"<w:sectPr>{type_xml}"
        f'<w:pgSz w:w="{A4_W}" w:h="{A4_H}" w:code="9"/>'
        f'<w:pgMar w:top="{MAR_TOP}" w:right="{MAR_RIGHT}" w:bottom="{MAR_BOTTOM}" '
        f'w:left="{MAR_LEFT}" w:header="720" w:footer="720" w:gutter="0"/>'
        f"{cols_xml}</w:sectPr>"
    )


def _sect_break_p(cols: int = 2) -> str:
    return f"<w:p><w:pPr>{_sect_pr(cols=cols, continuous=True)}</w:pPr></w:p>"


def _heading_roman(title: str) -> str:
    return _p(
        [_run(title, size_pt=10.0, bold=False, small_caps=True)],
        align="center",
        space_before=160,
        space_after=80,
        keep_next=True,
    )


def _heading_sub(title: str) -> str:
    return _p(
        [_run(title, size_pt=10.0, italic=True)],
        align="left",
        space_before=120,
        space_after=40,
        keep_next=True,
    )


def _body_p(runs: Sequence[str], indent: bool = True) -> str:
    return _p(
        runs,
        align="both",
        space_before=0,
        space_after=70,
        line=240,
        first_line=216 if indent else 0,
    )


def _bullet_p(lead_bold: Optional[str], text: str, marker: str = "•") -> str:
    runs: List[str] = [_run(f"{marker} ", size_pt=9.5, bold=True)]
    if lead_bold:
        runs.append(_run(lead_bold + " ", size_pt=9.5, bold=True, italic=True))
    runs.append(_run(text, size_pt=9.5))
    return _p(
        runs,
        align="both",
        space_before=0,
        space_after=50,
        line=235,
        left_indent=280,
        hanging=160,
    )


def _table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    col_widths: Sequence[int],
    font_size: float = 8.0,
    align_cols: Optional[Sequence[str]] = None,
) -> str:
    total_w = sum(col_widths)
    grid_xml = "".join(f'<w:gridCol w:w="{w}"/>' for w in col_widths)
    tbl_borders = (
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D0D0D0"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tbl_pr = (
        f'<w:tblPr><w:tblW w:w="{total_w}" w:type="dxa"/>'
        f'<w:jc w:val="center"/>{tbl_borders}'
        '<w:tblCellMar>'
        '<w:top w:w="55" w:type="dxa"/><w:left w:w="80" w:type="dxa"/>'
        '<w:bottom w:w="55" w:type="dxa"/><w:right w:w="80" w:type="dxa"/>'
        '</w:tblCellMar></w:tblPr>'
    )

    def _cell(text: str, width: int, is_header: bool = False, is_last_row: bool = False, bold_cell: bool = False, align: str = "left") -> str:
        borders = ""
        if is_header:
            borders = (
                '<w:tcBorders>'
                '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                '</w:tcBorders>'
            )
        elif is_last_row:
            borders = (
                '<w:tcBorders>'
                '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
                '</w:tcBorders>'
            )
        shd = '<w:shd w:val="clear" w:color="auto" w:fill="F4F6F9"/>' if is_header else ""
        tc_pr = f'<w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{borders}{shd}<w:vAlign w:val="center"/></w:tcPr>'
        para = _p(
            [_run(text, size_pt=font_size, bold=(is_header or bold_cell))],
            align=align,
            space_before=0,
            space_after=0,
            line=210,
        )
        return f"<w:tc>{tc_pr}{para}</w:tc>"

    tr_list: List[str] = []
    hdr_cells = "".join(
        _cell(h, w, is_header=True, align=(align_cols[i] if align_cols else "left"))
        for i, (h, w) in enumerate(zip(headers, col_widths))
    )
    tr_list.append(f"<w:tr><w:trPr><w:tblHeader/></w:trPr>{hdr_cells}</w:tr>")

    n_rows = len(rows)
    for r_idx, row in enumerate(rows):
        is_last = r_idx == (n_rows - 1)
        is_our_row = len(row) > 0 and "DermaVision AI" in row[0]
        cells = "".join(
            _cell(
                val,
                w,
                is_header=False,
                is_last_row=is_last,
                bold_cell=is_our_row,
                align=(align_cols[i] if align_cols else "left"),
            )
            for i, (val, w) in enumerate(zip(row, col_widths))
        )
        tr_list.append(f"<w:tr>{cells}</w:tr>")

    return f"<w:tbl>{tbl_pr}<w:tblGrid>{grid_xml}</w:tblGrid>{''.join(tr_list)}</w:tbl>"


def build_document_xml() -> str:
    elements: List[str] = []

    # --- 1-COLUMN TITLE & AUTHOR HEADER ---
    elements.append(
        _p(
            [
                _run(
                    "Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer "
                    "for Robust Skin Cancer Detection",
                    size_pt=19.5,
                    bold=False,
                )
            ],
            align="center",
            space_before=40,
            space_after=130,
            line=255,
        )
    )
    elements.append(
        _p(
            [
                _run(
                    "Ms. Yashini P, Dr. Resmi R Nair, Daniyel Antony Raj S D, Ragul K, Jeyaarikaran P",
                    size_pt=10.5,
                    bold=False,
                )
            ],
            align="center",
            space_before=0,
            space_after=35,
        )
    )
    elements.append(
        _p(
            [
                _run(
                    "Team No: 189  |  Saveetha Engineering College (Autonomous), Chennai, Tamil Nadu, India",
                    size_pt=9.5,
                    italic=True,
                )
            ],
            align="center",
            space_before=0,
            space_after=25,
        )
    )
    elements.append(
        _p(
            [
                _run(
                    "Mentors: Ms. Yashini P (Assistant Professor), Dr. Resmi R Nair (Professor)  |  "
                    "Reg. Nos: 212224220018, 212224040258, 212224240064",
                    size_pt=8.8,
                )
            ],
            align="center",
            space_before=0,
            space_after=140,
        )
    )

    # Continuous section break: 1-col header -> 2-col IEEE body
    elements.append(_sect_break_p(cols=1))

    # --- 2-COLUMN BODY: ABSTRACT, KEYWORDS, INTRO, RELATED WORK (BEFORE TABLE I) ---
    elements.append(
        _p(
            [
                _run("Abstract\u2014", size_pt=9.0, bold=True, italic=True),
                _run(
                    "Automated dermoscopic image analysis has achieved strong benchmark accuracy, yet robust multi-class skin "
                    "cancer detection requires overcoming dataset duplicate leakage, severe majority-class bias toward melanocytic "
                    "nevi (nv), uncalibrated softmax overconfidence on non-dermoscopic uploads, and spatial misalignment in visual "
                    "explanations. Grounded in IEEE skin-lesion XAI [5], Convolutional Block Attention Module (CBAM) [13], and "
                    "Vision Transformer (ViT) [14] literature, our DermaVision AI platform implements a modular Attention-Enhanced "
                    "Hybrid CNN-Transformer architecture (EfficientNet-B0 augmented with CBAM channel/spatial attention and a "
                    "Transformer encoder) alongside four verified reliability safeguards across seven canonical classes (akiec, "
                    "bcc, bkl, df, mel, nv, vasc). Evaluated on the protected 4,016,515-parameter EfficientNet-B0 baseline prior "
                    "to candidate hybrid training, an automated lesion-level governance pipeline audits 24,895 unified HAM10000 and "
                    "ISIC 2019 records and isolates 579 duplicate or cross-split entries into a clean 24,316-image candidate split. "
                    "A canonical EXIF-first preprocessor ensures identical 224x224 normalization and restores float32 Grad-CAM and "
                    "Grad-CAM++ maps with 0.0 logit diff across all 3,741 unrotated test images. SHA-256-bound post-hoc "
                    "temperature scaling (T = 2.9500) cuts held-out test ECE by 90.5% (0.1807 to 0.0172) while preserving 73.78% "
                    "baseline accuracy (0.6271 macro-F1), and a six-state OOD gate rejects 100% (14/14) of procedural non-skin "
                    "controls and 70.0% (21/30) of unsupported squamous cell carcinoma cases while lifting accepted test accuracy "
                    "to 83.22%. The prototype is strictly restricted to educational and research use.",
                    size_pt=9.0,
                    bold=True,
                ),
            ],
            align="both",
            space_before=0,
            space_after=90,
            line=220,
        )
    )

    elements.append(
        _p(
            [
                _run("Index Terms\u2014", size_pt=9.0, bold=True, italic=True),
                _run(
                    "Skin cancer detection, hybrid CNN-Transformer, CBAM attention, EfficientNet-B0, Grad-CAM++, "
                    "post-hoc temperature scaling, out-of-distribution abstention, dataset governance.",
                    size_pt=9.0,
                    bold=True,
                ),
            ],
            align="both",
            space_before=0,
            space_after=140,
            line=220,
        )
    )

    # Section I
    elements.append(_heading_roman("I. Introduction"))
    elements.append(
        _body_p(
            [
                _run(
                    "Cutaneous malignancies, particularly malignant melanoma (mel) and keratinocyte carcinomas such as "
                    "basal cell carcinoma (bcc) and actinic keratoses/intraepithelial carcinoma (akiec), require early "
                    "morphological triage to support timely specialist referral and histopathological biopsy [1], [2]. "
                    "Standardized digital dermoscopy visualizes subsurface pigment networks, vascular structures, and "
                    "regression features that aid differentiation among malignant and benign mimickers including benign "
                    "keratosis-like lesions (bkl), dermatofibroma (df), melanocytic nevus (nv), and vascular lesions "
                    "(vasc) [2], [3]. Deep convolutional neural networks (CNNs) have demonstrated dermatologist-competitive "
                    "accuracy under controlled evaluation protocols [1], inspiring compact architectures such as "
                    "EfficientNet-B0 [4].",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )
    elements.append(
        _body_p(
            [
                _run(
                    "Despite strong aggregate accuracy on curated dermoscopy benchmarks, our Phase 0 reliability audit "
                    "of a baseline EfficientNet-B0 model (4,016,515 parameters) trained across a unified 24,895-image "
                    "HAM10000 and ISIC 2019 corpus (17,423 training, 3,731 validation, and 3,741 held-out test samples) "
                    "exposed four systemic failure modes that undermine trustworthy research deployment:",
                    size_pt=10.0,
                )
            ]
        )
    )
    elements.append(
        _bullet_p(
            "1) Majority-Class Imbalance and Asymmetric Confusion:",
            "Because nv constitutes 51.71% (9,010/17,423) of training records versus only 167 df and 177 vasc samples, "
            "the baseline model predicts nv on 59.66% (2,232/3,741) of held-out test cases, misclassifying 300 of 679 "
            "melanomas (44.18%) and 93 of 395 bkl lesions as benign nevi. While overall accuracy reaches 73.78%, "
            "melanoma recall remains limited at 32.99% (macro-F1: 0.6271).",
            marker="1)",
        )
    )
    elements.append(
        _bullet_p(
            "2) Overfitting and Post-Hoc Miscalibration:",
            "During baseline fine-tuning, validation macro-F1 peaked early at epoch 6 (0.6275) while validation "
            "cross-entropy loss rose from 0.8007 to 1.5211 by epoch 13. Evaluated at raw uncalibrated temperature "
            "T = 1.0, held-out test expected calibration error (ECE) reached 0.1807, producing high softmax confidence "
            "even on borderline or unfamiliar inputs.",
            marker="2)",
        )
    )
    elements.append(
        _bullet_p(
            "3) Absence of Out-of-Distribution (OOD) Abstention and Clinical Domain Shift:",
            "Dermoscopy-trained classifiers receive uploads via browser interfaces where users frequently supply "
            "macroscopic clinical or web-sourced photographs, low-contrast images, or unsupported pathologies such as "
            "squamous cell carcinoma (SCC). Without an abstention gate, softmax normalization assigns 73.84% mean "
            "confidence on procedural non-skin controls (78.57% predicted as nv) and 77.17% mean confidence on "
            "quarantined SCC lesions.",
            marker="3)",
        )
    )
    elements.append(
        _bullet_p(
            "4) Preprocessing and XAI Spatial Misalignment:",
            "Inconsistent EXIF orientation handling between CLI scripts, REST APIs, and gradient hooks, combined with "
            "upscaling uint8-quantized class activation maps onto mismatched display aspect ratios, causes localization "
            "banding and coordinate drift in visual explanations.",
            marker="4)",
        )
    )
    elements.append(
        _body_p(
            [
                _run(
                    "To resolve these vulnerabilities without altering the verified baseline weights or making clinical "
                    "claims, this work presents DermaVision AI, an integrated research platform combining lesion-level "
                    "curation, geometry-preserving Explainable AI (XAI), validation-fitted probability calibration, and "
                    "principled OOD abstention. Its core contributions are:",
                    size_pt=10.0,
                )
            ]
        )
    )
    elements.append(
        _bullet_p(
            "Multi-Tier Dataset Leakage Governance:",
            "A deterministic manifest and perceptual-hash auditing framework isolating cross-split collisions, "
            "lesion-level leakage, and out-of-taxonomy SCC records (excluding 579 records from 24,895 unified entries)."
        )
    )
    elements.append(
        _bullet_p(
            "Canonical EXIF-First Geometry and Float32 XAI:",
            "A single shared preprocessing loader enforcing exif_transpose prior to RGB conversion, full geometric "
            "provenance logging, and float32 bilinear restoration of native Grad-CAM/Grad-CAM++ maps with probability "
            "parity verified within 0.0001 across CLI and REST endpoints."
        )
    )
    elements.append(
        _bullet_p(
            "Cryptographically Bound Calibration and 6-State Abstention:",
            "SHA-256-tied external temperature scaling (T = 2.9500, lowering test ECE by 90.5% from 0.1807 to 0.0172) "
            "coupled with an energy, entropy, margin, quality, and domain-framing gate that abstains on unfamiliar inputs."
        )
    )
    elements.append(
        _bullet_p(
            "Empirical Reliability Audit and Safety Framing:",
            "Transparent reporting of baseline performance, melanoma recall limitations, and clinical camera domain "
            "boundaries [12] strictly as an educational and research decision-support prototype."
        )
    )
    elements.append(
        _body_p(
            [
                _run(
                    "The remainder of this article is organized as follows. Section II reviews related work in "
                    "dermoscopic CNN classification, dataset hygiene, XAI visualization, probability calibration, and "
                    "OOD abstention. Section III summarizes the implemented DermaVision AI architecture, verified baseline "
                    "results, and clinical scope boundaries.",
                    size_pt=10.0,
                )
            ]
        )
    )

    # Section II
    elements.append(_heading_roman("II. Related Work"))
    elements.append(_heading_sub("A. Deep Learning for Dermoscopic Skin Lesion Classification"))
    elements.append(
        _body_p(
            [
                _run(
                    "Convolutional neural networks transformed automated dermatology following Esteva et al. [1], who "
                    "trained an Inception-v3 network across 129,450 clinical and dermoscopic images and matched the "
                    "diagnostic sensitivity and specificity of 21 board-certified dermatologists. Subsequent public dataset "
                    "curation enabled reproducible multi-class research. Tschandl et al. [2] released HAM10000 containing "
                    "10,015 multi-source dermatoscopic images across seven diagnostic classes with over 50% histopathological "
                    "confirmation and explicit lesion identifiers. Combalia et al. [3] introduced BCN20000 containing "
                    "unconstrained dermoscopic lesions across acral, mucosal, and large-lesion presentations incorporated "
                    "into the ISIC 2019 Challenge. To achieve efficient CPU and GPU inference, Tan and Le [4] introduced "
                    "compound scaling in EfficientNet, while Nigar et al. [5] combined ResNet-18 with LIME explainability in "
                    "IEEE Access across eight ISIC 2019 classes (94.47% accuracy). To jointly capture local lesion salience "
                    "and long-range structural context, Woo et al. [13] proposed the Convolutional Block Attention Module (CBAM) "
                    "and Dosovitskiy et al. [14] introduced Vision Transformer (ViT) self-attention. DermaVision AI builds upon "
                    "the seven-class HAM10000/ISIC 2019 taxonomy with modular CBAM + Transformer hybrid extensions atop its "
                    "verified 4.02M-parameter EfficientNet-B0 baseline prior to candidate hybrid training.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(_heading_sub("B. Dataset Governance, Duplicate Leakage, and Confounding Artifacts"))
    elements.append(
        _body_p(
            [
                _run(
                    "Benchmark accuracy in dermoscopy is frequently inflated when duplicate or near-duplicate lesion "
                    "acquisitions span both training and evaluation splits. Cassidy et al. [6] audited ISIC 2016--2020 "
                    "archives and uncovered extensive intra-split and cross-split duplicates, introducing curated "
                    "deduplicated splits to restore realistic evaluation benchmarks (AUC ~0.80). Beyond split leakage, "
                    "Winkler et al. [7] demonstrated that CNN melanoma classifiers exploit surgical skin markings, "
                    "producing elevated false-positive malignancy scores when ink lines appear on benign lesions. These "
                    "studies motivate both our automated lesion-level governance gate (isolating 579 duplicate, unmapped, "
                    "or cross-split records) and our quantitative XAI border-attention telemetry measuring saliency mass "
                    "concentration within the outer 10% image border.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(_heading_sub("C. Explainable Artificial Intelligence in Dermatology"))
    elements.append(
        _body_p(
            [
                _run(
                    "Black-box probability scores alone cannot support research auditing in dermatology. Selvaraju et al. [8] "
                    "proposed Grad-CAM to project class-specific gradients flowing into final convolutional feature maps "
                    "into coarse localization heatmaps without modifying network weights. Chattopadhay et al. [9] generalized "
                    "this method in Grad-CAM++ using positive higher-order gradient weights to capture complete lesion "
                    "extents and multi-focal cues. However, naive visual pipelines often upscale 8-bit quantized colormaps "
                    "or apply CSS cover cropping, breaking pixel correspondence on non-square or EXIF-rotated photos. "
                    "DermaVision AI inspects runtime native map shapes, performs 32-bit floating-point bilinear restoration "
                    "onto post-EXIF oriented image geometry, and enforces scoped PyTorch hook cleanup.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(_heading_sub("D. Probability Calibration, OOD Detection, and Clinical Domain Shift"))
    elements.append(
        _body_p(
            [
                _run(
                    "Modern networks trained with batch normalization and cross-entropy loss exhibit strong confidence "
                    "miscalibration. Guo et al. [10] demonstrated that post-hoc logit temperature scaling substantially "
                    "reduces ECE without altering top-1 predictions. Because closed-set softmax probabilities sum to unity "
                    "even on invalid inputs, Liu et al. [11] introduced free-energy scoring over logits to separate "
                    "in-distribution samples from OOD anomalies. Furthermore, Pacheco et al. [12] exposed the modality gap "
                    "between dermoscopy and consumer smartphone cameras by curating PAD-UFES-20 (2,298 clinical smartphone "
                    "images paired with patient metadata), illustrating why dermoscopy-only networks degrade on standard "
                    "camera uploads. DermaVision AI integrates temperature scaling [10] and energy thresholding [11] into "
                    "a validation-fitted six-state abstention framework.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    # Switch temporarily to 1-column continuous section for full-width Table I (IEEE table*)
    elements.append(_sect_break_p(cols=2))
    elements.append(
        _p(
            [
                _run(
                    "TABLE I: COMPARISON OF REPRESENTATIVE DERMOSCOPIC AI, GOVERNANCE, XAI, AND CALIBRATION LITERATURE",
                    size_pt=8.5,
                    small_caps=True,
                    bold=True,
                )
            ],
            align="center",
            space_before=100,
            space_after=60,
            keep_next=True,
        )
    )
    table1_rows = [
        ("Esteva et al. [1]", "Clinical & dermoscopic CNN", "Inception-v3 on 129,450 images", "Dermatologist-level binary triage", "No open leakage audit, OOD gate, or XAI"),
        ("Tschandl et al. [2]; Combalia et al. [3]", "Dermoscopy benchmarks", "HAM10000 (7 classes) & BCN20000", "Histopathology-linked lesion IDs", "Class skew (nv dominance); archive overlap"),
        ("Tan & Le [4]", "Compact CNN backbone", "Compound-scaled EfficientNet-B0", "High accuracy-per-FLOP efficiency", "Uncalibrated logits; majority-class skew"),
        ("Nigar et al. [5]", "XAI dermatology (IEEE Access)", "ResNet-18 + LIME (ISIC 2019)", "94.47% accuracy with LIME maps", "No OOD gate or leakage blocker"),
        ("Woo et al. [13]; Dosovitskiy et al. [14]", "Attention & Vision Transformers", "CBAM + ViT self-attention", "Captures local salience & global context", "Requires clean-split training & calibration"),
        ("Cassidy et al. [6]", "ISIC dataset hygiene", "Duplicate & cross-split audit", "Restored leak-free benchmark AUC", "Requires pre-flight runtime training gate"),
        ("Winkler et al. [7]", "Artifact sensitivity", "Surgical skin-marking evaluation", "Proved CNN reliance on ink artifacts", "Needs border-saliency warning telemetry"),
        ("Selvaraju et al. [8]; Chattopadhay et al. [9]", "Gradient XAI", "Grad-CAM and Grad-CAM++", "Class-discriminative localization", "Quantized resize banding; EXIF mismatch"),
        ("Guo et al. [10]; Liu et al. [11]", "Calibration & OOD", "Temperature scaling; energy score", "Lowers ECE; separates OOD inputs", "Rarely unified with domain/quality gates"),
        ("Pacheco et al. [12]", "Clinical photo shift", "PAD-UFES-20 smartphone dataset", "Captures real clinical camera shift", "Shows dermoscopy-only CNN limits"),
        ("DermaVision AI (Team 189)", "Governed & calibrated XAI", "Deduplicated splits + hybrid CBAM-ViT + T-scaled OOD gate", "ECE 0.1807->0.0172; 100% non-skin reject; 0.0 EXIF diff", "Clinical camera training requires PAD-UFES-20"),
    ]
    elements.append(
        _table(
            headers=["Study / Reference", "Primary Focus", "Core Methodology", "Reported Strength", "Gap Addressed Here"],
            rows=table1_rows,
            col_widths=[1750, 1550, 2350, 2350, 2282],  # sums to 10282 (FULL_TEXT_W)
            font_size=7.5,
        )
    )
    elements.append(_p([_run("", size_pt=6.0)], space_before=0, space_after=60))
    elements.append(_sect_break_p(cols=1))

    # Continue 2-column body
    elements.append(_heading_sub("E. Summary of Research Gaps Addressed"))
    elements.append(
        _body_p(
            [
                _run(
                    "Table I synthesizes how existing studies target model architecture [1], [4], [13], [14], dataset curation [6], "
                    "gradient attribution [5], [8], [9], or uncertainty estimation [10], [11] independently. In practice, "
                    "integrated research tools suffer when these components operate without shared invariants: uncalibrated "
                    "probabilities amplify majority-class nv bias, unfamiliar browser photographs bypass confidence checks, "
                    "and visual heatmaps drift on EXIF-rotated uploads. DermaVision AI bridges these gaps through unified "
                    "provenance and validation-gated reliability controls.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    # Section III
    elements.append(_heading_roman("III. System Overview and Verified Baseline Findings"))
    elements.append(_heading_sub("A. Protected Architecture and Data Governance"))
    elements.append(
        _body_p(
            [
                _run(
                    "DermaVision AI implements a configurable PyTorch model factory spanning the verified EfficientNet-B0 "
                    "baseline (4,016,515 trainable parameters) and modular CBAM + Transformer hybrid variants [13], [14] producing "
                    "seven canonical logits (akiec=0, bcc=1, bkl=2, df=3, mel=4, nv=5, vasc=6). Prior to approved clean-candidate "
                    "hybrid training, all quantitative metrics reported here come strictly from the protected V16 EfficientNet-B0 "
                    "baseline checkpoint (best_model.pt, SHA-256 prefix 88273cdd323d4830), preserved alongside 18 immutable "
                    "configuration and manifest artifacts. Auditing the unified 24,895-image corpus produced an isolated "
                    "24,316-image clean candidate (v17.0.3-clean-candidate) excluding 579 duplicate, unmapped, or leaky records.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(_heading_sub("B. Shared EXIF-First Geometry and Post-Hoc Reliability Results"))
    elements.append(
        _body_p(
            [
                _run(
                    "In Phase 1, a shared preprocessing routine (load_and_preprocess_image) was wired into CLI inference, "
                    "/predict, /batch-predict, and /explain, applying EXIF transposition before RGB conversion while retaining "
                    "the champion 224x224 ImageNet normalization. Before-and-after verification across all 3,741 held-out "
                    "images in unified_test.csv confirmed zero prediction drift (0.0 max logit and probability difference across "
                    "3,741 unrotated images). Table II reports the measured baseline performance and post-hoc calibration and "
                    "OOD abstention metrics fitted strictly on the 3,731-image validation split.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(
        _p(
            [
                _run(
                    "TABLE II: VERIFIED BASELINE, CALIBRATION, AND OOD ABSTENTION METRICS",
                    size_pt=8.0,
                    small_caps=True,
                    bold=True,
                )
            ],
            align="center",
            space_before=80,
            space_after=50,
            keep_next=True,
        )
    )
    table2_rows = [
        ("Baseline Test Accuracy (N = 3,741)", "73.78%"),
        ("Baseline Balanced Accuracy / Macro-F1", "64.79% / 0.6271"),
        ("Baseline mel / bcc / nv F1-Score", "0.4471 / 0.7827 / 0.8624"),
        ("Validation-Fitted Temperature T (N = 3,731)", "2.9500"),
        ("Validation ECE: Uncalibrated -> Scaled", "0.1672 -> 0.0190"),
        ("Held-Out Test ECE: Uncalibrated -> Scaled", "0.1807 -> 0.0172"),
        ("Test Accuracy: Unfiltered -> Accepted (2,711)", "73.27% -> 83.22%"),
        ("Held-Out Test Abstention Rate (1,030/3,741)", "27.53%"),
        ("Out-of-Taxonomy SCC Abstention (21/30)", "70.00%"),
        ("Procedural Non-Skin Control Rejection (14/14)", "100.00%"),
    ]
    elements.append(
        _table(
            headers=["Evaluation Metric / Partition", "Observed Value"],
            rows=table2_rows,
            col_widths=[3497, 1500],  # fits cleanly inside single column width (~4997 twips)
            font_size=7.5,
            align_cols=["left", "right"],
        )
    )
    elements.append(_p([_run("", size_pt=5.0)], space_before=0, space_after=40))

    elements.append(_heading_sub("C. Clinical Safety Classification and Scope Limitations"))
    elements.append(
        _body_p(
            [
                _run(
                    "DermaVision AI is an educational and research decision-support prototype only and is not a medical device. "
                    "Grad-CAM and Grad-CAM++ attributions highlight statistically correlated pixel regions rather than confirming "
                    "biological causation or biopsy margins. Because the active checkpoint was trained exclusively on contact "
                    "dermoscopy, accurate classification on external smartphone or clinical camera photos remains out-of-domain "
                    "until paired clinical training datasets such as PAD-UFES-20 [12] are incorporated.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    # References
    elements.append(_heading_roman("References"))
    refs = [
        '[1] A. Esteva, B. Kuprel, R. A. Novoa, J. Ko, S. M. Swetter, H. M. Blau, and S. Thrun, "Dermatologist-level classification of skin cancer with deep neural networks," Nature, vol. 542, pp. 115-118, Feb. 2017.',
        '[2] P. Tschandl, C. Rosendahl, and H. Kittler, "The HAM10000 dataset, a large collection of multi-source dermatoscopic images of common pigmented skin lesions," Scientific Data, vol. 5, Art. no. 180161, 2018.',
        '[3] M. Combalia et al., "BCN20000: Dermoscopic lesions in the wild," arXiv preprint arXiv:1908.02288, 2019.',
        '[4] M. Tan and Q. V. Le, "EfficientNet: Rethinking model scaling for convolutional neural networks," in Proc. Int. Conf. Machine Learning (ICML), 2019, pp. 6105-6114.',
        '[5] N. Nigar, M. Umar, M. K. Shahzad, S. Islam, and D. Abalo, "A deep learning approach based on explainable artificial intelligence for skin lesion classification," IEEE Access, 2022.',
        '[6] B. Cassidy, C. Kendrick, A. Brodzicki, J. Jaworek-Korjakowska, and M. H. Yap, "Analysis of the ISIC image datasets: Usage, benchmarks and recommendations," Medical Image Analysis, vol. 75, Art. no. 102305, 2022.',
        '[7] J. K. Winkler et al., "Association between surgical skin markings in dermoscopic images and diagnostic performance of a deep learning convolutional neural network for melanoma recognition," JAMA Dermatology, vol. 155, no. 10, pp. 1135-1141, Oct. 2019.',
        '[8] R. R. Selvaraju, M. Cogswell, A. Das, R. Vedantam, D. Parikh, and D. Batra, "Grad-CAM: Visual explanations from deep networks via gradient-based localization," in Proc. IEEE Int. Conf. Computer Vision (ICCV), 2017, pp. 618-626.',
        '[9] A. Chattopadhay, A. Sarkar, P. Howlader, and V. N. Balasubramanian, "Grad-CAM++: Generalized gradient-based visual explanations for deep convolutional networks," in Proc. IEEE Winter Conf. Applications of Computer Vision (WACV), 2018, pp. 839-847.',
        '[10] C. Guo, G. Pleiss, Y. Sun, and K. Q. Weinberger, "On calibration of modern neural networks," in Proc. Int. Conf. Machine Learning (ICML), 2017, pp. 1321-1330.',
        '[11] W. Liu, X. Wang, J. D. Owens, and Y. Li, "Energy-based out-of-distribution detection," in Advances in Neural Information Processing Systems (NeurIPS), vol. 33, pp. 21464-21475, 2020.',
        '[12] A. G. C. Pacheco et al., "PAD-UFES-20: A skin lesion dataset composed of patient data and clinical images collected from smartphones," Data in Brief, vol. 32, Art. no. 106221, 2020.',
        '[13] S. Woo, J. Park, J.-Y. Lee, and I. S. Kweon, "CBAM: Convolutional Block Attention Module," in Proc. Eur. Conf. Computer Vision (ECCV), 2018.',
        '[14] A. Dosovitskiy et al., "An image is worth 16x16 words: Transformers for image recognition at scale," in Proc. Int. Conf. Learning Representations (ICLR), 2021.',
    ]
    for r in refs:
        elements.append(
            _p(
                [_run(r, size_pt=8.0)],
                align="both",
                space_before=0,
                space_after=45,
                line=200,
                left_indent=260,
                hanging=260,
            )
        )

    final_sect = _sect_pr(cols=2, continuous=False)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:document xmlns:w="{W_NS}">'
        f"<w:body>{''.join(elements)}{final_sect}</w:body>"
        "</w:document>"
    )


def build_styles_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:styles xmlns:w="{W_NS}">'
        '<w:docDefaults><w:rPrDefault><w:rPr>'
        '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>'
        '<w:sz w:val="20"/><w:szCs w:val="20"/>'
        '</w:rPr></w:rPrDefault></w:docDefaults>'
        '<w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
        '<w:name w:val="Normal"/><w:qFormat/>'
        '</w:style>'
        '</w:styles>'
    )


def build_settings_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<w:settings xmlns:w="{W_NS}">'
        '<w:zoom w:percent="100"/>'
        '<w:defaultTabStop w:val="720"/>'
        '<w:compat><w:compatSetting w:name="compatibilityMode" '
        'w:uri="http://schemas.microsoft.com/office/word/2013/wordml" w:val="15"/></w:compat>'
        '</w:settings>'
    )


def build_content_types_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/word/settings.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
        '</Types>'
    )


def build_root_rels_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="word/document.xml"/>'
        '</Relationships>'
    )


def build_doc_rels_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
        '<Relationship Id="rId2" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" '
        'Target="settings.xml"/>'
        '</Relationships>'
    )


def main() -> int:
    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    parts: List[Tuple[str, str]] = [
        ("[Content_Types].xml", build_content_types_xml()),
        ("_rels/.rels", build_root_rels_xml()),
        ("word/_rels/document.xml.rels", build_doc_rels_xml()),
        ("word/styles.xml", build_styles_xml()),
        ("word/settings.xml", build_settings_xml()),
        ("word/document.xml", build_document_xml()),
    ]
    for name, xml_str in parts:
        ET.fromstring(xml_str.encode("utf-8"))

    with zipfile.ZipFile(OUT_DOCX, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, xml_str in parts:
            zf.writestr(name, xml_str.encode("utf-8"))

    size_bytes = OUT_DOCX.stat().st_size
    with zipfile.ZipFile(OUT_DOCX, "r") as zf:
        for name in zf.namelist():
            ET.fromstring(zf.read(name))

    print(f"Generated and XML-validated: {OUT_DOCX} ({size_bytes} bytes, {len(parts)} XML parts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
