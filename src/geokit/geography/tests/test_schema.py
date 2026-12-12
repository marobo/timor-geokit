"""Phase 2: the database itself rejects invalid data, whatever code writes it."""

import re
from collections.abc import Callable
from datetime import date

import pytest
from django.contrib.gis.geos import MultiPolygon, Point, Polygon
from django.db import IntegrityError, connection, transaction

from geokit.core.text import normalize_name
from geokit.geography.models import (
    AdministrativeLevel,
    AdministrativeUnit,
    Aldeia,
    Boundary,
    CodeScheme,
    Municipality,
    ReferencePoint,
    Suco,
    UnitCode,
    UnitName,
    UnitParentHistory,
    UnitType,
)
from geokit.provenance.models import DatasetRelease

from .conftest import square

pytestmark = pytest.mark.django_db

Tree = dict[str, AdministrativeUnit]


def rejected(match: str) -> "pytest.RaisesExc[IntegrityError]":
    """Expect an IntegrityError from one specific constraint or trigger message."""
    return pytest.raises(IntegrityError, match=match)


# --- seeds ------------------------------------------------------------------------------------


def test_levels_seeded() -> None:
    assert list(AdministrativeLevel.objects.values_list("key", "depth")) == [
        ("country", 0),
        ("municipality", 1),
        ("administrative_post", 2),
        ("suco", 3),
        ("aldeia", 4),
    ]


def test_code_schemes_seeded_and_none_official() -> None:
    assert set(CodeScheme.objects.values_list("key", flat=True)) == {
        "hdx_pcode",
        "who_srcid",
        "legacy_district_code",
        "legacy_post_code",
        "legacy_suco_code",
    }
    assert not CodeScheme.objects.filter(is_official=True).exists()


def test_special_administrative_region_is_a_municipality_level_type() -> None:
    assert UnitType.objects.get(key="special_administrative_region").level.key == "municipality"


def test_no_units_seeded() -> None:
    assert not AdministrativeUnit.objects.exists()


@pytest.mark.parametrize(
    ("scheme", "good", "bad"),
    [
        ("hdx_pcode", ["TLS", "TLS.001", "TLS.001.001", "TLS.013.004.012"], ["TLS.1", "TL01"]),
        ("who_srcid", ["276", "TL01", "TL0101", "TL010101"], ["TL1", "TLS.001"]),
        ("legacy_district_code", ["1", "13"], ["101", "x"]),
        ("legacy_post_code", ["101", "1304"], ["13", "10101"]),
        ("legacy_suco_code", ["10101", "130412"], ["1304", "TL010101"]),
    ],
)
def test_code_scheme_patterns_match_real_formats(
    scheme: str, good: list[str], bad: list[str]
) -> None:
    pattern = re.compile(CodeScheme.objects.get(key=scheme).pattern)
    assert all(pattern.fullmatch(v) for v in good)
    assert not any(pattern.fullmatch(v) for v in bad)


# --- hierarchy --------------------------------------------------------------------------------


def test_path_is_maintained(tree: Tree) -> None:
    c, m, p, s = tree["country"], tree["mun"], tree["post"], tree["suco"]
    assert s.path == f"/{c.id}/{m.id}/{p.id}/{s.id}/"
    subtree = AdministrativeUnit.objects.filter(path__startswith=m.path)
    assert set(subtree) == {m, p, s}


def test_reparent_rewrites_descendant_paths(tree: Tree) -> None:
    post, mun2, suco = tree["post"], tree["mun2"], tree["suco"]
    post.parent = mun2
    post.save()
    suco.refresh_from_db()
    assert suco.path.startswith(mun2.path)
    assert suco.path == f"{mun2.path}{post.id}/{suco.id}/"


def test_wrong_depth_parent_rejected(
    tree: Tree, make_unit: Callable[..., AdministrativeUnit]
) -> None:
    with rejected("cannot have a parent at depth"), transaction.atomic():
        make_unit("suco", tree["mun"])  # suco directly under a municipality


def test_non_root_without_parent_rejected(make_unit: Callable[..., AdministrativeUnit]) -> None:
    with rejected("must have a parent"), transaction.atomic():
        make_unit("municipality")


def test_country_with_parent_rejected(
    tree: Tree, make_unit: Callable[..., AdministrativeUnit]
) -> None:
    with rejected("cannot have a parent at depth"), transaction.atomic():
        make_unit("country", tree["country"])


def test_reparent_to_wrong_depth_rejected(tree: Tree) -> None:
    post = tree["post"]
    post.parent = tree["country"]
    with rejected("cannot have a parent at depth"), transaction.atomic():
        post.save()


