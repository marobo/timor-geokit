"""Database-enforced hierarchy rules for AdministrativeUnit.

* A unit at depth 0 has no parent; a unit at depth N > 0 has a parent at depth N - 1.
* A unit's ``unit_type`` belongs to the unit's ``level``.
* ``path`` is ``<parent path><own uuid>/`` (``/<uuid>/`` for a root) and is recomputed for the
  whole subtree when a unit is re-parented.
* A level's ``depth`` cannot change while units use it.

Violations raise SQLSTATE 23514 (check_violation), which Django surfaces as IntegrityError.
Because depth strictly decreases towards the root, cycles are impossible.
"""

from django.db import migrations

UNIT = "geokit_geography_administrativeunit"
LEVEL = "geokit_geography_administrativelevel"
UNIT_TYPE = "geokit_geography_unittype"

FORWARD = f"""
CREATE FUNCTION geokit_unit_before_write() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    own_depth   smallint;
    parent_depth smallint;
    parent_path text;
BEGIN
    SELECT depth INTO own_depth FROM {LEVEL} WHERE id = NEW.level_id;

    IF NOT EXISTS (
        SELECT 1 FROM {UNIT_TYPE} WHERE id = NEW.unit_type_id AND level_id = NEW.level_id
    ) THEN
        RAISE EXCEPTION 'unit % has a unit_type that does not belong to its level', NEW.id
            USING ERRCODE = 'check_violation';
    END IF;

    IF NEW.parent_id IS NULL THEN
        IF own_depth <> 0 THEN
            RAISE EXCEPTION 'unit % at depth % must have a parent', NEW.id, own_depth
                USING ERRCODE = 'check_violation';
        END IF;
        NEW.path := '/' || NEW.id::text || '/';
    ELSE
        SELECT l.depth, p.path INTO parent_depth, parent_path
        FROM {UNIT} p JOIN {LEVEL} l ON l.id = p.level_id
        WHERE p.id = NEW.parent_id;

        IF parent_depth IS DISTINCT FROM own_depth - 1 THEN
            RAISE EXCEPTION 'unit % at depth % cannot have a parent at depth %',
                NEW.id, own_depth, parent_depth
                USING ERRCODE = 'check_violation';
        END IF;
        NEW.path := parent_path || NEW.id::text || '/';
    END IF;

    RETURN NEW;
END;
$$;

CREATE TRIGGER geokit_unit_before_write
BEFORE INSERT OR UPDATE ON {UNIT}
FOR EACH ROW EXECUTE FUNCTION geokit_unit_before_write();

CREATE FUNCTION geokit_unit_after_update() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.path IS DISTINCT FROM OLD.path THEN
        -- Touch the children; their BEFORE trigger recomputes their path, and so on down.
        UPDATE {UNIT} SET path = path WHERE parent_id = NEW.id;
    END IF;
    RETURN NULL;
END;
$$;

CREATE TRIGGER geokit_unit_after_update
AFTER UPDATE OF path ON {UNIT}
FOR EACH ROW EXECUTE FUNCTION geokit_unit_after_update();

CREATE FUNCTION geokit_level_before_update() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.depth <> OLD.depth AND EXISTS (SELECT 1 FROM {UNIT} WHERE level_id = OLD.id) THEN
        RAISE EXCEPTION 'cannot change the depth of level % while units use it', OLD.key
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER geokit_level_before_update
BEFORE UPDATE OF depth ON {LEVEL}
FOR EACH ROW EXECUTE FUNCTION geokit_level_before_update();
"""

REVERSE = f"""
DROP TRIGGER IF EXISTS geokit_level_before_update ON {LEVEL};
DROP FUNCTION IF EXISTS geokit_level_before_update();
DROP TRIGGER IF EXISTS geokit_unit_after_update ON {UNIT};
DROP FUNCTION IF EXISTS geokit_unit_after_update();
DROP TRIGGER IF EXISTS geokit_unit_before_write ON {UNIT};
DROP FUNCTION IF EXISTS geokit_unit_before_write();
"""


class Migration(migrations.Migration):
    dependencies = [("geokit_geography", "0001_initial")]

    operations = [migrations.RunSQL(FORWARD, REVERSE)]
