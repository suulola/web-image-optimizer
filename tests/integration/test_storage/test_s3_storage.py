from io import BytesIO
from uuid import uuid4

import boto3
import pytest
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from web_image_optimizer.storage.s3 import S3StorageClient


@pytest.fixture()
def storage_client() -> S3StorageClient:
    boto3_client = boto3.client(
        "s3",
        endpoint_url="http://localhost:9000",
        region_name="us-east-1",
        aws_access_key_id="web-image-optimizer",
        aws_secret_access_key="local-development-only",
        config=Config(s3={"addressing_style": "path"}),
    )
    try:
        boto3_client.head_bucket(Bucket="web-image-optimizer")
    except (BotoCoreError, ClientError) as exc:
        pytest.skip(f"MinIO integration service unavailable: {exc}")

    return S3StorageClient(boto3_client=boto3_client, bucket="web-image-optimizer")


def test_upload_download_head_signed_url_and_delete(storage_client: S3StorageClient) -> None:
    key = f"jobs/test-{uuid4()}/manifest/manifest.json"
    body = b'{"status":"ok"}'

    storage_client.upload_object(key, body, "application/json")

    assert storage_client.object_exists(key)
    assert storage_client.download_object(key) == body
    head = storage_client.head_object(key)
    assert head["size"] == len(body)
    assert head["content_type"] == "application/json"
    signed_url = storage_client.generate_signed_url(key, "manifest.json")
    assert "Signature=" in signed_url or "X-Amz-Signature=" in signed_url

    storage_client.delete_object(key)
    assert not storage_client.object_exists(key)


def test_fileobj_round_trip_and_delete_prefix(storage_client: S3StorageClient) -> None:
    prefix = f"jobs/test-{uuid4()}/outputs/"
    one = f"{prefix}asset-1/image-400.webp"
    two = f"{prefix}asset-2/image-800.webp"

    storage_client.upload_fileobj(one, BytesIO(b"one"), "image/webp")
    storage_client.upload_fileobj(two, BytesIO(b"two"), "image/webp")

    spool = BytesIO()
    storage_client.download_fileobj(one, spool)
    assert spool.getvalue() == b"one"
    assert storage_client.object_exists(two)

    storage_client.delete_prefix(prefix)

    assert not storage_client.object_exists(one)
    assert not storage_client.object_exists(two)
