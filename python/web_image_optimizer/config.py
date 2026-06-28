from functools import lru_cache

from pydantic import AliasChoices, Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed service settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = Field(
        default="development",
        validation_alias=AliasChoices("ENVIRONMENT", "APP_ENV"),
    )
    redis_url: str = "redis://localhost:6379/0"
    s3_endpoint_url: str = Field(
        default="http://localhost:9000",
        validation_alias=AliasChoices("S3_ENDPOINT", "S3_ENDPOINT_URL"),
    )
    s3_public_endpoint_url: str | None = Field(
        default=None,
        validation_alias=AliasChoices("S3_PUBLIC_ENDPOINT", "S3_PUBLIC_ENDPOINT_URL"),
    )
    s3_region: str = "us-east-1"
    s3_bucket: str = "web-image-optimizer"
    s3_access_key_id: str = Field(
        default="web-image-optimizer",
        validation_alias=AliasChoices("S3_ACCESS_KEY", "S3_ACCESS_KEY_ID"),
    )
    s3_secret_access_key: str = Field(
        default="local-development-only",
        validation_alias=AliasChoices("S3_SECRET_KEY", "S3_SECRET_ACCESS_KEY"),
    )
    s3_force_path_style: bool = True
    session_hash_secret: str = "local-development-session-hash-secret"
    session_max_age: int = 172800
    cookie_secure: bool = False
    max_upload_bytes: int = 26_214_400
    max_width: int = 12_000
    max_height: int = 12_000
    max_pixels: int = 80_000_000
    max_output_widths: int = 8
    max_variants: int = 32
    max_generated_image_bytes: int = 268_435_456
    max_job_artifact_bytes: int = 536_870_912
    retention_seconds: int = 86_400
    failed_artifact_retention_seconds: int = 900
    abandoned_analyzed_seconds: int = 86_400
    tombstone_retention_seconds: int = 172_800
    cleanup_lock_ttl_ms: int = 120_000
    stale_queued_seconds: int = 60
    max_processing_attempts: int = 3
    upload_reservation_seconds: int = 1_800
    upload_spool_memory_bytes: int = 1_048_576
    analysis_lease_ttl_ms: int = 300_000
    conversion_lease_ttl_ms: int = 300_000
    conversion_soft_limit_seconds: int = 90
    conversion_hard_limit_seconds: int = 120
    preview_max_width: int = 800
    preview_max_bytes: int = 200_000
    width_presets: list[int] = [400, 800, 1200, 1600]
    default_avif_quality: int = 50
    default_webp_quality: int = 75
    default_jpeg_quality: int = 80

    @computed_field  # type: ignore[prop-decorator]
    @property
    def environment(self) -> str:
        return self.app_env


@lru_cache
def get_settings() -> Settings:
    return Settings()
