# Data Cleaning Log

## Dataset
Synthetic e-commerce order/review data (`raw_data.csv`) — 170 rows, 9 columns,
generated with deliberately realistic data quality issues (see project README
for why the data is synthetic).

## Summary

| Metric | Value |
|---|---|
| Initial rows | 170 |
| Final rows (after dedup) | 160 |
| Exact duplicate rows removed | 10 |
| Near-duplicate rows flagged (kept, not auto-removed) | 10 |
| Total individual issues logged | 206 |
| Rows affected by at least one issue | 121 (71% of source rows) |

## Cleaning Steps Performed

### 1. Customer Name — Whitespace & Casing
- **Issue:** extra leading/trailing/internal whitespace, ALL CAPS, all lowercase
- **Instances:** 35
- **Action:** collapsed whitespace, standardized to Title Case
- **Example:** `"  betty   anderson  "` → `Betty Anderson`

### 2. Email — Missing & Malformed
- **Issue:** empty values, missing `@`, truncated domains, stray whitespace
- **Instances:** 23 invalid-format + a portion of the 24 "missing" issues (across fields) + 4 whitespace-only fixes
- **Action:** trimmed whitespace where recoverable; validated against a proper
  email regex; unrecoverable values kept in the `email` column but marked
  `email_valid = False` rather than deleted, so downstream systems can decide
  whether to contact the customer another way
- **Result:** 30 of 160 final rows (18.8%) have an invalid or missing email
- **Example:** `michael.perezgmail.com` → kept as-is, `email_valid = False`

### 3. Rating — Out-of-Range & Non-Numeric
- **Issue:** ratings of `0` or `6` (outside the valid 1–5 scale), the word
  `"five"` instead of a digit, and missing values
- **Instances:** 10 out-of-range, 5 word-numbers (auto-corrected), rest missing
- **Action:** word-numbers ("five" → `5`) converted automatically; genuinely
  invalid or missing ratings kept visible but marked `rating_valid = False`
- **Result:** 10 of 160 final rows (6.3%) have an invalid or missing rating

### 4. Order Date — Inconsistent Formats & Unparseable Values
- **Issue:** four different date formats in the same column
  (`2024-09-16`, `02/15/2023`, `15-Jan-2024`, `January 5, 2024`), plus 2
  genuinely unparseable strings and some missing values
- **Instances:** 54 reformatted, 2 unparseable, rest missing
- **Action:** parsed against all four known formats and standardized to ISO
  `YYYY-MM-DD`; values matching no format kept as empty with `order_date_valid = False`
- **Result:** 10 of 160 final rows (6.3%) have an invalid or missing date

### 5. Price — Symbols, Outliers, and Invalid Values
- **Issue:** `$` and `USD` prefixes, unrealistically high values (~45x
  category norm, simulating a data-entry error), and negative prices
- **Instances:** 18 format fixes (symbol stripping), 6 high outliers, 5 non-positive
- **Action:** stripped currency symbols/commas and converted to a clean
  `X.XX` float for every row; flagged (not silently dropped) prices that are
  non-positive or that exceed a category-specific plausibility ceiling
- **Result:** 11 of 160 final rows (6.9%) have an invalid or outlier price
- **Example:** `"USD 45.99"` → `45.99` (format fix, still valid);
  `"-12.50"` → `-12.50`, flagged `price_valid = False` (not silently made positive)

### 6. Review Text — Whitespace & Missing Values
- **Issue:** leading/trailing whitespace, empty reviews
- **Action:** collapsed whitespace; missing text kept as empty string with
  `has_review_text = False` rather than a placeholder like "N/A"
- **Result:** 9 of 160 final rows (5.6%) have no review text

### 7. Duplicate Detection
- **Exact duplicates (10 removed):** identical `order_id` appearing twice —
  treated as a data export error, first occurrence kept, second dropped.
- **Near duplicates (10 flagged, not removed):** same customer + product +
  category + date but a different `order_id` and slightly different
  rating/review — kept in the dataset but marked `is_duplicate = True`,
  `duplicate_type = near_duplicate`, since this pattern is plausible as a
  legitimate repeat action and shouldn't be deleted without human review.

## Design Decisions Worth Noting
- **Nothing was silently dropped for being "invalid"** (except confirmed
  exact-duplicate rows). Every other issue is preserved in the data with a
  `_valid` flag, because deleting ambiguous data destroys information a
  downstream analyst might need — a QA pass should make problems visible,
  not just make them disappear.
- **Format fixes vs. validity flags are tracked separately.** A price of
  `"$45.99"` is a formatting issue (fixed silently, still valid); a price of
  `"-12.50"` is a validity issue (flagged, not corrected), because guessing
  the "real" intended value would be fabricating data.
- **Every single issue is traceable** in `issues_log.csv` by `order_id`,
  field, issue type, original value, and action taken.

## Files
- `raw_data.csv` — original synthetic dataset (170 rows)
- `cleaned_data.csv` — standardized dataset with validity/duplicate flags (160 rows)
- `issues_log.csv` — 206 individual issue records, one row per issue found
- `before_after_statistics.json` — machine-readable summary of the above
