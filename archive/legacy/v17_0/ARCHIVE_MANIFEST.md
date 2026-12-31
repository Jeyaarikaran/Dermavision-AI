# V17.0 Legacy Archive Manifest

> **Archived Date:** 2026-12-02  
> **Policy:** Original source/artifact history preserved under `archive/legacy/v17_0/`; active runtime paths no longer invoke or read these files.

| Original Path | Archived Copy | Reason Archived | Replacement / Active Source |
|---|---|---|---|
| `scripts/init_checkpoint.py` | `archive/legacy/v17_0/init_checkpoint.py` | Unreferenced script with fallback saving untrained weights + hardcoded metrics (`0.85`/`0.87`, `T=1.18`) over `best_model.pt`. Active path replaced with a `RuntimeError` guard. | `scripts/train_full.py` (run-isolated under `artifacts/training_runs/`) |
| `artifacts/reports/metrics.json` | `archive/legacy/v17_0/v15_collapsed_metrics.json` | Collapsed pre-V16 evaluation (`0.11` accuracy, `1,509` test samples) previously used as fallback by `experiments.py`. Disconnected from all active API routes; original file left intact for audit traceability. | `artifacts/evaluation_results.json` |
