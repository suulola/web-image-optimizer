from __future__ import annotations

from typing import Any, BinaryIO, TypedDict
from urllib.parse import quote

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

from web_image_optimizer.config import get_settings


class ObjectHead(TypedDict):
    size: int
    content_type: str | None
    etag: str | None


class S3StorageClient:
    """Abstraction over S3-compatible object storage (MinIO locally, real S3 in production).

    Provides upload, download, delete, signed URL generation, and prefix-based cleanup.
    Internal key layout uses ``quarantine/{job_id}/``, ``jobs/{job_id}/outputs/``, etc.
    The browser never sees these keys — downloads go through signed URLs.
    """

    def __init__(
        self,
        boto3_client: Any | None = None,
        bucket: str | None = None,
        presign_client: Any | None = None,
        public_endpoint_url: str | None = None,
    ) -> None:
        settings = get_settings()
        self.bucket = bucket or settings.s3_bucket
        client_config = Config(
            s3={"addressing_style": "path" if settings.s3_force_path_style else "auto"}
        )
        self.client: Any = boto3_client or boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            region_name=settings.s3_region,
            aws_access_key_id=settings.s3_access_key_id,
            aws_secret_access_key=settings.s3_secret_access_key,
            config=client_config,
        )
        presign_endpoint_url = (
            public_endpoint_url or settings.s3_public_endpoint_url or settings.s3_endpoint_url
        )
        self.presign_client: Any = presign_client or (
            self.client
            if boto3_client is not None
            and public_endpoint_url is None
            and settings.s3_public_endpoint_url is None
            else boto3.client(
                "s3",
                endpoint_url=presign_endpoint_url,
                region_name=settings.s3_region,
                aws_access_key_id=settings.s3_access_key_id,
                aws_secret_access_key=settings.s3_secret_access_key,
                config=client_config,
            )
        )

    def upload_object(self, key: str, data: bytes, content_type: str) -> None:
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type)

    def upload_fileobj(self, key: str, fileobj: BinaryIO, content_type: str) -> None:
        self.client.upload_fileobj(
            fileobj,
            self.bucket,
            key,
            ExtraArgs={"ContentType": content_type},
        )

    def download_fileobj(self, key: str, fileobj: BinaryIO) -> None:
        self.client.download_fileobj(self.bucket, key, fileobj)

    def download_object(self, key: str) -> bytes:
        response = self.client.get_object(Bucket=self.bucket, Key=key)
        return bytes(response["Body"].read())

    def generate_signed_url(self, key: str, filename: str, expires_in: int = 300) -> str:
        disposition = f"attachment; filename*=UTF-8''{quote(filename)}"
        return str(
            self.presign_client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": self.bucket,
                    "Key": key,
                    "ResponseContentDisposition": disposition,
                },
                ExpiresIn=expires_in,
            )
        )

    def delete_object(self, key: str) -> None:
        self.client.delete_object(Bucket=self.bucket, Key=key)

    def delete_prefix(self, prefix: str) -> None:
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=prefix):
            objects = [{"Key": item["Key"]} for item in page.get("Contents", [])]
            if objects:
                self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": objects})

    def object_exists(self, key: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=key)
            return True
        except ClientError as exc:
            code = exc.response.get("Error", {}).get("Code")
            if code in {"404", "NoSuchKey", "NotFound"}:
                return False
            raise

    def head_object(self, key: str) -> ObjectHead:
        response = self.client.head_object(Bucket=self.bucket, Key=key)
        return {
            "size": int(response["ContentLength"]),
            "content_type": response.get("ContentType"),
            "etag": response.get("ETag"),
        }


def quarantine_source_key(job_id: str) -> str:
    return f"quarantine/{job_id}/source"


def preview_key(job_id: str) -> str:
    return f"jobs/{job_id}/preview/preview.webp"


def output_key(job_id: str, asset_id: str, safe_filename: str) -> str:
    return f"jobs/{job_id}/outputs/{asset_id}/{safe_filename}"


def manifest_key(job_id: str) -> str:
    return f"jobs/{job_id}/manifest/manifest.json"


def package_key(job_id: str, safe_package_name: str) -> str:
    return f"jobs/{job_id}/package/{safe_package_name}.zip"
