"""Authentication routes."""

import logging
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from app.models.schemas import UserCreate, UserLogin, AuthResponse, UserResponse
from app.services.supabase_client import get_supabase
from app.utils.auth import create_access_token, get_current_user

logger = logging.getLogger("safecare.auth")
router = APIRouter()


@router.post("/register", response_model=AuthResponse)
async def register(data: UserCreate):
    logger.info(f"Register attempt: {data.email} as {data.role}")
    supabase = get_supabase()
    try:
        result = supabase.auth.sign_up({
            "email": data.email,
            "password": data.password,
            "options": {"data": {"full_name": data.full_name, "role": data.role}},
        })
    except Exception as e:
        logger.error(f"Supabase sign_up failed: {e}")
        raise HTTPException(status_code=400, detail=str(e))

    if result.user is None:
        logger.warning(f"Registration returned None user for {data.email}")
        raise HTTPException(status_code=400, detail="Registration failed")

    # Upsert into public.users (insert or update if exists)
    try:
        supabase.table("users").upsert({
            "id": result.user.id,
            "email": data.email,
            "full_name": data.full_name,
            "role": data.role,
            "provider": "email",
        }, on_conflict="id").execute()
        logger.info(f"Upserted user into public.users: {result.user.id} ({data.email}, role={data.role})")
    except Exception as e:
        logger.error(f"Failed to upsert user into public.users: {e}", exc_info=True)

    logger.info(f"Registered user: {result.user.id} ({data.email})")
    token = create_access_token({"sub": result.user.id, "role": data.role})
    return AuthResponse(
        user=UserResponse(
            id=result.user.id, email=data.email, full_name=data.full_name,
            role=data.role, created_at=result.user.created_at,
        ),
        token=token,
    )


@router.post("/login", response_model=AuthResponse)
async def login(data: UserLogin):
    logger.info(f"Login attempt: {data.email}")
    supabase = get_supabase()
    try:
        result = supabase.auth.sign_in_with_password({"email": data.email, "password": data.password})
    except Exception as e:
        logger.warning(f"Login failed for {data.email}: {e}")
        raise HTTPException(status_code=401, detail="Invalid email or password")

    if result.user is None:
        logger.warning(f"Login returned None user for {data.email}")
        raise HTTPException(status_code=401, detail="Invalid email or password")

    # Look up user by ID first, then by email as fallback
    user = supabase.table("users").select("*").eq("id", result.user.id).execute()
    if not user.data and result.user.email:
        user = supabase.table("users").select("*").eq("email", result.user.email).execute()

    if user.data:
        role = user.data[0].get("role", "patient")
        # Ensure row ID matches auth user ID (fix orphaned rows)
        if user.data[0]["id"] != result.user.id:
            try:
                supabase.table("users").delete().eq("id", user.data[0]["id"]).execute()
            except Exception:
                pass
            user_data = user.data[0]
            user_data["id"] = result.user.id
            supabase.table("users").upsert(user_data, on_conflict="id").execute()
            logger.info(f"Migrated user row to match auth ID: {result.user.id}")
    else:
        # Auto-create missing public.users row
        role = "patient"
        try:
            supabase.table("users").upsert({
                "id": result.user.id,
                "email": result.user.email or "",
                "full_name": "",
                "role": role,
                "provider": "email",
            }, on_conflict="id").execute()
            logger.info(f"Auto-created public.users row for {result.user.email}")
        except Exception as e:
            logger.warning(f"Failed to auto-create public.users row: {e}")

    token = create_access_token({"sub": result.user.id, "role": role})
    full_name = user.data[0].get("full_name", "") if user.data else ""
    logger.info(f"Login success: {data.email} (role={role})")
    return AuthResponse(
        user=UserResponse(
            id=result.user.id, email=result.user.email,
            full_name=full_name,
            role=role, created_at=result.user.created_at,
        ),
        token=token,
    )


@router.get("/google/login")
async def google_login():
    from app.config import settings
    http_url = settings.SUPABASE_HTTP_URL
    if not http_url:
        http_url = f"https://{settings.SUPABASE_URL.split('//')[-1].split('.')[0].replace('db.', '')}.supabase.co"
    auth_url = f"{http_url}/auth/v1/authorize?provider=google&redirect_to={settings.GOOGLE_REDIRECT_URI}"
    logger.info(f"Google OAuth redirect: {auth_url[:80]}...")
    return RedirectResponse(url=auth_url)


class TokenExchange(BaseModel):
    access_token: str


@router.post("/google/exchange", response_model=AuthResponse)
async def google_exchange(data: TokenExchange):
    """Exchange Supabase access_token (from Google OAuth) for our JWT."""
    logger.info("Google OAuth token exchange requested")
    from app.config import settings
    import httpx

    http_url = settings.SUPABASE_HTTP_URL
    if not http_url:
        http_url = f"https://{settings.SUPABASE_URL.split('//')[-1].split('.')[0].replace('db.', '')}.supabase.co"

    # Use the Supabase access_token to get user info
    async with httpx.AsyncClient() as client:
        response = await client.get(
            f"{http_url}/auth/v1/user",
            headers={
                "apikey": settings.SUPABASE_ANON_KEY,
                "Authorization": f"Bearer {data.access_token}",
            },
        )

    if response.status_code != 200:
        logger.error(f"Supabase user fetch failed: {response.status_code} {response.text[:200]}")
        raise HTTPException(status_code=401, detail="Invalid Google token")

    user_info = response.json()
    user_id = user_info.get("id")
    email = user_info.get("email", "")
    full_name = user_info.get("user_metadata", {}).get("full_name", "") or user_info.get("user_metadata", {}).get("name", "") or email.split("@")[0]

    if not user_id:
        raise HTTPException(status_code=400, detail="No user ID in token response")

    logger.info(f"Google OAuth user: {email}")

    # Find or create user in our users table
    supabase = get_supabase()
    existing = supabase.table("users").select("*").eq("id", user_id).execute()

    if existing.data:
        user = existing.data[0]
    else:
        # Create new user as patient (Google OAuth has no role selection)
        insert_result = supabase.table("users").insert({
            "id": user_id,
            "email": email,
            "full_name": full_name,
            "role": "patient",
            "provider": "google",
        }).execute()
        user = insert_result.data[0] if insert_result.data else {"id": user_id, "email": email, "full_name": full_name, "role": "patient"}

    role = user.get("role", "patient")
    jwt_token = create_access_token({"sub": user_id, "role": role})
    logger.info(f"Google OAuth success: {email} (role={role})")

    return AuthResponse(
        user=UserResponse(
            id=user_id, email=email, full_name=full_name,
            role=role, created_at=user.get("created_at", ""),
        ),
        token=jwt_token,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    logger.debug(f"GET /me: {user.get('email', 'unknown')}")
    return UserResponse(
        id=user["id"], email=user["email"], full_name=user.get("full_name", ""),
        role=user["role"], created_at=user["created_at"],
    )


@router.post("/logout")
async def logout(user: dict = Depends(get_current_user)):
    logger.info(f"Logout: {user.get('email')}")
    supabase = get_supabase()
    # Invalidate backend JWT by setting last_logout_at
    from datetime import datetime, timezone
    try:
        supabase.table("users").update({"last_logout_at": datetime.now(timezone.utc).isoformat()}).eq("id", user["id"]).execute()
    except Exception:
        pass  # Column may not exist yet; JWT stays valid until expiry
    supabase.auth.sign_out()
    return {"status": "logged_out"}
