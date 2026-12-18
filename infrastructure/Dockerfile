# Development/CI artifact. Terminate TLS and inject secrets externally.
FROM node:22.23.5-bookworm-slim@sha256:d20a7b8b4184bf74fe77499b5460a3d69e582bc733d50287e40c3fe791764851 AS dashboard
WORKDIR /build
COPY apps/dashboard/package.json apps/dashboard/package-lock.json ./
RUN npm ci --ignore-scripts
COPY apps/dashboard/index.html apps/dashboard/tsconfig.json apps/dashboard/vite.config.ts ./
COPY apps/dashboard/src ./src
RUN npm run build

FROM python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS dependencies
WORKDIR /build
RUN python -m pip install --no-cache-dir uv==0.9.30
COPY apps/api/pyproject.toml apps/api/uv.lock ./
COPY apps/api/src ./src
RUN uv sync --locked --no-dev --no-editable

FROM python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
RUN apt-get update \
    && apt-get install --no-install-recommends -y \
        libc-bin=2.41-12+deb13u6 \
        libc6=2.41-12+deb13u6 \
        libssl3t64=3.5.10-1~deb13u1 \
        openssl=3.5.10-1~deb13u1 \
        openssl-provider-legacy=3.5.10-1~deb13u1 \
        libzstd1=1.5.7+dfsg-1+deb13u1 \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/opt/autosoc/.venv/bin:/usr/local/bin:/usr/bin:/bin" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AUTOSOC_DASHBOARD_DIRECTORY=/opt/autosoc/dashboard \
    AUTOSOC_BFF_SUCCESS_PATH=/
WORKDIR /opt/autosoc
COPY --from=dependencies /build/.venv /opt/autosoc/.venv
COPY --from=dashboard /build/dist /opt/autosoc/dashboard
COPY apps/api/alembic.ini ./
COPY apps/api/migrations ./migrations
USER 10001:10001
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "autosoc.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
