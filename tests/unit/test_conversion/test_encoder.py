import pytest

from web_image_optimizer.conversion.encoder import EncoderVerificationError, verify_encoders


def test_verify_encoders() -> None:
    try:
        verify_encoders()
    except EncoderVerificationError as exc:
        if str(exc).startswith("Unable to import pyvips/libvips"):
            pytest.skip(f"native libvips unavailable on this host: {exc}")
        pytest.fail(f"required encoders should be available: {exc}")
    except Exception as exc:
        pytest.fail(f"required encoders should be available: {exc}")
