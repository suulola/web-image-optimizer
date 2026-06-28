from urllib.parse import urlparse

from web_image_optimizer.storage.s3 import S3StorageClient


def test_signed_url_uses_public_endpoint_when_configured() -> None:
    storage = S3StorageClient(
        bucket="web-image-optimizer",
        public_endpoint_url="http://localhost:9000",
    )

    signed_url = storage.generate_signed_url(
        "jobs/example/outputs/asset/example.avif",
        "example.avif",
    )

    parsed = urlparse(signed_url)
    assert parsed.scheme == "http"
    assert parsed.netloc == "localhost:9000"
    assert parsed.path.startswith("/web-image-optimizer/")
    assert "Signature=" in parsed.query or "X-Amz-Signature=" in parsed.query
