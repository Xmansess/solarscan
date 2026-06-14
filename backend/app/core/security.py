"""Authentication: pluggable OIDC with a local stub mode for dev/tests.

- ``auth_mode=stub`` (default): HS256 JWTs minted by ``POST /api/auth/dev-login``.
- ``auth_mode=oidc``: RS256/ES256 validated against the configured JWKS endpoint.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.models.enums import UserRole

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class Principal:
    sub: str
    email: str
    role: UserRole
    name: str | None = None

    @property
    def user_id(self) -> uuid.UUID | None:
        try:
            return uuid.UUID(self.sub)
        except (ValueError, TypeError):
            return None


def create_access_token(
    *,
    sub: str,
    email: str,
    role: UserRole | str,
    name: str | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    exp = now + (expires_delta or timedelta(days=settings.session_window_days))
    payload = {
        "sub": sub,
        "email": email,
        "role": role.value if isinstance(role, UserRole) else role,
        "name": name,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


_jwks_client: jwt.PyJWKClient | None = None


def _decode_oidc(token: str) -> dict:
    global _jwks_client
    if not settings.oidc_jwks_url:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "OIDC auth is not configured"
        )
    if _jwks_client is None:
        _jwks_client = jwt.PyJWKClient(settings.oidc_jwks_url)
    signing_key = _jwks_client.get_signing_key_from_jwt(token).key
    return jwt.decode(
        token,
        signing_key,
        algorithms=["RS256", "ES256"],
        audience=settings.oidc_audience,
        issuer=settings.oidc_issuer,
    )


def decode_token(token: str) -> dict:
    try:
        if settings.auth_mode == "oidc":
            return _decode_oidc(token)
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            f"Invalid authentication token: {exc}",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> Principal:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    claims = decode_token(credentials.credentials)
    try:
        role = UserRole(claims.get("role", "viewer"))
    except ValueError:
        role = UserRole.viewer
    return Principal(
        sub=str(claims.get("sub", "")),
        email=claims.get("email", ""),
        role=role,
        name=claims.get("name"),
    )


def require_roles(*roles: UserRole):
    """Dependency factory: require the caller to hold one of ``roles``."""

    async def _dependency(user: Principal = Depends(get_current_user)) -> Principal:
        if roles and user.role not in roles:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Requires one of roles: {[r.value for r in roles]}",
            )
        return user

    return _dependency
