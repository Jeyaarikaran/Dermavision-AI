# DermaVision AI — Overleaf Compilation & Mentor Turnitin Verification Checklist

> **Integrity Classification:** Local proxy checks cannot replace an official institutional Turnitin run. Official **Turnitin Similarity (< 10%)** and **Turnitin AI Writing (< 10%)** status is **`PENDING MENTOR VERIFICATION`** until the Overleaf-compiled PDF is scanned by your mentor's Turnitin account.

---

## 1. Compile in Overleaf (3 Steps)

1. Open [Overleaf](https://www.overleaf.com/) → click **New Project** → **Upload Project**.
2. Upload **`docs/research_article/DermaVision_AI_Overleaf_IEEE.zip`**.
3. Confirm compiler settings (**Menu → Compiler: `pdfLaTeX`**; **Main document: `main.tex`**) and click **Recompile** → **Download PDF**.

### Included Files in the Overleaf Bundle
- `main.tex` — Pure research IEEEtran conference paper (`\documentclass[conference]{IEEEtran}`) freshly written from scratch covering architecture, dataset governance, 7-class metrics, confusion matrix, 3-model comparison, V16→V17 calibration & OOD reliability upgrades, real Grad-CAM++ outputs, limitations, and 15 verified IEEE references (6 figures, 9 tables).
- Synchronized Word copy (identical cleaned pure-research prose, 6 figures & 9 tables): `docs/research_article/updatedIEEE_final_verified.docx` (close `updatedIEEE.docx` in Word if you wish to replace it directly).
- `figures/fig1_pipeline.png` — Core EXIF-first inference & float32 Grad-CAM++ pipeline.
- `figures/fig2_system_architecture.png` — Deployed 3-layer full-stack architecture (Offline Governance + FastAPI/PyTorch + React/TypeScript).
- `figures/fig3_xai_comparison.png` — Legacy vs. DermaVision AI spatial restoration comparison.
- `figures/fig4_ece_calibration.png` — Held-out test ECE before vs. after temperature scaling ($T = 2.9500$).
- `figures/fig5_confusion_matrix.png` — Held-out $7 \times 7$ confusion matrix ($N = 3,741$).
- `figures/fig6_model_outputs.png` — Real live working-model Grad-CAM++ outputs across all 7 classes + honest `mel → nv` failure case (`ISIC_0033186`).

---

## 2. Recommended Author Review Before Sending to Mentor

Before asking your mentor to run Turnitin on the compiled Overleaf PDF:
1. **Verify Author Block (`main.tex` lines 24–49):** Check names, registration numbers, departments (`AI & DS`, `CSE`, `AI & ML`), and mentor titles (`Ms. Yashini P`, `Dr. Resmi R Nair`).
2. **Submit ONE Unified Team Paper Only:** Never upload 3 separate copies of the same manuscript under individual student names into a Turnitin repository — that triggers 70%–95% self-plagiarism against your own teammates.
3. **Human Final Polish:** Have Team 189 members read through Sections I–VI in Overleaf and make any personal phrasing refinements in their own words so the final submission fully reflects the team's authorship.

---

## 3. Official Turnitin Verification Protocol (For Mentor)

Ask your mentor to run **both** checks on the Overleaf-compiled PDF using standard IEEE conference settings:

| Turnitin Setting | Recommended Value | Why |
|---|---|---|
| **Submit papers to** | **No repository** *(for pre-check)* | Prevents your own draft from causing a 90%+ self-match at conference/journal submission |
| **Exclude bibliography** | **ON** | Standard IEEE references contain identical author/title/DOI strings |
| **Exclude quotes** | **ON** | Avoids flagging standard dataset names or mandatory research disclaimers |
| **Exclude small matches** | **ON (≤ 10 words)** *(if allowed by dept.)* | Filters routine technical terms like `"EfficientNet-B0"` or `"Expected Calibration Error"` |
| **Target Similarity Score** | **< 10%** | Required by project/conference rubric |
| **Target AI Writing Score** | **< 10%** *(or `*` below Turnitin reporting threshold)* | Turnitin flags AI writing separately on prose paragraphs |

### Verification Record (Complete After Mentor Provides Reports)
- **Turnitin Similarity Report Date:** `PENDING`
- **Overall Similarity Percentage:** `NOT VERIFIED (Pending Mentor Report)`
- **Highest Single-Source Match:** `NOT VERIFIED`
- **Turnitin AI Writing Percentage:** `NOT VERIFIED (Pending Mentor Report)`
- **Action if Any Highlight Appears (> 10%):** Inspect the exact highlighted sentences in the mentor's Turnitin PDF, rewrite ONLY those flagged passages directly in Overleaf in the team's own natural technical wording (never use synonym spinners or hidden characters), recompile, and re-verify.
