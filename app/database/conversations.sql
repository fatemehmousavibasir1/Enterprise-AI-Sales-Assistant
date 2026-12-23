CREATE TABLE IF NOT EXISTS app.conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id INTEGER NOT NULL
        REFERENCES app.users(id),

    title VARCHAR(200),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE INDEX IF NOT EXISTS idx_conversations_user_updated
    ON app.conversations(user_id, updated_at DESC);


CREATE TABLE IF NOT EXISTS app.conversation_messages (
    id BIGSERIAL PRIMARY KEY,

    conversation_id UUID NOT NULL
        REFERENCES app.conversations(id)
        ON DELETE CASCADE,

    role VARCHAR(20) NOT NULL
        CHECK (role IN ('user', 'assistant', 'tool')),

    content TEXT,

    tool_name VARCHAR(100),

    tool_call_id VARCHAR(150),

    tool_calls JSONB,

    tool_result JSONB,

    model VARCHAR(150),

    prompt_tokens INTEGER NOT NULL DEFAULT 0,

    completion_tokens INTEGER NOT NULL DEFAULT 0,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conversation_messages_history
    ON app.conversation_messages(conversation_id, created_at, id);