---
name: pytorch-engineering
description: >-
  Guides real PyTorch checkpoint inference, tensor validation, device handling,
  autograd management, model evaluation mode, numerical stability, and CPU/GPU
  compatibility in DermaVision AI. Use when modifying src/dermavision/models/,
  src/dermavision/inference/, src/dermavision/engine/, or PyTorch execution code.
---

# PyTorch Engineering

## Activation Description

Use when implementing, debugging, or reviewing PyTorch model loading, tensor preprocessing, forward/backward passes, autograd gradients, temperature scaling, device selection, or CPU/GPU execution in DermaVision AI.

## Purpose and Scope

Ensures deterministic, numerically stable, checkpoint-verified PyTorch inference and gradient computation across EfficientNet-B0 architectures (`baseline`, `cbam`, `transformer`, `hybrid`) on Windows CPU-only and CUDA environments without silently substituting random weights or altering trained artifacts.

## Repository-Specific Context

- **Model Factory & Backbones:** `src/dermavision/models/__init__.py`, `efficientnet.py` (`DermaVisionEfficientNet`), `cbam.py` (`CBAM`), `transformer.py` (`VisionTransformerBridge`), `gradcam.py` (`GradCAM`).
- **Feature Tensor Flow (`DermaVisionEfficientNet`):** `features` -> `(B, 1280, 7, 7)` -> `cbam` (`CBAM` or `nn.Identity`) -> `transformer` (`VisionTransformerBridge` restoring `(B, 1280, 7, 7)` or `nn.Identity`) -> `avgpool` -> `flatten(1)` -> `classifier` (`Dropout` + `Linear(1280, 7)`).
- **Inference & Checkpoint Verification:** `src/dermavision/inference/predictor.py` (`DermaVisionPredictor`), `src/dermavision/engine/checkpoint.py` (`verify_checkpoint_integrity`, `CANONICAL_CLASSES`, `ChampionOverwriteError`).
- **Active V16 Champion:** `efficientnet_b0`, `variant="baseline"`, `4,016,515` params, `temperature=1.0`, `224x224` ImageNet normalization (`mean=[0.485, 0.456, 0.406]`, `std=[0.229, 0.224, 0.225]`).
- **Environment:** Windows CPU-first host (`torch`, `torchvision`, `numpy`, `pillow`; `timm` and `scipy` are not guaranteed installed).

## Mandatory Engineering Rules

1. **Verified Checkpoint Loading:** Always load `.pt` weights via `verify_checkpoint_integrity(..., expected_classes=CANONICAL_CLASSES, device=device)`—never call raw `torch.load` without schema and class-order checks.
2. **Eval Mode & Grad Scoping:** Call `model.eval()` before inference and attribution. Wrap pure inference in `torch.inference_mode()` or `torch.no_grad()`; enable gradients strictly inside scoped attribution blocks using `torch.autograd.grad` (preferred over `.backward()` when targeting specific activations) and clear stale gradients cleanly.
3. **Tensor Validation & Stability:** Assert expected tensor rank `(B, 3, 224, 224)`, dtype (`float32`), and finite values (`torch.isfinite(logits).all()`). Guard temperature scaling (`T = max(float(temperature), 1e-6)`) and softmax probabilities (`sum == 1.0 ± 1e-3`, all values in `[0, 1]`).
4. **Device & CPU/GPU Parity:** Never hardcode `.cuda()`. Resolve devices explicitly (`cuda` only when `torch.cuda.is_available()`, else `cpu`), map checkpoints to the target device, and move input tensors onto the model's device before forward passes.
5. **Reproducibility:** Keep inference deterministic (no stochastic dropout in eval mode); seed isolated tests with `torch.manual_seed(...)` and `pretrained=False` for offline unit tests.
6. **Global Rules:** Strictly obey `AGENTS.md` baseline protection and canonical 7-class ordering (`akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc`).

## Implementation Workflow

1. Read `src/dermavision/inference/predictor.py`, `src/dermavision/models/efficientnet.py`, and `src/dermavision/engine/checkpoint.py` before modifying tensor paths.
2. Validate input tensor shape, dtype, normalization constants (`configs/data.yaml`), and device placement.
3. Confirm `model.eval()` and explicit gradient context (`torch.inference_mode()` for prediction; scoped `torch.enable_grad()` + `torch.autograd.grad` for XAI).
4. Handle non-finite logits, zero gradients, and unsupported module shapes explicitly with typed errors or structured status flags.
5. Verify on CPU with isolated temporary `pretrained=False` checkpoints in `tmp_path` without touching `artifacts/checkpoints/best_model.pt`.

## Prohibited Actions

- Never silently fall back from a failed `pretrained=True` download to untrained random weights (`DermaVisionEfficientNet` must raise `RuntimeError`).
- Never leave `retain_graph=True`, persistent hooks, or `model.train()` enabled during inference/XAI.
- Never load checkpoints from arbitrary untrusted paths or bypass `CANONICAL_CLASSES` validation.
- Never launch training or overwrite `artifacts/checkpoints/best_model.pt` without explicit user authorization.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_model.py tests/test_v17_inference_and_gradcam_smoke.py -v
.\.venv\Scripts\python.exe -m pytest tests/test_v17_security_and_champion.py -v
```

## Acceptance Criteria

- Checkpoint loads cleanly on CPU (and CUDA when available) via `verify_checkpoint_integrity`.
- Output probabilities are finite, bounded in `[0, 1]`, sum to `1.0 ± 1e-3`, and preserve canonical 7-class ordering.
- Zero hook leaks and zero lingering gradient tensors remain after inference or attribution runs.
- All targeted PyTorch and smoke tests pass offline without modifying protected checkpoints.

## Failure-Handling Procedure

1. If checkpoint verification fails (`CheckpointIntegrityError`), fail closed—never substitute another checkpoint or random weights.
2. If non-finite logits/gradients occur, log sanitized tensor shape/device diagnostics (no image dumps) and return a structured error state.
3. If host shell execution is unavailable, report `IMPLEMENTED_NOT_VALIDATED` and provide exact PowerShell validation commands.
