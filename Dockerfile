FROM python:3.14-slim AS builder

WORKDIR /opt/app

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV UV_PYTHON_DOWNLOADS=0

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-install-project --no-dev

COPY . .
RUN uv sync --locked --no-dev

FROM python:3.14.4-slim-bookworm

WORKDIR /opt/app

# Run as non-root user for security
RUN useradd -m appuser && chown -R appuser:appuser /opt/app
USER appuser

# Copy app and dependencies from builder stage
COPY --from=builder --chown=appuser:appuser /opt/app /opt/app

ENV PATH="/opt/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV PORT=8080

# exec replaces shell so fastapi receives SIGTERM for clean shutdown
CMD ["/bin/sh", "-c", "exec fastapi run src/main.py --host 0.0.0.0 --port \"$PORT\" --proxy-headers --forwarded-allow-ips '*'"]
