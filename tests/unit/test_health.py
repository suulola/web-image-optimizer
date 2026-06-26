from web_image_optimizer.api.app import liveness


async def test_liveness() -> None:
    assert await liveness() == {"status": "ok"}
