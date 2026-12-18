-- JanaSeva (PS-17) Portable SQLite/SQL Schema & Seed Reference
CREATE TABLE IF NOT EXISTS complaints (
    id TEXT PRIMARY KEY,
    created TEXT,
    name TEXT,
    mobile TEXT,
    district TEXT,
    area TEXT,
    title TEXT,
    description TEXT,
    department TEXT,
    priority TEXT,
    status TEXT,
    sla_hours INTEGER,
    sla_due TEXT,
    updated TEXT,
    ward TEXT,
    lat REAL,
    lon REAL,
    officer TEXT,
    notes TEXT,
    rating INTEGER,
    feedback TEXT
);

CREATE TABLE IF NOT EXISTS history (
    cid TEXT,
    ts TEXT,
    status TEXT,
    note TEXT,
    public INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS evidence_files (
    id TEXT PRIMARY KEY,
    cid TEXT,
    filename TEXT,
    kind TEXT,
    uploaded_at TEXT
);
