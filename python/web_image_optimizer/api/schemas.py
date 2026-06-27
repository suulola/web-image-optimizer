from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from web_image_optimizer.conversion.pipeline import OutputFormat


class LivenessResponse(BaseModel):
    status: Literal["ok"]


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    checks: dict[str, str]


class SessionResponse(BaseModel):
    session_expires_at: str


class ConfigLimitsResponse(BaseModel):
    max_upload_bytes: int
    max_width: int
    max_height: int
    max_pixels: int
    max_output_widths: int
    max_variants: int
    max_generated_image_bytes: int
    max_job_artifact_bytes: int


class QualityDefaultsResponse(BaseModel):
    avif: int
    webp: int
    jpeg: int


class ConfigResponse(BaseModel):
    api_version: Literal["v1"]
    configuration_schema_version: int
    supported_inputs: list[Literal["jpeg", "png", "webp"]]
    supported_outputs: list[OutputFormat]
    limits: ConfigLimitsResponse
    width_presets: list[int]
    retention_seconds: int
    quality_defaults: QualityDefaultsResponse


class ImagesProcessedResponse(BaseModel):
    count: int
    as_of: str


class CreateJobLinksResponse(BaseModel):
    upload: str
    status: str


class CreateJobResponse(BaseModel):
    job_id: str
    state: Literal["uploading"]
    upload_expires_at: str
    links: CreateJobLinksResponse


class UploadSourceResponse(BaseModel):
    job_id: str
    state: Literal["analyzing"]


class PollingResponse(BaseModel):
    analyzing: float
    queued: float
    processing: float
    packaging: float
    network_failure_max_backoff: float


class ProgressResponse(BaseModel):
    completed_units: int | None
    total_units: int | None
    percent: int | None


class RetryStatusResponse(BaseModel):
    active: bool
    message: str | None


class PreviewLinkResponse(BaseModel):
    href: str


class CompletedJobLinksResponse(BaseModel):
    manifest: str
    code: str
    downloads: str


class JobStatusResponse(BaseModel):
    job_id: str
    state: Literal[
        "uploading",
        "analyzing",
        "ready_for_configuration",
        "queued",
        "processing",
        "packaging",
        "completed",
        "failed",
        "cancelled",
        "expired",
    ]
    ui_stage: Literal["upload", "configure", "process", "download", "error"]
    polling: PollingResponse
    source: dict[str, Any] | None = None
    recommendations: dict[str, Any] | None = None
    configuration: dict[str, Any] | None = None
    preview: PreviewLinkResponse | None = None
    progress: ProgressResponse | None = None
    can_cancel: bool | None = None
    retrying: RetryStatusResponse | None = None
    completed_at: str | None = None
    expires_at: str | None = None
    warnings: list[dict[str, Any]] | None = None
    links: CompletedJobLinksResponse | None = None
    failure_category: str | None = None
    failure_retryable: bool | None = None
    message: str | None = None


class ConversionQueuedResponse(BaseModel):
    job_id: str
    state: Literal["queued"]
    variant_count: int


class CancelJobResponse(BaseModel):
    job_id: str
    state: str
    cancellation_requested: bool


class RetryJobResponse(BaseModel):
    job_id: str
    state: Literal["queued"]


class ManifestSourceResponse(BaseModel):
    display_filename: str
    format: str
    size_bytes: int
    width: int
    height: int
    transparency: str
    classification: str


class ManifestConfigurationResponse(BaseModel):
    formats: list[OutputFormat]
    widths: list[int]
    quality: dict[str, int | str]
    image_role: str
    sizes: str
    fallback_format: OutputFormat
    asset_path: str
    alt_text: str
    decorative: bool
    preload: bool
    code_targets: list[str]


class ManifestAssetResponse(BaseModel):
    asset_id: str
    filename: str
    format: OutputFormat
    mime_type: str
    width: int
    height: int
    size_bytes: int
    quality: int | str | None
    transparency: str
    upscaled: bool


class ManifestPackageResponse(BaseModel):
    filename: str
    size_bytes: int
    entries: list[str] = Field(default_factory=list)


class PublicManifestResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    manifest_version: int
    job_id: str
    rule_version: str
    template_version: str
    source: ManifestSourceResponse
    configuration: ManifestConfigurationResponse
    assets: list[ManifestAssetResponse]
    default_asset_id: str
    warnings: list[dict[str, Any]]
    package: ManifestPackageResponse | None
    completed_at: str | None
    expires_at: str | None


class CodePreviewResponse(BaseModel):
    job_id: str
    code: dict[str, str]


class DownloadResponse(BaseModel):
    url: str
    filename: str
    expires_at: str
