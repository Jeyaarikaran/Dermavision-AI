"""
DermaVision AI V17 — Security, Local Authentication & RBAC Engine.
Provides scrypt password hashing, HMAC-SHA256 signed expiring session tokens,
token revocation, and FastAPI role-based access control dependencies.

Zero hardcoded default passwords or static bearer tokens.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent

# Ephemeral per-process fallback secret if DERMAVISION_AUTH_SECRET is unset (never a static string)
_EPHEMERAL_SECRET: bytes = secrets.token_bytes(32)
_REVOKED_LOCK = threading.Lock()
_USERS_FILE_LOCK = threading.Lock()
_REVOKED_JTIS: Dict[str, int] = {}
_DUMMY_SCRYPT_HASH: Optional[str] = None

ROLE_PERMISSIONS: Dict[str, List[str]] = {
    "viewer": [
        "read:dashboard",
        "read:evaluation",
        "read:datasets",
        "read:models",
    ],
    "researcher": [
        "read:dashboard",
        "read:evaluation",
        "read:datasets",
        "read:models",
        "inference:predict",
        "inference:explain",
        "reports:export",
    ],
    "admin": [
        "read:dashboard",
        "read:evaluation",
        "read:datasets",
        "read:models",
        "inference:predict",
        "inference:explain",
        "reports:export",
        "dataset:audit",
        "training:manage",
        "registry:promote",
        "users:manage",
    ],
}

bearer_scheme = HTTPBearer(auto_error=False)


def _get_signing_secret() -> bytes:
    env_secret = os.environ.get("DERMAVISION_AUTH_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    return _EPHEMERAL_SECRET


def get_token_ttl_seconds() -> int:
    raw = os.environ.get("DERMAVISION_TOKEN_TTL_SECONDS", "3600").strip()
    try:
        return max(60, int(raw))
    except ValueError:
        return 3600


def get_users_file_path() -> Path:
    custom = os.environ.get("DERMAVISION_USERS_FILE", "").strip()
    if custom:
        return Path(custom)
    return _REPO_ROOT / "artifacts" / "auth" / "users.json"


def hash_password(password: str, salt_hex: Optional[str] = None) -> str:
    """Hashes a plaintext password with salted scrypt (n=16384, r=8, p=1)."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=16384,
        r=8,
        p=1,
        dklen=32,
    )
    return f"scrypt${salt.hex()}${dk.hex()}"


def verify_password(password: str, encoded_hash: str) -> bool:
    """Verifies a plaintext password against a stored scrypt$<salt>$<hash> string."""
    if not password or not encoded_hash:
        return False
    parts = encoded_hash.split("$")
    if len(parts) != 3 or parts[0] != "scrypt":
        return False
    _, salt_hex, expected_hex = parts
    try:
        salt = bytes.fromhex(salt_hex)
        dk = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=16384,
            r=8,
            p=1,
            dklen=32,
        )
        return hmac.compare_digest(dk.hex().lower(), expected_hex.strip().lower())
    except Exception:
        return False


def get_dummy_password_hash() -> str:
    """Returns a valid scrypt hash used for constant-time login mitigation on missing/inactive users."""
    global _DUMMY_SCRYPT_HASH
    if _DUMMY_SCRYPT_HASH is None:
        _DUMMY_SCRYPT_HASH = hash_password(secrets.token_urlsafe(18))
    return _DUMMY_SCRYPT_HASH


