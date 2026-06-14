from __future__ import annotations

from fastapi import APIRouter

from app.api import (
    anomalies,
    auth,
    exceptions,
    exports,
    inverters,
    manifests,
    plants,
    positions,
    scans,
    signoff,
    specifications,
    strings,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(plants.router)
api_router.include_router(specifications.router)
api_router.include_router(inverters.router)
api_router.include_router(strings.router)
api_router.include_router(positions.router)
api_router.include_router(scans.router)
api_router.include_router(anomalies.router)
api_router.include_router(exceptions.router)
api_router.include_router(manifests.router)
api_router.include_router(exports.router)
api_router.include_router(signoff.router)
