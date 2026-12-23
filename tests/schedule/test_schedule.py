import pytest
from httpx import AsyncClient
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from src.schedule.models import Subject
from src.user.models import User
from tests.conftest import auth_header, create_test_user, login_user

WEEKS = "/api/schedule/weeks"
LESSONS = "/api/schedule/lessons"
SUBJECTS = "/api/schedule/subjects"


@pytest.fixture
async def student_headers(client: AsyncClient) -> dict[str, str]:
    await create_test_user(client, username="student", email="student@example.com")
    return auth_header(await login_user(client, email="student@example.com"))


@pytest.fixture
async def admin_headers(
    client: AsyncClient, db_session: AsyncSession
) -> dict[str, str]:
    user = await create_test_user(client, username="admin", email="admin@example.com")
    await db_session.execute(
        update(User).where(User.id == user["id"]).values(role="admin")
    )
    await db_session.commit()
    return auth_header(await login_user(client, email="admin@example.com"))


@pytest.fixture
async def subject_id(db_session: AsyncSession) -> int:
    subject = Subject(name="Math")
    db_session.add(subject)
    await db_session.commit()
    return subject.id


@pytest.fixture
async def week_id(client: AsyncClient, admin_headers) -> int:
    response = await client.post(
        WEEKS, json={"week_date": "2026-12-21"}, headers=admin_headers
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.fixture
def lesson_data(week_id: int, subject_id: int) -> dict:
    return {
        "scheduled_week_id": week_id,
        "subject_id": subject_id,
        "day_of_week": 1,
        "start_time": "09:00",
        "end_time": "10:00",
    }


@pytest.fixture
async def lesson_id(client: AsyncClient, admin_headers, lesson_data) -> int:
    response = await client.post(LESSONS, json=lesson_data, headers=admin_headers)
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.mark.anyio
@pytest.mark.parametrize("url", [WEEKS, LESSONS, SUBJECTS])
async def test_read_requires_auth(client: AsyncClient, url: str):
    response = await client.get(url)

    assert response.status_code == 401


@pytest.mark.anyio
async def test_student_cannot_create_week(client: AsyncClient, student_headers):
    response = await client.post(WEEKS, json={}, headers=student_headers)

    assert response.status_code == 403


@pytest.mark.anyio
async def test_student_cannot_change_lessons(
    client: AsyncClient, student_headers, lesson_data, lesson_id
):
    url = f"{LESSONS}/{lesson_id}"

    created = await client.post(
        LESSONS, json={**lesson_data, "day_of_week": 2}, headers=student_headers
    )
    updated = await client.patch(url, json={"day_of_week": 3}, headers=student_headers)
    deleted = await client.delete(url, headers=student_headers)

    assert created.status_code == 403
    assert updated.status_code == 403
    assert deleted.status_code == 403


@pytest.mark.anyio
async def test_student_can_read_schedule(
    client: AsyncClient, student_headers, week_id, lesson_id
):
    response = await client.get(
        LESSONS, params={"scheduled_week_id": week_id}, headers=student_headers
    )

    assert response.status_code == 200
    assert [lesson["id"] for lesson in response.json()] == [lesson_id]


@pytest.mark.anyio
async def test_create_week_uses_monday(client: AsyncClient, admin_headers):
    response = await client.post(
        WEEKS, json={"week_date": "2026-12-23"}, headers=admin_headers
    )

    assert response.status_code == 201
    assert response.json()["week_date"] == "2026-12-21"
    assert response.json()["year"] == 2026


@pytest.mark.anyio
async def test_duplicate_week(client: AsyncClient, admin_headers, week_id):
    response = await client.post(
        WEEKS, json={"week_date": "2026-12-25"}, headers=admin_headers
    )

    assert response.status_code == 409


@pytest.mark.anyio
async def test_find_week_by_any_day(client: AsyncClient, admin_headers, week_id):
    response = await client.get(
        WEEKS, params={"week_date": "2026-12-27"}, headers=admin_headers
    )

    assert response.status_code == 200
    assert [week["id"] for week in response.json()] == [week_id]


@pytest.mark.anyio
async def test_get_subjects(client: AsyncClient, student_headers, subject_id):
    response = await client.get(SUBJECTS, headers=student_headers)

    assert response.status_code == 200
    assert response.json() == [{"id": subject_id, "name": "Math"}]


# --- Уроки ---


@pytest.mark.anyio
async def test_create_lesson(client: AsyncClient, admin_headers, lesson_data):
    response = await client.post(LESSONS, json=lesson_data, headers=admin_headers)

    assert response.status_code == 201
    data = response.json()
    assert data["subject_id"] == lesson_data["subject_id"]
    assert data["start_time"] == "09:00:00"
    assert data["end_time"] == "10:00:00"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "changes",
    [
        {"day_of_week": 0},
        {"day_of_week": 8},
        {"end_time": "09:00"},
        {"end_time": "08:00"},
    ],
)
async def test_create_lesson_invalid_data(
    client: AsyncClient, admin_headers, lesson_data, changes: dict
):
    response = await client.post(
        LESSONS, json={**lesson_data, **changes}, headers=admin_headers
    )

    assert response.status_code == 422


@pytest.mark.anyio
@pytest.mark.parametrize("field", ["subject_id", "scheduled_week_id"])
async def test_create_lesson_missing_relation(
    client: AsyncClient, admin_headers, lesson_data, field: str
):
    response = await client.post(
        LESSONS, json={**lesson_data, field: 999999}, headers=admin_headers
    )

    assert response.status_code == 404


@pytest.mark.anyio
async def test_overlapping_lesson(
    client: AsyncClient, admin_headers, lesson_data, lesson_id
):
    response = await client.post(
        LESSONS,
        json={**lesson_data, "start_time": "09:30", "end_time": "10:30"},
        headers=admin_headers,
    )

    assert response.status_code == 409


@pytest.mark.anyio
async def test_back_to_back_lessons_allowed(
    client: AsyncClient, admin_headers, lesson_data, lesson_id
):
    response = await client.post(
        LESSONS,
        json={**lesson_data, "start_time": "10:00", "end_time": "11:00"},
        headers=admin_headers,
    )

    assert response.status_code == 201


@pytest.mark.anyio
async def test_update_lesson(client: AsyncClient, admin_headers, lesson_id):
    # Новое время пересекается со старым: сам с собой урок не конфликтует
    response = await client.patch(
        f"{LESSONS}/{lesson_id}",
        json={"start_time": "09:15"},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["start_time"] == "09:15:00"
    assert response.json()["end_time"] == "10:00:00"


@pytest.mark.anyio
async def test_update_lesson_invalid_time(
    client: AsyncClient, admin_headers, lesson_id
):
    response = await client.patch(
        f"{LESSONS}/{lesson_id}",
        json={"start_time": "11:00"},
        headers=admin_headers,
    )

    assert response.status_code == 400


@pytest.mark.anyio
async def test_delete_lesson(client: AsyncClient, admin_headers, lesson_id):
    url = f"{LESSONS}/{lesson_id}"

    deleted = await client.delete(url, headers=admin_headers)
    fetched = await client.get(url, headers=admin_headers)

    assert deleted.status_code == 204
    assert fetched.status_code == 404


@pytest.mark.anyio
async def test_delete_week_removes_lessons(
    client: AsyncClient, admin_headers, week_id, lesson_id
):
    deleted = await client.delete(f"{WEEKS}/{week_id}", headers=admin_headers)
    lesson = await client.get(f"{LESSONS}/{lesson_id}", headers=admin_headers)

    assert deleted.status_code == 204
    assert lesson.status_code == 404
