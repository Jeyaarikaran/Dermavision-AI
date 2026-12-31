"""Generate Saveetha LMS-ready IEEE two-column A4 .pdf and .docx deliverables
for all 3 Team 189 students under docs/research_article/team189_lms/:
  - 212224220018-Miniproject-IEEE-Conf.pdf / .docx (Daniyel Antony Raj S D)
  - 212224040258-Miniproject-IEEE-Conf.pdf / .docx (Ragul K)
  - 212224240064-Miniproject-IEEE-Conf.pdf / .docx (Jeyaarikaran P)
"""

from __future__ import annotations

import html
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from generate_ieee_article_docx import (  # noqa: E402
    W_NS,
    _body_p,
    _bullet_p,
    _heading_roman,
    _heading_sub,
    _p,
    _run,
    _sect_break_p,
    _sect_pr,
    _table,
    build_content_types_xml,
    build_doc_rels_xml,
    build_root_rels_xml,
    build_settings_xml,
    build_styles_xml,
)
from generate_team189_ieee_pdfs import (  # noqa: E402
    SHARED_REFERENCES,
    TABLE1_ROWS,
    _count_pdf_pages,
    _find_browser,
)

OUT_DIR = PROJECT_ROOT / "docs" / "research_article" / "team189_lms"

PAPER_TITLE = (
    "Enhanced Skin Lesion Classification Using Attention-Enhanced Hybrid CNN-Transformer "
    "for Robust Skin Cancer Detection"
)

TEAM_MEMBERS: List[Dict[str, str]] = [
    {"reg_no": "212224220018", "name": "Daniyel Antony Raj S D", "mentor": "Ms. Yashini P"},
    {"reg_no": "212224040258", "name": "Ragul K", "mentor": "Ms. Yashini P"},
    {"reg_no": "212224240064", "name": "Jeyaarikaran P", "mentor": "Dr. Resmi R Nair"},
]

AUTHORS_LINE = "Ms. Yashini P, Dr. Resmi R Nair, Daniyel Antony Raj S D, Ragul K, Jeyaarikaran P"
AFFILIATION_LINE = "Saveetha Engineering College (Autonomous), Chennai, Tamil Nadu, India"

ABSTRACT_TEXT = (
    "Automated dermoscopic skin lesion analysis has achieved high benchmark accuracy, yet trustworthy skin cancer detection "
    "requires resolving dataset duplicate leakage, severe majority-class bias toward melanocytic nevi (nv), uncalibrated "
    "softmax overconfidence on unfamiliar uploads, and spatial misalignment in visual explanations. Grounded in IEEE skin-lesion "
    "XAI, Convolutional Block Attention Module (CBAM), and Vision Transformer literature, DermaVision AI implements a modular "
    "Attention-Enhanced Hybrid CNN-Transformer architecture (EfficientNet-B0 augmented with CBAM channel/spatial attention and "
    "a Transformer encoder) alongside four verified reliability safeguards across seven canonical classes (akiec, bcc, bkl, df, "
    "mel, nv, vasc). Evaluated on the protected 4,016,515-parameter EfficientNet-B0 baseline prior to candidate hybrid training, "
    "lesion-level perceptual-hash auditing isolates 579 duplicate or cross-split records from 24,895 HAM10000/ISIC 2019 images "
    "into a clean 24,316-image candidate split. A canonical EXIF-first preprocessor ensures identical 224x224 normalization and "
    "float32 Grad-CAM/Grad-CAM++ restoration with 0.0 logit diff across all 3,741 unrotated held-out test images. SHA-256-bound "
    "post-hoc temperature scaling (T = 2.9500) lowers held-out test expected calibration error (ECE) by 90.5% (0.1807 to 0.0172) "
    "while preserving 73.78% baseline accuracy (0.6271 macro-F1), and a six-state OOD abstention gate rejects 100% (14/14) of "
    "procedural non-skin controls while lifting accepted test accuracy to 83.22%. The prototype is strictly for research use."
)

