"""Fixtures for schema tests. Geometries are tiny synthetic squares, not real boundaries."""

from collections.abc import Callable
from typing import Any

import pytest
from django.contrib.gis.geos import MultiPolygon, Polygon

from geokit.geography.models import AdministrativeLevel, AdministrativeUnit, UnitType
from geokit.provenance.models import DatasetRelease, DataSource


def square(x: float, y: float, size: float = 0.1) -> MultiPolygon:
    return MultiPolygon(
        Polygon(((x, y), (x + size, y), (x + size, y + size), (x, y + size), (x, y))),
        srid=4326,
    )


@pytest.fixture
def release(db: None) -> DatasetRelease:
    source = DataSource.objects.create(key="test-source", name="Test", publisher="Test")
    return DatasetRelease.objects.create(source=source, version_label="t1")


@pytest.fixture
def make_unit(db: None) -> Callable[..., AdministrativeUnit]:
    def _make(
        level: str, parent: AdministrativeUnit | None = None, **kwargs: Any
    ) -> AdministrativeUnit:
        unit = AdministrativeUnit.objects.create(
            level=AdministrativeLevel.objects.get(key=level),
            unit_type=UnitType.objects.get(key=kwargs.pop("unit_type", level)),
            parent=parent,
            **kwargs,
        )
        unit.refresh_from_db()  # pick up the trigger-maintained path
        return unit

    return _make


@pytest.fixture
def tree(make_unit: Callable[..., AdministrativeUnit]) -> dict[str, AdministrativeUnit]:
    """country → municipality → post → suco, plus a second municipality."""
    country = make_unit("country", slug="tl")
    mun = make_unit("municipality", country, slug="m1")
    mun2 = make_unit("municipality", country, slug="m2")
    post = make_unit("administrative_post", mun, slug="p1")
    suco = make_unit("suco", post, slug="s1")
    return {"country": country, "mun": mun, "mun2": mun2, "post": post, "suco": suco}
