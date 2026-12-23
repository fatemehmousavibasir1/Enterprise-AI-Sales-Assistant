
CREATE TABLE IF NOT EXISTS app.quotations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    customer_id INTEGER NOT NULL
        REFERENCES source.customers(id),

    service_id INTEGER NOT NULL
        REFERENCES source.services(id),

    created_by INTEGER NOT NULL
        REFERENCES app.users(id),

    branch VARCHAR(100) NOT NULL,

    quantity INTEGER NOT NULL CHECK (quantity > 0),

    unit_price_rial BIGINT NOT NULL
        CHECK (unit_price_rial > 0),

    discount_pct INTEGER NOT NULL DEFAULT 0
        CHECK (discount_pct BETWEEN 0 AND 100),

    subtotal_rial BIGINT NOT NULL
        CHECK (subtotal_rial > 0),

    discount_rial BIGINT NOT NULL
        CHECK (discount_rial >= 0),

    total_rial BIGINT NOT NULL
        CHECK (total_rial >= 0),

    status VARCHAR(20) NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'void')),

    idempotency_key VARCHAR(100) UNIQUE NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    voided_at TIMESTAMPTZ,

    voided_by INTEGER REFERENCES app.users(id)
);


CREATE TABLE IF NOT EXISTS app.quotation_events (
    id BIGSERIAL PRIMARY KEY,

    quotation_id UUID NOT NULL
        REFERENCES app.quotations(id),

    user_id INTEGER NOT NULL
        REFERENCES app.users(id),

    event_type VARCHAR(30) NOT NULL
        CHECK (
            event_type IN (
                'created',
                'confirmed',
                'voided'
            )
        ),

    details JSONB NOT NULL DEFAULT '{}'::jsonb,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


CREATE TABLE IF NOT EXISTS app.quotation_confirmations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    user_id INTEGER NOT NULL
        REFERENCES app.users(id),

    operation VARCHAR(20) NOT NULL
        CHECK (operation IN ('create', 'void')),

    request_hash VARCHAR(64) NOT NULL,

    idempotency_key VARCHAR(100) NOT NULL,

    confirmed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    consumed_at TIMESTAMPTZ,

    UNIQUE(user_id, operation, idempotency_key)
);


CREATE INDEX IF NOT EXISTS idx_quotations_customer
    ON app.quotations(customer_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_quotations_creator
    ON app.quotations(created_by, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_quotation_events_quote
    ON app.quotation_events(quotation_id, created_at);

CREATE INDEX IF NOT EXISTS idx_quotation_confirmations_user
    ON app.quotation_confirmations(user_id, confirmed_at DESC);
