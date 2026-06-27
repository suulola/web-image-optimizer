from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from web_image_optimizer.api.dependencies import get_settings_dependency
from web_image_optimizer.api.schemas import (
    ConfigLimitsResponse,
    ConfigResponse,
    QualityDefaultsResponse,
)
from web_image_optimizer.config import Settings

router = APIRouter(tags=["Configuration"])


@router.get("/config")
def get_config(settings: Annotated[Settings, Depends(get_settings_dependency)]) -> ConfigResponse:
    return ConfigResponse(
        api_version="v1",
        configuration_schema_version=1,
        supported_inputs=["jpeg", "png", "webp"],
        supported_outputs=["avif", "webp", "jpeg", "png"],
        limits=ConfigLimitsResponse(
            max_upload_bytes=settings.max_upload_bytes,
            max_width=settings.max_width,
            max_height=settings.max_height,
            max_pixels=settings.max_pixels,
            max_output_widths=settings.max_output_widths,
            max_variants=settings.max_variants,
            max_generated_image_bytes=settings.max_generated_image_bytes,
            max_job_artifact_bytes=settings.max_job_artifact_bytes,
        ),
        width_presets=settings.width_presets,
        retention_seconds=settings.retention_seconds,
        quality_defaults=QualityDefaultsResponse(
            avif=settings.default_avif_quality,
            webp=settings.default_webp_quality,
            jpeg=settings.default_jpeg_quality,
        ),
    )
