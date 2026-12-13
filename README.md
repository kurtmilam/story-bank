# story-bank

A Python service that takes a requirement from a job posting and returns the
best-matching stories from a story bank, using hybrid search: PostgreSQL
full-text search plus pgvector, combined by rank fusion and measured by recall@5.

Work in progress. The story bank itself is private and is never stored in this
repository; tests use made-up fixture stories.

Licensed under the MIT License; see [LICENSE](LICENSE).
