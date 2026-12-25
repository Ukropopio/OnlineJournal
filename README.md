# OnlineJournal (Korobka)

OnlineJournal is a web application built with **FastAPI** and **PostgreSQL**. It combines user accounts and authentication with article publishing and schedule-related functionality for students.

## Run with Docker

```bash
cp .env.example .env   # fill in the values
docker compose up --build
```

App: http://localhost:8080, API docs: http://localhost:8080/docs

## Run locally

```bash
uv sync
docker compose up -d postgres_db
uv run alembic upgrade head
uv run fastapi dev src/main.py
```

## Tests

```bash
docker compose exec postgres_db createdb -U bloguser test_db   # once
uv run pytest tests
```

## Admin role and subjects

```sql
UPDATE users SET role = 'admin' WHERE email = 'you@example.com';
INSERT INTO subject (name) VALUES ('Math');
```
