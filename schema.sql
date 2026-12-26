PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY, name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 100),
    city TEXT NOT NULL CHECK(length(city) BETWEEN 1 AND 60),
    type TEXT NOT NULL CHECK(type IN ('Residential','Commercial','Institutional'))
);
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id) ON DELETE RESTRICT,
    name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 100),
    capacity REAL NOT NULL CHECK(capacity > 0 AND capacity <= 1000),
    quote INTEGER NOT NULL CHECK(quote BETWEEN 1 AND 1000000000),
    stage TEXT NOT NULL CHECK(stage IN ('Lead','Quoted','Approved','Installing','Completed','Cancelled')),
    due TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS payments (
    id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES projects(id) ON DELETE RESTRICT,
    amount INTEGER NOT NULL CHECK(amount BETWEEN 1 AND 1000000000),
    date TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS project_customer ON projects(customer_id);
CREATE INDEX IF NOT EXISTS project_stage ON projects(stage);
CREATE INDEX IF NOT EXISTS payments_project ON payments(project_id);
CREATE VIEW IF NOT EXISTS project_balance AS
    SELECT p.id, p.name, p.customer_id, p.stage, p.quote,
           COALESCE(SUM(r.amount),0) AS received,
           p.quote - COALESCE(SUM(r.amount),0) AS outstanding
    FROM projects p LEFT JOIN payments r ON r.project_id = p.id
    GROUP BY p.id;