KEYWORDS_TEXT = (
    "Skin cancer detection, hybrid CNN-Transformer, CBAM attention, EfficientNet-B0, Grad-CAM++, "
    "post-hoc temperature scaling, out-of-distribution abstention, dataset governance."
)

TABLE1_TEAM189_ROW = (
    "DermaVision AI (Team 189)",
    "Governed & calibrated XAI system",
    "Deduplicated splits + EXIF float32 XAI + T-scaled OOD gate",
    "ECE 0.1807->0.0172; 100% non-skin reject; 0.0 EXIF diff",
    "Clinical camera training awaits PAD-UFES-20 dataset",
)

TABLE2_ROWS: List[Tuple[str, str]] = [
    ("Unified Corpus / Clean Candidate Split", "24,895 -> 24,316 (579 excluded)"),
    ("Baseline Test Overall Accuracy (N = 3,741)", "73.78%"),
    ("Baseline Balanced Accuracy / Macro-F1", "64.79% / 0.6271"),
    ("Baseline mel / bcc / nv F1-Score", "0.4471 / 0.7827 / 0.8624"),
    ("Test nv Prediction Rate vs True Share", "59.66% vs 51.62%"),
    ("Unrotated Test-Set Parity Diff (N = 3,741)", "0.0 max logit / prob diff"),
    ("Validation-Fitted Temperature T (N_val = 3,731)", "2.950044"),
    ("Validation ECE (Uncalibrated -> Scaled)", "0.1672 -> 0.0190"),
    ("Held-Out Test ECE (Uncalibrated -> Scaled)", "0.1807 -> 0.0172"),
    ("Test Accuracy: Unfiltered -> Accepted (2,711)", "73.27% -> 83.22% (27.53% abstained)"),
    ("Out-of-Taxonomy SCC Abstention (21/30)", "70.00%"),
    ("Procedural Non-Skin Control Rejection (14/14)", "100.00%"),
]


def _render_lms_html() -> str:
    t1_rows = list(TABLE1_ROWS) + [TABLE1_TEAM189_ROW]
    t1_body = "\n".join(
        f'<tr class="{"ours" if i == len(t1_rows) - 1 else ""}">'
        + "".join(f"<td>{html.escape(c)}</td>" for c in row)
        + "</tr>"
        for i, row in enumerate(t1_rows)
    )
    t2_body = "\n".join(
        f'<tr><td>{html.escape(m)}</td><td class="num">{html.escape(v)}</td></tr>'
        for m, v in TABLE2_ROWS
    )
    refs_html = "\n".join(
        f'<p class="ref"><span class="refnum">{html.escape(num)}</span> {html.escape(txt)}</p>'
        for num, txt in SHARED_REFERENCES
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{html.escape(PAPER_TITLE)}</title>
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
    margin-bottom: 9pt;
  }}
  h1.paper-title {{
    font-size: 19.5pt;
    font-weight: normal;
    line-height: 1.15;
    margin: 0 0 8pt 0;
  }}
  .authors-block {{
    font-size: 9.5pt;
    line-height: 1.28;
    margin: 0 auto 4pt auto;
  }}
  .authors-names {{
    font-size: 10.5pt;
    margin-bottom: 2pt;
  }}
  .authors-meta {{
    font-style: italic;
  }}
  .two-col {{
    column-count: 2;
    column-gap: 5.08mm;
    font-size: 9.4pt;
    line-height: 1.22;
    text-align: justify;
  }}
  .abstract-p, .keywords-p {{
    font-size: 8.7pt;
    line-height: 1.18;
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
    margin: 9pt 0 4.5pt 0;
    break-after: avoid;
  }}
  h3.sub-head {{
    font-size: 9.4pt;
    font-weight: normal;
    font-style: italic;
    text-align: left;
    margin: 6pt 0 2.5pt 0;
    break-after: avoid;
  }}
  p.first {{ margin: 0 0 4.5pt 0; text-indent: 0; }}
  p.body {{ margin: 0 0 4.5pt 0; text-indent: 12pt; }}
  .span-table-wrap {{
    column-span: all;
    margin: 7pt 0 8pt 0;
    break-inside: avoid;
  }}
  .col-table-wrap {{
    margin: 6pt 0 7pt 0;
    break-inside: avoid;
  }}
  .tbl-caption {{
    font-size: 7.7pt;
    font-variant: small-caps;
    text-align: center;
    margin: 0 0 3pt 0;
  }}
  table.ieee-tbl {{
    width: 100%;
    border-collapse: collapse;
    font-size: 7.3pt;
    line-height: 1.14;
    text-align: left;
  }}
  table.ieee-tbl th, table.ieee-tbl td {{
    padding: 2.3pt 4pt;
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
    font-size: 7.7pt;
    line-height: 1.16;
    margin: 0 0 2.8pt 0;
    padding-left: 16pt;
    text-indent: -16pt;
    text-align: justify;
  }}
  .refnum {{ display: inline-block; min-width: 14pt; }}
