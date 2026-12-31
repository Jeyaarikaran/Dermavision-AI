# DermaVision AI — Current Frontend Feature & Architecture Audit

> **Audit Type:** Read-Only Evidence-Based Inventory (`frontend/` & Backend API Contracts)  
> **Audit Date / Timestamp:** `2026-12-02T16:17:00+05:30` *(local environment metadata)*  
> **Git Identity:** Branch `main` | HEAD `6e306ae4f18944fa9824cd8de50081e1aabeb7b9` | Working tree **dirty** *(uncommitted V17 work verified via file inspection; live `git status` shell command `NOT_EXECUTED`)*  
> **Runtime / Build Execution Status:** **`NOT_EXECUTED`** *(sandbox shell `run_command` blocked because `powershell` is unavailable on `%PATH%`; historical V17 baseline logs are cited only as dated historical context)*

---

## 1. Executive Summary and Audit Limitations

DermaVision AI's frontend is a React 18 + TypeScript + Vite single-page workbench organized around a custom state-driven `ScreenId` switcher (`frontend/src/App.tsx`), a centralized `fetch` API client (`frontend/src/api/client.ts`), and 15 screen components covering model inference, Grad-CAM explainability, unified dataset browsing, CLI training history, 7x7 evaluation inspection, experiment comparison, checkpoint registry inspection, exportable reports, live system telemetry, local preferences, notifications, researcher profiles, login, and batch upload.

**Headline Architectural & Quality Findings:**
1. **Orphan / Unimported Stylesheet Causing Unstyled Primitives (`FE-BUG-001`):** Core UI primitives in `frontend/src/components/UI.tsx` and several screens render CSS classes `.status-pill`, `.notice`, `.empty-state`, `.loading`, `.spin`, `.metric-box`, `.metric-value`, `.cm-diag`, `.cm-error`, and custom properties `--teal-soft` / `--surface-muted`. None of these selectors or variables exist in the imported stylesheet (`frontend/src/styles.css`); instead, they reside in an **unimported file** `frontend/src/screens/dermavision-premium.css`.
2. **Broken Mobile Drawer Trigger & Hidden Navigation (`FE-BUG-002`):** In `frontend/src/components/Layout.tsx` (lines 171-177), the mobile hamburger button carries inline `style={{ display: 'none' }}` with no mobile media-query override in `styles.css`, rendering the slide-in sidebar unreachable on viewports `<= 900px`.
3. **Unreachable Screen (`FE-BUG-003`):** `BatchAnalysisScreen` (`batch-analysis`) is wired into `App.tsx` and exported in `screens/index.tsx`, but zero navigation links, sidebar items, or screen buttons route to `'batch-analysis'`.
4. **Disconnected Settings, Topbar Search, Experiment Run Evaluation & Remembered Email (`FE-BUG-004`–`FE-BUG-007`):** Global search submits only navigate without passing the query string; `ExperimentsScreen` navigates to `model-evaluation` without forwarding `run_id`; `SettingsScreen` edits (`apiUrl`, `minSharpness`, `ampFp16`) do not configure runtime behavior or `client.ts`; `LoginScreen` writes `dv_user_email` to `localStorage` without reading it on mount.
5. **Authenticity & Research Boundaries:** Following V17 cleanup, fabricated V15/V16 demo data, hardcoded metrics, and synthetic fallback predictions have been removed from runtime TypeScript code (`tests/test_v17_data_authenticity.py`). Remaining subtle gaps include `"calibrated probabilities"` copy in `ImageAnalysisScreen.tsx` when temperature `T=1.0`, static HAM10000-era counts `(7,007 / 1,499 / 1,509)` hardcoded in `DatasetManagerScreen.tsx`'s split filter `<option>` labels, and a fallback `{ x: 112, y: 112 }` centroid if `lesion_center` is omitted.

**Audit Limitations:**
- Shell execution is blocked in this sandbox (`powershell` missing on `%PATH%`), so `npm.cmd run build`, `npx tsc --noEmit`, `vite dev`, live browser accessibility/contrast checks, and runtime network E2E flows are labeled **`NOT_EXECUTED`**.
- Existing `frontend/dist/index.html` and `docs/v17/V17_BASELINE_SNAPSHOT.json` contain dated historical build output (`2026-12-02T10:44:28Z`, `tsc -b && vite build` passed in `1.73s`) treated strictly as historical context.
- Because subagent/shell directory listing hit quota/shell limits, file discovery inside `frontend/` was performed directly across all imports from `frontend/index.html` -> `src/main.tsx` -> `App.tsx` -> `screens/` + historical working-tree inventory; hidden unreferenced dot-files inside `frontend/` (other than `.gitignore` and `.env.example`, which were inspected) were not enumerated via OS directory globs.

---

## 2. Technology Stack and Repository Identity

### 2.1 Repository Identity & Environment Configuration
- **Branch / HEAD:** `main` at `6e306ae4f18944fa9824cd8de50081e1aabeb7b9` (`.git/HEAD`, `.git/refs/heads/main`).
- **Working Tree State:** Dirty (uncommitted modifications and untracked V17 files observed directly on disk; dated snapshot `docs/v17/V17_BASELINE_SNAPSHOT.json` recorded modified `frontend/` files and untracked `frontend/src/screens/dermavision-premium.css`).
- **Declared Env Variables (names only):**
  - Frontend (`frontend/.env.example`): `VITE_API_BASE_URL`, `VITE_MAX_UPLOAD_MB`. *(Note: `frontend/.gitignore` ignores `.env` and `dist/`.)*
  - Root (`.env.example`): `DERMAVISION_ENV`, `DERMAVISION_CONFIG_DIR`, `DERMAVISION_DATA_DIR`, `DERMAVISION_ARTIFACTS_DIR`, `DERMAVISION_LOG_LEVEL`, `DERMAVISION_API_PORT`, `DERMAVISION_API_HOST`, `DERMAVISION_AUTH_SECRET`, `DERMAVISION_TOKEN_TTL_SECONDS`, `DERMAVISION_USERS_FILE`.
- **Vite Dev/Proxy Config (`frontend/vite.config.ts`):** Binds strictly to `127.0.0.1:5173` and proxies `/api` to `http://127.0.0.1:8000` (`changeOrigin: true`). Note `frontend/.env.example` specifies `http://localhost:8000`, whereas `client.ts` falls back to relative paths `''` (using the Vite proxy in dev) when `VITE_API_BASE_URL` is unset.
- **TypeScript Config (`frontend/tsconfig.json`):** `target: "ES2022"`, `strict: true`, `noUnusedLocals: true`, `noUnusedParameters: true`, `noFallthroughCasesInSwitch: true`, `moduleResolution: "Bundler"`, `jsx: "react-jsx"`, `include: ["src"]`.

### 2.2 Dependency Matrix (Declared vs. Lockfile vs. Installed)

| Package | Kind | Declared (`frontend/package.json`) | Lockfile (`frontend/package-lock.json`) | Installed (`frontend/node_modules/*/package.json`) | Notes / Purpose |
|---|---|---:|---:|---:|---|
| `react` | Runtime | `^18.3.1` | `18.3.1` | `18.3.1` | UI rendering & hooks |
| `react-dom` | Runtime | `^18.3.1` | `18.3.1` | `18.3.1` | DOM mounting (`createRoot`) |
| `lucide-react` | Runtime | `^0.468.0` | `0.468.0` | `0.468.0` | Vector SVG icons |
| `vite` | Dev / Build | `^6.0.5` | `6.4.5` | `6.4.5` | Bundler, HMR, `/api` dev proxy |
| `@vitejs/plugin-react` | Dev / Build | `^4.3.4` | `4.7.0` | `4.7.0` | React JSX/Fast Refresh transform |
| `typescript` | Dev / Typecheck | `^5.7.2` | `5.9.3` | `5.9.3` | Static type checking (`tsc -b`) |
| `@types/react` | Dev / Types | `^18.3.12` | `18.3.31` | `18.3.31` | React 18 type definitions |
| `@types/react-dom` | Dev / Types | `^18.3.1` | `18.3.7` | `18.3.7` | ReactDOM 18 type definitions |
| Router (`react-router-dom`) | — | None | None | None | Custom `useState<ScreenId>` + `dv-navigate` event |
| Charting Library | — | None | None | None | Custom HTML/CSS progress rails & HTML `<table>` matrix |
| Test Runner (`vitest` / `@testing-library/react` / Playwright) | — | None | None | None | Zero frontend JS/TS unit or E2E test runner installed |

