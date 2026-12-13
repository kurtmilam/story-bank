-- Initial schema: stories and their embeddings.
--
-- DRAFT by Claude Code, as a starting point for Kurt to rework and complete.
-- Lines marked "OPEN:" are choices still to make.

-- migrate:up

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE stories (
    -- Natural ID from the story bank, e.g. "AC-01".
    -- OPEN: is the CHECK on the ID format worth having, and is this the right pattern?
    id            text PRIMARY KEY CHECK (id ~ '^[A-Z]{2,}-[0-9]{2,}$'),

    -- The folder the story lives in, i.e. its employer.
    -- OPEN: plain text, or a separate employers table with a foreign key?
    employer      text NOT NULL,

    title         text NOT NULL,
    last_updated  timestamptz NOT NULL,

    -- OPEN: text with a CHECK (as here) or an enum type? Enums are stricter but
    -- harder to change later.
    status        text NOT NULL CHECK (status IN ('pre-filled', 'confirmed', 'deepened')),
    status_date   date,
    CONSTRAINT stories_status_date_only_when_deepened
        CHECK ((status = 'deepened') = (status_date IS NOT NULL)),

    -- The period as written in the entry, e.g. "2019-03 to 2020-11".
    period        text NOT NULL,
    -- Years taken from the period, for filtering.
    -- OPEN: two columns (as here) or one int4range? A range makes overlap
    -- queries (&&) neat; two columns are simpler to fill and read.
    year_start    smallint NOT NULL,
    year_end      smallint NOT NULL,
    CONSTRAINT stories_years_in_order CHECK (year_start <= year_end),

    level         text NOT NULL,
    what_happened text NOT NULL,
    result        text,
    related       text,
    note          text,

    -- Named "uses" because each entry lists several. Values: resume, cover letter, interview.
    uses          text[] NOT NULL
        CHECK (uses <@ ARRAY['resume', 'cover letter', 'interview']::text[]),
    tags          text[] NOT NULL DEFAULT '{}',
    source        text NOT NULL,

    -- Hash of the entry's content, so the import can skip unchanged stories.
    -- OPEN: text (hex) or bytea? And which hash function, set by the import?
    content_hash  text NOT NULL,

    created_at    timestamptz NOT NULL DEFAULT now(),
    -- OPEN: set by the import, or kept current by a trigger?
    updated_at    timestamptz NOT NULL DEFAULT now(),

    -- Text for keyword search. Tags, employer and years are filters, not search text.
    -- OPEN: which fields, which weights, and which text search configuration
    -- ('english' here; 'simple' keeps words unstemmed)?
    search_vector tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', title), 'A')
        || setweight(to_tsvector('english', what_happened), 'B')
        || setweight(to_tsvector('english', coalesce(result, '')), 'B')
    ) STORED
);

CREATE INDEX stories_search_vector_idx ON stories USING gin (search_vector);
CREATE INDEX stories_tags_idx ON stories USING gin (tags);
CREATE INDEX stories_employer_idx ON stories (employer);
CREATE INDEX stories_years_idx ON stories (year_start, year_end);

CREATE TABLE story_embeddings (
    story_id   text NOT NULL REFERENCES stories (id) ON DELETE CASCADE,
    model      text NOT NULL,
    -- Untyped: each model has its own dimension.
    embedding  vector NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (story_id, model)
);

-- OPEN: the dimension design. This draft uses an untyped column plus, per model,
-- a partial HNSW index on the column cast to that model's dimension. Queries must
-- repeat the same cast and WHERE clause for the index to be used. Alternatives:
-- one table per model, or one typed column per dimension.
-- OPEN: also add a CHECK per model that vector_dims(embedding) matches?
CREATE INDEX story_embeddings_te3_small_hnsw_idx ON story_embeddings
    USING hnsw ((embedding::vector(1536)) vector_cosine_ops)
    WHERE model = 'text-embedding-3-small';

-- migrate:down

DROP TABLE story_embeddings;
DROP TABLE stories;
DROP EXTENSION IF EXISTS vector;
