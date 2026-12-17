-- KAP Analyst Agent schema. Every column that can be missing is nullable:
-- we never invent a value that could not be parsed from a source document.

CREATE TABLE IF NOT EXISTS companies (
    id      INTEGER PRIMARY KEY,
    ticker  TEXT NOT NULL UNIQUE,
    name    TEXT NOT NULL,
    sector  TEXT
);

CREATE TABLE IF NOT EXISTS documents (
    id          INTEGER PRIMARY KEY,
    company_id  INTEGER NOT NULL REFERENCES companies(id),
    source_type TEXT NOT NULL,        -- 'prospectus' | 'broker_summary' | 'disclosure'
    file_path   TEXT NOT NULL UNIQUE,
    page_count  INTEGER
);

CREATE TABLE IF NOT EXISTS ipos (
    id                   INTEGER PRIMARY KEY,
    company_id           INTEGER NOT NULL UNIQUE REFERENCES companies(id),
    prospectus_file      TEXT,
    offer_price          REAL,        -- TRY per share
    total_shares_offered REAL,        -- nominal TRY
    free_float_ratio     REAL,        -- percent, e.g. 25.0
    offering_start       TEXT,        -- ISO date
    offering_end         TEXT,        -- ISO date
    intermediary         TEXT,
    offering_size_try    REAL
);

CREATE TABLE IF NOT EXISTS ipo_fund_usage (
    id         INTEGER PRIMARY KEY,
    ipo_id     INTEGER NOT NULL REFERENCES ipos(id),
    category   TEXT NOT NULL,         -- e.g. debt repayment, investment, working capital
    percentage REAL,                  -- percent of proceeds
    source_page INTEGER               -- prospectus page the figure was read from
);

CREATE TABLE IF NOT EXISTS disclosures (
    id              INTEGER PRIMARY KEY,
    company_id      INTEGER NOT NULL REFERENCES companies(id),
    disclosure_type TEXT,
    title           TEXT,
    published_at    TEXT,
    url             TEXT,
    body_text       TEXT
);