def load_users_store() -> Dict[str, Dict[str, Any]]:
    """Loads provisioned users from local JSON store and optional env admin."""
    users: Dict[str, Dict[str, Any]] = {}
    users_path = get_users_file_path()
    if users_path.exists() and users_path.is_file():
        try:
            data = json.loads(users_path.read_text(encoding="utf-8"))
            raw_users = data.get("users", {}) if isinstance(data, dict) else {}
            if isinstance(raw_users, dict):
                for email_key, u in raw_users.items():
                    if isinstance(u, dict) and u.get("password_hash"):
                        users[email_key.strip().lower()] = u
        except Exception:
            pass

    env_email = os.environ.get("DERMAVISION_ADMIN_EMAIL", "").strip().lower()
    env_hash = os.environ.get("DERMAVISION_ADMIN_PASSWORD_HASH", "").strip()
    if env_email and env_hash and env_email not in users:
        users[env_email] = {
            "user_id": f"usr_env_{hashlib.sha256(env_email.encode()).hexdigest()[:8]}",
            "email": env_email,
            "name": os.environ.get("DERMAVISION_ADMIN_NAME", "Platform Administrator"),
            "role": "admin",
            "institution": os.environ.get("DERMAVISION_INSTITUTION", "DermaVision Research Workspace"),
            "password_hash": env_hash,
            "active": True,
        }
    return users


def save_user_record(
    email: str,
    password: str,
    role: str = "researcher",
    name: str = "DermaVision Researcher",
    institution: str = "DermaVision Research Workspace",
) -> Dict[str, Any]:
    """Creates or updates a scrypt-hashed user record in the local users store."""
    role_clean = role.strip().lower()
    if role_clean not in ROLE_PERMISSIONS:
        raise ValueError(f"Unsupported role '{role}'. Must be one of: {list(ROLE_PERMISSIONS.keys())}")

    email_clean = email.strip().lower()
    if "@" not in email_clean:
        raise ValueError("Valid email address is required.")

    users_path = get_users_file_path()
    users_path.parent.mkdir(parents=True, exist_ok=True)
    with _USERS_FILE_LOCK:
        if users_path.exists():
            try:
                payload = json.loads(users_path.read_text(encoding="utf-8"))
            except Exception as exc:
                raise RuntimeError(
                    f"Existing users store '{users_path.name}' is corrupted or unreadable; refusing to overwrite."
                ) from exc
            if not isinstance(payload, dict) or not isinstance(payload.get("users"), dict):
                raise RuntimeError(
                    f"Existing users store '{users_path.name}' has an invalid schema; refusing to overwrite."
                )
        else:
            payload = {"users": {}}

        existing = payload["users"].get(email_clean, {})
        user_id = existing.get("user_id") or f"usr_{secrets.token_hex(6)}"
        record = {
            "user_id": user_id,
            "email": email_clean,
            "name": (name or "").strip() or email_clean,
            "role": role_clean,
            "institution": (institution or "").strip(),
            "password_hash": hash_password(password),
            "active": True,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        payload["users"][email_clean] = record
        fd, tmp_path = tempfile.mkstemp(dir=str(users_path.parent), suffix=".tmp")
        os.close(fd)
        try:
            Path(tmp_path).write_text(json.dumps(payload, indent=2), encoding="utf-8")
            os.replace(tmp_path, str(users_path))
        except Exception:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
            raise
    return public_user_profile(record)


def public_user_profile(record: Dict[str, Any]) -> Dict[str, Any]:
    """Strips secret password_hash and formats safe frontend user profile."""
    name = str(record.get("name") or "Researcher")
    parts = [p for p in name.replace(",", "").split() if p]
    initials = "".join(p[0].upper() for p in parts[:2]) or "DV"
    role = str(record.get("role", "viewer")).lower()
    return {
        "user_id": str(record.get("user_id", "")),
        "name": name,
        "email": str(record.get("email", "")),
        "role": role,
        "institution": str(record.get("institution", "DermaVision Research Workspace")),
        "avatar_initials": initials,
        "active_sessions": 1,
        "last_login": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "permissions": ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["viewer"]),
    }


def is_auth_configured() -> bool:
    return len(load_users_store()) > 0


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode((encoded + padding).encode("ascii"))


