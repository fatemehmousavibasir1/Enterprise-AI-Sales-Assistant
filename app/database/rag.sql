
CREATE TABLE IF NOT EXISTS app.knowledge_documents (
    id BIGSERIAL PRIMARY KEY,

    document_id VARCHAR(100) NOT NULL UNIQUE,
    title TEXT NOT NULL,
    content TEXT NOT NULL,

    valid_from DATE,
    valid_to DATE,

    source_path TEXT NOT NULL,
    content_hash VARCHAR(64) NOT NULL,

    embedding vector(4096),

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_date_range CHECK (
        valid_to IS NULL OR
        valid_from IS NULL OR
        valid_to >= valid_from
    )
);

CREATE INDEX IF NOT EXISTS idx_knowledge_documents_active
ON app.knowledge_documents (is_active);

CREATE INDEX IF NOT EXISTS idx_knowledge_documents_validity
ON app.knowledge_documents (valid_from, valid_to);
