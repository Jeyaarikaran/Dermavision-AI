---
name: react-typescript
description: >-
  Enforces strict TypeScript, React 18 hook discipline, typed API integration,
  AbortController timeouts, stale-response prevention, error boundaries, and
  accessible component patterns in DermaVision AI frontend. Use when editing
  frontend/src/ files.
---

# React & TypeScript Engineering

## Activation Description

Use when creating or editing React components, screens, hooks, API client wrappers, or TypeScript interfaces under `frontend/src/` in DermaVision AI.

## Purpose and Scope

Ensures the DermaVision AI React 18 + TypeScript + Vite 6 frontend compiles cleanly under strict TypeScript settings (`tsc -b && vite build`) with predictable async lifecycles, zero stale-response races, strong accessibility, and strict schema parity with FastAPI.

## Repository-Specific Context

- **Tooling (`frontend/package.json` & `frontend/tsconfig.json`):** React `18.3.1`, TypeScript `5.7+`, Vite `6.0.5`, `lucide-react`. Compiler flags enforce `strict: true`, `noUnusedLocals: true`, `noUnusedParameters: true`, `noFallthroughCasesInSwitch: true`.
- **Architecture (`frontend/src/`):**
  - Entry & Router State: `App.tsx` (screen state, theme, user session, `dv-navigate` & `dv-session-expired` events, shared `file`, `prediction`, `selectedRunId`, `globalSearchQuery`).
  - API Layer & Types: `api/client.ts` (typed `fetch` wrapper, Bearer token injection, `401` expiry dispatch, `AbortController` timeout), `types.ts` (`ScreenId`, `Prediction`, `ExplanationResponse`, `DatasetStatus`, `EvaluationData`, etc.).
  - Shared UI & Screens: `components/Layout.tsx`, `components/UI.tsx` (`Card`, `Notice`, `StatusPill`, `EmptyState`, `Loading`, `PageHeading`, `MetricValue`), and 15 screens in `screens/`.

## Mandatory Engineering Rules

1. **Zero Unsafe Type Escapes:** Never use `any`, `@ts-ignore`, `@ts-expect-error`, or blind `as` assertions to silence compiler diagnostics. Type every prop, state variable, event handler, and API payload accurately in `frontend/src/types.ts`.
2. **Event Handler Signature Safety:** Never pass a parameterized function directly to `onClick={fn}` (which passes `React.MouseEvent` as the first argument and triggers `TS2322`). Always wrap parameterized callbacks explicitly (`onClick={() => void loadData(selectedRunId)}`).
3. **Request Cancellation & Stale-Response Protection:**
   - Combine caller `AbortSignal` and configurable per-endpoint timeouts (e.g., `>=30000ms` for CPU Grad-CAM/faithfulness vs `10000ms` for lightweight metadata) so neither overrides the other.
   - Guard async `useEffect` and user-triggered fetches with monotonic request IDs / `AbortController` cleanup so late responses from earlier images or classes never overwrite newer UI state.
4. **Memory & Object URL Hygiene:** Revoke every `URL.createObjectURL(...)` in `useEffect` cleanup and immediately after blob export downloads (`URL.revokeObjectURL(url)`).
5. **No DOM `innerHTML` Injection:** Render fallbacks (e.g., broken thumbnails, modals, dynamic tooltips) strictly through React state and JSX—never mutate `parentElement.innerHTML`.
6. **Error Resilience & Accessibility:** Wrap critical viewer/report surfaces cleanly with error states or an ErrorBoundary, keep semantic `<button type="button">`, `aria-label`, keyboard handlers (`Escape`, `Enter`, `Space`), and focus rings intact.

## Implementation Workflow

1. Check `frontend/src/types.ts` and `frontend/src/api/client.ts` against the exact FastAPI schema before editing screen components.
2. Update types, API client methods (including custom timeout/signal handling), and `App.tsx` shared state cleanly.
3. Implement component updates with explicit event wrappers, `AbortController` / request-ID guards, and unused-variable hygiene.
4. Audit all modified `onClick` / `onChange` / `useEffect` dependencies and verify zero `any` or `@ts-ignore` additions.
5. Run `npx tsc --noEmit` and `npm run build` in `frontend/`.

## Prohibited Actions

- Never silence TypeScript errors with `any`, `@ts-ignore`, `@ts-expect-error`, or unsafe double casts (`as unknown as ...`).
- Never leave dangling `URL.createObjectURL` leaks or uncleaned `window.addEventListener` / timer handles.
- Never hardcode backend counts, fake progress percentages, or banned V15 literals in `frontend/src/`.
- Never install unnecessary npm packages when React 18, Canvas API, Fetch API, and `lucide-react` suffice.

## Validation Commands

```powershell
cd frontend
npx tsc --noEmit
npm run build
cd ..
```

## Acceptance Criteria

- `npx tsc --noEmit` exits with code `0` and zero diagnostics.
- `npm run build` (`tsc -b && vite build`) exits with code `0` and produces `frontend/dist/`.
- Switching images, target classes, or experiment runs rapidly never renders stale responses or passes `MouseEvent` into API query parameters.

## Failure-Handling Procedure

1. On any `TS` error, inspect the underlying contract mismatch between `types.ts`, `client.ts`, and component props and fix the root cause (never cast it away).
2. If an API call times out or aborts, distinguish intentional cancellation (ignore silently) from network/timeout failure (display explicit retryable `<Notice tone="error">`).
3. If host shell execution is unavailable, perform a manual strict-type audit of all modified `.ts`/`.tsx` files and report `IMPLEMENTED_NOT_VALIDATED`.
