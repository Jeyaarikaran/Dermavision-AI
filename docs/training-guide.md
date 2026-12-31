# DermaVision AI — PyTorch Model Training Guide

> **⚠️ Historical V15 Reference Notice:** For canonical V16/V17.0 unified full fine-tuning (`scripts/train_full.py` -> isolated `artifacts/training_runs/<experiment_id>` protecting V16 `best_model.pt`), inspect [`scripts/train_full.py`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/scripts/train_full.py) and [`STATE.md`](file:///c:/IMPLEMENTAION%20LEVEL%20OF%20WORK/Dermavision%20AI/STATE.md). Legacy `--variant hybrid` in this guide has known V17 architecture blockers deferred until V17.2/V17.3.

> **Document Version:** 1.0.0  
> **Target Framework:** PyTorch 2.0+ (Torchvision, AMP FP16)  
> **Entry Point:** `dermavision train` / `python -m dermavision.cli train`

---

## 1. Quick Start Commands

### Step 1: Pre-Validate Data & Generate Split Manifests
```bash
python -m dermavision.cli prepare-data
```
Generates `train.csv`, `val.csv`, and `test.csv` in `data/manifests/` with zero lesion leakage.

### Step 2: Train Model
```bash
# Train default hybrid variant (EfficientNet-B0 + CBAM + Transformer)
python -m dermavision.cli train --variant hybrid --epochs 30

# Train baseline EfficientNet-B0
python -m dermavision.cli train --variant baseline --epochs 30

# Resume from previous checkpoint
python -m dermavision.cli train --resume artifacts/checkpoints/last_checkpoint.pt
```

### Step 3: Evaluate on Held-Out Test Split
```bash
python -m dermavision.cli evaluate --checkpoint artifacts/checkpoints/best_model.pt
```

---

## 2. Configuration Settings

Training hyperparameters are controlled via `configs/train.yaml`:

```yaml
training:
  experiment_name: "efficientnet_b0_hybrid"
  seed: 42
  mixed_precision: true       # Automatic Mixed Precision (AMP FP16) on CUDA

optimization:
  batch_size: 32
  num_workers: 2
  epochs: 30
  optimizer: "adamw"
  learning_rate: 1.0e-4
  weight_decay: 1.0e-2
  gradient_clip_val: 1.0     # L2 gradient clipping norm

loss:
  criterion: "cross_entropy"  # Options: cross_entropy, focal_loss
  use_class_weights: true     # Balanced inverse-frequency weighting from train.csv

scheduler:
  type: "cosine_annealing"
  t_max: 30
  eta_min: 1.0e-6

early_stopping:
  enabled: true
  monitor: "val_macro_f1"     # Halts if validation Macro-F1 does not improve
  patience: 5
  min_delta: 0.001

checkpointing:
  save_dir: "artifacts/checkpoints"
  save_top_k: 1
```

---

## 3. Checkpoint Artifacts & Recovery

Each training run serializes checkpoints into `artifacts/checkpoints/`:
- **`best_model.pt`**: Top-performing model weights evaluated on `val_macro_f1`.
- **`last_checkpoint.pt`**: State dictionary at the latest completed epoch for resumption.

Every `.pt` file contains:
- `model_state_dict`
- `optimizer_state_dict`
- `epoch`
- `best_val_macro_f1`
- `arch_variant`
- `class_to_idx` (`0: akiec` ... `6: vasc`)
- `temperature` (calibrated scaling factor)
- `preprocessing_config` (`input_size: [224, 224]`, `mean`, `std`)