*Manifest naming mismatch:* `frontend/package.json` sets `"name": "frontend"`, whereas `frontend/package-lock.json` (`lockfileVersion: 3`) still records `"name": "dermavision-ai-ui"`.
*Production Bundle Evidence:* `frontend/dist/index.html` exists on disk referencing `assets/index-DFocl3qQ.js` and `assets/index-DUbVRgm-.css`, matching historical `vite build` output in `docs/v17/V17_BASELINE_SNAPSHOT.json` (not re-executed in sandbox).

---

## 3. Directory Tree and Architecture Diagram

### 3.1 Frontend Directory Tree (Discovered Paths Only)

```text
frontend/
├── .env.example                          # VITE_API_BASE_URL, VITE_MAX_UPLOAD_MB (2 lines)
├── .gitignore                            # Ignores node_modules/, dist/, .env
├── README.md                             # Outdated V15/V16 11-screen overview (68 lines)
├── index.html                            # Vite HTML5 entry (#root, theme-color #071427)
├── package.json                          # Scripts: dev, build (tsc -b && vite build), preview
├── package-lock.json                     # lockfileVersion 3 (1,919 lines)
├── tsconfig.json                         # Strict ES2022 + Bundler TS config
├── vite.config.ts                        # 127.0.0.1:5173 + /api -> 127.0.0.1:8000 proxy
├── dist/                                 # Existing static build output (historical)
├── node_modules/                         # Installed npm packages
└── src/
    ├── main.tsx                          # ReactDOM.createRoot + imports styles.css (10 lines)
    ├── App.tsx                           # Top-level state owner, startup probes & ScreenId switch (291 lines)
    ├── types.ts                          # ScreenId union, API DTO contracts, `classes` array (326 lines)
    ├── styles.css                         # Active global CSS theme, shell, tables, cards (1,900 lines)
    ├── vite-env.d.ts                     # Vite client ambient types
    ├── api/
    │   └── client.ts                     # Fetch wrapper, 10s AbortController, Bearer token header, 22 api exports (130 lines)
    ├── components/
    │   ├── Layout.tsx                    # Sidebar, topbar, breadcrumbs, search, health badge, profile/login trigger (260 lines)
    │   └── UI.tsx                        # PageHeading, Card, EmptyState, StatusPill, Notice, ResearchNotice, Loading, MetricValue (37 lines)
    └── screens/
        ├── index.tsx                     # Barrel exports for all 15 screens
        ├── dermavision-premium.css       # UNIMPORTED V16 light-mode CSS defining missing UI.tsx selectors (284 lines)
        ├── LoginScreen.tsx               # Sign-in form calling /api/v1/auth/login (145 lines)
        ├── DashboardScreen.tsx           # Overview KPIs, class bars, hardware, experiment summary (446 lines)
        ├── ImageAnalysisScreen.tsx       # Upload/drop/presets, /predict, top-3, 7-class bars, ABCD, SHA provenance (373 lines)
        ├── ExplainabilityScreen.tsx      # Grad-CAM overlay/heatmap/contour/centroid viewer & class probe (325 lines)
        ├── DatasetManagerScreen.tsx      # Dataset integrity KPIs, 7-class table, paginated explorer & modal (424 lines)
        ├── TrainingScreen.tsx            # CLI commands & historical epoch trajectory table (207 lines)
        ├── EvaluationScreen.tsx          # Held-out KPIs, interactive 7x7 matrix, per-class & BCC slice (371 lines)
        ├── ExperimentsScreen.tsx         # Run search, variant filter & benchmark comparison table (187 lines)
        ├── RegistryScreen.tsx            # Checkpoint inspection & promotion modal (locked in V17) (229 lines)
        ├── ReportsScreen.tsx             # Artifact report paper, CSV/JSON download & window.print (274 lines)
        ├── SystemMonitoringScreen.tsx    # 5s live GPU/VRAM/CPU/disk/checkpoint polling (235 lines)
        ├── SettingsScreen.tsx            # 5-tab preferences (localStorage + health ping; mostly UI-only) (277 lines)
        ├── NotificationsScreen.tsx       # Startup readiness alert feed (129 lines)
        ├── ProfileScreen.tsx             # Researcher credentials, RBAC permissions & logout (132 lines)
        └── BatchAnalysisScreen.tsx       # UNREACHABLE queue table & batch CSV export (196 lines)
```

### 3.2 Architecture Diagram

```mermaid
flowchart TD
    HTML["frontend/index.html"] --> Main["src/main.tsx"]
    Main --> Styles["src/styles.css"]
    Main --> App["src/App.tsx\nState: screen, theme, user, notifications,\napiOnline, readiness, model, file, prediction, activeJob"]

    Styles -. "NOT IMPORTED\n(orphan selectors)" .- PremCSS["src/screens/dermavision-premium.css"]

    App -->|"screen === 'login'"| Login["LoginScreen.tsx"]
    App --> Layout["components/Layout.tsx\nSidebar + Topbar + Global Search"]
    Layout --> Screens["13 Reachable Screens\n(Dashboard..Profile)"]
    App -. "Unreachable in UI\n(only dv-navigate / switch)" .-> Batch["BatchAnalysisScreen.tsx"]

    Screens --> UI["components/UI.tsx\nShared Primitives"]
    Screens --> Client["src/api/client.ts\n10s timeout + Bearer dv_auth_token"]
    Login --> Client
    App -->|"Startup: health, ready, modelInfo, currentUser"| Client

    Client -->|"/api/* proxy (127.0.0.1:5173 -> 8000)"| Backend["FastAPI backend/app/main.py\n(/api/v1 router)"]
```

---

## 4. Complete Screen / Feature Matrix

All 15 screen components in `frontend/src/screens/` were inspected line-by-line. `VERIFIED_RUNTIME` is **0** because live browser execution is `NOT_EXECUTED` in this environment.

