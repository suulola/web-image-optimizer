from web_image_optimizer.api.app import liveness


async def test_liveness() -> None:
    response = await liveness()

    assert response.model_dump() == {"status": "ok"}
