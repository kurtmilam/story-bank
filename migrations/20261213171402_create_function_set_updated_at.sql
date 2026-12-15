-- Shared trigger function for updated_at; each table attaches it.
-- Conventions: docs/adr/0003-schema-conventions.md

-- migrate:up

SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

-- Keeps updated_at current. Attached to every table as a BEFORE UPDATE trigger.
-- Leaves updated_at alone when nothing else changed. Generated columns are left
-- out of the comparison: in a BEFORE trigger they are not computed yet.
CREATE FUNCTION set_updated_at() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    ignored text[];
BEGIN
    SELECT coalesce(array_agg(attname), '{}') || '{updated_at}'
      INTO ignored
      FROM pg_attribute
     WHERE attrelid = TG_RELID AND attnum > 0 AND NOT attisdropped AND attgenerated <> '';
    IF (to_jsonb(NEW) - ignored) IS DISTINCT FROM (to_jsonb(OLD) - ignored) THEN
        NEW.updated_at := now();
    END IF;
    RETURN NEW;
END;
$$;

-- migrate:down

SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

-- squawk-ignore ban-drop-function
DROP FUNCTION set_updated_at();
