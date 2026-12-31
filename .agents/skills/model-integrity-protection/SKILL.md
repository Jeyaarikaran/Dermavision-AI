---
name: model-integrity-protection
description: >-
  Enforces strict cryptographic integrity and immutability of all 18 trusted V16
  baseline artifacts, best_model.pt, last_checkpoint.pt, configs, and manifests
  in DermaVision AI. Use before any checkpoint, registry, evaluation, training,
  or release-validation change.
---

# Model Integrity Protection

## Activation Description

Use whenever a task touches `artifacts/checkpoints/`, `backend/app/api/routes/registry.py`, `model_info.py`, `src/dermavision/engine/checkpoint.py`, `scripts/v17_verify_baseline.py`, `scripts/train_full.py`, `scripts/evaluate.py`, or any release gate in DermaVision AI.

## Purpose and Scope

Guarantees cryptographic preservation of the V16 champion baseline (`best_model.pt`, `last_checkpoint.pt`, historical training/evaluation artifacts, configs, and manifests) and prevents unauthorized checkpoint overwrite, hash tampering, model promotion, or unverified `torch.load` execution.

## Repository-Specific Context

- **Champion Checkpoint Identity:**
  - Path: `artifacts/checkpoints/best_model.pt` (`48,670,565` bytes)
  - Architecture: `efficientnet_b0`, `variant="baseline"`, `training_regime="full_finetune"`, `4,016,515` parameters, Epoch `6` of `13`, `temperature=1.0`
  - **Trusted Champion SHA-256:** `88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`
- **All 18 Trusted V16 Baseline Artifacts (`docs/v17/V17_BASELINE_SNAPSHOT.json` & `artifacts/backups/v16_baseline_backup/`):**
  1. `artifacts/checkpoints/best_model.pt` (`88273cdd...`)
  2. `artifacts/checkpoints/last_checkpoint.pt` (`88273cdd...`)
  3. `artifacts/training_history.json` (`44dc7f9d...`)
  4. `artifacts/evaluation_results.json` (`e23d309a...`)
  5. `artifacts/confusion_matrix.csv` (`f3ac130c...`)
  6. `configs/data.yaml` (`0d9fcc0e...`)
  7. `configs/model.yaml` (`2d95f059...`)
  8. `configs/train.yaml` (`9448fee6...`)
  9. `data/manifests/quarantined_records.csv` (`bd011cb0...`)
  10. `data/manifests/split_manifest.csv` (`16861b58...`)
  11. `data/manifests/split_manifest.json` (`7c1b3555...`)
  12. `data/manifests/test.csv` (`c2e1328f...`)
  13. `data/manifests/train.csv` (`b29e39f1...`)
  14. `data/manifests/unified_split_manifest.csv` (`3649e983...`)
  15. `data/manifests/unified_test.csv` (`20d96e28...`)
  16. `data/manifests/unified_train.csv` (`445ba95e...`)
  17. `data/manifests/unified_val.csv` (`c11499ff...`)
  18. `data/manifests/val.csv` (`949096a4...`)
- **Code Protections:** `src/dermavision/engine/checkpoint.py` (`ChampionOverwriteError`, `CheckpointIntegrityError`, `verify_checkpoint_integrity`, `compute_checkpoint_sha256`, `allow_champion_overwrite=False`), `backend/app/api/routes/registry.py` (V17.0 HTTP `403` activation containment lock), `scripts/v17_verify_baseline.py`.

## Mandatory Engineering Rules

1. **Zero Unauthorized Mutations:** Treat all 18 trusted baseline files and `artifacts/backups/v16_baseline_backup/` as strictly read-only unless the user explicitly authorizes a new training/promotion step in writing.
2. **Isolated Experiment Outputs:** Any authorized new training run or CLI test must write checkpoints exclusively under isolated directories (`artifacts/training_runs/<run_id>/checkpoints/` or `pytest`'s `tmp_path`) with `allow_champion_overwrite=False`.
3. **Mandatory Integrity Verification:** Every checkpoint loader (`predictor.py`, `model_info.py`, `registry.py`, `scripts/evaluate.py`, `src/dermavision/cli.py`) must verify checkpoints via `verify_checkpoint_integrity(..., expected_classes=CANONICAL_CLASSES)` and reject corrupted or class-mismatched files cleanly.
4. **CWD-Invariant Resolution:** Resolve `artifacts/checkpoints/best_model.pt` relative to `_PROJECT_ROOT = Path(__file__).resolve()...`, never bare relative strings that break when started outside repo root.
5. **Post-Change Verification:** After any release stabilization or backend/ML change, verify all `18/18` trusted baseline hashes via `scripts/v17_verify_baseline.py --run-checks`.

## Implementation Workflow

1. Confirm before editing whether the task touches checkpoint loading, registry metadata, or training CLI code.
2. Use temporary synthetic checkpoints in `tmp_path` (`pretrained=False`) for all unit, smoke, and API tests.
3. Preserve the HTTP `403` direct-activation lock in `backend/app/api/routes/registry.py` until an explicit post-V17 promotion workflow is authorized.
4. Run `scripts/v17_verify_baseline.py --run-checks` on the host and record the exact `18/18` hash match output.

## Prohibited Actions

- Never overwrite `artifacts/checkpoints/best_model.pt` or `artifacts/checkpoints/last_checkpoint.pt`.
- Never run `scripts/v17_verify_baseline.py --update-snapshot` to conceal hash drift on any of the 18 trusted files.
- Never regenerate `artifacts/training_history.json`, `artifacts/evaluation_results.json`, or `artifacts/confusion_matrix.csv` from unapproved runs.
- Never launch model training, promote a candidate checkpoint, or disable `ChampionOverwriteError` without explicit user authorization.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe scripts/v17_verify_baseline.py --run-checks
.\.venv\Scripts\python.exe -m pytest tests/test_v17_security_and_champion.py tests/test_v17_verification_scripts.py -v
```

## Acceptance Criteria

- `scripts/v17_verify_baseline.py --run-checks` reports `18/18` trusted baseline hashes matched (`mismatches: []`).
- `artifacts/checkpoints/best_model.pt` SHA-256 equals `88273cdd323d4830ff1b478dd6f5f6b9c3292607921e050bd8caf8cd1eb15428`.
- `test_champion_overwrite_protection` and `test_checkpoint_integrity_verification` pass without weakening assertions.

## Failure-Handling Procedure

1. If any of the 18 trusted hashes mismatches, **STOP IMMEDIATELY**—report `HOLD_VALIDATION_FAILED` with the exact differing path and SHA-256, and do not update `V17_BASELINE_SNAPSHOT.json`.
2. Restore only if explicitly instructed by the user from the verified copy in `artifacts/backups/v16_baseline_backup/`.
3. If host execution is blocked, inspect modified files to confirm zero writes to protected paths and report `IMPLEMENTED_NOT_VALIDATED`.
