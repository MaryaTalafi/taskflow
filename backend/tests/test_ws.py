import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_websocket_unauthorized(client: AsyncClient):
    # Testing websocket invalid token handling
    # Fastapi TestClient/httpx support for websocket
    from app.main import app
    from starlette.testclient import TestClient

    with TestClient(app) as test_client:
        with pytest.raises(Exception):
            with test_client.websocket_connect("/ws/notifications?token=invalid_token") as websocket:
                pass
