"""Phase 1 smoke tests: the project boots, talks to PostGIS and serves the health check."""

import pytest
from django.core.management import call_command
from django.db import connection
from django.test import Client

import geokit


def test_package_version() -> None:
    assert geokit.__version__


def test_system_checks_pass() -> None:
    call_command("check", fail_level="WARNING")


@pytest.mark.django_db
def test_postgis_and_required_extensions_available() -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT name FROM pg_available_extensions "
            "WHERE name IN ('postgis', 'pg_trgm', 'unaccent', 'btree_gist')"
        )
        available = {row[0] for row in cursor.fetchall()}
    assert available == {"postgis", "pg_trgm", "unaccent", "btree_gist"}


@pytest.mark.django_db
def test_healthz() -> None:
    response = Client().get("/healthz/")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["postgis"]


@pytest.mark.django_db
def test_no_missing_migrations() -> None:
    call_command("makemigrations", "--check", "--dry-run", verbosity=0)