def create_access_token(user_record: Dict[str, Any], ttl_seconds: Optional[int] = None) -> Dict[str, Any]:
    """Issues a short-lived HMAC-SHA256 signed bearer token."""
    now = int(time.time())
    ttl = ttl_seconds if ttl_seconds is not None else get_token_ttl_seconds()
    role = str(user_record.get("role", "viewer")).lower()
    payload = {
        "jti": secrets.token_hex(12),
        "sub": str(user_record.get("user_id", "")),
        "email": str(user_record.get("email", "")),
        "name": str(user_record.get("name", "")),
        "role": role,
        "institution": str(user_record.get("institution", "")),
        "permissions": ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["viewer"]),
        "iat": now,
        "exp": now + ttl,
    }
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    sig = hmac.new(_get_signing_secret(), payload_b64.encode("ascii"), hashlib.sha256).digest()
    sig_b64 = _b64url_encode(sig)
    return {
        "access_token": f"dv1.{payload_b64}.{sig_b64}",
        "token_type": "bearer",
        "expires_in": ttl,
    }


def verify_access_token(token: str) -> Dict[str, Any]:
    """Verifies token signature, expiration, and revocation status."""
    if not token or token.count(".") != 2:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token format.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    prefix, payload_b64, sig_b64 = token.split(".", 2)
    if prefix != "dv1":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unsupported authentication token version.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload_bytes = payload_b64.encode("ascii")
        actual_sig = _b64url_decode(sig_b64)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    expected_sig = hmac.new(_get_signing_secret(), payload_bytes, hashlib.sha256).digest()
    if not hmac.compare_digest(actual_sig, expected_sig):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token signature.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed authentication token payload.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    now = int(time.time())
    try:
        exp_ts = int(payload.get("exp", 0))
    except (TypeError, ValueError):
        exp_ts = 0
    if exp_ts <= now:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    jti = str(payload.get("jti", ""))
    with _REVOKED_LOCK:
        # Prune expired revocations opportunistically to keep memory bounded
        if len(_REVOKED_JTIS) > 256:
            expired_keys = [k for k, v in _REVOKED_JTIS.items() if v <= now]
            for k in expired_keys:
                _REVOKED_JTIS.pop(k, None)
        is_revoked = (not jti) or (jti in _REVOKED_JTIS)

    if is_revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has been revoked.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return payload


def revoke_token(token: str) -> bool:
    """Adds token jti to active revocation map until expiration."""
    try:
        payload = verify_access_token(token)
        jti = str(payload.get("jti", ""))
        exp_ts = int(payload.get("exp", int(time.time()) + 3600))
        if jti:
            now = int(time.time())
            with _REVOKED_LOCK:
                expired_keys = [k for k, v in _REVOKED_JTIS.items() if v <= now]
                for k in expired_keys:
                    _REVOKED_JTIS.pop(k, None)
                _REVOKED_JTIS[jti] = exp_ts
            return True
    except HTTPException:
        pass
    return False


def clear_revoked_tokens_for_test() -> None:
    with _REVOKED_LOCK:
        _REVOKED_JTIS.clear()


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Dict[str, Any]:
    """Requires a valid signed Bearer token; raises HTTP 401 otherwise."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = verify_access_token(credentials.credentials)
    iat_ts = payload.get("iat")
    last_login_iso = (
        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(iat_ts)))
        if isinstance(iat_ts, (int, float))
        else time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    )
    return {
        "user_id": payload.get("sub"),
        "email": payload.get("email"),
        "name": payload.get("name"),
        "role": payload.get("role"),
        "institution": payload.get("institution", "DermaVision Research Workspace"),
        "permissions": payload.get("permissions", []),
        "jti": payload.get("jti"),
        "last_login": last_login_iso,
    }


def require_role(*allowed_roles: str):
    """Dependency factory enforcing RBAC against authenticated user role."""
    allowed = {r.lower() for r in allowed_roles}

    def _checker(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
        role = str(user.get("role", "")).lower()
        if role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {sorted(list(allowed))}.",
            )
        return user

    return _checker