| # | Screen Name | Route Key(s) & Nav Section | Component (`src/screens/`) | Access Role (UI vs API) | Core Features, Controls & Exports | Data Source / Refresh | Empty / Error / Offline States | Accessibility, Responsive & Disclaimers | Gaps / Bugs / Hardcoded Values | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Dashboard | `dashboard` (`overview`) — Workspace | `DashboardScreen.tsx` (L1-446) | Public UI; APIs unauthenticated GET | 6 KPI cards, V16 summary banner, 7-class progress rails, HW summary, benchmark table, manual Refresh | `systemMonitoring`, `datasetStatus`, `experiments`, `evaluation` on mount + props (`apiOnline`, `modelInfo`, `readiness`) | Loading spinner, offline warning `Notice`, `EmptyState`, null `MetricValue` (`—`) | Grid stacks on mobile (`1200`/`768`); clickable buttons; explicit bottom research `Notice` | `activeJob` prop ignored; `.status-pill`/`.notice`/`.metric-box` unstyled in `styles.css` | `IMPLEMENTED_NOT_VALIDATED` |
| 2 | Image Analysis | `image-analysis` (`single-image`, `prediction-output`) — Workspace | `ImageAnalysisScreen.tsx` (L1-373) | Public UI; `POST /predict` unauthenticated | Drag/drop + file picker (`jpg`/`png`), 4 presets, `Run PyTorch Inference`, top prediction, risk badge, top-3 diff, 7-class bars, ABCD cards, SHA-256 trace | `api.predict(file)`, raw `fetch(datasetImageUrl)` for presets, shared `file`/`prediction` in `App.tsx` | Clears stale prediction during load (`onPrediction(null)`); error `Notice`; empty prompt | `<label>` wraps hidden `<input>`; `dropzone` not keyboard-focusable (`div`); mandatory clinical disclaimer at bottom | No dropzone size/MIME validation; presets lack 10s AbortController timeout; `prediction.quality` & `uncertainty` omitted; wording says `"Calibrated"` even at `T=1.0`; `0%` confidence edge (`prediction.confidence ? ...`) | `IMPLEMENTED_NOT_VALIDATED` |
| 3 | Explainability (Grad-CAM) | `explainability` — Workspace | `ExplainabilityScreen.tsx` (L1-325) | Public UI; `POST /explain` unauthenticated | 320px viewer with 4 tabs (`overlay`/`heatmap`/`contour`/`original`), opacity slider (`0-100%`), crosshair overlay, target class `<select>`, `Re-Compute Saliency`, centroid XY | `api.explain(file, targetClass)` auto-runs on `[file]` change; reads shared `file` & `prediction` | Loading spinner, error `Notice`, `EmptyState` linking back to `image-analysis` | Fixed `320px` square slightly tight on `<=360px`; native `<select>` & `<input type="range">`; explicit Grad-CAM limitation `Notice` | Changing `targetClass` does NOT re-run or clear stale heatmap; centroid falls back to hardcoded `{x:112,y:112}`; copy assumes `CBAM Spatial Map` on `features[-1]` regardless of active variant; `contour_base64` duplicates `heatmap_base64` | `PARTIAL` |
| 4 | Dataset Manager | `dataset-manager` (`dataset-training`, `dataset-validation`) — Research | `DatasetManagerScreen.tsx` (L1-424) | Public view; `Re-Validate Integrity` calls **admin** `POST` | 3 audit cards, 7-class distribution + target weights, search form (`image_id`/`lesion_id`), split & `dx` filters, 24/page gallery, pagination, detail modal | `api.datasetStatus()`, `api.datasetExplorer(...)`, `api.validateDataset()` on button click, `<img src={datasetImageUrl}>` | Loading state, warning `Notice` on missing manifests, `EmptyState`; modal close button | Gallery cards use clickable `<div>` (not `<button>`); no Escape handler on modal; no explicit research banner | **Stale hardcoded counts** in split dropdown (`7,007 / 1,499 / 1,509` HAM10000 counts vs `24,895` unified); global topbar search not wired; `validateDataset` lacks admin UI guard; `onError` mutates `parentElement.innerHTML` (bad React/XSS hygiene) | `PARTIAL` |
| 5 | Model Training | `model-training` (`training-monitor`) — Research | `TrainingScreen.tsx` (L1-207) | Public read; CLI-only policy | CLI smoke-test & full commands, latest run summary card (epoch, F1, duration, sample counts), epoch-by-epoch trajectory table | `api.trainingHistory()` on mount + `Refresh History` | `Notice` explaining live in-API training disabled; loading & `EmptyState` | Table scrolls horizontally; copyable `<code>` blocks; no explicit diagnostic disclaimer banner | Unused `activeJob` / `onJobUpdate` props; smoke-test prose still references `6 dataset integrity gates` instead of `7`; orphaned `api.startTraining`/`api.trainingJob` never used | `IMPLEMENTED_NOT_VALIDATED` *(CLI-only)* |
| 6 | Model Evaluation | `model-evaluation` (`evaluation-report`) — Research | `EvaluationScreen.tsx` (L1-371) | Public GET; unauthenticated | 8 KPI cards (`Overall/Balanced Acc`, `Macro-F1/Rec/Prec`, `BCC/MEL Recall`, `Temp/ECE`), interactive 7x7 confusion matrix + hover tooltip, per-class table, BCC error slice | `api.evaluation()` on mount (no `runId` passed) + `Refresh Metrics` | Loading spinner, empty/unavailable card (`scripts/evaluate.py` hint), error `Notice` | Confusion matrix tooltip uses mouse-only `onMouseEnter`/`onMouseLeave` (inaccessible on keyboard/touch); bottom research `Notice` | CSS class mismatch (`cm-diag`/`cm-error`/`cm-header-cell`/`cm-row-label` unstyled in `styles.css`); `runId` URL/state never passed from `ExperimentsScreen` | `PARTIAL` |
| 7 | Experiments | `experiments` — Research | `ExperimentsScreen.tsx` (L1-187) | Public GET | Run ID/variant text filter, variant dropdown (`baseline`/`cbam`/`transformer`/`hybrid`), benchmark table with champion highlight, `Evaluate` nav button | `api.experiments()` on mount + `Refresh Runs` | Loading spinner, error `Notice`, `EmptyState` | Native `<input>`/`<select>`, scrollable table; lacks research disclaimer | `Evaluate` navigates to `model-evaluation` **without** passing `run_id` (`V17` multi-run comparison disconnected) | `IMPLEMENTED_NOT_VALIDATED` |
| 8 | Model Registry | `model-registry` (`model-information`) — Operations *(Note: code comment & Layout puts under Research)* | `RegistryScreen.tsx` (L1-229) | Public GET; `Promote` calls **admin** `POST` (`403` locked) | Checkpoint table (`Status`, SHA-256 prefix, arch, variant, epoch, F1, MB, classes), `Promote to Live` modal (when enabled), `Refresh Registry` | `api.registeredModels()` on mount; `api.activateModel(filename)` inside modal | Loading, empty CTA -> `model-training`, `Warning` notice when `directActivationEnabled=false`, `Error` notice | Modal backdrop click closes; lacks `role="dialog"` / Escape key; no research disclaimer banner | Subtitle states `"Saved in artifacts/checkpoints/"` only (misses `training_runs/`); `Promote` disabled solely on `directActivationEnabled`, not `user?.role === 'admin'`; tooltip mentions `V17.0 Foundation` | `IMPLEMENTED_NOT_VALIDATED` |
| 9 | Research Reports | `reports` — Operations | `ReportsScreen.tsx` (L1-274) | Public GET | Structured paper layout (Overall KPIs, Partitioning & Provenance, Per-Class table, Uncomputed Metrics + Disclaimers), `Export CSV`, `Export JSON`, `Print / PDF` | `api.evaluation()`, `api.datasetStatus()`, `api.modelInfo()` via `Promise.allSettled` | Loading spinner, empty card when eval unavailable, warning `Notice` on errors | Explicit `RESEARCH ONLY` stamp & Section 4 disclaimer | **No `@media print` in `styles.css`** (`dermavision-premium.css` has `@media print` but isn't imported), so PDF printing dumps sidebar/dark background; CSV builder lacks quote/formula escaping | `PARTIAL` |
| 10 | System Telemetry | `system-monitoring` — Operations | `SystemMonitoringScreen.tsx` (L1-235) | Public GET | Auto-poll toggle (5s), manual Refresh, Accelerator/Host/Checkpoint strips, VRAM bar & stats, Host Disk bar + storage footprint (`data/`, `artifacts/`) | `api.systemMonitoring()` every 5s while `autoRefresh` is true | Loading spinner, `EmptyState` offline fallback, error `Notice` | Native checkbox + scrollable layout; no research disclaimer | Renders bogus `5%` VRAM bar on CPU (`flex: 0.05` when `vram_total_mb === 0`); unguarded `/ telemetry.host.disk_total_gb` division; 5s polling continues in background tabs; telemetry error notice only cleared on next success | `IMPLEMENTED_NOT_VALIDATED` |
| 11 | Settings | `settings` — Operations | `SettingsScreen.tsx` (L1-277) | Public UI; no backend write API | 5 segmented tabs (`general`, `paths`, `training`, `safety`, `api`), theme toggle, read-only path preview, form inputs, `Save Settings`, `Test Connection` | `api.health()` in `api` tab; `localStorage` writes on `Save Settings` (`400ms` simulated delay) | `saving` spinner notice; inline pass/fail text for health test | `<select>` missing `<label htmlFor>`, checkbox labeled; no research disclaimer | **Mock save & UI-only controls:** `apiUrl`, `minSharpness`, `ampFp16`, `language` are never saved; `dv_setting_*` keys are never read back on mount or used anywhere in app; paths (`10,015` vs `24,895` note OK) are static defaults | `PARTIAL` |
| 12 | Notifications | `notifications` — Topbar Bell | `NotificationsScreen.tsx` (L1-129) | Public UI | Filter `All`/`Unread`, click-to-mark-read + deep-link nav (`model-registry` / `system-monitoring`), `Clear All` | Props from `App.tsx` (`ready_ok` or `ready_fail` populated once at startup) | `EmptyState` (`All Caught Up`) | Notification rows use clickable `<div>` instead of `<button>`/`<a>` | Ephemeral client state only; cleared items vanish forever; static string `'Checked on startup'` timestamp; not updated on later refreshes | `PARTIAL` |
| 13 | Profile | `profile` — Topbar User Badge | `ProfileScreen.tsx` (L1-132) | Authenticated profile display; unauth prompt | Unauthenticated empty card -> `Sign In`; authenticated card (`avatar_initials`, `name`, `role`, `institution`, `email`, `user_id`, `active_sessions`), RBAC `permissions` list, `Sign Out` | Props `user`, `onLogout` (`App.tsx` -> `/auth/me` on mount or `login` result) | Explicit unauthenticated `EmptyState` | Semantic lists & buttons; no explicit disclaimer | `UserProfile.last_login` exists in `types.ts` & `/auth/login`, but is omitted by `/auth/me` and never displayed on `ProfileScreen` | `IMPLEMENTED_NOT_VALIDATED` |
| 14 | Login | `login` — Topbar `"Sign In"` / Profile | `LoginScreen.tsx` (L1-145) | Public POST `/auth/login` | Email/password form, show/hide password toggle, `Remember email` checkbox, `Continue Read-Only`, footer provisioning note (`scripts/create_user.py`) | `api.login({ email, password })`; stores `dv_auth_token` & `dv_user_email` in `localStorage` | Loading button, error `Notice` | `htmlFor` labels paired; **password visibility button has `tabIndex={-1}` and no `aria-label`** (keyboard trap) | `remember` writes `dv_user_email` but never initializes `email`/`remember` from `localStorage` on mount; `api.authStatus()` never called to show unconfigured-auth state proactively | `PARTIAL` |
| 15 | Batch Analysis | `batch-analysis` — **ORPHAN** *(Unreachable in UI)* | `BatchAnalysisScreen.tsx` (L1-196) | Unreachable from UI; `POST /batch-predict` unauthenticated | Multi-file picker (up to 50), queue table (`Completed`/`Failed`/`Queued`), row removal, clear queue, `Run Batch Prediction`, `Export Results (CSV)` | `api.predictBatch(files)` | `EmptyState` when queue empty; notice on error/success; partial per-item failure badge | `aria-label` on row delete `<button>`; dropzone has no drag/drop or keyboard click target except inner `<label>`; lacks research disclaimer banner | **Unreachable screen** (`Layout` & screens never link to `batch-analysis`); `<div className="dropzone">` lacks `onDrop`/`onDragOver`; no client size check; CSV export leaks Blob URL (`no URL.revokeObjectURL`) & lacks CSV escaping; name-based result lookup breaks on duplicate filenames | `PARTIAL` *(ORPHAN)* |

---

## 5. User Journeys and Navigation Map

### 5.1 Navigation Architecture
DermaVision AI uses **no URL router** (`window.history` / React Router are absent). Instead, `App.tsx` maintains `const [screen, setScreen] = useState<ScreenId>('dashboard')`, intercepts `'login'` cleanly outside `AppLayout` (lines 154-164), and passes `screen` + `navigate` to `AppLayout` and screens. A secondary `window` `CustomEvent<ScreenId>('dv-navigate')` listener is registered in `App.tsx` (lines 145-152), though no component currently dispatches it.

```mermaid
flowchart LR
    Boot["Mount App\nrefreshStatus()"] --> Dash["Dashboard\n(default screen)"]

    subgraph Sidebar["Sidebar Navigation (Desktop; Broken Toggle on Mobile <=900px)"]
        Dash --- IA["Image Analysis"]
        IA -->|"Inspect Grad-CAM Saliency ->"| XAI["Explainability (Grad-CAM)"]
        XAI -->|"<- Back to Analysis / Upload"| IA
        Dash --- DM["Dataset Manager"]
        DM -->|"Configure Training ->"| TR["Model Training"]
        TR -->|"Inspect Evaluation ->"| EV["Model Evaluation"]
        EV -->|"Export Report ->"| RP["Research Reports"]
        Dash --- EXP["Experiments"]
        EXP -->|"Evaluate (no run_id)"| EV
        EXP -->|"Training CLI Info ->"| TR
        REG["Model Registry"] --- RP
        MON["System Telemetry"] --- SET["Settings"]
    end

    subgraph Topbar["Topbar Global Chrome"]
        Search["Global Search input\n(Enter -> Dataset Manager, drops query)"] --> DM
        Bell["Bell Icon"] --> NOTIF["Notifications Center"]
        NOTIF -->|"linkScreen"| REG
        NOTIF -->|"linkScreen"| MON
        AuthBtn["Sign In / Avatar Badge"] --> LOGIN["Login Screen"]
        AuthBtn --> PROF["Profile Screen"]
        PROF -->|"Sign In"| LOGIN
        PROF -->|"Sign Out"| Dash
        LOGIN -->|"Success / Cancel"| Dash
    end

    ORPHAN["Batch Analysis\n(batch-analysis)\nORPHAN: No incoming UI link"]
```

### 5.2 Key End-to-End Flows & Friction Points
1. **Single-Image Inference & Grad-CAM Flow:** `Dashboard` -> `Image Analysis` (upload or preset) -> `Run PyTorch Inference` -> `Inspect Grad-CAM Saliency` -> `Explainability` (auto-computes for `predicted_code`). *Friction:* Returning to `Explainability` after changing `targetClass` dropdown does not auto-update until manually clicking `Re-Compute Saliency`; `BatchAnalysis` is unreachable.
2. **Research Evaluation & Dissemination Flow:** `Dataset Manager` -> `Model Training` (CLI history) -> `Model Evaluation` -> `Research Reports` (`Export CSV`/`JSON`/`Print`). *Friction:* Selecting a specific experiment row's `"Evaluate"` button in `ExperimentsScreen` fails to carry over `run_id`, and browser printing lacks `@media print` CSS.
3. **Authentication & Protected Admin Actions:** Anonymous read-only users see `Sign In (Read-Only)` -> `LoginScreen` -> `Dashboard` (badge updates to `user.name` / `role`). *Friction:* Clicking `"Re-Validate Integrity"` on `DatasetManagerScreen` while unauthenticated or non-admin triggers an avoidable 401/403 API error rather than prompting role sign-in.

---

## 6. API Integration Matrix

Every method on `api` (`frontend/src/api/client.ts`) and direct `fetch`/media URL was cross-checked against `backend/app/api/router.py` and route handlers. Note `backend/app/main.py` also exposes root `/`, `/health`, and `/ready` outside `/api/v1`.

| # | Client Method (`src/api/client.ts`) | Method & Endpoint | Caller Screen(s) | Request Payload / Params | Backend Handler & Status Codes | Auth (Frontend Sends / Backend Enforces) | Contract / Error / Data Authenticity Notes | Integration Status |
|---|---|---|---|---|---|---|---|---|
| 1 | `api.health()` | `GET /api/v1/health` | `App.tsx`, `SettingsScreen` | None | `health.py:health_check` (`200`) | Token sent if present / Public | Clean liveness probe | `IMPLEMENTED_NOT_VALIDATED` |
| 2 | `api.readiness()` | `GET /api/v1/ready` | `App.tsx` | None | `health.py:readiness_check` (`200` / `503`) | Token sent if present / Public | Real checkpoint & manifest gate; populates startup notification | `IMPLEMENTED_NOT_VALIDATED` |
| 3 | `api.modelInfo()` | `GET /api/v1/model-info` | `App.tsx`, `ReportsScreen` | None | `model_info.py:get_model_info` (`200`) | Public / Public | Backend `torch.load(..., weights_only=False)` uses relative `Path("artifacts/checkpoints/best_model.pt")` | `IMPLEMENTED_NOT_VALIDATED` |
| 4 | `api.predict(file)` | `POST /api/v1/predict` | `ImageAnalysisScreen` | `FormData('file')`, no-cache headers | `predict.py:predict_lesion` (`200`, `400`, `503`) | Public / Public | Matches `Prediction` schema cleanly; `ImageAnalysisScreen` drops `quality` & `uncertainty` blocks cleanly from view (never shown!) | `IMPLEMENTED_NOT_VALIDATED` |
| 5 | `api.predictBatch(files)` | `POST /api/v1/batch-predict` | `BatchAnalysisScreen` *(orphan)* | `FormData('files'[])` | `batch_predict.py:batch_predict` (`200`, `422`, `503`) | Public / Public | **Mismatch:** `batch_predict.py` skips `validate_image_upload` extension/MIME guard; caller screen unreachable | `PARTIAL` *(Orphan UI)* |
| 6 | `api.explain(file, classCode?)` | `POST /api/v1/explain` | `ExplainabilityScreen` | `FormData('file', 'target_class')` | `explain.py:explain_lesion` (`200`, `400`, `503`) | Public / Public | Backend returns `contour_base64 === heatmap_base64` (same blended PNG used twice in overlay & contour tabs) | `PARTIAL` |
| 7 | `api.experiments()` | `GET /api/v1/experiments` | `DashboardScreen`, `ExperimentsScreen` | None | `experiments.py:list_experiments` (`200`) | Public / Public | Null-safe `macro_roc_auc` / `expected_calibration_error` preserved | `IMPLEMENTED_NOT_VALIDATED` |
| 8 | `api.trainingHistory()` | `GET /api/v1/training/history` | `TrainingScreen` | None | `experiments.py:get_training_history` & `admin.py` (`200`) | Public / Public | Duplicate route path also registered at `/api/v1/admin/training/history` in backend | `IMPLEMENTED_NOT_VALIDATED` |
| 9 | `api.datasetStatus()` | `GET /api/v1/admin/dataset/status` | `DashboardScreen`, `DatasetManagerScreen`, `ReportsScreen` | None | `admin.py:get_dataset_status` (`200`) | **Named `/admin/...` but Public GET** | Note reads `data/processed/reports/dataset_integrity_report.json` / `duplicate_report.json` rather than V17.0.4 `artifacts/reports/v17_dataset_governance_audit.json` | `PARTIAL` |
| 10 | `api.validateDataset()` | `POST /api/v1/admin/dataset/validate` | `DatasetManagerScreen` | Empty POST | `admin.py:validate_dataset` (`200`, `401`, `403`) | Sends Bearer / **`require_role("admin")`** | Clicking button while unauth/non-admin triggers `401`/`403` error notice | `IMPLEMENTED_NOT_VALIDATED` |
| 11 | `api.startTraining(config)` | `POST /api/v1/admin/training/jobs` | **None (ORPHAN)** | JSON config | `admin.py:start_training_job` (`401`, `403`, **`501`**) | Sends Bearer / **`require_role("admin")`** | Intentionally returns HTTP `501 Not Implemented` | `NOT_IMPLEMENTED` *(Orphan + 501)* |
| 12 | `api.trainingJob(jobId)` | `GET /api/v1/admin/training/jobs/{job_id}` | **None (ORPHAN)** | `job_id` path param | `admin.py:get_training_job` (`200`, `404`) | Public / Public | Ignores `job_id`, returns `latest_run` summary if artifacts exist; **schema drift** vs `types.ts` `TrainingJob` | `PARTIAL` *(Orphan)* |
| 13 | `api.evaluation(runId?)` | `GET /api/v1/evaluation` | `DashboardScreen`, `EvaluationScreen`, `ReportsScreen` | Optional `?run_id=` *(never passed by UI)* | `experiments.py:get_evaluation` (`200`) | Public / Public | `runId` query parameter supported on client & backend, unused by screens | `IMPLEMENTED_NOT_VALIDATED` |
| 14 | `api.systemMonitoring()` | `GET /api/v1/system/monitoring` | `DashboardScreen`, `SystemMonitoringScreen` | None | `system.py:get_system_monitoring` (`200`) | Public / Public | Scans disk footprint with 10-min cache; note `root = Path(".")` is CWD-dependent | `IMPLEMENTED_NOT_VALIDATED` |
| 15 | `api.registeredModels()` | `GET /api/v1/models/registry` | `RegistryScreen` | None | `registry.py:list_registered_models` (`200`) | Public / Public | Lists relative paths only; detects corrupted `.pt` safely | `IMPLEMENTED_NOT_VALIDATED` |
| 16 | `api.activateModel(filename)` | `POST /api/v1/models/registry/activate` | `RegistryScreen` *(modal disabled)* | `{ filename }` | `registry.py:activate_model` (`400`, `401`, **`403`**) | Sends Bearer / **`require_role("admin")`** | Intentionally locked HTTP `403` in V17.0 (`direct_activation_enabled: false`) | `BLOCKED` *(Policy Lock)* |
| 17 | `api.datasetExplorer(params)` | `GET /api/v1/dataset/explorer` | `DatasetManagerScreen` | `page`, `page_size`, `split`, `dx`, `search` | `dataset_explorer.py:explore_dataset` (`200`, `422`) | Public / Public | Error caught silently with `console.error` (no user error notice in UI!) | `IMPLEMENTED_NOT_VALIDATED` |
| 18 | `api.datasetImageUrl(imageId)` | `GET /api/v1/dataset/image/{image_id}` | `ImageAnalysisScreen` (`fetch`), `DatasetManagerScreen` (`<img>`) | Path `image_id` | `dataset_explorer.py:get_dataset_image` (`200`, `400`, `403`, `404`) | Browser image/fetch / Public | Backend regex `^[A-Za-z0-9_-]+$` + `RAW_DATA_ROOT` containment prevents traversal | `IMPLEMENTED_NOT_VALIDATED` |
| 19 | `api.authStatus()` | `GET /api/v1/auth/status` | **None (ORPHAN)** | None | `auth.py:auth_status` (`200`) | Public / Public | Never called by `LoginScreen`; minor schema drift (`auth_scheme` omitted in TS type) | `PARTIAL` *(Orphan)* |
| 20 | `api.login(credentials)` | `POST /api/v1/auth/login` | `LoginScreen` | `{ email, password }` | `auth.py:login` (`200`, `400`, `401`, `503`) | Public / scrypt + `dv1.` token | Properly handles unprovisioned store (`503`) and bad password (`401`) | `IMPLEMENTED_NOT_VALIDATED` |
| 21 | `api.logout()` | `POST /api/v1/auth/logout` | `App.tsx` | None (Bearer header) | `auth.py:logout` (`200`) | Bearer / Optional Bearer (`revoke_token`) | Clears `dv_auth_token` in `localStorage` | `IMPLEMENTED_NOT_VALIDATED` |
| 22 | `api.currentUser()` | `GET /api/v1/auth/me` | `App.tsx` | None (Bearer header) | `auth.py:get_me` (`200`, `401`) | Bearer / **`get_current_user`** | **Schema gap:** `UserProfile.last_login` (required in `types.ts:304`) is NOT returned by `/auth/me` | `PARTIAL` |

*(Client also exposes static string field `api.baseUrl`.)*

### 6.1 Canonical 7-Class Taxonomy Verification
Verified **100% consistent** across frontend and backend in code order `['akiec', 'bcc', 'bkl', 'df', 'mel', 'nv', 'vasc']`:
- `frontend/src/types.ts` (L318-326 `classes`): `akiec`, `bcc`, `bkl`, `df`, `mel`, `nv`, `vasc`
- `frontend/src/screens/DashboardScreen.tsx` (L31 `CANONICAL_CODES`): matches
- `frontend/src/screens/DatasetManagerScreen.tsx` (L91 `canonicalOrder`): matches
- `frontend/src/screens/EvaluationScreen.tsx` (L25 `CANONICAL_CLASSES`): matches
- `frontend/src/screens/ReportsScreen.tsx` (L22 `CANONICAL_CLASSES`): matches
- `backend/app/core/config.py` (L12 `CLASSES`), `backend/app/services/inference_service.py` (L100), `backend/app/api/routes/experiments.py` (L23): all match cleanly (`SCC` never conflated with `akiec`).

---

## 7. State Management and Reusable Components

### 7.1 State Ownership Model
- **Root State (`App.tsx`):** Owns navigation (`screen`), persistent UI theme (`theme` -> `localStorage['dv_theme']`), session profile (`user`), startup alerts (`notifications`), startup API status (`apiOnline`, `readiness`, `model`), and shared cross-screen inference context (`file` & `prediction` shared between `ImageAnalysisScreen` and `ExplainabilityScreen`). `activeJob` / `setActiveJob` are dead props initialized to `null` and never updated.
- **Persistence Keys in `localStorage`:** `dv_theme`, `dv_auth_token`, `dv_user_email` (write-only bug), `dv_setting_mel_thresh`, `dv_setting_batch`, `dv_setting_epochs` (write-only bug).
- **HTTP Client State (`api/client.ts`):** Stateless wrapper reading `localStorage.getItem('dv_auth_token')` per request with a hardcoded 10-second `AbortController` timeout. No central 401 interceptor clears `user` mid-session when a token expires after startup.

### 7.2 Reusable Components Inventory
- **`components/Layout.tsx` (`AppLayout`):** Left fixed sidebar (`260px`, collapsible to `76px`), sticky topbar (`68px`), breadcrumbs, search input, API online badge, theme toggle, notification dot button, and user profile / sign-in trigger.
- **`components/UI.tsx`:** Exports 8 lightweight presentational primitives: `PageHeading`, `Card`, `EmptyState`, `StatusPill`, `Notice`, `ResearchNotice`, `Loading`, `MetricValue`. Notice `ResearchNotice` is defined (L26-28) but **never imported by any screen**.
- **Duplicate Helpers:** Multiple screens redefine local `CLASS_NAME_MAP` / `CANONICAL_CLASSES` instead of consuming `classes` from `types.ts` cleanly (`DashboardScreen`, `DatasetManagerScreen`, `EvaluationScreen`, `ReportsScreen`), and no shared CSV exporter or ErrorBoundary component exists.

---

## 8. Design System, UX, Accessibility and Responsiveness

### 8.1 Visual Design Tokens & Critical Stylesheet Mismatch
- **Active Fonts (`styles.css` L1, L34-36):** Loads external Google Fonts (`DM Sans`, `Manrope`, `JetBrains Mono`) — note offline environments fall back cleanly to `-apple-system, BlinkMacSystemFont, Consolas`, though external Google Fonts URL leaks outbound font requests unless self-hosted.
- **Active Color Palette (`styles.css` L6-61):** Supports `:root` dark (`#071426` canvas, `#0D2038` cards, `#2388F5` primary blue, `#14C8B8` teal) and `[data-theme='light']` (`#F8FAFC` canvas, `#FFFFFF` cards, dark `#091A30` sidebar preserved).
- **Broken Styling Inheritance (High-Impact Finding):**
  - `UI.tsx` and all screens rely heavily on `.status-pill.tone-{good|warning|danger|neutral}`, `.notice.notice-{info|warning|error}`, `.empty-state`, `.loading`, `.spin`, `.metric-box`, `.metric-value`, `.cm-diag`, `.cm-error`, `.cm-header-cell`, `.cm-row-label`, `--teal-soft`, and `--surface-muted`.
  - None of those exist in `frontend/src/styles.css`! Meanwhile, `frontend/src/screens/dermavision-premium.css` contains `.notice`, `.empty-state`, `.loading`, `.spin`, `.metric-box`, `.metric-value`, `.status-pill` (though with `.good` rather than `.tone-good`), `@media print`, `@media (prefers-reduced-motion: reduce)`, and `:focus-visible`, **but `dermavision-premium.css` is completely unimported** and targets a light-only `.sidebar` / `.app-shell` grid layout incompatible with `Layout.tsx`'s `.dv-sidebar` / `.main-wrapper`!
  - Even within `styles.css`, rules are duplicated at lines 454-977 and 980-1900 (`.grid-2`/`.grid-cols-2`, `.abcd-item`/`.abcd-card`, `.dataset-grid` redefined at L863 vs L1567).

### 8.2 UX, Accessibility & Performance Findings
- **Accessibility Gaps (Code-Verified):**
  1. Missing `:focus-visible` indicator rules in active `styles.css` (and `.button { outline: none; }` removes native browser focus ring without replacement!).
  2. Clickable non-button `<div>` elements without `role="button"`, `tabIndex`, or `onKeyDown`: dataset gallery cards (`DatasetManagerScreen.tsx:323`), notification rows (`NotificationsScreen.tsx:82`), and profile badge (`Layout.tsx:230`).
  3. Keyboard-inaccessible controls: `LoginScreen.tsx:90` sets `tabIndex={-1}` on password show/hide toggle; `EvaluationScreen.tsx:263` only triggers cell detail tooltip on `onMouseEnter` (no click/focus/keyboard arrow support).
  4. Missing `aria-label` on icon-only buttons (`Layout.tsx` theme/bell buttons have `title` only; modal `X` buttons and hamburger button lack accessible labels) and missing `aria-modal="true"` / Escape-key closing / focus trap on `DatasetManagerScreen` and `RegistryScreen` modals.
  5. No `@media (prefers-reduced-motion: reduce)` rule in active `styles.css`.
- **Responsiveness Gaps:**
  - `Layout.tsx:173` hardcodes `style={{ display: 'none' }}` on the hamburger menu button with no responsive CSS override below `900px`, locking mobile users out of navigation.
  - `ReportsScreen.tsx` `.report-kpi-row` uses inline `gridTemplateColumns: 'repeat(4, 1fr)'`, overflowing narrow mobile viewports (`<600px`).
  - Fixed `320px` square `ExplainabilityScreen` canvas crowds very narrow mobile screens.
- **Performance Hypotheses (Unmeasured in Runtime):**
  - Topbar `SettingsScreen` / `ImageAnalysisScreen` presets fetch raw dataset image bytes without resize/thumbnail query params (`datasetImageUrl`), and `DatasetManagerScreen` loads full-resolution raw ISIC/HAM images (up to 1024x1024 or larger) into `120px` thumbnail grids (24 per page).
  - `SystemMonitoringScreen` polls every 5s without checking `document.visibilityState`.
  - No route-level `React.lazy` code splitting (`15` screens bundled in single `index-*.js`, historically `283.38 kB` / `79.56 kB` gzip).

---

## 9. Data Authenticity and Security Findings

### 9.1 Data Authenticity & Clinical/Research Presentation
- **Positive Controls Verified:** Zero hardcoded fallback arrays (`FALLBACK_EXPERIMENTS`), demo users, or banned synthetic metrics exist in `frontend/src/` (`test_v17_data_authenticity.py` checks these statically). Empty/null/uncomputed metrics (`macro_roc_auc`, `expected_calibration_error`) render `'—'` or `'Not computed'` cleanly. Promoted notices cleanly present `"Educational and research use only. Not a medical device."` across Dashboard, Image Analysis, Explainability, Evaluation, and Reports.
- **Residual Authenticity Risks:**
  1. `DatasetManagerScreen.tsx` lines 289-291 hardcode old HAM10000 split totals `(7,007)`, `(1,499)`, `(1,509)` in filter labels while the actual unified dataset contains `17,423 / 3,731 / 3,741` (`24,895`).
  2. `ImageAnalysisScreen.tsx` describes `probabilities` as `"calibrated probabilities"` / `"Calibrated Diagnostic Probabilities"` even when active champion checkpoint temperature `T = 1.0` and `ECE` is uncomputed (`null`), potentially implying empirical calibration before Phase 17 calibration is run.
  3. `ImageAnalysisScreen.tsx:250` uses truthiness `prediction.confidence ? ...` instead of `prediction.confidence != null`, which falls back cleanly to `probabilities[predicted_code]` except if `0` is handled identically, and omits `prediction.quality` (`quality_verdict`, sharpness warning) and `prediction.uncertainty` flags returned by the backend schema! That means **uncertain/blurry predictions flagged by the backend (`uncertainty.flagged === true`, `quality.quality_verdict`) are silently ignored by the UI!**
  4. `ReportsScreen` & `DatasetManagerScreen` surface `datasetStatus`, which backend `admin.py` reads from `data/processed/reports/dataset_integrity_report.json` / `duplicate_report.json` rather than V17.0.4 `artifacts/reports/v17_dataset_governance_audit.json` (and Gate 7 / `dependent_training_allowed` status is not displayed anywhere in the UI).

### 9.2 Frontend Security Posture
- **Positive Security Controls:** Vite (`127.0.0.1:5173`) and FastAPI CORS (`localhost:5173`, `localhost:3000`, `127.0.0.1:5173`) enforce localhost containment; no credentials/secrets or private patient metadata are embedded in `frontend/src/`; no `dangerouslySetInnerHTML` in normal TSX render paths.
- **Security Findings:**
  1. **Bearer Token in `localStorage` (`FE-SEC-001`):** `dv_auth_token` (`dv1.` HMAC bearer token) is stored in `localStorage`, making it readable to any same-origin XSS.
  2. **DOM `innerHTML` Mutation (`FE-SEC-002`):** `DatasetManagerScreen.tsx:337` injects `${item.dx.toUpperCase()}` via `parentElement.innerHTML = ...` on image load error instead of React fallback state.
  3. **Unescaped CSV Export (`FE-SEC-003`):** `BatchAnalysisScreen.tsx:44-51` & `ReportsScreen.tsx:97-109` concatenate raw filenames/values into CSV without CSV quote escaping or formula-injection sanitization (`=`, `+`, `-`, `@`).
  4. **Role-Blind Admin Buttons (`FE-SEC-004`):** `DatasetManagerScreen` exposes `"Re-Validate Integrity"` (`POST /admin/dataset/validate`) and `RegistryScreen` gates `"Promote to Live"` only on `directActivationEnabled`, not `user?.role === 'admin'`. Backend RBAC protects the endpoints (`401`/`403`), but UI role awareness is missing.
  5. **No Global 401 Session Expiry Handler (`FE-SEC-005`):** If a token expires (`3600s` default TTL) or the server restarts with a new `_EPHEMERAL_SECRET`, subsequent API calls fail without clearing stale `user` state in `App.tsx`.

---

## 10. Runtime / Build / Test Evidence and Gaps

### 10.1 Current Audit Run (`NOT_EXECUTED`)
Command execution is blocked in this sandbox (`powershell` executable not found in `%PATH%`), so runtime frontend checks could not be executed in this session:
- `npm.cmd run build` (`tsc -b && vite build`): **`NOT_EXECUTED`**
- `npx tsc --noEmit`: **`NOT_EXECUTED`**
- Frontend JS/TS unit/component/E2E tests: **`NOT_EXECUTED` (and none exist in `frontend/`)**

### 10.2 Existing Automated Test Coverage Relevant to Frontend
Backend pytest suites in `tests/` cover API contract and data authenticity expectations indirectly:
- `tests/test_v17_data_authenticity.py` (L137-161 `test_static_runtime_scan_has_no_banned_v15_fake_literals`): Scans `frontend/src/**/*.{ts,tsx}` to verify zero banned V15/V16 fake literals.
- `tests/test_v17_inference_and_gradcam_smoke.py` & `tests/test_v17_security_and_champion.py`: Verify backend endpoints consumed by the frontend (`/predict`, `/explain`, `/auth/login`, `/auth/me`, `/models/registry`, `/dataset/image/{id}`).
- **Critical Gap:** Zero Vitest / React Testing Library / Playwright tests exist in `frontend/` to catch broken CSS classes, unreachable screens, missing drop handlers, dead settings, or keyboard traps.

### 10.3 Dated Historical Reference Only (Pre-Audit Host Runs)
- `docs/v17/V17_BASELINE_SNAPSHOT.json` (`captured_at: "2026-12-02"`, timestamp `2026-12-02T10:44:28Z`) records an earlier host run where `npm run build` (`tsc -b && vite build`) exited `0` (`vite v6.4.5`, `1597 modules transformed`, built in `1.73s` producing `dist/index.html`, `dist/assets/index-DUbVRgm-.css`, `dist/assets/index-DFocl3qQ.js`). This is historical context only and does not verify current runtime behavior or UI interaction quality.

### 10.4 Exact Host Validation Commands
Run in PowerShell from `frontend/`:
```powershell
cd "c:\IMPLEMENTAION LEVEL OF WORK\Dermavision AI\frontend"
npm.cmd run build
npx tsc --noEmit
npm.cmd run dev
```

---

## 11. Prioritized Enhancement Backlog and Acceptance Criteria

| ID | Category | User Problem | Current Source Evidence | Proposed Enhancement | Affected Files / Screens | Backend Dependencies | Acceptance Tests | Complexity | Priority | Order |
|---|---|---|---|---|---|---|---|---|---|---|
| `FE-FIX-001` | Bug Fix | Dozens of UI primitives (`StatusPill`, `Notice`, `EmptyState`, `Loading`, `.spin`, `.metric-box`, confusion matrix highlights) are unstyled because classes live in unimported `dermavision-premium.css` while `styles.css` omits them | `components/UI.tsx`, `styles.css`, `screens/dermavision-premium.css` | Reconcile missing selectors (`status-pill`, `notice`, `empty-state`, `loading`, `spin`, `metric-box`, `metric-value`, `cm-diag`/`cm-error`, `--teal-soft`, `--surface-muted`, `@media print`, `:focus-visible`, `prefers-reduced-motion`) into active `styles.css` supporting dark & light themes; delete or archive orphan CSS after merge | `styles.css`, `EvaluationScreen.tsx`, `UI.tsx`, `screens/dermavision-premium.css` | None | Visual screenshot check (dark + light + print) + CSS lint verifying every class in TSX exists in `styles.css` | S | **P0** | 1 |
| `FE-FIX-002` | Bug Fix / A11y | Mobile users (`<=900px`) cannot open the sidebar because the menu button has inline `display: none` with no responsive rule | `components/Layout.tsx:171-177`, `styles.css:946-955` | Add responsive CSS class `.mobile-menu-btn` shown at `<=900px` with `aria-label="Open navigation menu"` and `aria-expanded={mobileOpen}` | `Layout.tsx`, `styles.css` | None | Browser viewport test at `375px` & `1280px` verifying drawer opens/closes cleanly | S | **P0** | 2 |
| `FE-FIX-003` | Safety / Authenticity | Backend uncertainty (`uncertainty.flagged`) and image quality warnings (`quality.quality_verdict`) from `/predict` are silently dropped in the UI | `ImageAnalysisScreen.tsx:223-366`, `backend/app/services/inference_service.py:227-269` | Render explicit Uncertainty Warning & Image Quality Verdict banners whenever `prediction.uncertainty?.flagged` or low sharpness/contrast is returned; clarify uncalibrated `T=1.0` status dynamically from `model_version` / `modelInfo` | `ImageAnalysisScreen.tsx`, `App.tsx` | Existing `Prediction` fields (`quality`, `uncertainty`) already returned | Component test with `uncertainty.flagged=true` & low `sharpness_score` asserts visible warning banners | S | **P0** | 3 |
| `FE-FIX-004` | Bug Fix | Stale hardcoded HAM10000 counts (`7,007 / 1,499 / 1,509`) shown in `DatasetManager` split dropdown; unsafe `innerHTML` on image error | `DatasetManagerScreen.tsx:289-291,334-338` | Populate split counts dynamically from `status?.split_counts`; replace DOM `innerHTML` fallback with React state for broken thumbnails + display user error notice when `loadExplorer` fails | `DatasetManagerScreen.tsx` | None | Unit test verifies dynamic `split_counts` labels and zero raw DOM `innerHTML` mutation on `<img>` `onError` | S | **P0** | 4 |
| `FE-FIX-005` | Bug Fix | `ExplainabilityScreen` shows stale heatmap when changing `targetClass` dropdown & shows hardcoded CBAM prose even on baseline models | `ExplainabilityScreen.tsx:49-79,274-315` | Auto-recompute or clear stale heatmap/centroid immediately on `targetClass` change; read active model variant metadata from `App.tsx`/`modelInfo` instead of static `CBAM` copy | `ExplainabilityScreen.tsx`, `App.tsx` | Optional backend fix so `contour_base64` differs from `heatmap_base64` | Component test verifies changing `<select>` updates or clears heatmap cleanly | S | **P1** | 5 |
| `FE-FIX-006` | Bug Fix / UX | `BatchAnalysisScreen` is completely unreachable in UI, lacks drag-and-drop `onDrop`, and leaks CSV Blob URLs without escaping | `App.tsx:262`, `Layout.tsx:36-53`, `BatchAnalysisScreen.tsx:41-99,126` | Add `Batch Analysis` link/tab from `ImageAnalysisScreen` (or `Workspace` nav), add real `onDrop`/15MB/MIME validation, fix duplicate-filename keying, revoke Blob URLs, escape CSV formulas | `Layout.tsx`, `ImageAnalysisScreen.tsx`, `BatchAnalysisScreen.tsx` | Backend `batch_predict.py` should call `validate_image_upload` | RTL test verifying navigation to batch screen, file drop, 15MB rejection & CSV escaping | M | **P1** | 6 |
| `FE-FIX-007` | Bug Fix | `ExperimentsScreen` `"Evaluate"` button drops `run_id`; `EvaluationScreen` cannot switch runs | `ExperimentsScreen.tsx:163-169`, `EvaluationScreen.tsx:41` | Pass `selectedRunId` through `App.tsx` navigation/state and call `api.evaluation(selectedRunId)` with a run selector dropdown | `App.tsx`, `ExperimentsScreen.tsx`, `EvaluationScreen.tsx` | Existing `GET /api/v1/evaluation?run_id=` | Clicking `Evaluate` on run X loads run X metrics cleanly | S | **P1** | 7 |
| `FE-FIX-008` | Bug Fix / Security | Global search drops query string; `LoginScreen` ignores saved `dv_user_email` and skips `authStatus()`; `SettingsScreen` fakes save; stale 401 session lingers | `Layout.tsx:185-196`, `LoginScreen.tsx:13-32`, `SettingsScreen.tsx:26-47`, `api/client.ts:36-40` | Thread search text to `DatasetManager`; restore `dv_user_email` on Login mount & query `authStatus()`; persist or clearly mark read-only YAML settings; dispatch session-expired handler on `401` | `App.tsx`, `Layout.tsx`, `LoginScreen.tsx`, `SettingsScreen.tsx`, `api/client.ts` | `/auth/me` should return `last_login` | Test `401` triggers `user -> null`; remembered email prefills login form | M | **P1** | 8 |
| `FE-FEAT-001` | Feature / Governance | UI displays legacy `dataset_integrity_report.json` / `duplicate_report.json` stats, hiding V17.0.4 Gate 7 status, `dependent_training_allowed`, `197` quarantine overlaps, `24,895` missing `patient_id`, and `v17_clean_candidate/` approval status | `DatasetManagerScreen.tsx`, `ReportsScreen.tsx`, `TrainingScreen.tsx`, `backend/app/api/routes/admin.py` | Surface V17.0.4 Governance & Gate 7 Readiness panel (`algorithm_version`, `integrity_gate_passed`, `dependent_training_allowed`, `training_block_reasons`, `v17_clean_candidate` `PENDING_EXPLICIT_APPROVAL` status, CLI workflow update showing all 7 gates) without bypassing Gate 7 | `DatasetManagerScreen.tsx`, `TrainingScreen.tsx`, `ReportsScreen.tsx`, `types.ts` | New/extended backend endpoint exposing safe metadata from `v17_dataset_governance_audit.json` & `v17_clean_candidate/dataset_version.json` | Mocked API tests asserting blocked training notice displays when `dependent_training_allowed=false` | M | **P1** | 9 |
| `FE-FIX-009` | A11y / Security | Missing keyboard focus styles, `tabIndex={-1}` on password toggle, clickable `<div>`s, hover-only confusion matrix tooltip, role-blind admin action buttons | `Layout.tsx`, `LoginScreen.tsx`, `EvaluationScreen.tsx`, `DatasetManagerScreen.tsx`, `RegistryScreen.tsx`, `ProfileScreen.tsx` | Convert clickable divs to native `<button>`, restore `tabIndex` + `aria-label` on password toggle, support click/keyboard focus on 7x7 matrix cells, add modal focus/Escape handling, disable/annotate admin-only buttons when `user?.role !== 'admin'` | All affected screens + `styles.css` | None | Keyboard-only navigation & automated `axe` / RTL accessibility assertions pass | M | **P2** | 10 |
| `FE-FEAT-002` | QA / Tooling | Zero automated frontend unit/component/integration tests exist | `frontend/package.json` | Add `vitest`, `@testing-library/react`, `@testing-library/user-event`, `jsdom` + component test suite covering API mocking, Upload/Predict/Grad-CAM/Auth/Matrix/Dataset Explorer flows | `frontend/package.json`, `frontend/src/__tests__/` | None (uses MSW/fetch mocks) | `npm test` passes cleanly in CI/host without backend dependency | M | **P2** | 11 |
| `FE-FEAT-003` | Performance / UX | Raw full-size ISIC/HAM images downloaded for 120px grid thumbnails; no route lazy splitting; background 5s polling continues off-tab | `DatasetManagerScreen.tsx`, `SystemMonitoringScreen.tsx`, `App.tsx` | Pause `setInterval` when `document.hidden`; lazy-load secondary screens (`React.lazy`); request backend resized thumbnails (`?w=256`) | `App.tsx`, `DatasetManagerScreen.tsx`, `SystemMonitoringScreen.tsx` | Backend optional `?size=` thumbnail query param on `/dataset/image/{id}` | Reduced image payload & paused background requests when hidden | M | **P3** | 12 |

*Notice Cross-Team Dependencies:* `FE-FEAT-001` requires safe V17.0.4 governance & candidate status metadata exposed by backend `/admin/dataset/status` (or a dedicated read-only governance endpoint); `FE-FIX-006` benefits from adding `validate_image_upload` to backend `/batch-predict`; `FE-FIX-008` aligns `/auth/me` with `UserProfile.last_login`. None alter the V16 champion checkpoint or bypass Gate 7.

---

## 12. Recommended Implementation Sequence and Questions Requiring Approval

1. **Wave 1 — Visual & Critical Safety Quick Wins (No Backend Changes):** `FE-FIX-001` (reconcile missing CSS primitives & print styles), `FE-FIX-002` (fix mobile drawer button), `FE-FIX-003` (surface backend uncertainty/quality warnings & calibrate wording), `FE-FIX-004` (fix stale `7,007/1,499/1,509` split counts & `innerHTML`).
2. **Wave 2 — Flow Completeness & Accessibility Hardening:** `FE-FIX-005` (`Explainability` auto-clear/recompute), `FE-FIX-006` (wire `BatchAnalysisScreen`), `FE-FIX-007` (pass `run_id`), `FE-FIX-008` (global search, remembered email, truthful settings), `FE-FIX-009` (keyboard/ARIA/role awareness).
3. **Wave 3 — V17 Governance Visibility, Test Harness & Optimization:** `FE-FEAT-001` (Gate 7 & V17.0.4 governance UI paired with backend route update), `FE-FEAT-002` (Vitest + RTL harness), `FE-FEAT-003` (thumbnail sizing, `React.lazy`, visibility-aware polling).

**Questions Requiring User / Lead Approval Before Implementing:**
1. Which visual identity should be authoritative going forward: the **Dark Research Dashboard (`styles.css`)** with light toggle, or the light-only clinical paper palette (`dermavision-premium.css`)?
2. Should `BatchAnalysisScreen` be a dedicated Workspace sidebar item (`batch-analysis`) or a segmented mode tab inside `Image Analysis`?
3. Should interactive `SettingsScreen` controls (`melanomaThreshold`, `minSharpness`, `defaultEpochs`) remain removed/read-only (reflecting YAML/CLI provenance) or be wired cleanly to persisted user/backend configs with admin RBAC?

---

## 13. Evidence Index & Summary Counts

### 13.1 Verified Source Evidence Index
- Git identity: `.git/HEAD` (`ref: refs/heads/main`), `.git/refs/heads/main` (`6e306ae4f18944fa9824cd8de50081e1aabeb7b9`).
- Package/Build/Config: `frontend/package.json` (L1-23), `frontend/package-lock.json` (L1-100, L200-700, L900-1919), `frontend/node_modules/*/package.json` (direct deps L1-15), `frontend/vite.config.ts` (L1-16), `frontend/tsconfig.json` (L1-20), `frontend/index.html` (L1-14), `frontend/dist/index.html` (L1-15), `frontend/.env.example` (L1-2), `.env.example` (L1-14).
- Core App & Types: `frontend/src/main.tsx` (L1-10), `frontend/src/App.tsx` (L1-291), `frontend/src/types.ts` (L1-326), `frontend/src/api/client.ts` (L1-130), `frontend/src/components/Layout.tsx` (L1-260), `frontend/src/components/UI.tsx` (L1-37), `frontend/src/styles.css` (L1-1900), `frontend/src/screens/dermavision-premium.css` (L1-284), `frontend/src/screens/index.tsx` (L1-15).
- Screens: `LoginScreen.tsx` (L1-145), `DashboardScreen.tsx` (L1-446), `ImageAnalysisScreen.tsx` (L1-373), `BatchAnalysisScreen.tsx` (L1-196), `ExplainabilityScreen.tsx` (L1-325), `DatasetManagerScreen.tsx` (L1-424), `TrainingScreen.tsx` (L1-207), `EvaluationScreen.tsx` (L1-371), `ExperimentsScreen.tsx` (L1-187), `RegistryScreen.tsx` (L1-229), `ReportsScreen.tsx` (L1-274), `SystemMonitoringScreen.tsx` (L1-235), `SettingsScreen.tsx` (L1-277), `NotificationsScreen.tsx` (L1-129), `ProfileScreen.tsx` (L1-132).
- Backend Counterparts & Historical Logs: `backend/app/main.py` (L1-84), `backend/app/core/config.py` (L1-14), `backend/app/core/security.py` (L1-363), `backend/app/api/router.py` (L1-27), `backend/app/api/routes/{health,model_info,predict,batch_predict,explain,admin,experiments,system,registry,dataset_explorer,auth}.py`, `backend/app/schemas/prediction.py` (L1-78), `backend/app/services/{inference_service,explain_service,image_validation}.py`, `tests/test_v17_data_authenticity.py` (L1-161), `docs/v17/V17_BASELINE_SNAPSHOT.json`.

### 13.2 Calculated Audit Counts
- **Discovered Screen Modules (`frontend/src/screens/*Screen.tsx`):** **15** total (**14** reachable in UI: **11** via sidebar + **3** via topbar; **1** orphan/unreachable: `BatchAnalysisScreen`; plus **8** backward-compatibility route aliases normalizing in `App.tsx`/`Layout.tsx`).
- **Screen Status Breakdown:** `VERIFIED_RUNTIME`: **0** (`NOT_EXECUTED` in sandbox) | `IMPLEMENTED_NOT_VALIDATED`: **7** (`Dashboard`, `ImageAnalysis`, `Training`, `Experiments`, `Registry`, `SystemMonitoring`, `Profile`) | `PARTIAL`: **8** (`Explainability`, `DatasetManager`, `Evaluation`, `Reports`, `Settings`, `Notifications`, `Login`, `BatchAnalysis`) | `PLACEHOLDER`/`BLOCKED`/`NOT_IMPLEMENTED`: **0**.
- **API Client Endpoints / Helpers (`frontend/src/api/client.ts`):** **22** items on `api` (**20** `request()` endpoints + **1** URL builder helper `datasetImageUrl` + **1** static `baseUrl` field; **21** total backend endpoints referenced). Breakdown across the 22 endpoint/helper rows: `IMPLEMENTED_NOT_VALIDATED`: **14**, `PARTIAL`: **6** (including 2 orphans `trainingJob`, `authStatus`), `BLOCKED`: **1** (`activateModel` HTTP `403` V17.0 lock), `NOT_IMPLEMENTED`: **1** (`startTraining` orphan + HTTP `501`). Total orphan helpers in `client.ts`: **3** (`startTraining`, `trainingJob`, `authStatus`) + **1** helper used only by an orphan screen (`predictBatch`).
- **Prioritized Enhancement Backlog Items:** **12** total (**9** bug/safety/a11y fixes, **3** new features/tooling/perf). By priority: **P0 = 4**, **P1 = 5**, **P2 = 2**, **P3 = 1**.
- **Uninspected / Unexecuted Items:** Live browser rendering, interactive mouse/keyboard/focus behavior, runtime HTTP requests/timeouts, `npm run build` / `tsc --noEmit` in current turn (`NOT_EXECUTED`), and filesystem glob enumeration of any non-imported files under `frontend/`.
