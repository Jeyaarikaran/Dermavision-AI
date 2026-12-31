---
name: fastapi-engineering
description: >-
  Guides FastAPI route handlers, Pydantic v2 schemas, API contracts, async
  threadpool offloading, bounded uploads, explicit HTTP error semantics, and
  backward compatibility in DermaVision AI. Use when modifying backend/app/.
---

# FastAPI Engineering

## Activation Description

Use when creating or modifying REST endpoints, Pydantic response/request schemas, middleware, service-layer wiring, or error handling under `backend/app/` in DermaVision AI.

## Purpose and Scope

Maintains clean, strongly typed, backward-compatible FastAPI `/api/v1` endpoints with non-blocking async execution, bounded upload handling, explicit error semantics, and zero fabricated payloads.

## Repository-Specific Context

- **App Entrypoint & Middleware:** `backend/app/main.py` (`app = FastAPI(..., version="0.17.0")`, localhost CORS, `add_security_headers` setting `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and sanitized 500 JSON fallback).
- **Mounted Routers (`backend/app/api/router.py`, prefix `/api/v1`):** `health` (`/health`, `/ready`), `model_info` (`/model-info`), `predict` (`/predict`), `batch_predict` (`/batch-predict`), `explain` (`/explain`), `experiments` (`/experiments`, `/evaluation`, `/training/history`), `system` (`/system/monitoring`), `registry` (`/models/registry`, `/models/registry/activate`), `dataset_explorer` (`/dataset/explorer`, `/dataset/image/{image_id}`, `/datasets/integrity`), `auth` (`/auth/status`, `/auth/login`, `/auth/logout`, `/auth/me`), `admin` (`/admin/dataset/status`, `/admin/dataset/validate`, `/admin/training/history`, `/admin/training/jobs`, `/admin/training/jobs/{job_id}`).
- **Schemas & Services:** `backend/app/schemas/prediction.py`, `model_info.py`; `backend/app/services/image_validation.py`, `inference_service.py`, `explain_service.py`.
- **Import Path Anchoring:** Project root is 4 `.parent` levels above `backend/app/services/*.py` and `backend/app/api/routes/*.py` (verify `_PROJECT_ROOT / "src"` rather than 3-level paths).

## Mandatory Engineering Rules

1. **Typed Pydantic v2 Contracts:** Define explicit Pydantic models in `backend/app/schemas/` with additive, backward-compatible optional fields when extending existing endpoints (`/predict`, `/explain`, `/admin/dataset/status`, `/evaluation`). Keep `frontend/src/types.ts` synchronized in the same change.
2. **Non-Blocking Async Handlers:** Offload CPU-bound PyTorch inference, Grad-CAM backprop, disk scanning, and system telemetry via `fastapi.concurrency.run_in_threadpool`—never block the Uvicorn event loop in `async def` routes.
3. **Bounded Uploads & Modern Status Constants:** Stream uploads via `read_bounded_upload_bytes` (`UPLOAD_MAX_SIZE_MB = 15`, `MAX_BATCH_FILES = 16`, `MAX_BATCH_TOTAL_MB = 64`) and use `HTTP_413_CONTENT_TOO_LARGE = getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413)` (never deprecated `HTTP_413_REQUEST_ENTITY_TOO_LARGE`).
4. **Explicit Error & Unavailable Semantics:** Use accurate status codes (`400` bad input/class/magic bytes, `401` unauthenticated, `403` RBAC/policy lock, `404` missing run/resource, `413` oversized upload, `429`/`503` overload/unavailable, `501` unsupported in-API training). For optional/missing disk artifacts, return structured `available: false` / `status` metadata rather than crashing or substituting fake defaults.
5. **No-Cache & Provenance Headers:** Set `Cache-Control: no-store, no-cache, must-revalidate, max-age=0` and `X-Request-ID` on inference and explainability responses.
6. **Separation of Concerns:** Keep route modules thin (validation, auth dependencies, headers, HTTP mapping); place ML/image/artifact logic in `backend/app/services/` or `src/dermavision/`.

## Implementation Workflow

1. Inspect the route in `backend/app/api/routes/`, its schema in `backend/app/schemas/`, its service in `backend/app/services/`, and its frontend caller in `frontend/src/api/client.ts`.
2. Design additive schema fields preserving existing keys and types.
3. Verify `_PROJECT_ROOT` and `src/` path resolution works regardless of process CWD.
4. Implement explicit validation, threadpool offloading, and sanitized error handling.
5. Test via `tests/asgi_client.py` (`SyncASGIClient`) covering happy path, error codes, and backward compatibility.

## Prohibited Actions

- Never return unhandled Python tracebacks or absolute host filesystem paths (`C:\...`) in API responses.
- Never silently swallow malformed JSON artifact errors with bare `except Exception: pass`.
- Never break existing `/api/v1` response fields consumed by `frontend/src/api/client.ts` or existing tests.
- Never reintroduce deprecated `status.HTTP_413_REQUEST_ENTITY_TOO_LARGE`.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_data_authenticity.py tests/test_v17_security_and_champion.py tests/test_v17_inference_and_gradcam_smoke.py -v
```

## Acceptance Criteria

- All touched routes validate inputs cleanly, return documented status codes and headers, and serialize without Pydantic validation errors.
- Zero Starlette/FastAPI deprecation warnings during pytest execution.
- Frontend TypeScript types (`frontend/src/types.ts`) match backend schemas without drift.

## Failure-Handling Procedure

1. If an upstream service raises `ModelNotFoundError` or `CheckpointIntegrityError`, return a clear sanitized HTTP `503` (never raw stack traces or fallback mock predictions).
2. If an optional artifact JSON on disk is malformed or stale, expose explicit `MALFORMED_ARTIFACT` / `STALE_*` status rather than masking the defect.
3. If `run_command` is unavailable, read-verify every edited route, schema, and test and mark status `IMPLEMENTED_NOT_VALIDATED`.
