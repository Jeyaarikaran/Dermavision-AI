---
name: explainable-ai
description: >-
  Directs Grad-CAM and Grad-CAM++ attribution computation, architecture-aware
  target-layer resolution, hook lifecycle safety, attribution sanity checks,
  quantitative saliency telemetry, degenerate-map handling, and perturbation
  faithfulness evaluation in DermaVision AI. Use when modifying Grad-CAM or XAI logic.
---

# Explainable AI (Grad-CAM & Grad-CAM++)

## Activation Description

Use when building, fixing, auditing, or testing Grad-CAM / Grad-CAM++ attribution methods, target-layer selection, saliency metrics, faithfulness checks, or `/api/v1/explain` semantics in DermaVision AI.

## Purpose and Scope

Provides scientifically defensible, architecture-aware, thread-safe visual attributions and quantitative faithfulness metrics for `DermaVisionEfficientNet` while preventing hook leaks, silent class fallbacks, degenerate NaN maps, and unsupported clinical localization claims.

## Repository-Specific Context

- **Core XAI Engine:** `src/dermavision/models/gradcam.py` (`GradCAM`, `CANONICAL_CLASSES`, `CLASS_TO_IDX`).
- **Service & Route:** `backend/app/services/explain_service.py`, `backend/app/api/routes/explain.py`, `backend/app/schemas/prediction.py` (`ExplanationResponse`).
- **Supported Architectures (`src/dermavision/models/efficientnet.py`):**
  - `baseline`: `model.features[-1]` -> `(B, 1280, 7, 7)`.
  - `cbam`: `model.cbam` (when `use_cbam=True` and not `nn.Identity`) -> `(B, 1280, 7, 7)`.
  - `transformer` / `hybrid`: `model.transformer` (`VisionTransformerBridge.forward()` restores 4D `(B, 1280, 7, 7)` before `avgpool`). Any module emitting non-4D activations must fail explicitly with an unsupported-architecture error rather than silently substituting another layer.
- **No Extra ML Dependencies:** Implement Grad-CAM, Grad-CAM++, weighted centroids, border-attention ratio, entropy concentration, and perturbation faithfulness strictly with PyTorch, NumPy, and Pillow.

## Mandatory Engineering Rules

1. **Method Fidelity (Grad-CAM & Grad-CAM++):**
   - Standard Grad-CAM: global average pool gradients over spatial `(H, W)` dimensions, apply weighted activation sum and ReLU.
   - Grad-CAM++: compute second- and third-order gradient weights (`alpha_ij = g^2 / (2*g^2 + sum(A * g^3) + eps)`) applied to positive gradients (`ReLU(g)`) before activation summation.
   - Reject unsupported `method` values explicitly with HTTP `400`.
2. **Target-Class Integrity:** If `target_class` is omitted on `/api/v1/explain`, default to the model's genuine top-predicted class from a live forward pass. If a caller supplies an unrecognized class code, return HTTP `400`—never silently fall back to `"mel"`.
3. **Scoped Hook Lifecycle & Gradient Safety:** Register forward/backward hooks inside a `try/finally` context manager (or capture activations and compute `torch.autograd.grad(score, activations)` without lingering hooks). Assert `len(target_layer._forward_hooks) == 0` and `len(target_layer._backward_hooks) == 0` after every call, including exceptions.
4. **Degenerate Map Handling:** Explicitly detect non-finite gradients, zero gradients, or flat/constant activation maps (`max - min < eps`). Return a structured degenerate status (`ZERO_GRADIENT` / `FLAT_MAP` / `NON_FINITE`) rather than dividing by zero or emitting a misleading blank/all-1 map.
5. **Quantitative Saliency & Faithfulness Telemetry:** Compute authentic metrics from the normalized `[0, 1]` map: peak coordinates (pixel + normalized), top-20% weighted centroid, high-activation area (`>= 0.50`) and peak-core area (`>= 0.75`), border-attention ratio (outer 10% ring) with artifact-focus warning, spatial concentration (`1 - normalized_entropy`), and on-demand perturbation faithfulness (top-15% salient occlusion probability drop paired with a random/low-saliency baseline control). Return `null` for uncomputed optional checks.
6. **Sanity Checks:** Support parameter-randomization sanity tests (verifying attributions change meaningfully when head/backbone weights are randomized).
7. **Clinical Boundary:** Frame saliency strictly as correlated neural feature attribution for artifact auditing (gel bubbles, rulers, dark vignettes), never as verified pathology segmentation or biological causation.

## Implementation Workflow

1. Read `src/dermavision/models/gradcam.py`, `backend/app/services/explain_service.py`, `backend/app/api/routes/explain.py`, and `src/dermavision/models/efficientnet.py`.
2. Resolve and validate the 4D spatial target layer dynamically for the active checkpoint variant.
3. Compute prediction probabilities and target-class attribution under the shared model execution guard (see `concurrency-safety`).
4. Produce raw/alpha/contour layers (see `computer-vision`) and quantitative saliency telemetry cleanly separated from uncomputed faithfulness fields.
5. Add unit and API tests verifying hook cleanup, invalid `target_class` -> `400`, Grad-CAM vs Grad-CAM++, degenerate map handling, and parameter-randomization sanity.

## Prohibited Actions

- Never default invalid `target_class` inputs silently to `"mel"`.
- Never claim CBAM or Transformer attention is active when the loaded checkpoint is `variant="baseline"`.
- Never emit `contour_base64 == heatmap_base64` or fabricate faithfulness scores without running perturbation inference.
- Never claim Grad-CAM proves diagnostic accuracy or clinical lesion borders.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_inference_and_gradcam_smoke.py -v
```

## Acceptance Criteria

- Both `gradcam` and `gradcam++` execute cleanly on CPU with finite `[0, 1]` heatmaps and `0` retained hooks after repeated or failing calls.
- Invalid `target_class` or `method` returns HTTP `400`; omitted `target_class` attributes the genuine top predicted class.
- Degenerate maps are detected explicitly without `NaN`/`Inf` propagation.
- Parameter-randomization sanity check and perturbation faithfulness (when invoked) produce real, reproducible deltas.

## Failure-Handling Procedure

1. If target layer activations are non-4D or missing, clean up hooks in `finally` and raise a clear unsupported-architecture error (HTTP `422`/`500` sanitized, never silent fallback).
2. If gradients are zero or non-finite, surface an explicit attribution status and `null` centroid/coverage metrics instead of synthetic defaults like `(112, 112)`.
3. If faithfulness perturbation exceeds budget or is not requested, mark faithfulness status `"not_requested"` / `"timed_out"` with `null` delta fields.