</style>
</head>
<body>
  <div class="header-block">
    <h1 class="paper-title">{html.escape(PAPER_TITLE)}</h1>
    <div class="authors-block">
      <div class="authors-names">{html.escape(AUTHORS_LINE)}</div>
      <div class="authors-meta">Team No: 189 &bull; {html.escape(AFFILIATION_LINE)}</div>
      <div>Mentors: Ms. Yashini P (Assistant Professor), Dr. Resmi R Nair (Professor)</div>
      <div>Members: Daniyel Antony Raj S D (212224220018), Ragul K (212224040258), Jeyaarikaran P (212224240064)</div>
    </div>
  </div>

  <div class="two-col">
    <p class="abstract-p"><span class="lead-italic">Abstract&mdash;</span>{html.escape(ABSTRACT_TEXT)}</p>
    <p class="keywords-p"><span class="lead-italic">Index Terms&mdash;</span>{html.escape(KEYWORDS_TEXT)}</p>

    <h2 class="sec-head">I. Introduction</h2>
    <p class="first">Cutaneous cancers including malignant melanoma (mel) and basal cell carcinoma (bcc), alongside precancerous actinic keratoses/intraepithelial carcinoma (akiec), require timely morphological assessment prior to specialist excision and histopathological biopsy [1], [2]. Standardized digital dermoscopy captures subsurface pigment networks and vascular patterns across seven diagnostic categories including benign keratosis-like lesions (bkl), dermatofibroma (df), melanocytic nevus (nv), and vascular lesions (vasc) [2], [3]. Deep convolutional neural networks (CNNs) such as Inception-v3 and compound-scaled EfficientNet-B0 architectures have achieved competitive multi-class accuracy while enabling lightweight CPU/GPU inference [1], [4], [5].</p>
    <p class="body">However, our Phase 0 reliability audit of a protected EfficientNet-B0 baseline model (4,016,515 parameters) across 24,895 unified HAM10000 and ISIC 2019 dermoscopic images exposed four systemic failure modes: (1) Majority-Class Skew, where nv forms 51.71% (9,010/17,423) of training records versus 167 df and 177 vasc samples, driving 59.66% nv test predictions and misclassifying 300/679 melanomas (44.18%) and 93/395 bkl lesions as benign nevi; (2) Overfitting and Uncalibrated Confidence, with validation macro-F1 peaking early at epoch 6 (0.6275) while validation loss rose from 0.8007 to 1.5211 by epoch 13 and raw test ECE reached 0.1807 at T = 1.0; (3) Missing OOD Abstention, assigning 73.84% mean confidence to procedural non-skin controls (78.57% nv) and 77.17% to quarantined SCC lesions; and (4) EXIF and XAI spatial drift across CLI, API, and UI views.</p>
    <p class="body">DermaVision AI addresses these four weaknesses without modifying protected baseline weights or making clinical claims by uniting deterministic dataset deduplication (24,895 to 24,316 records), canonical EXIF-first preprocessing with float32 Grad-CAM++ restoration, SHA-256-bound validation temperature scaling (T = 2.9500), and a six-state OOD/clinical abstention gate.</p>

    <h2 class="sec-head">II. Related Work</h2>
    <h3 class="sub-head">A. Deep Learning for Dermoscopic Lesion Classification</h3>
    <p class="first">Esteva et al. [1] trained Inception-v3 on 129,450 images and matched 21 board-certified dermatologists. Tschandl et al. [2] curated HAM10000 (10,015 dermoscopic images across seven classes with &gt;50% histopathology), while Combalia et al. [3] released BCN20000 for ISIC 2019 covering challenging acral and mucosal lesions. Tan and Le [4] introduced EfficientNet compound scaling for compact accuracy, and Nigar et al. [5] combined ResNet-18 with LIME explainability in IEEE Access across eight ISIC 2019 classes (94.47% accuracy). To jointly model local lesion borders and global structural context, Woo et al. [13] proposed CBAM channel/spatial attention and Dosovitskiy et al. [14] introduced Vision Transformer (ViT) self-attention. DermaVision AI implements modular CBAM and Transformer blocks alongside its verified EfficientNet-B0 baseline model factory prior to clean-candidate hybrid training.</p>

    <h3 class="sub-head">B. Dataset Governance, Duplicate Leakage, and Confounding Artifacts</h3>
    <p class="first">Cassidy et al. [6] audited ISIC 2016&ndash;2020 archives, exposing pervasive cross-split duplicates inflating benchmark metrics and establishing cleaned splits (~0.80 AUC). Winkler et al. [7] proved that CNN melanoma classifiers exploit surgical skin markings, elevating false positives when ink lines appear on benign lesions. DermaVision AI counters both with automated lesion-level Gatekeeper checks and border-attention saliency telemetry.</p>

    <h3 class="sub-head">C. Explainable AI and Spatial Attribution Integrity</h3>
    <p class="first">Selvaraju et al. [8] introduced Grad-CAM and Chattopadhay et al. [9] generalized it via Grad-CAM++ using positive higher-order derivatives for tighter localization. Unlike pipelines that upscale uint8-quantized heatmaps or crop displays, DermaVision AI performs 32-bit floating-point bilinear restoration onto post-EXIF image coordinates with scoped PyTorch hook cleanup.</p>

    <h3 class="sub-head">D. Confidence Calibration, OOD Energy Scoring, and Domain Shift</h3>
    <p class="first">Guo et al. [10] showed that post-hoc temperature scaling substantially cuts ECE without changing top-1 accuracy. Liu et al. [11] proposed Helmholtz free-energy scoring over logits for OOD separation. Pacheco et al. [12] released PAD-UFES-20 (2,298 clinical smartphone photos + metadata), demonstrating why dermoscopy-only networks require clinical training data or OOD abstention on macroscopic camera photos.</p>

    <div class="span-table-wrap">
      <div class="tbl-caption">TABLE I<br/>Comparative Synthesis of Representative Dermoscopic AI, Governance, XAI, and Calibration Literature</div>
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

    <h3 class="sub-head">E. Research Gaps Addressed</h3>
    <p class="first">As shown in Table I, prior studies typically address backbone architecture [1], [4], dataset deduplication [6], XAI [5], [8], [9], or calibration/OOD [10], [11] separately. DermaVision AI integrates all four into one reproducible PyTorch, FastAPI, and TypeScript research system.</p>

    <h2 class="sec-head">III. System Overview and Verified Baseline Findings</h2>
    <h3 class="sub-head">A. Architecture, Governance, Calibration, and OOD Evaluation</h3>
    <p class="first">DermaVision AI implements a configurable PyTorch model factory spanning the verified EfficientNet-B0 baseline (4,016,515 parameters; SHA-256 prefix 88273cdd323d4830) and experimental CBAM + Transformer hybrid variants [13], [14] over seven canonical classes (akiec=0 through vasc=6), keeping all 18 baseline files cryptographically protected. While candidate hybrid training awaits explicit dataset approval, automated perceptual-hash auditing excluded 579 duplicate or leaky records from 24,895 entries to form a clean 24,316-image candidate split. Shared EXIF-first loading achieved 0.0 max logit and probability diff across all 3,741 unrotated test images and &le;0.0001 CLI-API parity.</p>
    <p class="body">Fitted strictly on the 3,731-image validation split, SHA-256-bound temperature scaling (T = 2.950044) cut held-out test ECE by 90.5% (0.1807 to 0.0172), while the six-state abstention gate lifted accepted dermoscopy accuracy from 73.27% to 83.22% (27.53% abstained) and rejected 100% (14/14) of procedural non-skin controls plus 70.0% (21/30) of quarantined SCC cases.</p>

    <div class="col-table-wrap">
      <div class="tbl-caption">TABLE II<br/>Verified Empirical Baseline, Parity, Calibration, and OOD Metrics</div>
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

    <h3 class="sub-head">B. Clinical Safety Classification and Limitations</h3>
    <p class="first">DermaVision AI is strictly an educational and research decision-support prototype and is not a medical device. Grad-CAM/Grad-CAM++ overlays reflect correlated image features rather than histopathological causation. External clinical/smartphone photo classification remains out-of-domain until labeled clinical cohorts such as PAD-UFES-20 [12] are incorporated under explicit dataset approval.</p>

    <h2 class="sec-head">References</h2>
    {refs_html}
  </div>
