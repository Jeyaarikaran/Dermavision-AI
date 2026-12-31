---
name: security-audit
description: >-
  Guides authentication, RBAC, upload security, path-traversal prevention,
  sensitive-data protection, rate/concurrency limiting, sanitized errors, and
  dependency hygiene in DermaVision AI. Use when auditing or modifying auth,
  uploads, routes, exports, or dependencies.
---

# Security Audit & Containment

## Activation Description

Use when implementing or reviewing authentication, RBAC permissions, multipart file uploads, path resolution, CSV/HTML/JSON exports, CORS/security headers, rate limits, or third-party dependencies in DermaVision AI.

## Purpose and Scope

Protects DermaVision AI against unauthorized administrative access, path traversal, malicious/oversized image uploads, secret leakage, CSV/DOM injection, and unauthorized exfiltration of uploaded dermoscopic images.

## Repository-Specific Context

- **Auth & RBAC (`backend/app/core/security.py`, `backend/app/api/routes/auth.py`, `scripts/create_user.py`):** Salted `scrypt` (`n=16384, r=8, p=1`), HMAC-SHA256 `dv1.` expiring bearer tokens, in-memory token revocation (`_REVOKED_JTIS`), roles `viewer` / `researcher` / `admin` via `require_role(...)`, env vars `DERMAVISION_AUTH_SECRET`, `DERMAVISION_TOKEN_TTL_SECONDS`, `DERMAVISION_USERS_FILE` (default `artifacts/auth/users.json`). Zero hardcoded passwords or static bearer tokens.
- **Upload & Path Containment:** `backend/app/services/image_validation.py` (`15 MB` cap, `40M` pixel ceiling, magic bytes, EXIF strip, `MAX_BATCH_FILES=16`, `MAX_BATCH_TOTAL_MB=64`), `backend/app/api/routes/dataset_explorer.py` (`_SAFE_IMAGE_ID_RE = ^[A-Za-z0-9_-]+$` + `resolved.relative_to(RAW_DATA_ROOT)`), `backend/app/api/routes/registry.py` (relative paths only, `../` rejection -> `400`, V17 `403` activation lock).
- **HTTP Hardening (`backend/app/main.py`):** Localhost-only CORS origins, `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, sanitized HTTP 500 handler.
- **Frontend Safety:** `BatchAnalysisScreen.tsx` CSV formula neutralization (`escapeCsvCell`), React state rendering instead of `innerHTML`, `401` session cleanup (`dv-session-expired`).

## Mandatory Engineering Rules

1. **RBAC & Auth Enforcement:** Protect every mutating or admin route (`POST /admin/dataset/validate`, `GET /admin/training/history`, `POST /admin/training/jobs`, `GET /admin/training/jobs/{job_id}`, `POST /models/registry/activate`) with `Depends(require_role("admin"))`. Keep `/auth/me` and `/auth/logout` strictly authenticated (`401` when missing/expired/revoked).
2. **Strict Path Containment:** Sanitize every user-supplied identifier (`image_id`, `run_id`, `filename`) with strict allowlist regex or `Path(val).name`, resolve paths, and verify `.relative_to(ALLOWED_ROOT)` before reading disk files. Never expose absolute host paths in API JSON or logs.
3. **Upload & Resource Limits:** Enforce streaming byte caps (`HTTP_413_CONTENT_TOO_LARGE`), binary magic-byte checks, EXIF metadata stripping, and bounded concurrency/rate guards on heavy `/predict`, `/batch-predict`, and `/explain` endpoints.
4. **Zero Data Exfiltration & Secret Hygiene:** Never send uploaded medical images, user credentials, bearer tokens, or private records to external third-party APIs without explicit authorization. Never log raw passwords, tokens, raw image bytes, or unredacted secrets; cite environment variable names only in reports.
5. **Safe Output Encoding:** Escape CSV cells starting with `=`, `+`, `-`, `@`, `\t`, `\r` and never assign unescaped strings to `innerHTML` or `dangerouslySetInnerHTML`.
6. **Dependency & Plugin Hygiene:** Never install untrusted third-party packages, skills, or scripts.

## Implementation Workflow

1. Audit route decorators and dependencies in `backend/app/api/routes/` for missing auth/RBAC checks.
2. Trace all file/path inputs (`Path`, `open`, `read_bytes`, `torch.load`) for traversal, symlink escape, and integrity checks.
3. Verify upload routes stream via `read_bounded_upload_bytes` and validate bytes via `validate_image_bytes`.
4. Check API error responses and logs for tracebacks, absolute paths, filenames, or credentials.
5. Add or run security regression tests (`401`, `403`, `400` traversal/magic bytes, `413` oversized).

## Prohibited Actions

- Never add default/demo passwords, static bearer tokens, or `allow_origins=["*"]` with credentials.
- Never load untrusted `.pt` / pickle payloads without `verify_checkpoint_integrity`.
- Never disable RBAC checks or path containment to simplify testing.
- Never transmit uploaded dermoscopic images to external cloud APIs without explicit authorization.

## Validation Commands

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_v17_security_and_champion.py tests/test_v17_inference_and_gradcam_smoke.py tests/test_v17_data_authenticity.py -v
```

## Acceptance Criteria

- Unauthenticated protected requests return `401`; non-admin access to admin routes returns `403`; revoked tokens fail immediately with `401`.
- Traversal inputs (`..`, `*`, `../evil.pt`) and disguised image binaries return `400`; oversized payloads return `413`.
- Serialized responses from `/models/registry`, `/admin/*`, and error handlers contain zero absolute host paths, stack traces, or secrets.

## Failure-Handling Procedure

1. If a security check fails or exposes host paths/unauthenticated access, halt release (`HOLD_VALIDATION_FAILED`) and patch the boundary before proceeding.
2. Never work around missing auth configuration by bypassing `require_role`—surface explicit `/api/v1/auth/status` provisioning guidance instead.
3. If dependency advisories or untrusted packages are encountered, stop and report to the user before installing anything.
