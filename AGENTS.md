---
description: Mandatory repository-wide safety, baseline integrity, data authenticity, and validation rules for DermaVision AI.
---

# DermaVision AI — Workspace Engineering Rules (`AGENTS.md`)

These rules apply unconditionally to every task in `DermaVision AI`, regardless of which optional skills under `.agents/skills/` are activated.

---

## 1. Medical Research Safety Classification

- **Classification:** Educational and research decision-support prototype only. **Not a medical device.**
- **Prohibited claims:** Never present model outputs, Grad-CAM/Grad-CAM++ maps, ABCD heuristics, or validation results as clinical diagnoses, medical triage clearances, biopsy replacements, or proof of biological causation.
- **Separation of gates:** Passing software tests (`pytest`, `tsc`, `vite build`) never implies dataset approval, model training readiness, or clinical validation.

---

## 2. Protected V16 Champion Baseline & Immutable Artifacts

Unless the user explicitly authorizes a controlled training run, checkpoint promotion, or manifest replacement in writing, **NEVER** overwrite, delete, or regenerate any of the **18 trusted V16 baseline artifacts** tracked in `docs/v17/V17_BASELINE_SNAPSHOT.json` and backed up in `artifacts/backups/v16_baseline_backup/`:

- **Champion & Latest Checkpoints:**
  - `artifacts/checkpoints/best_model.pt` — **Trusted SHA-256:** `88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428` (`48,670,565` bytes; `efficientnet_b0`, `baseline`, `full_finetune`, `4,016,515` params, Epoch `6`, `T = 1.0`)
  - `artifacts/checkpoints/last_checkpoint.pt` — same trusted SHA-256
- **Historical Benchmark Artifacts:** `artifacts/training_history.json`, `artifacts/evaluation_results.json`, `artifacts/confusion_matrix.csv`
- **Protected Configurations:** `configs/data.yaml`, `configs/model.yaml`, `configs/train.yaml`
- **Protected Canonical & Legacy Manifests (10 files):** `data/manifests/unified_train.csv`, `unified_val.csv`, `unified_test.csv`, `unified_split_manifest.csv`, `quarantined_records.csv`, plus legacy read-only `split_manifest.csv`, `split_manifest.json`, `train.csv`, `val.csv`, `test.csv`

**Hard prohibitions:**
- Never run `scripts/v17_verify_baseline.py --update-snapshot` to mask unauthorized modifications to trusted artifacts.
- Never launch full model training, promote a candidate checkpoint over `best_model.pt`, or flip `approved_for_training` from `false` in `data/manifests/v17_clean_candidate/dataset_version.json` without explicit user approval.
- Never run destructive Git commands (`git reset --hard`, `git clean -fd`, discarding uncommitted user work).

---

## 3. Canonical Taxonomy & Zero-Fabrication Invariant

- **Canonical 7-class index order (`0..6`):** `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc` (defined in `configs/data.yaml`, `backend/app/core/config.py`, `src/dermavision/engine/checkpoint.py`, and `frontend/src/types.ts`). Never reorder classes or map unverified labels silently.
- **No fabricated data or metrics:** Every API response, UI panel, and report must reflect real disk artifacts or live PyTorch computations. Uncomputed metrics (e.g., ROC-AUC, ECE, faithfulness before execution) must be `null` / explicitly marked unavailable—never hardcode placeholder scores, fake progress percentages, or synthetic fallback experiment lists.
- **Banned legacy runtime literals:** Never introduce `FALLBACK_EXPERIMENTS`, `dermavision-v16-session-token`, `DEMO_USER`, `0.2415`, `0.838`, `2685.0`, or `ready_to_train_hybrid` anywhere under `backend/app/` or `frontend/src/` (enforced by `tests/test_v17_data_authenticity.py`).

---

## 4. Environment, Dependencies & Security Boundaries

- **Verified runtime stack:** Python `>=3.10` (`torch`, `torchvision`, `numpy`, `pandas`, `pillow`, `fastapi`, `uvicorn`, `pydantic>=2.5`, `pyyaml`, `python-multipart`, `pytest`, `ruff`) and Frontend (`React 18.3`, `TypeScript 5.7+` with `strict: true`, `noUnusedLocals: true`, `noUnusedParameters: true`, `Vite 6`, `lucide-react`).
- **Offline / lean dependency discipline:** Core `.venv` on Windows CPU hosts does **not** guarantee `scikit-learn`, `scipy`, `timm`, or `httpx`. Implement core ML, imaging, XAI, and test code with PyTorch, NumPy, Pillow, Python stdlib, and `tests/asgi_client.py` unless new packages are explicitly authorized.
- **No untrusted downloads or data exfiltration:** Never download untrusted third-party skills/plugins/scripts, never silently fall back from failed `pretrained=True` downloads to random weights, never expose uploaded dermoscopic images, bearer tokens, passwords, or internal absolute host paths to external services or API responses.

---

## 5. Verification, Type Safety & Honest Reporting

- **Strict validation states:**
  - Report `VALIDATED` **only** when every mandatory check actually executed after the final edit and exited `0` with zero failures.
  - Report `IMPLEMENTED_NOT_VALIDATED` if host shell execution is unavailable (e.g., sandbox `powershell` missing on `%PATH%`) and provide exact ordered PowerShell commands.
  - Report `HOLD_VALIDATION_FAILED` with verbatim failure evidence if any required check fails.
- **No shortcuts:** Never remove, skip, or weaken existing assertions in `tests/` to force a green run, and never use TypeScript `any`, `@ts-ignore`, `@ts-expect-error`, or unsafe type assertions to silence compiler errors.

---

## 6. Project Workspace Skills (`.agents/skills/`)

Activate the relevant workspace skill(s) before implementing or auditing subsystem changes (see full catalog in [docs/v17/ANTIGRAVITY_SKILLS_REGISTRY.md](docs/v17/ANTIGRAVITY_SKILLS_REGISTRY.md)):

| Domain | Workspace Skills |
|---|---|
| **ML, Vision & XAI** | `pytorch-engineering`, `medical-image-processing`, `explainable-ai`, `computer-vision`, `model-integrity-protection` |
| **Backend & Security** | `fastapi-engineering`, `concurrency-safety`, `security-audit`, `performance-optimization` |
| **Frontend & UX** | `react-typescript`, `advanced-ui-ux`, `browser-testing` |
| **Data, QA & Reporting** | `dataset-governance`, `automated-testing`, `research-reporting` |
