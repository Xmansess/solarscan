from __future__ import annotations

from fastapi import APIRouter

from app.api import auth, inverters, plants, positions, specifications, strings

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(plants.router)
api_router.include_router(specifications.router)
api_router.include_router(inverters.router)
api_router.include_router(strings.router)
api_router.include_router(positions.router)
