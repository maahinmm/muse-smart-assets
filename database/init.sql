CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS assets (
    id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    object_name TEXT NOT NULL,
    mime_type TEXT NOT NULL,
    status TEXT DEFAULT 'Pending',
    summary TEXT,
    tags JSONB DEFAULT '[]',
    analysis JSONB DEFAULT '{}',
    error TEXT,
    text_embedding vector(768),
    multimodal_embedding vector(1408),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS text_vector_idx
ON assets USING hnsw (text_embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS media_vector_idx
ON assets USING hnsw (multimodal_embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS collections (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS collection_assets (
    collection_id INTEGER REFERENCES collections(id) ON DELETE CASCADE,
    asset_id TEXT REFERENCES assets(id) ON DELETE CASCADE,
    PRIMARY KEY (collection_id, asset_id)
);

CREATE TABLE IF NOT EXISTS brand_kit (
    id INTEGER PRIMARY KEY,
    name TEXT,
    tone TEXT,
    audience TEXT,
    colors TEXT
);
