---
name: computer-vision
description: >-
  Governs heatmap color mapping, transparent alpha overlays, resolution-scaled
  iso-contours, coordinate normalization, aspect-ratio-preserving image
  alignment, zoom/pan/fullscreen inspection, and canvas image export in
  DermaVision AI. Use when modifying visual rendering in gradcam.py or XAI UI.
---

# Computer Vision Visualization & Alignment

## Activation Description

Use when implementing or auditing saliency colormap rendering, alpha-blended overlays, iso-contour masks, pixel/normalized coordinate mapping, aspect-ratio image alignment, zoom/pan controls, or composite PNG export in DermaVision AI.

## Purpose and Scope

Guarantees pixel-accurate 1:1 spatial correspondence between the post-EXIF original dermoscopic image and every derived overlay (alpha heatmap, raw heatmap, multi-level iso-contours, peak marker, weighted centroid) across square and rectangular resolutions, both in interactive browser views and exported PNG reports.

## Repository-Specific Context

- **Backend Rendering (`src/dermavision/models/gradcam.py`):** Resizes normalized `[0, 1]` 2D CAM via `Image.Resampling.BILINEAR` to post-EXIF `(orig_w, orig_h)` using Pillow + NumPy (`ImageFilter`, RGBA arrays, PNG data URIs).
- **Frontend Viewer (`frontend/src/screens/ExplainabilityScreen.tsx`):** Displays original preview/normalized image, overlay/raw/contour/side-by-side layers, opacity slider, marker overlays, and HTML5 Canvas export.
- **Known Pitfall to Prevent:** Never apply `objectFit: 'cover'` inside a forced square container (e.g., `320x320`) on rectangular HAM10000/ISIC images (`600x450`, `4:3`), because `cover` crops horizontal/vertical edges while `[0, 1]` normalized coordinates map to the uncropped image—causing crosshair drift.

## Mandatory Engineering Rules

1. **Pixel-Accurate Aspect-Ratio Alignment:**
   - Render the image stack inside a container locked to the exact post-EXIF aspect ratio (`aspectRatio: `${origW} / ${origH}``) with matching `100% x 100%` image layers (`objectFit: 'fill'` or exact intrinsic aspect container)—zero cropping, zero distortion.
   - Normalize coordinates strictly against `(orig_w, orig_h)` (`x_norm = x / max(1, orig_w - 1)` or pixel-center convention consistently documented and matched in CSS `%` positioning).
2. **Transparent Activation-Weighted Overlays:**
   - Generate an **RGBA overlay** (`alpha_heatmap_base64`) where low-activation pixels below threshold (e.g., `cam < 0.15`) have alpha `0` (fully transparent) and alpha scales smoothly with activation intensity.
   - Composite in the browser with `mixBlendMode: 'normal'` and adjustable user opacity (`0..100%`) so dark pigmented melanomas are never washed out by opaque dark-blue JET backgrounds under `screen` blend mode.
   - Retain a separate opaque `raw_heatmap_base64` for standalone heatmap inspection and include an accurate visual colorbar legend (`0.0` to `1.0`).
3. **Resolution-Scaled Iso-Contours:**
   - Compute morphological contour stroke radius proportionally to `min(orig_w, orig_h)` (e.g., odd kernel size scaled so lines stay crisp on both `224x224` and `1024x1024+` ISIC images).
   - Support distinct multi-level contours (e.g., `50%` and `75%` activation thresholds) on a transparent RGBA canvas.
4. **Interactive Inspection Controls:**
   - Implement synchronized zoom, pan, reset-view, fullscreen, and 3-panel side-by-side comparison (`Original` | `Overlay` | `Iso-Contours`) using a single shared transform state so all panels pan/zoom identically.
   - Provide independent visibility toggles for Heatmap Overlay, Iso-Contours, Peak Crosshair, and Weighted Centroid.
5. **Faithful Canvas PNG Export:** Composite the exact post-EXIF image, active overlay/contours, colorbar legend, verified metrics, and research disclaimer onto an offscreen HTML5 `<canvas>` and release blob URLs immediately after download.

## Implementation Workflow

1. Read `src/dermavision/models/gradcam.py` and `frontend/src/screens/ExplainabilityScreen.tsx` to verify shared dimension and coordinate conventions.
2. Confirm backend returns `image_dimensions: [orig_w, orig_h]`, post-EXIF normalized image (or identical dimensions), `alpha_heatmap_base64`, `raw_heatmap_base64`, `contour_base64`, `peak_coords` + `peak_coords_norm`, and `weighted_centroid` + `weighted_centroid_norm`.
3. Update the frontend viewer container to preserve exact `orig_w / orig_h` aspect ratio across all tabs and zoom/pan transforms.
4. Test with both square (`224x224`) and rectangular (`600x450`, `450x600`, `1024x768`) images plus EXIF-rotated JPEGs.

## Prohibited Actions

- Never use `objectFit: 'cover'` on an attribution viewer container that renders `[0, 1]` overlay markers.
- Never composite an opaque JET image with `mixBlendMode: 'screen'` over dermoscopic lesions.
- Never hardcode `/ 224` when positioning coordinates computed on `(orig_w, orig_h)`.
- Never depend on OpenCV (`cv2`) or `scipy` (use Pillow + NumPy in Python and Canvas/CSS in React).

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_inference_and_gradcam_smoke.py -v
cd frontend; npx tsc --noEmit; npm run build; cd ..
```

## Acceptance Criteria

- Output PNGs (`alpha_heatmap_base64`, `raw_heatmap_base64`, `contour_base64`) match post-EXIF `(orig_w, orig_h)` exactly; alpha channel is `0` where activation is below threshold.
- Crosshair and weighted centroid land on exact matching pixels for both `4:3` and `3:4` rectangular images and EXIF-rotated inputs.
- Multi-level contours remain clearly legible on `224x224` and `1024x1024` inputs.

## Failure-Handling Procedure

1. If an attribution map is flat or degenerate, skip contour drawing cleanly (return transparent RGBA contour + explicit degenerate status) instead of crashing `ImageFilter.MaxFilter`.
2. If browser Canvas export fails due to a missing layer, surface an inline `<Notice tone="error">` and preserve JSON/Print export fallback.
3. Verify visual alignment in a real browser (`browser-testing`) whenever UI layout or zoom/pan transforms change.