def test_unit_type_must_match_level(
    tree: Tree, make_unit: Callable[..., AdministrativeUnit]
) -> None:
    with rejected("does not belong to its level"), transaction.atomic():
        make_unit("administrative_post", tree["mun"], unit_type="suco")


def test_special_administrative_region_allowed_at_depth_1(
    tree: Tree, make_unit: Callable[..., AdministrativeUnit]
) -> None:
    raeoa = make_unit("municipality", tree["country"], unit_type="special_administrative_region")
    assert raeoa.path == f"{tree['country'].path}{raeoa.id}/"


def test_level_depth_locked_once_used(tree: Tree) -> None:
    level = AdministrativeLevel.objects.get(key="aldeia")
    level.depth = 4  # unchanged is fine
    level.save()
    used = AdministrativeLevel.objects.get(key="suco")
    used.depth = 4
    with rejected("cannot change the depth"), transaction.atomic():
        used.save()


def test_unit_type_level_locked_once_used(tree: Tree) -> None:
    unused = UnitType.objects.get(key="special_administrative_region")
    unused.level = AdministrativeLevel.objects.get(key="administrative_post")
    unused.save()  # no units use it yet
    used = UnitType.objects.get(key="suco")
    used.level = AdministrativeLevel.objects.get(key="aldeia")
    with rejected("cannot change the level of unit type"), transaction.atomic():
        used.save()


def test_proxy_managers_filter_by_level(tree: Tree) -> None:
    assert set(Municipality.objects.all()) == {tree["mun"], tree["mun2"]}
    assert list(Suco.objects.all()) == [tree["suco"]]
    assert not Aldeia.objects.exists()


def test_validity_end_before_start_rejected(tree: Tree) -> None:
    unit = tree["suco"]
    unit.valid_from, unit.valid_to = date(2020, 1, 1), date(2019, 1, 1)
    with rejected("unit_valid_to_after_valid_from"), transaction.atomic():
        unit.save()


# --- boundaries -------------------------------------------------------------------------------


def test_valid_boundary_accepted(tree: Tree, release: DatasetRelease) -> None:
    Boundary.objects.create(unit=tree["suco"], release=release, geom=square(125.5, -8.6))


def test_invalid_geometry_rejected(tree: Tree, release: DatasetRelease) -> None:
    bowtie = MultiPolygon(Polygon(((0, 0), (1, 1), (1, 0), (0, 1), (0, 0))), srid=4326)
    assert not bowtie.valid
    with rejected("boundary_geom_valid_and_not_empty"), transaction.atomic():
        Boundary.objects.create(unit=tree["suco"], release=release, geom=bowtie)


def test_empty_geometry_rejected(tree: Tree, release: DatasetRelease) -> None:
    empty = MultiPolygon(srid=4326)
    assert empty.empty
    with rejected("boundary_geom_valid_and_not_empty"), transaction.atomic():
        Boundary.objects.create(unit=tree["suco"], release=release, geom=empty)


def test_wrong_srid_rejected_by_column_type(tree: Tree, release: DatasetRelease) -> None:
    with pytest.raises(Exception, match="SRID"), transaction.atomic(), connection.cursor() as cur:
        cur.execute(
            "INSERT INTO geokit_geography_boundary "
            "(id, unit_id, release_id, geom, validation_status, created_at, updated_at) "
            "VALUES (gen_random_uuid(), %s, %s, "
            "ST_GeomFromText('MULTIPOLYGON(((0 0,1 0,1 1,0 1,0 0)))', 3857), "
            "'unverified', now(), now())",
            [tree["suco"].id, release.id],
        )


def test_second_current_boundary_rejected(tree: Tree, release: DatasetRelease) -> None:
    Boundary.objects.create(
        unit=tree["suco"], release=release, geom=square(125.5, -8.6), valid_from=date(2020, 1, 1)
    )
    # Two current periods are both open-ended, so they always overlap: whichever of the two
    # constraints PostgreSQL checks first rejects the row.
    with (
        rejected("boundary_one_current_per_unit|boundary_no_overlapping_validity"),
        transaction.atomic(),
    ):
        Boundary.objects.create(
            unit=tree["suco"],
            release=release,
            geom=square(125.5, -8.6),
            valid_from=date(2021, 1, 1),
        )


def test_overlapping_validity_rejected(tree: Tree, release: DatasetRelease) -> None:
    unit = tree["suco"]
    Boundary.objects.create(
        unit=unit,
        release=release,
        geom=square(0, 0),
        valid_from=date(2010, 1, 1),
        valid_to=date(2015, 1, 1),
    )
    with rejected("boundary_no_overlapping_validity"), transaction.atomic():
        Boundary.objects.create(
            unit=unit,
            release=release,
            geom=square(0, 0),
            valid_from=date(2014, 1, 1),
            valid_to=date(2016, 1, 1),
        )


