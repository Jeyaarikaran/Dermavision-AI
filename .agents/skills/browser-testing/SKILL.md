---
name: browser-testing
description: >-
  Guides live browser end-to-end verification of DermaVision AI frontend screens,
  upload and Grad-CAM alignment workflows, interactive controls, responsive
  layouts, accessibility, network traffic, console errors, and exports. Use when
  verifying live UI behavior in a real browser.
---

# Browser Testing & Live UI Verification

## Activation Description

Use when performing real browser verification of DermaVision AI screens, image upload/inference/Grad-CAM workflows, overlay pixel alignment, responsive breakpoints, accessibility, console/network cleanliness, or PNG/JSON/CSV/Print exports.

## Purpose and Scope

Verifies actual rendered DOM, CSS layout, network contracts, and user interactions against the running FastAPI backend (`http://127.0.0.1:8000`) and Vite frontend (`http://127.0.0.1:5173`) using the Antigravity `browser` subagent (when available and authorized) or verified host browser tooling.

## Repository-Specific Context

- **Local Servers:**
  - Backend FastAPI: `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`
  - Frontend Vite (`frontend/package.json`): `npm run dev` (`vite --host 127.0.0.1`, port `5173`, proxying `/api` via `frontend/vite.config.ts`).
- **Critical Interactive Flows to Verify:**
  - `ImageAnalysisScreen`: file upload / preset load / drag-and-drop -> `/api/v1/predict` -> top prediction, 7-class bars, ABCD cards, quality/uncertainty banners.
  - `ExplainabilityScreen`: aspect-ratio alignment on rectangular (`4:3`) and square images, transparent alpha overlay + opacity slider, iso-contours, crosshair/centroid alignment, Grad-CAM/Grad-CAM++ switching, top-3 differential probing, zoom/pan/reset, 3-panel view, PNG/JSON/Print export.
  - `BatchAnalysisScreen`: multi-file queue (`<=16`), `/api/v1/batch-predict`, CSV export download.
  - `DatasetManagerScreen`: live split counts, V17 governance & `v17_clean_candidate` status card, global topbar search, modal `Escape` close.
  - `ExperimentsScreen` -> `EvaluationScreen`: `run_id` drill-down, Refresh Metrics button (must NOT send `?run_id=[object%20Object]`), keyboard-navigable 7x7 confusion matrix.
  - Responsive & Theme Checks: Dark/Light toggle (`[data-theme='light']`), desktop (`1440px`), tablet/mobile (`<=900px` `.mobile-menu-btn` drawer, `<=600px`).

## Mandatory Engineering Rules

1. **Use Real Browser Tooling Only:** Prefer the built-in Antigravity `browser` subagent when local servers are running and browser testing is authorized. Never fake browser checks with `curl` or HTML regexes.
2. **Verify Zero Console & Network Errors:** Inspect browser DevTools console and network logs during every flow—confirm zero uncaught JS exceptions, zero React hydration/key warnings, zero `404`/`500` responses on expected paths, and exact query parameters (e.g., valid `run_id`, clean `/api/v1/explain`).
3. **Verify Pixel Alignment & Visual Integrity:** On `ExplainabilityScreen`, confirm rectangular dermoscopic images are NOT cropped into squares and that overlay layers + markers align 1:1 across resize, zoom, and theme toggles.
4. **Verify Accessibility & Privacy:** Test keyboard Tab focus rings (`:focus-visible`), `Escape` modal dismissal, ARIA labels on icon buttons, and confirm no uploaded image or auth token leaks to external origins.
5. **Respect Sandbox & Authorization Boundaries:** Never auto-start background services or bypass login/CAPTCHA gates without authorization; if local servers are not running or browser execution is blocked, report the exact block honestly.

## Implementation Workflow

1. Confirm FastAPI (`127.0.0.1:8000`) and Vite (`127.0.0.1:5173`) are running (start on host first if authorized).
2. Delegate structured browser checks via the Antigravity `browser` subagent with a clear pass/fail checklist (screens, viewport sizes, dark/light theme, upload/XAI/export actions, console/network audit).
3. Capture observed screenshots/findings for any visual misalignment, clipped control, contrast defect, or failed network request.
4. Fix defects in `frontend/src/` or `backend/app/`, rebuild (`npm run build`), and re-verify in the browser.

## Prohibited Actions

- Never claim browser validation passed based solely on `tsc --noEmit` or `vite build`.
- Never use untrusted third-party browser automation plugins or install Playwright/Cypress unnecessarily unless explicitly authorized.
- Never ignore console errors, broken thumbnail requests, or `?run_id=[object%20Object]` regressions.

## Validation Commands

```powershell
# Terminal 1 (Host): Start FastAPI backend
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 (Host): Start Vite frontend
cd frontend
npm run dev
```

## Acceptance Criteria

- All tested screens render cleanly in dark and light themes at desktop (`1440px`) and mobile (`<=900px`) widths with zero console errors.
- Image upload -> prediction -> Grad-CAM/Grad-CAM++ -> report export executes end-to-end with verified pixel alignment and clean network responses.
- Keyboard navigation and focus indicators work across topbar, sidebar drawer, modals, and evaluation matrix.

## Failure-Handling Procedure

1. If the target URL (`127.0.0.1:5173` / `127.0.0.1:8000`) is unreachable, stop and state clearly that local servers are not running—do not guess rendered UI behavior.
2. If any console error, visual misalignment, or failed network request occurs, log the exact screen, viewport, HTTP status, and screenshot/DOM finding and report `HOLD_VALIDATION_FAILED`.
