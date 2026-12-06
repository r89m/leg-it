# Built from the repository root, so the image carries config/routes.yaml:
#   docker build -f backend/Dockerfile .
FROM python:3.15-slim

# A fixed uv version, so a new release does not invalidate every layer below.
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH" ROUTES_FILE=/config/routes.yaml TZ=Europe/London

WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY backend/src ./src
RUN uv sync --frozen --no-dev
COPY config/routes.yaml /config/routes.yaml

RUN useradd --uid 1000 --create-home app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --start-interval=2s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)"]
CMD ["uvicorn", "legit.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
