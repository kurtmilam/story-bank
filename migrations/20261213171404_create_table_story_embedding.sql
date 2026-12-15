-- One embedding per story and model.
-- Conventions: docs/adr/0003-schema-conventions.md

-- migrate:up

SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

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

SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

-- squawk-ignore ban-drop-table
DROP TABLE story_embedding;
