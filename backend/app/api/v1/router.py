"""API v1 router registration."""

from fastapi import APIRouter
from backend.app.api.v1.endpoints import assessment, community, forecast, ingestion, simulation, system

api_v1_router = APIRouter()
api_v1_router.include_router(system.router)
api_v1_router.include_router(ingestion.router)
api_v1_router.include_router(assessment.router)
api_v1_router.include_router(forecast.router)
api_v1_router.include_router(simulation.router)
api_v1_router.include_router(community.router)
