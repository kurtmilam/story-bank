-- pgvector, for storing and searching embeddings.
-- Conventions: docs/adr/0003-schema-conventions.md

-- migrate:up

CREATE EXTENSION IF NOT EXISTS vector;

-- migrate:down

DROP EXTENSION IF EXISTS vector;
