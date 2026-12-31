"""
DermaVision AI V17 — Authentication & Session Management Endpoints.
Uses salted scrypt password verification and HMAC-SHA256 signed expiring tokens.
Zero hardcoded credentials or static demo bypasses.
"""

from typing import Dict, Any, Optional
from fastapi import APIRouter, Body, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials

from backend.app.core.security import (
    bearer_scheme,
    create_access_token,
    get_current_user,
    get_dummy_password_hash,
    is_auth_configured,
    load_users_store,
    public_user_profile,
    revoke_token,
    verify_password,
)

router = APIRouter()


@router.get("/auth/status")
def auth_status() -> Dict[str, Any]:
    """Reports whether local user accounts are provisioned (without leaking identities)."""
    return {
        "auth_configured": is_auth_configured(),
        "auth_scheme": "scrypt + hmac-sha256 bearer",
        "read_only_routes_available": True,
        "provisioning_hint": "Run scripts/create_user.py --email <email> --role admin to provision local accounts.",
    }


@router.post("/auth/login")
def login(credentials: Dict[str, str] = Body(...)) -> Dict[str, Any]:
    email = str(credentials.get("email", "")).strip().lower()
    password = str(credentials.get("password", ""))

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required.",
        )

    users = load_users_store()
    if not users:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "No local user accounts are provisioned. "
                "Create a user with 'python scripts/create_user.py --email <email> --role admin' "
                "or configure DERMAVISION_ADMIN_EMAIL / DERMAVISION_ADMIN_PASSWORD_HASH."
            ),
        )

    user_record = users.get(email)
    # Constant-work verification against dummy hash when user is missing/inactive to reduce timing oracle
    candidate_hash = str(user_record.get("password_hash", "")) if user_record else get_dummy_password_hash()
    password_ok = verify_password(password, candidate_hash)
    if not user_record or not user_record.get("active", True) or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_bundle = create_access_token(user_record)
    return {
        **token_bundle,
        "user": public_user_profile(user_record),
    }


@router.post("/auth/logout")
def logout(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Dict[str, Any]:
    if credentials and credentials.scheme.lower() == "bearer":
        revoked = revoke_token(credentials.credentials)
    else:
        revoked = False
    return {"status": "logged_out", "token_revoked": revoked}


@router.get("/auth/me")
def get_me(user: Dict[str, Any] = Depends(get_current_user)) -> Dict[str, Any]:
    return {
        "user_id": user.get("user_id"),
        "name": user.get("name"),
        "email": user.get("email"),
        "role": user.get("role"),
        "institution": user.get("institution"),
        "avatar_initials": "".join(
            p[0].upper() for p in str(user.get("name") or "").replace(",", "").split()[:2]
        ) or "DV",
        "active_sessions": 1,
        "last_login": user.get("last_login", ""),
        "permissions": user.get("permissions", []),
    }
