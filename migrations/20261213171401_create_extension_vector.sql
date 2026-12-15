-- pgvector, for storing and searching embeddings.
-- Conventions: docs/adr/0003-schema-conventions.md

-- migrate:up

SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

CREATE EXTENSION IF NOT EXISTS vector;

-- migrate:down

SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

-- squawk-ignore ban-drop-extension
DROP EXTENSION IF EXISTS vector;
