BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> ab72181416e8

CREATE TABLE customers (
    id SERIAL NOT NULL, 
    name VARCHAR(160) NOT NULL, 
    PRIMARY KEY (id), 
    UNIQUE (name)
);

CREATE TABLE materials (
    sku VARCHAR(40) NOT NULL, 
    name VARCHAR(120) NOT NULL, 
    unit VARCHAR(8) NOT NULL, 
    PRIMARY KEY (sku)
);

CREATE TABLE prices (
    id SERIAL NOT NULL, 
    sku VARCHAR(40) NOT NULL, 
    effective_date DATE NOT NULL, 
    price NUMERIC NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(sku) REFERENCES materials (sku), 
    UNIQUE (sku, effective_date)
);

CREATE TABLE quotes (
    code VARCHAR(32) NOT NULL, 
    project VARCHAR(160) NOT NULL, 
    customer_id INTEGER, 
    latest INTEGER NOT NULL, 
    status VARCHAR(20) NOT NULL, 
    revision INTEGER NOT NULL, 
    PRIMARY KEY (code), 
    FOREIGN KEY(customer_id) REFERENCES customers (id)
);

CREATE TABLE versions (
    id SERIAL NOT NULL, 
    code VARCHAR(32) NOT NULL, 
    number INTEGER NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    valid_until DATE NOT NULL, 
    sent_at TIMESTAMP WITH TIME ZONE, 
    inputs JSONB, 
    snapshot JSONB NOT NULL, 
    sale NUMERIC NOT NULL, 
    cost NUMERIC NOT NULL, 
    target NUMERIC NOT NULL, 
    sku VARCHAR(40) NOT NULL, 
    sheet NUMERIC NOT NULL, 
    base_price NUMERIC NOT NULL, 
    locked NUMERIC, 
    lock_ref VARCHAR(100), 
    PRIMARY KEY (id), 
    FOREIGN KEY(code) REFERENCES quotes (code), 
    FOREIGN KEY(sku) REFERENCES materials (sku), 
    UNIQUE (code, number)
);

CREATE TABLE cost_lines (
    id SERIAL NOT NULL, 
    version_id INTEGER NOT NULL, 
    item VARCHAR(40) NOT NULL, 
    sku VARCHAR(40), 
    unit VARCHAR(8) NOT NULL, 
    quantity NUMERIC NOT NULL, 
    price NUMERIC NOT NULL, 
    total NUMERIC NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(sku) REFERENCES materials (sku), 
    FOREIGN KEY(version_id) REFERENCES versions (id), 
    UNIQUE (version_id, item)
);

INSERT INTO alembic_version (version_num) VALUES ('ab72181416e8') RETURNING alembic_version.version_num;

-- Running upgrade ab72181416e8 -> 0c0b5e30fcd4

CREATE TABLE import_batches (
    id SERIAL NOT NULL, 
    name VARCHAR(255) NOT NULL, 
    rows JSONB NOT NULL, 
    confirmed INTEGER, 
    PRIMARY KEY (id)
);

UPDATE alembic_version SET version_num='0c0b5e30fcd4' WHERE alembic_version.version_num = 'ab72181416e8';

-- Running upgrade 0c0b5e30fcd4 -> dfe4b1318ab2

CREATE TABLE users (
    username VARCHAR(64) NOT NULL, 
    password_hash VARCHAR NOT NULL, 
    role VARCHAR NOT NULL, 
    name VARCHAR NOT NULL, 
    PRIMARY KEY (username)
);

CREATE TABLE sessions (
    digest VARCHAR(64) NOT NULL, 
    username VARCHAR(64) NOT NULL, 
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL, 
    PRIMARY KEY (digest), 
    FOREIGN KEY(username) REFERENCES users (username)
);

