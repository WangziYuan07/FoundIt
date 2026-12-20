-- FoundIt schema. One table for items, one for the audit trail, one for reports.
-- Nothing is ever hard-deleted: "collected" means the pin is gone, the row stays.

CREATE TABLE IF NOT EXISTS items (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    title        TEXT    NOT NULL,
    category     TEXT    NOT NULL,
    note         TEXT,
    x            INTEGER NOT NULL,              -- 0..1000, resolution free
    y            INTEGER NOT NULL,
    desk         TEXT    NOT NULL,              -- '' for a lost-item pin (no desk involved)
    kind         TEXT    NOT NULL DEFAULT 'found',   -- found = someone picked it up, lost = owner is looking
    state        TEXT    NOT NULL DEFAULT 'found',   -- found | lost | at_desk | collected | archived
    found_at     TEXT    NOT NULL,              -- ISO, from EXIF when available
    created_at   TEXT    NOT NULL,
    received_at  TEXT,
    collected_at TEXT,
    archived_at  TEXT,
    photo        TEXT,                          -- base name, e.g. 3f9a1c...; NULL = placeholder
    photo_hidden INTEGER NOT NULL DEFAULT 0,    -- 1 = sensitive category, never publish
    code_salt    TEXT    NOT NULL,
    code_hash    TEXT    NOT NULL,
    report_count INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_items_state ON items(state, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_items_desk  ON items(desk, state);

CREATE TABLE IF NOT EXISTS events (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES items(id),
    kind    TEXT    NOT NULL,   -- posted | received | collected | archived | reported | edited
    actor   TEXT    NOT NULL,   -- finder | desk:e13 | system
    at      TEXT    NOT NULL,
    detail  TEXT
);

CREATE INDEX IF NOT EXISTS idx_events_item ON events(item_id, id);

CREATE TABLE IF NOT EXISTS reports (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL REFERENCES items(id),
    reason  TEXT,
    at      TEXT NOT NULL
);
