"""PostgreSQL extensions every GeoKit app relies on. Runs before any GeoKit table is created.

Reversing is a deliberate no-op: a host project (or PostGIS itself) may use these extensions,
so GeoKit never drops them.
"""

from django.db import migrations

EXTENSIONS = ["postgis", "pg_trgm", "unaccent", "btree_gist"]


class Migration(migrations.Migration):
    initial = True
    dependencies: list[tuple[str, str]] = []

    operations = [
        migrations.RunSQL(
            f"CREATE EXTENSION IF NOT EXISTS {name};",
            reverse_sql=migrations.RunSQL.noop,
        )
        for name in EXTENSIONS
    ]
