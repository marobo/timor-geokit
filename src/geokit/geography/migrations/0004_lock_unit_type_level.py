"""A unit type's ``level`` cannot change while units use it.

The unit trigger (0002) only checks that ``unit_type`` belongs to ``level`` when a unit is
written. Without this lock, moving a type to another level would leave its units mismatched,
and their next save would fail. Same pattern as the level depth lock in 0002.
"""

from django.db import migrations

UNIT = "geokit_geography_administrativeunit"
UNIT_TYPE = "geokit_geography_unittype"

FORWARD = f"""
CREATE FUNCTION geokit_unit_type_before_update() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.level_id <> OLD.level_id
       AND EXISTS (SELECT 1 FROM {UNIT} WHERE unit_type_id = OLD.id) THEN
        RAISE EXCEPTION 'cannot change the level of unit type % while units use it', OLD.key
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER geokit_unit_type_before_update
BEFORE UPDATE OF level_id ON {UNIT_TYPE}
FOR EACH ROW EXECUTE FUNCTION geokit_unit_type_before_update();
"""

REVERSE = f"""
DROP TRIGGER IF EXISTS geokit_unit_type_before_update ON {UNIT_TYPE};
DROP FUNCTION IF EXISTS geokit_unit_type_before_update();
"""


class Migration(migrations.Migration):
    dependencies = [("geokit_geography", "0003_seed_levels_types_code_schemes")]

    operations = [migrations.RunSQL(FORWARD, REVERSE)]