CREATE TABLE approvals (
    id SERIAL NOT NULL, 
    version_id INTEGER NOT NULL, 
    username VARCHAR(64) NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    before VARCHAR NOT NULL, 
    after VARCHAR NOT NULL, 
    reason VARCHAR(500) NOT NULL, 
    price_id INTEGER NOT NULL, 
    margin NUMERIC NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(price_id) REFERENCES prices (id), 
    FOREIGN KEY(username) REFERENCES users (username), 
    FOREIGN KEY(version_id) REFERENCES versions (id), 
    UNIQUE (version_id)
);

UPDATE alembic_version SET version_num='dfe4b1318ab2' WHERE alembic_version.version_num = '0c0b5e30fcd4';

-- Running upgrade dfe4b1318ab2 -> c2f7f24e6d60

CREATE TABLE lots (
    code VARCHAR(48) NOT NULL, 
    sku VARCHAR(40) NOT NULL, 
    position INTEGER NOT NULL, 
    opening NUMERIC NOT NULL, 
    on_hand NUMERIC NOT NULL, 
    reserved NUMERIC NOT NULL, 
    minimum NUMERIC NOT NULL, 
    PRIMARY KEY (code), 
    FOREIGN KEY(sku) REFERENCES materials (sku)
);

CREATE TABLE movements (
    id SERIAL NOT NULL, 
    reference VARCHAR(60) NOT NULL, 
    request_key VARCHAR(128) NOT NULL, 
    version_id INTEGER, 
    lot VARCHAR(48) NOT NULL, 
    kind VARCHAR NOT NULL, 
    quantity NUMERIC NOT NULL, 
    note VARCHAR(500) NOT NULL, 
    username VARCHAR(64) NOT NULL, 
    at TIMESTAMP WITH TIME ZONE NOT NULL, 
    result JSONB NOT NULL, 
    PRIMARY KEY (id), 
    CHECK ((kind='RECEIPT')=(version_id IS NULL)), 
    FOREIGN KEY(lot) REFERENCES lots (code), 
    FOREIGN KEY(username) REFERENCES users (username), 
    FOREIGN KEY(version_id) REFERENCES versions (id), 
    UNIQUE (reference), 
    UNIQUE (request_key)
);

CREATE INDEX ix_movements_version_id ON movements (version_id);

UPDATE alembic_version SET version_num='c2f7f24e6d60' WHERE alembic_version.version_num = 'dfe4b1318ab2';

-- Running upgrade c2f7f24e6d60 -> af41a0b05bcb

CREATE TABLE reconciliation_proofs (
    id SERIAL NOT NULL, 
    version_id INTEGER NOT NULL, 
    username VARCHAR(64) NOT NULL, 
    confirmed_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    reference VARCHAR(100) NOT NULL, 
    actual_price NUMERIC NOT NULL, 
    movement_ids JSONB NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(username) REFERENCES users (username), 
    FOREIGN KEY(version_id) REFERENCES versions (id)
);

CREATE INDEX ix_reconciliation_proofs_version_id ON reconciliation_proofs (version_id);

UPDATE alembic_version SET version_num='af41a0b05bcb' WHERE alembic_version.version_num = 'c2f7f24e6d60';

-- Running upgrade af41a0b05bcb -> c983ac0b614f

ALTER TABLE users ADD COLUMN permissions JSONB;

ALTER TABLE users ADD COLUMN active BOOLEAN DEFAULT true NOT NULL;

ALTER TABLE users ADD COLUMN revision INTEGER DEFAULT '1' NOT NULL;

ALTER TABLE users ADD CONSTRAINT ck_user_role CHECK (role in ('sales','manager','warehouse','admin'));

CREATE TABLE account_events (
    id SERIAL NOT NULL, 
    actor VARCHAR(64) NOT NULL, 
    username VARCHAR(64) NOT NULL, 
    at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    before JSONB, 
    after JSONB NOT NULL, 
    password_reset BOOLEAN NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(actor) REFERENCES users (username), 
    FOREIGN KEY(username) REFERENCES users (username)
);

UPDATE alembic_version SET version_num='c983ac0b614f' WHERE alembic_version.version_num = 'af41a0b05bcb';

COMMIT;

