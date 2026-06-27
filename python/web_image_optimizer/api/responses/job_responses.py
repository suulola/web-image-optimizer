from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from web_image_optimizer.jobs.repository import Job
from web_image_optimizer.jobs.states import JobState

POLLING_INTERVALS_SECONDS = {
    "analyzing": 1.0,
    "queued": 1.5,
    "processing": 1.5,
    "packaging": 1.5,
    "network_failure_max_backoff": 10.0,
}

FAILURE_MESSAGES: dict[str, str] = {
    "animated_image": "Animated images are not supported.",
    "unsupported_format": "This image format is not supported.",
    "source_unreadable": "The uploaded image could not be read.",
    "source_too_large": "The uploaded image exceeds the active service limits.",
    "conversion_configuration_invalid": "The conversion settings are invalid.",
    "conversion_failed": "The image could not be converted.",
    "output_limit": "The generated output exceeds the active service limits.",
    "packaging_failed": "The download package could not be created.",
    "temporary_worker": "A temporary processing issue occurred. Retrying may help.",
}


def build_status_response(job_id: str, job: Job) -> dict[str, Any]:
    state = JobState.EXPIRED if is_expired(job) else job.state
    body: dict[str, Any] = {
        "job_id": job_id,
        "state": state.value,
        "ui_stage": ui_stage(state),
        "polling": POLLING_INTERVALS_SECONDS,
    }

    if state == JobState.READY_FOR_CONFIGURATION:
        source = build_source_summary(job)
        body.update(
            {
                "source": source,
                "recommendations": loads_json(job.get("recommendations_json")),
                "preview": {"href": f"/api/v1/jobs/{job_id}/preview"},
            }
        )
    elif state in {JobState.ANALYZING, JobState.QUEUED, JobState.PROCESSING, JobState.PACKAGING}:
        body.update(
            {
                "source": build_source_summary(job),
                "configuration": build_configuration_summary(job),
                "preview": {"href": f"/api/v1/jobs/{job_id}/preview"},
                "progress": build_progress(job),
                "can_cancel": state in {JobState.QUEUED, JobState.PROCESSING},
                "retrying": {"active": False, "message": None},
            }
        )
    elif state == JobState.COMPLETED:
        body.update(
            {
                "progress": {"completed_units": 1, "total_units": 1, "percent": 100},
                "completed_at": job.get("completed_at"),
                "expires_at": job.get("expires_at"),
                "warnings": loads_json(job.get("warnings_json")) or [],
                "links": {
                    "manifest": f"/api/v1/jobs/{job_id}/manifest",
                    "code": f"/api/v1/jobs/{job_id}/code",
                    "downloads": f"/api/v1/jobs/{job_id}/downloads",
                },
            }
        )
    elif state == JobState.FAILED:
        category = job.get("failure_category", "processing_failed") or "processing_failed"
        body.update(
            {
                "failure_category": category,
                "failure_retryable": job.get("failure_retryable", "false") == "true",
                "message": safe_failure_message(category),
            }
        )
    elif state == JobState.CANCELLED:
        body["message"] = "The job was cancelled."
    elif state == JobState.EXPIRED:
        body["message"] = "These files have expired and were automatically deleted."

    return body


def build_source_summary(job: Job) -> dict[str, Any]:
    source = loads_json(job.get("analysis_json"))
    source["display_filename"] = job.get("source_display_filename") or "image"
    source["size_bytes"] = int(job.get("source_size_bytes") or job.get("declared_size") or 0)
    return source


def build_configuration_summary(job: Job) -> dict[str, Any]:
    configuration = loads_json(job.get("validated_configuration_json"))
    formats = configuration.get("formats")
    widths = configuration.get("widths")
    if not isinstance(formats, list):
        formats = []
    if not isinstance(widths, list):
        widths = []
    return {
        "formats": formats,
        "widths": widths,
        "variant_count": len(formats) * len(widths),
    }


def sanitize_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    public = dict(manifest)
    public.pop("configuration_hash", None)
    public["assets"] = [
        {k: v for k, v in asset.items() if k != "storage_ref"}
        for asset in manifest.get("assets", [])
    ]
    package = manifest.get("package")
    if isinstance(package, dict):
        public["package"] = {k: v for k, v in package.items() if k != "storage_ref"}
    return public


def find_asset_by_id(manifest: dict[str, Any], asset_id: str) -> dict[str, Any] | None:
    for asset in manifest.get("assets", []):
        if asset.get("asset_id") == asset_id:
            return dict(asset)
    return None


def is_expired(job: Job) -> bool:
    expires_at = job.get("expires_at")
    if not expires_at:
        return job.state == JobState.EXPIRED
    return parse_timestamp(expires_at) <= datetime.now(UTC) or job.state == JobState.EXPIRED


def ui_stage(state: JobState) -> str:
    if state in {JobState.UPLOADING, JobState.ANALYZING}:
        return "upload"
    if state == JobState.READY_FOR_CONFIGURATION:
        return "configure"
    if state in {JobState.QUEUED, JobState.PROCESSING, JobState.PACKAGING}:
        return "process"
    if state == JobState.COMPLETED:
        return "download"
    return "error"


def safe_failure_message(category: str) -> str:
    return FAILURE_MESSAGES.get(category, "The job could not be completed.")


def build_progress(job: Job) -> dict[str, int | None]:
    return {
        "completed_units": optional_int(job.get("progress_completed_units")),
        "total_units": optional_int(job.get("progress_total_units")),
        "percent": optional_int(job.get("progress_percent")),
    }


def optional_int(value: str | None) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def loads_json(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    loaded = json.loads(value)
    return loaded if isinstance(loaded, dict) else {}
