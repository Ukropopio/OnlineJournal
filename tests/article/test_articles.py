import pytest
import requests
from httpx import AsyncClient
from sqlalchemy import select

from src.article.models import Article
from tests.conftest import auth_header, create_test_user, login_user


@pytest.fixture
async def author(client: AsyncClient) -> dict[str, str]:
    await create_test_user(client)
    return auth_header(await login_user(client))


@pytest.fixture
async def other(client: AsyncClient) -> dict[str, str]:
    user = await create_test_user(client, username="other", email="other@example.com")
    token = await login_user(client, email="other@example.com")
    return {**auth_header(token), "user-id": str(user["id"])}


@pytest.fixture
async def article_url(client: AsyncClient, author) -> str:
    response = await client.post(
        "/api/articles",
        json={"title": "Title", "content": "Content"},
        headers=author,
    )
    return f"/api/articles/{response.json()['id']}"


async def add_comment(
    client: AsyncClient, article_url: str, headers: dict, content: str = "Nice"
) -> int:
    response = await client.post(
        f"{article_url}/comments", json={"content": content}, headers=headers
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.mark.anyio
async def test_get_posts_empty(client: AsyncClient):
    response = await client.get("api/articles")

    assert response.status_code == 200

    try:
        data = response.json()
    except requests.JSONDecodeError:
        content_type = response.headers.get("Content-Type")
        print(content_type)

    assert data["articles"] == []
    assert data["total"] == 0
    assert data["has_more"] is False


@pytest.mark.anyio
async def test_get_post_not_found(client: AsyncClient):
    response = await client.get("api/articles/999")

    assert response.status_code == 404

    assert response.json()["detail"] == "Article not found"


@pytest.mark.anyio
async def test_create_post_success(client: AsyncClient):
    user = await create_test_user(client)
    token = await login_user(client)
    headers = auth_header(token)

    response = await client.post(
        "/api/articles",
        json={"title": "My First Post", "content": "This is the content"},
        headers=headers,
    )

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "My First Post"
    assert data["content"] == "This is the content"
    assert data["user_id"] == user["id"]
    assert "id" in data
    assert "date_posted" in data
    assert data["author"]["username"] == "testuser"


@pytest.mark.anyio
async def test_create_post_unauthorized(client: AsyncClient):
    response = await client.post(
        "/api/articles",
        json={"title": "Test Post", "content": "Test content"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Not authenticated"


@pytest.mark.anyio
async def test_update_post_success(client: AsyncClient):
    await create_test_user(client)
    token = await login_user(client)
    headers = auth_header(token)

    response = await client.post(
        "/api/articles",
        json={"title": "Original Title", "content": "Original content"},
        headers=headers,
    )
    post_id = response.json()["id"]

    response = await client.patch(
        f"/api/articles/{post_id}",
        json={"title": "Updated Title"},
        headers=headers,
    )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Updated Title"
    assert data["content"] == "Original content"


@pytest.mark.anyio
async def test_put_post_requires_full_body(client: AsyncClient):
    await create_test_user(client)
    token = await login_user(client)
    headers = auth_header(token)

    response = await client.post(
        "/api/articles",
        json={"title": "Original Title", "content": "Original content"},
        headers=headers,
    )
    post_id = response.json()["id"]

    partial = await client.put(
        f"/api/articles/{post_id}",
        json={"title": "Only title"},
        headers=headers,
    )
    assert partial.status_code == 422

    full = await client.put(
        f"/api/articles/{post_id}",
        json={"title": "Replaced Title", "content": "Replaced content"},
        headers=headers,
    )
    assert full.status_code == 200
    data = full.json()
    assert data["title"] == "Replaced Title"
    assert data["content"] == "Replaced content"


@pytest.mark.anyio
async def test_update_post_wrong_user(client: AsyncClient):
    await create_test_user(client, username="user1", email="user1@example.com")
    token1 = await login_user(client, email="user1@example.com")

    response = await client.post(
        "/api/articles",
        json={"title": "User 1's Post", "content": "Only user 1 can edit this"},
        headers=auth_header(token1),
    )
    post_id = response.json()["id"]

    await create_test_user(client, username="user2", email="user2@example.com")
    token2 = await login_user(client, email="user2@example.com")

    response = await client.patch(
        f"/api/articles/{post_id}",
        json={"title": "Hacked Title"},
        headers=auth_header(token2),
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Not authorized to update the article"


@pytest.mark.anyio
async def test_get_posts_with_pagination(client: AsyncClient):
    await create_test_user(client)
    token = await login_user(client)
    headers = auth_header(token)

    for i in range(5):
        response = await client.post(
            "/api/articles",
            json={"title": f"Post {i}", "content": f"Content for post {i}"},
            headers=headers,
        )
        assert response.status_code == 201

    response = await client.get("/api/articles")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["articles"]) == 5
    assert data["has_more"] is False

    response = await client.get("/api/articles?limit=2")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["articles"]) == 2
    assert data["has_more"] is True

    response = await client.get("/api/articles?skip=2&limit=2")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["articles"]) == 2
    assert data["skip"] == 2
    assert data["limit"] == 2


@pytest.mark.anyio
async def test_article_counts_views(client: AsyncClient, db_session):
    await create_test_user(client)
    headers = auth_header(await login_user(client))
    created = await client.post(
        "/api/articles",
        json={"title": "Title", "content": "Content"},
        headers=headers,
    )
    article_id = created.json()["id"]
    url = f"/api/articles/{article_id}"

    async def views() -> int | None:
        return await db_session.scalar(
            select(Article.views).where(Article.id == article_id)
        )

    assert await views() == 0

    opened = await client.get(url)
    assert opened.json()["views"] == 1

    page = await client.get(f"/articles/{article_id}")
    assert page.status_code == 200
    assert await views() == 2

    body = {"title": "New", "content": "New content"}
    await client.put(url, json=body, headers=headers)
    await client.patch(url, json={"title": "Newer"}, headers=headers)
    await client.get("/api/articles")

    assert await views() == 2


@pytest.mark.anyio
async def test_comment_flow(client: AsyncClient, author, article_url):
    url = f"{article_url}/comments"
    ids = [await add_comment(client, article_url, author, f"C{i}") for i in range(3)]

    first = (await client.get(f"{url}?limit=2")).json()
    rest = (await client.get(f"{url}?skip=2&limit=2")).json()

    assert [c["content"] for c in first["comments"]] == ["C2", "C1"]
    assert [c["content"] for c in rest["comments"]] == ["C0"]
    assert (first["total"], first["has_more"], rest["has_more"]) == (3, True, False)
    assert first["comments"][0]["author"]["username"] == "testuser"

    deleted = await client.delete(f"{url}/{ids[0]}", headers=author)
    assert deleted.status_code == 204
    assert (await client.get(url)).json()["total"] == 2
