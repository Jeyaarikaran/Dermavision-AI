---
name: concurrency-safety
description: >-
  Enforces shared PyTorch model execution locks, thread synchronization, scoped
  hook cleanup, per-request isolation, bounded queues, cancellation safety, and
  deadlock prevention in DermaVision AI. Use when modifying inference_service.py,
  explain_service.py, gradcam.py, batch_predict.py, or async concurrency code.
---

# Concurrency Safety

## Activation Description

Use when modifying concurrent FastAPI endpoints, `run_in_threadpool` workers, shared `DermaVisionPredictor` singletons, PyTorch hook lifecycles, caching layers, or bounded concurrency controls in DermaVision AI.

## Purpose and Scope

Prevents race conditions, hook corruption, gradient cross-contamination, deadlocks, and unbounded memory exhaustion when multiple `/api/v1/predict`, `/api/v1/batch-predict`, and `/api/v1/explain` requests execute concurrently against the shared PyTorch model on CPU/GPU.

## Repository-Specific Context

- **Shared Singleton Risk:** `backend/app/services/inference_service.py` caches a process-wide `DermaVisionPredictor` (`predictor.model`), which is also consumed by `backend/app/services/explain_service.py` inside Starlette's threadpool (`run_in_threadpool` in `predict.py` / `explain.py`).
- **Mutable PyTorch State:** `GradCAM` (`src/dermavision/models/gradcam.py`) registers temporary forward/backward hooks on target layers and runs gradient computation on `predictor.model`. Without a shared execution guard, concurrent `/predict` + `/explain` or parallel `/explain` calls can interleave hooks, `zero_grad()`, and backward passes on the same `nn.Module`.
- **Caching & Manifest State:** `backend/app/api/routes/dataset_explorer.py` caches `_cached_df` with mtime invalidation; any XAI/inference cache must isolate by full cryptographic provenance keys and protect mutations with locks.

## Mandatory Engineering Rules

1. **Shared Model Execution Guard:** Guard all mutable model lifecycle operations (checkpoint initialization/reload, forward inference, and Grad-CAM/Grad-CAM++ attribution) with a single shared synchronization primitive (e.g., `threading.RLock` or coordinated lock hierarchy) owned in one place so `/predict`, `/batch-predict`, and `/explain` never mutate `predictor.model` simultaneously.
2. **Deadlock Prevention:** Maintain strict single-lock ordering (never acquire lock A -> lock B in one service and lock B -> lock A in another), never hold a `threading.Lock` across `await` boundaries, and use `RLock` only when deliberate nested entry on the same thread is required (e.g., `/explain` running forward prediction + attribution).
3. **Bounded Concurrency & Queue Backpressure:** Enforce explicit concurrency/wait caps (e.g., bounded `threading.Semaphore` or acquire timeout) so traffic bursts return HTTP `429` or `503` cleanly instead of queuing unbounded images in RAM.
4. **Scoped Hooks & Per-Request State:** Never store request tensors, activations, or gradients on module-level singletons. Construct per-call attribution state and always remove hooks in `try/finally` blocks.
5. **Cancellation & Stale-Response Safety:** Respect client disconnects/timeouts where feasible and stamp every response with a unique `request_id` / `analysis_id` so frontends can discard out-of-order completions.
6. **Thread-Safe Caches:** Protect TTL/LRU caches with a dedicated short-held cache lock (separate from model compute lock) and key strictly by `(image_sha256, checkpoint_sha256, method, target_class, config_version)` so responses never bleed across images, sessions, or checkpoints.

## Implementation Workflow

1. Trace every threadpool entry point touching `get_predictor()` (`inference_service.py`, `explain_service.py`, `batch_predict.py`).
2. Centralize the shared model guard and optional concurrency limiter in `inference_service.py` (or a dedicated lightweight lock helper imported by both services).
3. Wrap model forward/grad passes cleanly inside `with model_lock:` with bounded acquisition timeout, releasing the lock before PNG base64 encoding or non-model post-processing wherever safe.
4. Write a multi-threaded regression test (`concurrent.futures.ThreadPoolExecutor`) running parallel `/predict` and `/explain` calls against an isolated checkpoint and asserting zero exceptions, valid per-image outputs, and `0` retained PyTorch hooks.

## Prohibited Actions

- Never invoke `GradCAM` on the shared `predictor.model` from concurrent worker threads without holding the shared model execution guard.
- Never block the asyncio event loop waiting on an unbounded synchronous lock inside an `async def` coroutine (always run lock acquisition inside `run_in_threadpool`).
- Never share mutable request state (e.g., `self.activations` / `self.gradients` on a singleton `GradCAM` instance) across concurrent threads.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_inference_and_gradcam_smoke.py -v
```

## Acceptance Criteria

- Concurrent `/predict` + `/explain` requests complete without race errors, cross-image mixing, or `RuntimeError` hook collisions.
- `len(target_layer._forward_hooks) == 0` and `len(target_layer._backward_hooks) == 0` after concurrent execution, including injected error paths.
- Overload conditions fail fast with documented HTTP `429`/`503` status instead of deadlocking or exhausting memory.

## Failure-Handling Procedure

1. If lock acquisition times out under load, release any semaphore slot in `finally` and return HTTP `503` (`Service busy; retry shortly`) with `X-Request-ID`.
2. If an exception occurs mid-attribution, ensure hooks are removed and gradients cleared in `finally` before releasing the model lock so subsequent requests are unaffected.
3. If a concurrency test flakes or deadlocks, fail validation (`HOLD_VALIDATION_FAILED`) and inspect lock ordering immediately.
