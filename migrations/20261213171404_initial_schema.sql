-- Initial schema: stories and their embeddings.
-- Conventions: docs/adr/0003-schema-conventions.md

-- migrate:up

CREATE EXTENSION IF NOT EXISTS vector;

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

CREATE TABLE story (
    created_at        timestamptz NOT NULL DEFAULT now(),
    updated_at        timestamptz NOT NULL DEFAULT now(),
    sto_id            uuid NOT NULL DEFAULT uuidv7(),

    -- Natural ID from the story bank, e.g. "AC-01". The import upserts on it.
    sto_code          text NOT NULL,
    -- The folder the story lives in, i.e. its employer.
    sto_employer      text NOT NULL,
    sto_title         text NOT NULL,
    sto_last_updated  timestamptz NOT NULL,
    sto_status        text NOT NULL,
    sto_status_date   date,
    -- The period as written in the entry; the years are taken from it for filtering.
    sto_period        text NOT NULL,
    sto_year_start    smallint NOT NULL,
    sto_year_end      smallint NOT NULL,
    sto_level         text NOT NULL,
    sto_what_happened text NOT NULL,
    sto_result        text,
    sto_related       text,
    sto_note          text,
    sto_uses          text[] NOT NULL,
    sto_tags          text[] NOT NULL DEFAULT '{}',
    sto_source        text NOT NULL,
    -- Hex SHA-256 of the entry, set by the import to skip unchanged stories.
    sto_content_hash  text NOT NULL,
    -- Keyword search text. Tags, employer and years are filters, not search text.
    sto_search_vector tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', sto_title), 'A')
        || setweight(to_tsvector('english', sto_what_happened), 'B')
        || setweight(to_tsvector('english', coalesce(sto_result, '')), 'B')
    ) STORED,

    CONSTRAINT story_pkey PRIMARY KEY (sto_id),
    CONSTRAINT story_code_key UNIQUE (sto_code),
    CONSTRAINT story_code_check CHECK (sto_code ~ '^[A-Z]{2,}-[0-9]{2,}$'),
    CONSTRAINT story_status_check
        CHECK (sto_status IN ('pre-filled', 'confirmed', 'deepened')),
    CONSTRAINT story_status_date_check
        CHECK ((sto_status = 'deepened') = (sto_status_date IS NOT NULL)),
    CONSTRAINT story_years_check CHECK (sto_year_start <= sto_year_end),
    CONSTRAINT story_uses_check
        CHECK (sto_uses <@ ARRAY['resume', 'cover letter', 'interview']::text[]),
    CONSTRAINT story_content_hash_check CHECK (sto_content_hash ~ '^[0-9a-f]{64}$')
);

COMMENT ON TABLE story IS 'prefix: sto';

CREATE INDEX story_search_vector_idx ON story USING gin (sto_search_vector);
CREATE INDEX story_tags_idx ON story USING gin (sto_tags);
CREATE INDEX story_employer_idx ON story (sto_employer);
CREATE INDEX story_years_idx ON story (sto_year_start, sto_year_end);

CREATE TRIGGER story_updated_at_trg
    BEFORE UPDATE ON story
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

CREATE TABLE story_embedding (
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    ste_id     uuid NOT NULL DEFAULT uuidv7(),

    sto_id     uuid NOT NULL,
    -- The embedding model's name, e.g. "text-embedding-3-small".
    ste_model  text NOT NULL,
    -- Untyped, because each model has its own dimension; checked per model below.
    ste_vector vector NOT NULL,

    CONSTRAINT story_embedding_pkey PRIMARY KEY (ste_id),
    CONSTRAINT story_embedding_story_fkey
        FOREIGN KEY (sto_id) REFERENCES story (sto_id) ON DELETE CASCADE,
    CONSTRAINT story_embedding_story_model_key UNIQUE (sto_id, ste_model),
    -- One condition per model. Add a model by replacing this constraint in a new migration.
    CONSTRAINT story_embedding_vector_dims_check CHECK (
        ste_model = 'text-embedding-3-small' AND vector_dims(ste_vector) = 1536
    )
);

COMMENT ON TABLE story_embedding IS 'prefix: ste';

-- No vector index yet: an exact scan is fast at this size and finds every match.
-- Add a partial HNSW index per model when the recall@5 eval shows it is needed.

CREATE TRIGGER story_embedding_updated_at_trg
    BEFORE UPDATE ON story_embedding
    FOR EACH ROW
    EXECUTE FUNCTION set_updated_at();

-- migrate:down

DROP TABLE story_embedding;
DROP TABLE story;
DROP FUNCTION set_updated_at();
DROP EXTENSION IF EXISTS vector;
