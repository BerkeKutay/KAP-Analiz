# Findings log

A running record of problems we hit, what we measured, how we fixed (or
did not fix) them, and what we would do differently. Newest entries go at
the bottom of each section. Everything here is meant to be reusable later
(blog post, README, interview material), so entries state numbers and
caveats, not just conclusions.

Entry format: **Problem → Evidence → Fix / decision → Status**.

---

## 1. Data extraction (OCR and vision)

### 1.1 Seven of nine prospectus PDFs are scans
- **Problem:** `pymupdf` text extraction returned nothing useful for most
  prospectuses; every page is a full-page image.
- **Evidence:** all 2,281 pages in the corpus contain an embedded image.
  Pages carry only a short digital-signature stamp as text.
- **Fix:** per-page "text layer first, else Tesseract" pipeline
  (`tur+eng`, `tessdata_fast`, 200 dpi, `--psm 3`), one page at a time to
  fit 8 GB RAM.
- **Status:** done.

### 1.2 OCR stamp noise
- **Problem:** the verification stamp ("Doğrulama Kodu ...") was OCR'd into
  garbled lines on 405 pages and polluted search text.
- **Fix:** loosened `strip_stamp` regexes and re-cleaned the saved page
  files without re-running OCR. One legitimate table label that looked like
  a stamp was kept on purpose.
- **Status:** done.

### 1.3 Tesseract reads `%` as `9` / `90` / `96`
- **Problem:** `%120` became `96120`, `%45` became `9645`. Fund-use
  percentages were unusable from OCR alone.
- **Evidence (measured, see 1.4):** only 37.5% of `%` figures are exactly
  right at 200 dpi, versus 93% of ordinary words.
- **Fix:** do not trust OCR numbers. Use a second reader (Gemini vision) on
  the specific pages that matter, and compare (see section 2).
- **Status:** mitigated for fund use only. Not solved in free text.

### 1.4 How accurate is prose OCR really?
- **Method:** Çitlekçi's prospectus has a real text layer, so it can act as
  ground truth. Render its pages to images, run the pipeline's Tesseract,
  compare to the text layer. 21 pages, 7,946 words.
- **Results (exact match):**

| dpi | words | numbers (711) | `%` figures (40) |
|---|---|---|---|
| 120 | 92.4% | 85.9% | 25.0% |
| 200 (pipeline) | 93.4% | 90.0% | 37.5% |
| 300 | 93.6% | 90.9% | 45.0% |

- **Takeaways:** prose is fine for search; about 1 in 10 numbers is wrong;
  `%` is the worst symbol; raising dpi barely helps.
- **Caveats:** clean digital pages, so this is a **lower bound** on error
  versus real scans. One company, 21 pages, 40 `%` figures. The error rate
  on genuinely scanned pages is **not measured yet**.
- **Mistake we made while measuring:** the first run counted `’` vs `'` and
  digital-signature timestamps as OCR errors and overstated the damage.
  Lesson: normalise before scoring, and sanity-read a few disagreements by
  hand before trusting an aggregate.

### 1.5 Coverage: what do we actually read?
Measured locally (page counts, not accuracy):

| Item | Count |
|---|---|
| Prospectus pages OCR'd with Tesseract | 2,281 of 2,281 (100%) |
| Pages that look table-like in the OCR text (heuristic) | 462 (about 20%) |
| Pages sent to the vision model | fund-use candidate pages only (29 images) |
| Pages whose tables are parsed into structured rows | the fund-use table only |

- Every page is read as flat text. **Tables are not reconstructed**: a
  table cell becomes a text line, columns can interleave, and numbers
  inside are unreliable (1.3, 1.4).
- **Charts, logos and photos** are not interpreted. Only text inside them,
  if Tesseract can read it, is kept.
- Structured data (IPO price, size, fund use) came from a handful of chosen
  pages and broker summaries, not from reading everything.
- The earlier wording "we read the PDFs" overstates this: we **searched
  everything as OCR text** and **extracted structure from selected pages**.

---

## 2. Verification design

### 2.1 Two readers plus arithmetic
- Reader A: Tesseract text. Reader B: Gemini vision on the page image.
- Sum check: ranges must be able to add up to 100.
- Broker summaries cross-check price × shares ≈ offering size.
- Manual review CSV (`data/review/fund_use_manual.csv`).
- Rule: unverified rows are stored with `verified=0`; missing stays NULL;
  a company whose percentages cannot add up is not stored.

### 2.2 Agreement is not proof
- **Problem:** the comparator accepted "OCR and vision agree" as proof.
  A self-audit (prompted by the project owner's question) found two weak
  spots.
  1. "GES Yatırımı" was matched using the line of a different item,
     because 3-letter words like "GES" were ignored. The value happened to
     be right, the reason was wrong.
  2. Garbled tokens such as `“010` and `“5` were counted as evidence.
- **Fix:** min word length 3, stems must start a word, an item needs ≥2
  shared category words including one distinctive word, a trailing number
  counts only if it is a clean integer, a half-readable range is "silent"
  not "conflict".
- **Result:** 22 of 23 rows verified (13 by a human, 9 by two readers,
  1 unverified: EGEGY "Pazarlama ve genel yönetim giderleri" 5%).
- **Principle:** a wrongly verified row is worse than a wrongly
  unverified one, so rules lean strict. Always read the evidence behind
  each "verified", not only the count.

### 2.3 Models report wrong page numbers
- **Problem:** Gemini said p.34 when pages 35–36 were sent.
- **Fix:** page numbers are recovered by matching category words in the
  OCR text, never taken from the model.

### 2.4 The agent invented citations
- **Problem:** the agent answered "BALSU prospectus, p. 191" with no such
  source in the data.
- **Fix:** `ipos.terms_source` column, tools return their own sources, and
  a prompt rule "cite sources only as tools return them". Verified with
  repeated questions afterwards.

---

## 3. Engineering lessons

- Stale SQLite schema: `CREATE TABLE IF NOT EXISTS` does not alter an
  existing table. After a schema change, delete the DB and re-ingest.
- A leaked API key reached a commit once. History was purged, the key was
  rotated, and a pre-push scan (exact key via `git grep -F` over all
  revisions plus an `AIza...` pattern) is now run before every push.
- KAP returns HTTP 666 to automated requests; we did not bypass it. Files
  were provided manually.
- Test PDFs built with the built-in font cannot draw Turkish letters, so
  the PDF-text function is monkeypatched in tests.
- Small real-model quirks: it sometimes answers from the row counts shown
  in the tool description without calling a tool; it guessed sector
  strings ("perakende" vs "retail") over three queries.

---

## 4. Open items (accuracy)

1. Measure OCR accuracy on **real scanned pages** (needs a ground truth;
   options: Gemini transcription of sampled pages, or hand-typed samples).
2. Try `tessdata_best` or different page segmentation for the `%` problem.
3. Decide how to treat tables: vision-read only the pages that matter, or
   a table-detection pass first.
4. Prompt rule for Stage 2: numbers found in OCR prose are unverified and
   must be labelled as such.
5. 9 rows are verified by two readers only; a human check would raise
   them to the same level as the other 13.
6. EGEGY "Pazarlama" 5% is unverified.
7. Price/size for AKFIS, CITAS, GLRMK; Vişne fund use; `intermediary`;
   KAP `disclosures` table are empty or missing.
