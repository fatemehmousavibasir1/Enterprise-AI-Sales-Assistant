
CREATE TABLE IF NOT EXISTS app.agent_instructions (
    id BIGSERIAL PRIMARY KEY,

    title VARCHAR(200) NOT NULL,
    instruction TEXT NOT NULL
        CHECK (LENGTH(TRIM(instruction)) > 0),

    priority INTEGER NOT NULL DEFAULT 100,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_by INTEGER NOT NULL
        REFERENCES app.users(id),

    updated_by INTEGER
        REFERENCES app.users(id),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_agent_instructions_active
    ON app.agent_instructions(is_active, priority);
