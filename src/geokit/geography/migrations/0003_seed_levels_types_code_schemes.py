"""Seed configuration rows: administrative levels, unit types and code schemes.

These are configuration, not geographic data. No administrative units are created here.
Labels are given in English and Portuguese only (the legal terms); Tetun and Indonesian labels
are added later from a documented source, not translated here.
"""

from typing import Any

from django.db import migrations

HDX_URL = "https://data.humdata.org/dataset/cod-ab-tls"
LEGACY_URL = "https://github.com/marobo/timor_geodata"

LEVELS: list[dict[str, Any]] = [
    {
        "key": "country",
        "depth": 0,
        "expected_geometry": "polygon",
        "labels": {"en": "Country", "pt": "País"},
    },
    {
        "key": "municipality",
        "depth": 1,
        "expected_geometry": "polygon",
        "labels": {"en": "Municipality", "pt": "Município"},
    },
    {
        "key": "administrative_post",
        "depth": 2,
        "expected_geometry": "polygon",
        "labels": {"en": "Administrative post", "pt": "Posto Administrativo"},
    },
    {
        "key": "suco",
        "depth": 3,
        "expected_geometry": "polygon",
        "labels": {"en": "Suco", "pt": "Suco"},
    },
    {
        "key": "aldeia",
        "depth": 4,
        "expected_geometry": "point",
        "labels": {"en": "Aldeia", "pt": "Aldeia"},
    },
]

# (key, level key, labels)
UNIT_TYPES: list[tuple[str, str, dict[str, str]]] = [
    ("country", "country", {"en": "Country", "pt": "País"}),
    ("municipality", "municipality", {"en": "Municipality", "pt": "Município"}),
    (
        "special_administrative_region",
        "municipality",
        {"en": "Special administrative region", "pt": "Região Administrativa Especial"},
    ),
    (
        "administrative_post",
        "administrative_post",
        {"en": "Administrative post", "pt": "Posto Administrativo"},
    ),
    ("suco", "suco", {"en": "Suco", "pt": "Suco"}),
    ("aldeia", "aldeia", {"en": "Aldeia", "pt": "Aldeia"}),
]

CODE_SCHEMES: list[dict[str, Any]] = [
    {
        "key": "hdx_pcode",
        "name": "HDX COD-AB P-code",
        "authority": "WHO via OCHA HDX",
        "url": HDX_URL,
        "pattern": r"^TLS(\.[0-9]{3}){0,3}$",
    },
    {
        "key": "who_srcid",
        "name": "WHO source identifier (HDX adm*_srcid)",
        "authority": "WHO via OCHA HDX",
        "url": HDX_URL,
        "pattern": r"^(276|TL([0-9]{2}){1,3})$",
    },
    {
        "key": "legacy_district_code",
        "name": "timor_geodata DISTCODE",
        "authority": "timor_geodata (2023)",
        "url": LEGACY_URL,
        "pattern": r"^[0-9]{1,2}$",
    },
    {
        "key": "legacy_post_code",
        "name": "timor_geodata SUBDSTCODE",
        "authority": "timor_geodata (2023)",
        "url": LEGACY_URL,
        "pattern": r"^[0-9]{3,4}$",
    },
    {
        "key": "legacy_suco_code",
        "name": "timor_geodata SUCOCODE",
        "authority": "timor_geodata (2023)",
        "url": LEGACY_URL,
        "pattern": r"^[0-9]{5,6}$",
    },
]


def seed(apps: Any, schema_editor: Any) -> None:
    level_model = apps.get_model("geokit_geography", "AdministrativeLevel")
    type_model = apps.get_model("geokit_geography", "UnitType")
    scheme_model = apps.get_model("geokit_geography", "CodeScheme")

    levels = {}
    for row in LEVELS:
        defaults = {k: v for k, v in row.items() if k != "key"}
        levels[row["key"]], _ = level_model.objects.update_or_create(
            key=row["key"], defaults=defaults
        )
    for key, level_key, labels in UNIT_TYPES:
        type_model.objects.update_or_create(
            key=key, defaults={"level": levels[level_key], "labels": labels}
        )
    for row in CODE_SCHEMES:
        defaults = {k: v for k, v in row.items() if k != "key"} | {"is_official": False}
        scheme_model.objects.update_or_create(key=row["key"], defaults=defaults)


def unseed(apps: Any, schema_editor: Any) -> None:
    apps.get_model("geokit_geography", "CodeScheme").objects.filter(
        key__in=[row["key"] for row in CODE_SCHEMES]
    ).delete()
    apps.get_model("geokit_geography", "UnitType").objects.filter(
        key__in=[key for key, _, _ in UNIT_TYPES]
    ).delete()
    apps.get_model("geokit_geography", "AdministrativeLevel").objects.filter(
        key__in=[row["key"] for row in LEVELS]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [("geokit_geography", "0002_hierarchy_triggers")]

    operations = [migrations.RunPython(seed, unseed)]