def test_adjacent_validity_accepted(tree: Tree, release: DatasetRelease) -> None:
    unit = tree["suco"]
    Boundary.objects.create(
        unit=unit,
        release=release,
        geom=square(0, 0),
        valid_from=date(2010, 1, 1),
        valid_to=date(2015, 1, 1),
    )
    Boundary.objects.create(
        unit=unit, release=release, geom=square(0, 0), valid_from=date(2015, 1, 1)
    )


def test_reference_point_accepted(tree: Tree, release: DatasetRelease) -> None:
    ReferencePoint.objects.create(
        unit=tree["suco"], release=release, location=Point(125.57, -8.55, srid=4326), kind="seat"
    )


# --- names, codes, parent history -------------------------------------------------------------


def test_name_normalized_on_save(tree: Tree, release: DatasetRelease) -> None:
    name = UnitName.objects.create(
        unit=tree["mun"], language="pt", name="Liquiçá", kind="official", release=release
    )
    assert name.name == "Liquiçá"  # stored verbatim
    assert name.name_normalized == "liquica" == normalize_name(" LIQUIÇÁ ")


def test_one_current_preferred_name_per_language(tree: Tree, release: DatasetRelease) -> None:
    unit = tree["suco"]
    UnitName.objects.create(
        unit=unit,
        language="pt",
        name="Rrailaco Leten",
        kind="official",
        is_preferred=True,
        release=release,
    )
    # A non-preferred variant and a closed historical preferred name are both fine.
    UnitName.objects.create(
        unit=unit, language="pt", name="Railaco Leten", kind="source_variant", release=release
    )
    UnitName.objects.create(
        unit=unit,
        language="pt",
        name="Old",
        kind="historical",
        is_preferred=True,
        release=release,
        valid_to=date(2000, 1, 1),
    )
    with rejected("unitname_one_current_preferred_per_language"), transaction.atomic():
        UnitName.objects.create(
            unit=unit,
            language="pt",
            name="Other",
            kind="official",
            is_preferred=True,
            release=release,
        )


def test_current_code_resolves_to_one_unit(tree: Tree, release: DatasetRelease) -> None:
    pcode = CodeScheme.objects.get(key="hdx_pcode")
    UnitCode.objects.create(unit=tree["mun"], scheme=pcode, value="TLS.001", release=release)
    with rejected("unitcode_current_value_unique_per_scheme"), transaction.atomic():
        UnitCode.objects.create(unit=tree["mun2"], scheme=pcode, value="TLS.001", release=release)


def test_retired_code_can_be_reused(tree: Tree, release: DatasetRelease) -> None:
    pcode = CodeScheme.objects.get(key="hdx_pcode")
    UnitCode.objects.create(
        unit=tree["mun"], scheme=pcode, value="TLS.001", release=release, valid_to=date(2020, 1, 1)
    )
    UnitCode.objects.create(unit=tree["mun2"], scheme=pcode, value="TLS.001", release=release)


def test_one_current_code_per_unit_and_scheme(tree: Tree, release: DatasetRelease) -> None:
    pcode = CodeScheme.objects.get(key="hdx_pcode")
    UnitCode.objects.create(unit=tree["mun"], scheme=pcode, value="TLS.001", release=release)
    with rejected("unitcode_one_current_per_unit_and_scheme"), transaction.atomic():
        UnitCode.objects.create(unit=tree["mun"], scheme=pcode, value="TLS.002", release=release)


def test_one_parent_at_a_time(tree: Tree, release: DatasetRelease) -> None:
    post = tree["post"]
    UnitParentHistory.objects.create(
        unit=post, parent=tree["mun"], release=release, valid_to=date(2020, 1, 1)
    )
    UnitParentHistory.objects.create(
        unit=post, parent=tree["mun2"], release=release, valid_from=date(2020, 1, 1)
    )
    with rejected("parenthistory_one_parent_at_a_time"), transaction.atomic():
        UnitParentHistory.objects.create(
            unit=post, parent=tree["mun"], release=release, valid_from=date(2021, 1, 1)
        )


def test_unit_cannot_be_its_own_parent_in_history(tree: Tree, release: DatasetRelease) -> None:
    with rejected("parenthistory_not_own_parent"), transaction.atomic():
        UnitParentHistory.objects.create(unit=tree["post"], parent=tree["post"], release=release)
