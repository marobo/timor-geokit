# syntax=docker/dockerfile:1

# ---- build: resolve dependencies into a virtualenv with uv ----
FROM python:3.12-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.7 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /app
COPY pyproject.toml uv.lock README.md LICENSE NOTICE.md ./
RUN uv sync --frozen --no-default-groups --group server --extra api --no-install-project
COPY src ./src
RUN uv sync --frozen --no-default-groups --group server --extra api

# ---- runtime: GDAL/GEOS/PROJ shared libraries + app ----
# Debian trixie ships GDAL 3.10; GDAL >= 3.9 is required so Django can block file/network
# access from malicious spatial references (Django check gis.W001).
FROM python:3.12-slim-trixie AS runtime
RUN apt-get update \
    && apt-get install -y --no-install-recommends gdal-bin libgdal36 libgeos-c1t64 libproj25 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 geokit
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.prod
WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY --chown=geokit:geokit . .
# collectstatic needs settings to import; a throwaway key and URL are enough at build time.
RUN DJANGO_SECRET_KEY=build DATABASE_URL=postgis://build@localhost/build \
    python manage.py collectstatic --noinput
USER geokit
EXPOSE 8000
# Migrations run as a separate release job, never on container start.
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--access-logfile", "-"]
