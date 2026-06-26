from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed service settings."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    redis_url: str = "redis://localhost:6379/0"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_region: str = "us-east-1"
    s3_bucket: str = "web-image-optimizer"
    s3_access_key_id: str = "web-image-optimizer"
    s3_secret_access_key: str = "local-development-only"
    s3_force_path_style: bool = True
    session_hash_secret: str = "local-development-session-hash-secret"


@lru_cache
def get_settings() -> Settings:
    return Settings()
