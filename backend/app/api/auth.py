from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.core.config import settings
from app.core.security import Principal, create_access_token
from app.models import User
from app.schemas.auth import DevLoginRequest, PrincipalRead, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/dev-login", response_model=TokenResponse)
async def dev_login(body: DevLoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    """Mint a stub JWT (stub auth mode only). Provisions the User if needed so
    that `created_by` / `scanned_by` foreign keys resolve."""
    if settings.auth_mode != "stub":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN, "dev-login is only available in stub auth mode"
        )
    user = await db.scalar(select(User).where(User.email == body.email))
    if user is None:
        user = User(email=body.email, display_name=body.name, role=body.role)
        db.add(user)
    else:
        user.role = body.role
        if body.name:
            user.display_name = body.name
    await db.commit()
    await db.refresh(user)
    token = create_access_token(
        sub=str(user.id), email=user.email, role=user.role, name=user.display_name
    )
    return TokenResponse(access_token=token)


@router.get("/me", response_model=PrincipalRead)
async def me(user: Principal = Depends(get_current_user)) -> PrincipalRead:
    return PrincipalRead(sub=user.sub, email=user.email, role=user.role, name=user.name)
