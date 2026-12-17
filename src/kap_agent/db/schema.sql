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
    offering_size_try    REAL,
    terms_source         TEXT         -- file the price/size/float/date figures were read from
);

CREATE TABLE IF NOT EXISTS ipo_fund_usage (
    id          INTEGER PRIMARY KEY,
    ipo_id      INTEGER NOT NULL REFERENCES ipos(id),
    category    TEXT NOT NULL,        -- as printed in the prospectus (Turkish)
    category_en TEXT,                 -- short English label from the vision pass; may be NULL
    pct_min     REAL,                 -- percent of proceeds; prospectuses often give a range
    pct_max     REAL,                 -- equals pct_min when a single value is stated
    source_file TEXT,                 -- PDF the figure was read from (prospectuses can be split)
    source_page INTEGER,              -- 1-based page of source_file
    read_method TEXT,                 -- 'text_layer' | 'ocr' | 'vision' | 'ocr+vision'
    verified    INTEGER NOT NULL DEFAULT 0,  -- 1 only if independent readers/checks agree
    CHECK (pct_min IS NULL OR pct_max IS NULL OR pct_min <= pct_max),
    CHECK (pct_min IS NULL OR (pct_min >= 0 AND pct_min <= 100)),
    CHECK (pct_max IS NULL OR (pct_max >= 0 AND pct_max <= 100)),
    CHECK (verified IN (0, 1))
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