</body>
</html>
"""


def _build_lms_document_xml() -> str:
    elements: List[str] = []
    elements.append(
        _p(
            [_run(PAPER_TITLE, size_pt=19.5, bold=False)],
            align="center",
            space_before=40,
            space_after=120,
            line=250,
        )
    )
    elements.append(
        _p(
            [_run(AUTHORS_LINE, size_pt=10.5, bold=False)],
            align="center",
            space_before=0,
            space_after=35,
        )
    )
    elements.append(
        _p(
            [_run(f"Team No: 189  |  {AFFILIATION_LINE}", size_pt=9.5, italic=True)],
            align="center",
            space_before=0,
            space_after=25,
        )
    )
    elements.append(
        _p(
            [
                _run(
                    "Mentors: Ms. Yashini P (Assistant Professor), Dr. Resmi R Nair (Professor)\n"
                    "Members: Daniyel Antony Raj S D (212224220018), Ragul K (212224040258), Jeyaarikaran P (212224240064)",
                    size_pt=8.8,
                )
            ],
            align="center",
            space_before=0,
            space_after=130,
        )
    )

    elements.append(_sect_break_p(cols=1))

    elements.append(
        _p(
            [
                _run("Abstract\u2014", size_pt=9.0, bold=True, italic=True),
                _run(ABSTRACT_TEXT, size_pt=9.0, bold=True),
            ],
            align="both",
            space_before=0,
            space_after=80,
            line=216,
        )
    )
    elements.append(
        _p(
            [
                _run("Index Terms\u2014", size_pt=9.0, bold=True, italic=True),
                _run(KEYWORDS_TEXT, size_pt=9.0, bold=True),
            ],
            align="both",
            space_before=0,
            space_after=120,
            line=216,
        )
    )

    elements.append(_heading_roman("I. Introduction"))
    elements.append(
        _body_p(
            [
                _run(
                    "Cutaneous cancers including malignant melanoma (mel) and basal cell carcinoma (bcc), alongside "
                    "precancerous actinic keratoses/intraepithelial carcinoma (akiec), require timely morphological "
                    "assessment prior to specialist excision and histopathological biopsy [1], [2]. Standardized digital "
                    "dermoscopy captures subsurface pigment networks and vascular patterns across seven diagnostic "
                    "categories including benign keratosis-like lesions (bkl), dermatofibroma (df), melanocytic nevus (nv), "
                    "and vascular lesions (vasc) [2], [3]. Deep convolutional neural networks (CNNs) such as Inception-v3 "
                    "and compound-scaled EfficientNet-B0 architectures have achieved competitive multi-class accuracy while "
                    "enabling lightweight CPU/GPU inference [1], [4], [5].",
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
                    "However, our Phase 0 reliability audit of a protected EfficientNet-B0 baseline model (4,016,515 "
                    "parameters) across 24,895 unified HAM10000 and ISIC 2019 dermoscopic images exposed four systemic "
                    "failure modes: (1) Majority-Class Skew, where nv forms 51.71% (9,010/17,423) of training records versus "
                    "167 df and 177 vasc samples, driving 59.66% nv test predictions and misclassifying 300/679 melanomas "
                    "(44.18%) and 93/395 bkl lesions as benign nevi; (2) Overfitting and Uncalibrated Confidence, with "
                    "validation macro-F1 peaking early at epoch 6 (0.6275) while validation loss rose from 0.8007 to 1.5211 "
                    "by epoch 13 and raw test ECE reached 0.1807 at T = 1.0; (3) Missing OOD Abstention, assigning 73.84% "
                    "mean confidence to procedural non-skin controls (78.57% nv) and 77.17% to quarantined SCC lesions; and "
                    "(4) EXIF and XAI spatial drift across CLI, API, and UI views.",
                    size_pt=10.0,
                )
            ]
        )
    )
    elements.append(
        _body_p(
            [
                _run(
                    "DermaVision AI addresses these four weaknesses without modifying protected baseline weights or making "
                    "clinical claims by uniting deterministic dataset deduplication (24,895 to 24,316 records), canonical "
                    "EXIF-first preprocessing with float32 Grad-CAM++ restoration, SHA-256-bound validation temperature "
                    "scaling (T = 2.9500), and a six-state OOD/clinical abstention gate.",
                    size_pt=10.0,
                )
            ]
        )
    )

    elements.append(_heading_roman("II. Related Work"))
    elements.append(_heading_sub("A. Deep Learning for Dermoscopic Lesion Classification"))
    elements.append(
        _body_p(
            [
                _run(
                    "Esteva et al. [1] trained Inception-v3 on 129,450 images and matched 21 board-certified dermatologists. "
                    "Tschandl et al. [2] curated HAM10000 (10,015 dermoscopic images across seven classes with >50% "
                    "histopathology), while Combalia et al. [3] released BCN20000 for ISIC 2019 covering challenging acral "
                    "and mucosal lesions. Tan and Le [4] introduced EfficientNet compound scaling for compact accuracy, and "
                    "Nigar et al. [5] combined ResNet-18 with LIME explainability in IEEE Access across eight ISIC 2019 "
                    "classes (94.47% accuracy). To jointly model local lesion borders and global structural context, Woo et al. "
                    "[13] proposed CBAM channel/spatial attention and Dosovitskiy et al. [14] introduced Vision Transformer "
                    "(ViT) self-attention. DermaVision AI implements modular CBAM and Transformer blocks alongside its verified "
                    "EfficientNet-B0 baseline model factory prior to clean-candidate hybrid training.",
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
                    "Cassidy et al. [6] audited ISIC 2016-2020 archives, exposing pervasive cross-split duplicates inflating "
                    "benchmark metrics and establishing cleaned splits (~0.80 AUC). Winkler et al. [7] proved that CNN "
                    "melanoma classifiers exploit surgical skin markings, elevating false positives when ink lines appear on "
                    "benign lesions. DermaVision AI counters both with automated lesion-level Gatekeeper checks and "
                    "border-attention saliency telemetry.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )
    elements.append(_heading_sub("C. Explainable AI and Spatial Attribution Integrity"))
    elements.append(
        _body_p(
            [
                _run(
                    "Selvaraju et al. [8] introduced Grad-CAM and Chattopadhay et al. [9] generalized it via Grad-CAM++ "
                    "using positive higher-order derivatives for tighter localization. Unlike pipelines that upscale "
                    "uint8-quantized heatmaps or crop displays, DermaVision AI performs 32-bit floating-point bilinear "
                    "restoration onto post-EXIF image coordinates with scoped PyTorch hook cleanup.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )
    elements.append(_heading_sub("D. Confidence Calibration, OOD Energy Scoring, and Domain Shift"))
    elements.append(
        _body_p(
            [
                _run(
                    "Guo et al. [10] showed that post-hoc temperature scaling substantially cuts ECE without changing top-1 "
                    "accuracy. Liu et al. [11] proposed Helmholtz free-energy scoring over logits for OOD separation. Pacheco "
                    "et al. [12] released PAD-UFES-20 (2,298 clinical smartphone photos + metadata), demonstrating why "
                    "dermoscopy-only networks require clinical training data or OOD abstention on macroscopic camera photos.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(_sect_break_p(cols=2))
    elements.append(
        _p(
            [
                _run(
                    "TABLE I: COMPARATIVE SYNTHESIS OF DERMOSCOPIC AI, GOVERNANCE, XAI, AND CALIBRATION LITERATURE",
                    size_pt=8.2,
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
    elements.append(
        _table(
            headers=["Study / Reference", "Primary Focus", "Core Methodology", "Reported Strength", "Gap Addressed by DermaVision AI"],
            rows=list(TABLE1_ROWS) + [TABLE1_TEAM189_ROW],
            col_widths=[1750, 1550, 2350, 2350, 2282],
            font_size=7.4,
        )
    )
    elements.append(_p([_run("", size_pt=5.0)], space_before=0, space_after=50))
    elements.append(_sect_break_p(cols=1))

    elements.append(_heading_sub("E. Research Gaps Addressed"))
    elements.append(
        _body_p(
            [
                _run(
                    "As shown in Table I, prior studies typically address backbone architecture [1], [4], dataset deduplication "
                    "[6], XAI [5], [8], [9], or calibration/OOD [10], [11] separately. DermaVision AI integrates all four into "
                    "one reproducible PyTorch, FastAPI, and TypeScript research system.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(_heading_roman("III. System Overview and Verified Baseline Findings"))
    elements.append(_heading_sub("A. Architecture, Governance, Calibration, and OOD Evaluation"))
    elements.append(
        _body_p(
            [
                _run(
                    "DermaVision AI implements a configurable PyTorch model factory spanning the verified EfficientNet-B0 "
                    "baseline (4,016,515 parameters; SHA-256 prefix 88273cdd323d4830) and experimental CBAM + Transformer "
                    "hybrid variants [13], [14] over seven canonical classes (akiec=0 through vasc=6), keeping all 18 "
                    "baseline files cryptographically protected. While candidate hybrid training awaits explicit dataset "
                    "approval, automated perceptual-hash auditing excluded 579 duplicate or leaky records from 24,895 "
                    "entries to form a clean 24,316-image candidate split. Shared EXIF-first loading achieved 0.0 max logit "
                    "and probability diff across all 3,741 unrotated test images and <= 0.0001 CLI-API parity.",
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
                    "Fitted strictly on the 3,731-image validation split, SHA-256-bound temperature scaling (T = 2.950044) cut "
                    "held-out test ECE by 90.5% (0.1807 to 0.0172), while the six-state abstention gate lifted accepted "
                    "dermoscopy accuracy from 73.27% to 83.22% (27.53% abstained) and rejected 100% (14/14) of procedural "
                    "non-skin controls plus 70.0% (21/30) of quarantined SCC cases.",
                    size_pt=10.0,
                )
            ]
        )
    )
    elements.append(
        _p(
            [
                _run(
                    "TABLE II: VERIFIED EMPIRICAL BASELINE, PARITY, CALIBRATION, AND OOD METRICS",
                    size_pt=8.0,
                    small_caps=True,
                    bold=True,
                )
            ],
            align="center",
            space_before=70,
            space_after=45,
            keep_next=True,
        )
    )
    elements.append(
        _table(
            headers=["Evaluation Metric / Partition", "Observed Value"],
            rows=TABLE2_ROWS,
            col_widths=[3400, 1597],
            font_size=7.4,
            align_cols=["left", "right"],
        )
    )
    elements.append(_p([_run("", size_pt=4.0)], space_before=0, space_after=40))

    elements.append(_heading_sub("B. Clinical Safety Classification and Limitations"))
    elements.append(
        _body_p(
            [
                _run(
                    "DermaVision AI is strictly an educational and research decision-support prototype and is not a medical "
                    "device. Grad-CAM/Grad-CAM++ overlays reflect correlated image features rather than histopathological "
                    "causation. External clinical/smartphone photo classification remains out-of-domain until labeled "
                    "clinical cohorts such as PAD-UFES-20 [12] are incorporated under explicit dataset approval.",
                    size_pt=10.0,
                )
            ],
            indent=False,
        )
    )

    elements.append(_heading_roman("References"))
    for num, txt in SHARED_REFERENCES:
        elements.append(
            _p(
                [_run(f"{num} {txt}", size_pt=8.0)],
                align="both",
                space_before=0,
                space_after=42,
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


def _write_docx(out_path: Path) -> int:
    parts: List[Tuple[str, str]] = [
        ("[Content_Types].xml", build_content_types_xml()),
        ("_rels/.rels", build_root_rels_xml()),
        ("word/_rels/document.xml.rels", build_doc_rels_xml()),
        ("word/styles.xml", build_styles_xml()),
        ("word/settings.xml", build_settings_xml()),
        ("word/document.xml", _build_lms_document_xml()),
    ]
    for _, xml_str in parts:
        ET.fromstring(xml_str.encode("utf-8"))
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, xml_str in parts:
            zf.writestr(name, xml_str.encode("utf-8"))
    with zipfile.ZipFile(out_path, "r") as zf:
        for name in zf.namelist():
            ET.fromstring(zf.read(name))
    return out_path.stat().st_size


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    browser = _find_browser()
    html_src = _render_lms_html()

    for m in TEAM_MEMBERS:
        reg_no = m["reg_no"]
        stem = f"{reg_no}-Miniproject-IEEE-Conf"
        tmp_html = OUT_DIR / f"_tmp_{stem}.html"
        pdf_path = OUT_DIR / f"{stem}.pdf"
        docx_path = OUT_DIR / f"{stem}.docx"

        tmp_html.write_text(html_src, encoding="utf-8")
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            tmp_html.resolve().as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if tmp_html.exists():
            tmp_html.unlink()
        if proc.returncode != 0 or not pdf_path.is_file():
            raise RuntimeError(f"PDF render failed for {stem}: exit={proc.returncode}, stderr={proc.stderr}")

        pdf_bytes = pdf_path.read_bytes()
        if not pdf_bytes.startswith(b"%PDF-") or len(pdf_bytes) < 20_000:
            raise RuntimeError(f"Invalid PDF size/header for {pdf_path}: {len(pdf_bytes)} bytes")
        pages = _count_pdf_pages(pdf_bytes)

        docx_bytes = _write_docx(docx_path)
        print(f"[OK] {stem}.pdf ({len(pdf_bytes)} bytes, {pages} pages) | {stem}.docx ({docx_bytes} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
