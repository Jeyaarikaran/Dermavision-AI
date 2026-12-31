---
name: performance-optimization
description: >-
  Guides CPU-first PyTorch inference efficiency, memory hygiene, measured
  latency instrumentation, configurable frontend/backend timeouts, bounded
  concurrency, cache correctness, and optional GPU acceleration in DermaVision AI.
  Use when optimizing inference, Grad-CAM, batch processing, or UI responsiveness.
---

# Performance Optimization

## Activation Description

Use when profiling or optimizing CPU/GPU inference latency, Grad-CAM/Grad-CAM++ execution, perturbation faithfulness cost, memory consumption, request timeouts, bounded concurrency, or caching in DermaVision AI.

## Purpose and Scope

Delivers predictable, memory-safe responsiveness on Windows CPU-only hosts (and CUDA GPUs when available) using measured timings and strictly validated caches—never sacrificing correctness or fabricating benchmarks.

## Repository-Specific Context

- **Hardware Reality:** Current Windows host runs CPU-only PyTorch (`torch` CPU wheel; `cuda_available: false`), while code must remain CUDA-ready when a GPU is present (`configs/train.yaml` `device: "auto"`).
- **Compute Hotspots:**
  - `DermaVisionPredictor.predict()` (`src/dermavision/inference/predictor.py`): `224x224` EfficientNet-B0 forward pass.
  - `GradCAM` (`src/dermavision/models/gradcam.py`): forward + gradient pass + Pillow bilinear resize + contour generation + PNG base64 encoding; optional perturbation faithfulness adds extra forward passes.
  - `backend/app/api/routes/batch_predict.py`: up to `16` images / `64 MB` total.
  - `backend/app/api/routes/dataset_explorer.py`: manifest DataFrame caching with `_manifest_signature()` mtime invalidation.
- **Timeout Constraint (`frontend/src/api/client.ts`):** Default `10000ms` timeout is safe for metadata endpoints but too short for heavy CPU Grad-CAM++ or perturbation faithfulness calls (`>=30000ms` configurable timeout recommended for XAI endpoints).

## Mandatory Engineering Rules

1. **Measure Before & After:** Always report only real wall-clock timings (`time.perf_counter()` -> `inference_ms`, `explain_ms`, `elapsed_seconds`) actually observed on hardware—never invent latency figures, speedup multipliers, or throughput claims.
2. **CPU-First Efficiency Without Accuracy Loss:**
   - Keep pure inference inside `torch.inference_mode()`.
   - Release model execution locks before pure-Python/Pillow PNG encoding when activations/heatmaps have been detached to NumPy.
   - Make expensive optional operations (such as perturbation faithfulness occlusion checks) explicitly **on-demand** rather than running unconditionally on every slider or tab click.
3. **Memory Discipline:** Enforce streaming upload caps (`15 MB` single, `64 MB` batch) and `MAX_IMAGE_PIXELS = 40_000_000`; avoid holding full-resolution intermediate NumPy float64 copies unnecessarily (prefer `float32` / `uint8`); cap any in-memory TTL/LRU cache entry count and byte footprint explicitly.
4. **Cache Correctness Over Speed:** Any inference or XAI cache MUST key on `(image_sha256, checkpoint_sha256, method, target_class, config_version)` with bounded size and TTL, never returning stale results after checkpoint swaps or different `target_class`/`method` queries.
5. **Configurable Endpoint Timeouts:** Allow per-request timeouts in `frontend/src/api/client.ts` (`>=30s` for `/api/v1/explain`, default `10s` for lightweight GETs) and ensure caller `AbortSignal` composes cleanly with timeouts.
6. **GPU Acceleration Readiness:** Automatically place tensors/models on `cuda` only when `torch.cuda.is_available()` without changing deterministic CPU behavior.

## Implementation Workflow

1. Identify the bottleneck (model forward/grad, Pillow resize/encode, disk CSV parsing, or frontend re-renders/timeouts) via direct timing logs or code inspection.
2. Check memory bounds, lock hold duration, and unnecessary re-computation (e.g., redundant `/explain` calls or unmemoized frontend transforms).
3. Implement clean optimizations using existing PyTorch/NumPy/Pillow/React primitives without adding heavy external dependencies.
4. Measure actual latency on the target host and verify numerical outputs remain within tolerance (`1e-5` logits / identical predicted class).

## Prohibited Actions

- Never fabricate latency metrics, FPS numbers, or VRAM/CPU benchmarks.
- Never sacrifice `verify_checkpoint_integrity`, upload magic-byte checks, or `model_lock` safety to shave milliseconds.
- Never cache across different checkpoints, target classes, or attribution methods, or retain unbounded uploaded image buffers in memory.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_inference_and_gradcam_smoke.py -v
cd frontend; npm run build; cd ..
```

## Acceptance Criteria

- Inference and Grad-CAM/Grad-CAM++ execute reliably within configured timeouts on CPU with bounded memory usage.
- Any cache returns identical verified payloads on hits and misses cleanly whenever image SHA-256, checkpoint SHA-256, method, or target class changes.
- Reported timings come strictly from executed measurements (or are marked `NOT_MEASURED` if sandbox execution is blocked).

## Failure-Handling Procedure

1. If an optimization alters numerical outputs unexpectedly or causes hook/memory leaks, revert immediately and profile step-by-step.
2. If CPU perturbation faithfulness approaches timeout, cap sample/step count cleanly and return explicit `"timed_out"` / partial status instead of hanging the worker thread.
3. If host profiling cannot run in the sandbox, state `NOT_MEASURED` clearly and supply exact host benchmark commands.
