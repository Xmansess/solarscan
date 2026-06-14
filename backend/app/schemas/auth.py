from __future__ import annotations

from pydantic import BaseModel

from app.models.enums import UserRole


class DevLoginRequest(BaseModel):
    email: str
    role: UserRole = UserRole.technician
    name: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PrincipalRead(BaseModel):
    sub: str
    email: str
    role: UserRole
    name: str | None = None
