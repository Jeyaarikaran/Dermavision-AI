---
name: advanced-ui-ux
description: >-
  Guides medical-research dashboard UX, responsive dark/light design systems,
  visual hierarchy, interactive telemetry, accessible controls, honest loading
  states, and clinical-safety framing in DermaVision AI. Use when designing or
  refining frontend layouts, styles, and interactive workflows.
---

# Advanced Medical Research UI/UX

## Activation Description

Use when designing or updating DermaVision AI layouts, CSS tokens, dark/light themes, interactive visualization panels, upload workflows, status indicators, or responsive/accessible UX across `frontend/src/`.

## Purpose and Scope

Delivers a disciplined, high-contrast, accessible dermatology research interface that foregrounds model provenance, uncertainty, and visual evidence while avoiding misleading clinical cues, decorative bloat, or fabricated telemetry.

## Repository-Specific Context

- **Design System (`frontend/src/styles.css` & `frontend/src/screens/dermavision-premium.css`):** Dark research default (`--bg: #071426`, `--bg-card: #0D2038`, `--primary-blue: #2388F5`, `--teal: #14C8B8`, `--teal-soft`, `--surface-muted`) with full `[data-theme='light']` support, `DM Sans` / `Manrope` / `JetBrains Mono` typography, `@media (max-width: 1200px / 900px / 600px)`, `@media (prefers-reduced-motion: reduce)`, and `@media print`.
- **Shared Components (`frontend/src/components/Layout.tsx`, `UI.tsx`):** Responsive collapsible sidebar + `.mobile-menu-btn` drawer, topbar search & API status badge, `Card`, `Notice` (`info`/`warning`/`error`), `StatusPill` (`tone-good`/`tone-warning`/`tone-danger`/`tone-neutral`), `EmptyState`, `Loading`, `MetricValue`.
- **Key Interactive Surfaces:** `ImageAnalysisScreen`, `BatchAnalysisScreen`, `ExplainabilityScreen`, `DatasetManagerScreen`, `EvaluationScreen`, `ReportsScreen`.

## Mandatory Engineering Rules

1. **Both Themes First-Class:** Use semantic CSS custom properties (`var(--bg-card)`, `var(--text-primary)`, `var(--border)`, `var(--surface-muted)`) so every new panel, badge, legend, and modal has readable WCAG-friendly contrast in both dark and `[data-theme='light']` modes.
2. **Honest Status & Progress Feedback:** Show real staged workflow states (e.g., *Uploading*, *Running PyTorch Inference*, *Computing Grad-CAM++*, *Running Perturbation Faithfulness*) and measured elapsed seconds (`0.4s`)—never animate fake percentage progress bars or synthetic countdowns.
3. **Clear Safety & Uncertainty Visual Hierarchy:** Keep non-clinical research disclaimers visible without cluttering controls; prominently display uncertainty warnings, image-quality notices, `DOMAIN_SUITABILITY_UNVERIFIED` indicators, and border/artifact attention warnings using distinct warning tones (`tone-warning` / `tone-danger`), never misleading green badges when blocked or unverified.
4. **Responsive & Keyboard Accessibility:** Support desktop and narrow viewports (`<=900px` mobile drawer), visible `:focus-visible` outlines, semantic button/label associations, keyboard-accessible interactive cells/modals (`Escape` to close), and `@media (prefers-reduced-motion: reduce)`.
5. **Purposeful Research Controls:** Keep interactive controls (drag/drop, clipboard paste, opt-in camera capture, layer toggles, opacity sliders, side-by-side comparison, top-3 differential class switchers) uncluttered, labeled clearly, and disabled cleanly during active requests.
6. **Clean Print/Export Presentation:** Ensure report cards and print views hide navigation chrome (`.dv-sidebar`, `.dv-topbar`, action buttons) and switch to crisp light print colors under `@media print`.

## Implementation Workflow

1. Audit existing tokens and utility classes in `frontend/src/styles.css` and `UI.tsx` before introducing new CSS classes (reuse existing patterns to avoid drift).
2. Design the layout hierarchy: primary visual evidence -> key verified metrics & warnings -> interactive probe controls -> technical provenance & research disclaimer.
3. Verify dark mode, light mode, mobile width (`<=900px`), empty/loading/error states, and print layout CSS rules.
4. Ensure every icon-only button has `type="button"` and a descriptive `aria-label`.

## Prohibited Actions

- Never render fabricated analysis metrics, synthetic fallback charts, fake `%` loading indicators, or default `0` counts when an artifact is unavailable.
- Never use green "passed/safe" pills for blocked governance gates (`INTEGRITY_PASSED_TRAINING_BLOCKED`), uncalibrated predictions, or unverified domain suitability.
- Never add heavy decorative animations or break `prefers-reduced-motion`.
- Never auto-activate a user's webcam without an explicit button click and browser permission flow.

## Validation Commands

```powershell
cd frontend
npx tsc --noEmit
npm run build
cd ..
```

## Acceptance Criteria

- Every new CSS class is defined in `frontend/src/styles.css` with readable dark and light theme contrast.
- Empty, loading, error, unavailable, warning, and populated states are all explicitly designed and verified.
- All interactive controls are keyboard-reachable and responsive down to `<=900px` and `<=600px`.

## Failure-Handling Procedure

1. If a backend metric or image layer is unavailable (`null`/omitted), render an explicit `MetricValue` unavailable indicator (`—` / `"Not computed"`) instead of collapsing layout grids or showing `0`.
2. If browser camera permission is denied or unsupported, show a clear inline `<Notice tone="warning">` and keep file upload and clipboard paste active.
3. Follow `browser-testing` to verify visual alignment, contrast, and responsive behavior in a real browser when available.
