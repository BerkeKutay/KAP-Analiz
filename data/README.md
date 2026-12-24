# Data

Everything here comes from public Turkish capital-markets documents.

| Path | What it is |
|---|---|
| `raw/prospectuses/` | SPK-approved IPO prospectuses (PDF), as published by the issuers/KAP |
| `raw/disclosures/` | Broker summaries and related public disclosure PDFs |
| `processed/text/` | Text extracted from the PDFs (embedded text, or Tesseract OCR for scanned pages) |
| `processed/vision/` | Values read from page images by a vision model (marked unverified in answers) |
| `processed/review/` | Hand-checked values used for correction and evaluation |
| `processed/kap.db` | SQLite database built from the above |
| `review/`, `examples/` | Hand-labelled retrieval cases and pre-computed example answers |

Not committed (rebuild locally): the ChromaDB vector index (`python scripts/build_index.py`),
MLflow store, quota counters and raw evaluation run outputs.

## Source and rights

The PDFs are public documents originally published by the issuers and on the KAP
(Public Disclosure Platform). I did not find an explicit licence or reuse
restriction for them, and this is not legal advice. They are redistributed here
only so the project can be reproduced. Text extracted from scanned pages may contain
OCR errors. If a rights holder objects to any file, open an issue and it will be removed.
