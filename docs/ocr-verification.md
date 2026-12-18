# OCR accuracy: how we verify scanned-prospectus numbers

Seven of the eight prospectuses are scanned images, so every number we extract from them
passes through OCR. A single wrong digit (40 vs 46) would silently corrupt answers, so OCR
output is never trusted on its own.

## What was done (Stage 1)

1. **Per-page extraction** with a text-layer-first, tesseract-fallback policy
   (`src/kap_agent/ingestion/ocr.py`): 2,281 pages, resumable, 200 dpi, `tur+eng`,
   `tessdata_fast`.
2. **SPK stamp noise removed.** The verification stamp is garbled by OCR
   (`Doğrulama Kodu;`, `pk.gov.tr/dokuman-dogrulama`), so 405 pages kept stamp residue. The
   patterns were loosened (URL pattern limited to lines of 90 chars or less so real text is
   never dropped), tested, and existing files were re-cleaned with
   `scripts/restamp_clean.py` without re-running OCR. One legitimate table label
   ("Doğrulama Kodu", BALSU p.17) was intentionally kept.
3. **Spot check on a fund-use table** (Akfen, p.44), same page at different settings:

   | Setting | Row 1 (true: %35-%45) | Row 2 (true: %55-%65) | Row 3 |
   |---|---|---|---|
   | 200 dpi, psm 3 (current) | `%35-%A5` | `2455-9065` | `“40-010` |
   | 300 dpi, psm 3 | `%35-%45` | `455-9965` | `Y0-Y10` |
   | 300 dpi, psm 6 | table lost | table lost | table lost |

   The true values for rows 1-2 come from the prose below the table. Row 3 was not
   confirmed against the source.

## Findings

- Tesseract is reliable for prose but **not for digits inside table cells**, especially
  next to the `%` glyph. Higher dpi helps only partly; `--psm 6` makes it worse.
- Prospectuses give **ranges** (e.g. "%35-%45"), not single percentages. The schema needs
  `pct_min` and `pct_max` (equal when a single value is given).
- Rule-based extraction from table OCR is therefore not safe on its own.

## Verification layers (decided)

1. **Second reader:** send images of only the fund-use and price pages (about 2-3 pages per
   company) to Gemini and extract values as JSON. Tesseract and Gemini agreeing means high
   confidence; disagreement goes to a manual-review CSV. User approved sending these public
   SPK-approved page images to the Gemini free tier; nothing else is sent.
2. **Arithmetic checks:** fund-use ranges must be consistent with 100% (sum of minima <= 100
   <= sum of maxima; exactly 100 for single values); price x shares ~ offering size.
3. **Cross-check with broker summaries** (real text layer, 6 companies): price, offering
   size, free float and intermediary must match the prospectus-derived values.
4. **Provenance:** every stored value keeps `source_page` and how it was read
   (text layer / OCR / vision). The agent cites the page and says when a value came from a
   scanned document.
5. **Unparsed or unverified means NULL** plus a log line. Values are never guessed.

## First vision run: fund-use pages (2026-12-17)

9 requests, 29 page images, model `gemini-3.5-flash-lite`; results in
`data/processed/vision/fund_use/` (local). Sum check = 100 lies inside [sum of mins,
sum of maxes].

| Source | Items | Sum check | Remark |
|---|---|---|---|
| AKFIS | 3 (35-45, 55-65, 0-10) | ok | fixes the tesseract table digits (p.44) |
| BALSU | 3 (40, 30, 30) | ok | matches tesseract p.42 |
| CITAS part1/part2 | 4 | ok | same table in both parts |
| DSTKF | 1 (100% factoring) | ok | prose states "tamamini" |
| EGEGY | 4 (45, 40, 10, 5) | ok | same table on p.36 and p.207 |
| GLRMK | 3 (ranges) | ok | |
| MOPAS | 5 | ok | see below |
| VSNMD | 1 | **mismatch** | only one item found; needs manual review |

Findings:
- **Tesseract and Gemini disagreed on Mopas "tarimsal yatirim"**: tesseract p.276 read `%5`,
  p.32 read `elS`, Gemini read 15. With 5 the minimum/maximum sums are 85-95 (cannot reach
  100); with 15 they are 95-105. The sum check therefore sides with Gemini. This is a real
  example of a single OCR digit error caught by cross-checking.
- **The model's `page` field is unreliable** (CITAS part1: reported 34, pages sent 35-36;
  probably the printed page number). Never store it as `source_page`; derive the PDF page
  by matching the extracted text against the OCR pages instead.
- **Sum check with ranges is weak** (wide ranges pass easily), so it cannot prove
  correctness alone; agreement with tesseract is still needed.
- **VSNMD** describes fund use in prose per investment; the model returned one item and the
  sum check correctly flagged it. Still unverified.
- `category` is sometimes the whole sentence (MOPAS); normalise categories later.
- Automatic comparison is now in `ingestion/compare.py` (+ `scripts/compare_fund_use.py`,
  review CSV in `data/processed/review/fund_use.csv`). Result: **10 of 28 items verified**
  (tesseract and vision agree AND sum check ok); 1 real conflict (MOPAS agricultural 15 vs 5);
  17 silent (tesseract garbled or lost the figure, so no independent confirmation).
- Comparator lessons: matching on generic words (finansman, yatirim, proje) linked rows to the
  wrong item, so a line must share >=2 category words incl. one that sets the item apart;
  neighbouring bullets must not lend numbers; half-readable ranges count as silent, not
  conflict; tesseract sometimes reads tables column by column (checked in order).
  A wrongly "verified" item is worse than a wrongly "unverified" one, so rules lean strict.
- Known limit: AKFIS (3/3 correct by hand) stays unverified because the garbled table line
  matches only half the range and the prose line shares one category word.

## Manual review (2026-12-18)

The 13 rows that no second reader could confirm were listed with PDF pages and checked
by the project owner against the PDFs; all 13 were correct, including MOPAS agricultural
investment = 15% (tesseract's `%5` was the misread). Decisions live in
`data/review/fund_use_manual.csv` and are re-applied on every ingest
(`read_method = 'manual'`). Final state: 23 of 23 rows verified (10 machine, 13 manual);
VSNMD still has no fund-use rows.

Caveat: this shows the vision model was right on these 13 rows; it does not measure the
OCR error rate of prose, and price/size for AKFIS, CITAS, GLRMK is still missing.

## Planned, not done yet

- ~~Add `pct_min`/`pct_max`, `read_method`, `verified` to the schema.~~ Done.
- Tesseract word-confidence (`tsv`) for the pages we actually use, as a cheap quality signal.
- Re-OCR only unresolved critical pages with `tessdata_best` and 300 dpi.
- **Revisit accuracy after the first fund-use vision run (user request).**
- Small hand-checked gold set (about 20 critical pages) to report a real error rate.
- Manual-review CSV for every disagreement or failed check.
