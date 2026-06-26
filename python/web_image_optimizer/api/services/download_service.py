from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from io import BytesIO
from typing import Any

from web_image_optimizer.api.errors import ProblemException
from web_image_optimizer.api.responses.job_responses import find_asset_by_id, sanitize_manifest
from web_image_optimizer.api.services.job_service import ensure_completed_and_available, not_found
from web_image_optimizer.codegen.generator import generate_code
from web_image_optimizer.jobs.repository import Job, to_timestamp
from web_image_optimizer.storage.s3 import S3StorageClient, preview_key

SIGNED_DOWNLOAD_TTL_SECONDS = 300


class DownloadService:
    """Handles manifest retrieval, code preview rendering, and signed download URLs.

    All methods require a completed, unexpired job. The manifest is loaded from S3
    and sanitized (internal storage refs removed) before returning to the client.
    """

    def __init__(self, storage: S3StorageClient) -> None:
        self.storage = storage

    def get_preview(self, job_id: str, job: Job) -> tuple[BytesIO, str]:
        preview_object_key = job.get("preview_object_key") or preview_key(job_id)
        if not self.storage.object_exists(preview_object_key):
            raise not_found()
        return BytesIO(self.storage.download_object(preview_object_key)), "image/webp"

    def get_public_manifest(self, job: Job) -> dict[str, Any]:
        ensure_completed_and_available(job)
        manifest = self._load_manifest(job)
        return sanitize_manifest(manifest)

    def render_code_preview(
        self,
        job: Job,
        *,
        asset_path: str,
        alt_text: str,
        decorative: bool,
        sizes: str | None,
    ) -> dict[str, str]:
        ensure_completed_and_available(job)
        manifest = self._load_manifest(job)
        return generate_code(
            manifest,
            {
                "asset_path_prefix": asset_path,
                "alt_text": alt_text,
                "decorative": decorative,
                "sizes": sizes or manifest["configuration"]["sizes"],
            },
        )

    def create_signed_download(self, job: Job, kind: str, asset_id: str | None) -> dict[str, str]:
        ensure_completed_and_available(job)
        manifest = self._load_manifest(job)

        if kind == "package":
            package = manifest.get("package") or {}
            key = str(package.get("storage_ref") or job.get("package_object_ref") or "")
            filename = str(package.get("filename") or "image-package.zip")
        else:
            if not asset_id:
                raise ProblemException(
                    status_code=422,
                    code="invalid_request",
                    title="Invalid request",
                    detail="asset_id is required when kind is asset.",
                    field="asset_id",
                )
            asset = find_asset_by_id(manifest, asset_id)
            if asset is None:
                raise not_found()
            key = str(asset["storage_ref"])
            filename = str(asset["filename"])

        if not key:
            raise not_found()
        return {
            "url": self.storage.generate_signed_url(key, filename, SIGNED_DOWNLOAD_TTL_SECONDS),
            "filename": filename,
            "expires_at": to_timestamp(
                datetime.now(UTC) + timedelta(seconds=SIGNED_DOWNLOAD_TTL_SECONDS)
            ),
        }

    def _load_manifest(self, job: Job) -> dict[str, Any]:
        manifest_ref = job.get("manifest_object_ref") or ""
        if not manifest_ref:
            raise not_found()
        loaded: dict[str, Any] = json.loads(self.storage.download_object(manifest_ref))
        return loaded
