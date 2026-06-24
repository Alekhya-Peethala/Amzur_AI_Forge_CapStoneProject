"""JWT authentication utilities."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt

logger = logging.getLogger("safecare.auth")
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.services.supabase_client import get_supabase

security = HTTPBearer()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.JWT_EXPIRATION_MINUTES)
    )
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc).timestamp()})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    """Decode and validate JWT token."""
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Get current authenticated user from JWT token."""
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    supabase = get_supabase()
    result = supabase.table("users").select("*").eq("id", user_id).execute()

    if not result.data:
        # Try finding by email (auth user email from JWT metadata)
        email = payload.get("email", "")
        role = payload.get("role", "patient")
        if email:
            by_email = supabase.table("users").select("*").eq("email", email).execute()
            if by_email.data:
                # Found by email but ID mismatch — update the ID
                old_row = by_email.data[0]
                try:
                    supabase.table("users").delete().eq("id", old_row["id"]).execute()
                except Exception:
                    pass
                old_row["id"] = user_id
                supabase.table("users").upsert(old_row, on_conflict="id").execute()
                logger.info(f"Fixed user ID mismatch: {email} -> {user_id}")
                return old_row

        # Auto-create missing row
        try:
            supabase.table("users").upsert({
                "id": user_id,
                "email": email,
                "full_name": "",
                "role": role,
                "provider": "email",
            }, on_conflict="id").execute()
            logger.info(f"Auto-created public.users row for {user_id} ({email})")
            return {"id": user_id, "email": email, "full_name": "", "role": role}
        except Exception as e:
            logger.error(f"Failed to auto-create public.users row: {e}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
            )

    user_data = result.data[0]

    # Check if token was issued before last logout (JWT invalidation)
    token_iat = payload.get("iat")
    last_logout = user_data.get("last_logout_at")
    if token_iat and last_logout:
        try:
            from datetime import datetime as dt
            logout_ts = dt.fromisoformat(last_logout.replace("Z", "+00:00")).timestamp()
            if token_iat < logout_ts:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token invalidated by logout",
                )
        except (ValueError, TypeError):
            pass  # If we can't parse the date, skip the check

    return user_data


async def require_approver(user: dict = Depends(get_current_user)) -> dict:
    """Require current user to be an approver."""
    if user.get("role") != "approver":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Approver access required",
        )
    return user


async def require_patient(user: dict = Depends(get_current_user)) -> dict:
    """Require current user to be a patient."""
    if user.get("role") != "patient":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Patient access required",
        )
    return user
