# Data Dictionary

## `raw_data.csv` (source, 170 rows)

| Column | Type | Notes |
|---|---|---|
| `order_id` | integer | Not guaranteed unique in raw data — duplicated `order_id` values indicate an export error |
| `customer_name` | string | May contain inconsistent whitespace or casing |
| `email` | string | May be empty or malformed |
| `product_category` | string | One of 8 fixed categories (see below) |
| `product` | string | Product name within its category |
| `rating` | string | Expected 1–5; may contain out-of-range numbers, the word "five", or be empty |
| `order_date` | string | Mixed formats: `YYYY-MM-DD`, `MM/DD/YYYY`, `DD-Mon-YYYY`, `Month DD, YYYY`, or empty/unparseable |
| `price` | string | May include `$` or `USD` prefixes, negative values, or unrealistic outliers |
| `review_text` | string | Free text; may be empty or have extra whitespace |

**Product categories:** Electronics, Home & Kitchen, Clothing, Books,
Sports & Outdoors, Beauty, Toys, Office Supplies

## `cleaned_data.csv` (output, 160 rows)

| Column | Type | Notes |
|---|---|---|
| `order_id` | integer | Unique after exact-duplicate removal |
| `customer_name` | string | Whitespace collapsed, Title Case |
| `email` | string | Trimmed; kept even if invalid (see `email_valid`) |
| `email_valid` | boolean | `True` if the value matches a standard email pattern |
| `product_category` | string | Unchanged from source |
| `product` | string | Unchanged from source |
| `rating` | string | Numeric 1–5 where derivable (word-numbers converted); otherwise the flagged raw value |
| `rating_valid` | boolean | `True` if rating is a number in the 1–5 range |
| `order_date` | string | Standardized to `YYYY-MM-DD` where parseable |
| `order_date_valid` | boolean | `True` if the date was parseable in a known format |
| `price` | string | Numeric `X.XX`, symbols/commas stripped |
| `price_valid` | boolean | `True` if price is positive and within a category-plausible range |
| `review_text` | string | Whitespace collapsed |
| `has_review_text` | boolean | `True` if review text is non-empty |
| `is_duplicate` | boolean | `True` if flagged as a near-duplicate of another row |
| `duplicate_type` | string | `"near_duplicate"` or empty |

## `issues_log.csv` (206 rows — one per issue instance)

| Column | Type | Notes |
|---|---|---|
| `order_id` | integer | Which record the issue belongs to |
| `field` | string | Which column had the issue |
| `issue` | string | Issue type (see below) |
| `original_value` | string | The raw value before cleaning |
| `action` | string | What was done: standardized / trimmed / flagged_invalid / flagged_outlier / dropped_kept_first_occurrence / flagged_for_manual_review |

**Issue types:** `whitespace_or_casing`, `missing`, `invalid_format`,
`word_number`, `out_of_range`, `inconsistent_format`, `unparseable`,
`non_numeric_format`, `invalid_non_positive`, `outlier_high`,
`exact_duplicate_row`, `near_duplicate`, `whitespace`

## Validity Rules Reference
| Field | Valid if |
|---|---|
| `email` | Matches `^[^@\s]+@[^@\s]+\.[^@\s]+$` |
| `rating` | Integer between 1 and 5 inclusive |
| `order_date` | Parseable as `YYYY-MM-DD`, `MM/DD/YYYY`, `DD-Mon-YYYY`, or `Month DD, YYYY` |
| `price` | Positive number, at or below the category's plausibility ceiling (2x the category's realistic max, e.g. $400 for Electronics) |
