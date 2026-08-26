import pytest
import requests
from httpx import AsyncClient


@pytest.mark.anyio
async def test_get_posts_empty(client: AsyncClient):
    response = await client.get("api/articles")

    assert response.status_code == 200

    try:
        data = response.json()
    except requests.JSONDecodeError:
        content_type = response.headers.get('Content-Type')
        print(content_type)

    assert data["articles"] == []
    assert data["total"] == 0
    assert data["has_more"] is False