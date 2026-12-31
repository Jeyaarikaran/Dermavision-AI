---
name: automated-testing
description: >-
  Directs pytest unit, ASGI API integration, regression, and numerical-invariant
  testing in DermaVision AI using isolated fixtures and zero-dependency ASGI
  clients. Use when adding tests, fixing test failures, or running validation suites.
---

# Automated Testing (Pytest & Integration)

## Activation Description

Use when authoring, updating, debugging, or executing automated Python tests under `tests/` in DermaVision AI.

## Purpose and Scope

Ensures comprehensive, deterministic, offline-safe verification of PyTorch models, Grad-CAM/Grad-CAM++, FastAPI endpoints, authentication/RBAC, dataset governance, and CLI verification scripts without ever weakening assertions or touching protected V16 baseline artifacts.

## Repository-Specific Context

- **Pytest Configuration (`pyproject.toml`):** `testpaths = ["tests"]`, `pythonpath = [".", "src"]`, `addopts = "-v --tb=short"`.
- **Zero-Dependency ASGI Client:** `tests/asgi_client.py` (`SyncASGIClient`) replaces `httpx`/`TestClient` because `httpx` is not installed in the lean Windows `.venv`.
- **Key Test Suites (`tests/`):**
  - Core ML/Data: `test_config.py`, `test_indexing.py`, `test_data_validation.py`, `test_splits.py`, `test_dataset.py`, `test_model.py`, `test_training.py`.
  - V17 Suites: `test_v17_data_authenticity.py` (banned literal scan, governance status contract, unknown `run_id`), `test_v17_dataset_governance.py` (duplicate accounting, quarantine, Gate 7), `test_v17_duplicate_quality.py` (multiscale crop/vignette regimes), `test_v17_inference_and_gradcam_smoke.py` (CPU predictor, Grad-CAM hooks, upload/batch guards), `test_v17_security_and_champion.py` (champion overwrite, integrity, scrypt/RBAC, traversal), `test_v17_verification_scripts.py` (baseline verifier & clean-candidate builder).
- **Latest Observed Suite Baseline:** `76` collected tests across `17` modules (after V17.0.6 additions).

## Mandatory Engineering Rules

1. **Test Isolation:** Always use `tmp_path` and `monkeypatch` for temporary checkpoints (`pretrained=False`), users files (`DERMAVISION_USERS_FILE`), auth secrets (`DERMAVISION_AUTH_SECRET`), manifests, and governance reports. Never write to `artifacts/checkpoints/best_model.pt` or real `data/manifests/`.
2. **Offline Determinism:** Seed PyTorch/NumPy generators explicitly (`torch.manual_seed`, `np.random.default_rng`), use `tests/asgi_client.py`, and avoid network calls or optional uninstalled libraries (`httpx`, `scipy`, `scikit-learn`).
3. **Preserve Existing Assertions:** Never delete, `@pytest.mark.skip`, `xfail`, or weaken existing test assertions to make a failing test pass—fix the underlying root cause instead.
4. **Test Meaningful Invariants:** Assert concrete numerical and contract invariants: probability normalization (`sum ≈ 1.0`), finite outputs, `0` leaked PyTorch hooks, exact HTTP status codes (`200`/`400`/`401`/`403`/`404`/`413`/`501`), missing/malformed/stale artifact handling, and parameter-randomization/concurrency behavior for XAI.
5. **Exact Failure & Warning Reporting:** Report verbatim collected/passed/failed/skipped counts, warnings, and exit codes from the actual command run after the final edit.

## Implementation Workflow

1. Read existing fixtures in `tests/conftest.py` and the relevant `tests/test_v17_*.py` module before adding new tests.
2. Write focused tests covering both the primary behavior and negative/edge cases (invalid input, malformed artifact, concurrency, RBAC denial).
3. Run targeted test module(s) first, then the complete `pytest -v` suite.
4. Verify zero regressions in `test_static_runtime_scan_has_no_banned_v15_fake_literals` and zero new deprecation warnings.

## Prohibited Actions

- Never skip, delete, or loosen an existing test assertion to conceal a defect.
- Never claim tests passed if `run_command` failed or was not executed after the final file edit.
- Never mutate protected V16 checkpoints, manifests, or `V17_BASELINE_SNAPSHOT.json` inside tests.

## Validation Commands

```powershell
# Targeted V17 suites
.\.venv\Scripts\python.exe -m pytest tests/test_v17_inference_and_gradcam_smoke.py tests/test_v17_security_and_champion.py tests/test_v17_data_authenticity.py -v

# Complete regression suite
.\.venv\Scripts\python.exe -m pytest -v
```

## Acceptance Criteria

- All existing tests plus all newly added tests pass with `0` failures and `0` unexpected skips/warnings.
- All tests execute offline on CPU without modifying tracked baseline artifacts.

## Failure-Handling Procedure

1. On any test failure, inspect the exact traceback and root-cause module rather than patching the test blindly; report `HOLD_VALIDATION_FAILED` if unresolved.
2. If sandbox shell execution fails (`powershell` unavailable on `%PATH%`), verify syntax/imports/assertions by reading edited test files and report `IMPLEMENTED_NOT_VALIDATED` with exact PowerShell commands.
