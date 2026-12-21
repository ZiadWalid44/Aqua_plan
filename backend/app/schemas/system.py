"""Pydantic v2 response schemas for system health and configuration."""

from typing import Dict, List
from pydantic import BaseModel


class StorageBucketStatus(BaseModel):
    available: bool
    writable: bool


class HealthResponse(BaseModel):
    status: str  # ok | degraded
    app_name: str
    version: str
    stage: str
    database_connected: bool
    storage: Dict[str, StorageBucketStatus]
    frontend_build_available: bool


class AppConfigResponse(BaseModel):
    app_name: str
    version: str
    stage: str
    environment: str
    api_v1_prefix: str
    supported_languages: List[str]
    default_language: str
    offline_runtime: bool
    modules: Dict[str, str]