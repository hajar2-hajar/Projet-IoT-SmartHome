CREATE TABLE measurements (
    id SERIAL PRIMARY KEY,
    device_id TEXT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    metric TEXT NOT NULL,
    value TEXT NOT NULL
);

CREATE TABLE device_states (
    id SERIAL PRIMARY KEY,
    device_id TEXT NOT NULL,
    ts TIMESTAMPTZ NOT NULL,
    power TEXT NOT NULL
);

CREATE TABLE commands (
    id SERIAL PRIMARY KEY,
    device_id TEXT NOT NULL,
    ts TIMESTAMPTZ DEFAULT now(),
    command TEXT NOT NULL,
    source TEXT DEFAULT 'dashboard'
);

CREATE TABLE events (
    id SERIAL PRIMARY KEY,
    ts TIMESTAMPTZ DEFAULT now(),
    type TEXT NOT NULL,
    details TEXT
);