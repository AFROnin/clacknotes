# --- build: install exactly the locked dependencies into /app/.venv ---
FROM python:3.12-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --no-dev --frozen

# --- runtime: plain Python + the venv, no uv or build tools ---
FROM python:3.12-slim-trixie
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY . .

# Which build this is (set by the GitHub workflow); shown in Settings.
ARG CLACK_VERSION=dev
ARG CLACK_BUILT=
ENV CLACK_VERSION=${CLACK_VERSION} \
    CLACK_BUILT=${CLACK_BUILT}

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--no-access-log", "--log-level", "warning"]
