"""
Cleans raw_data.csv and produces:
  - cleaned_data.csv       : standardized data + traceable quality-flag columns
  - issues_log.csv         : one row per individual issue found, with the
                              original value and the action taken
  - before_after_statistics.json : aggregate before/after quality metrics

Design choice: rather than silently overwriting bad values, every field gets
a paired `<field>_valid` flag (or is dropped/kept per an explicit rule below)
so a reviewer can trace exactly what was changed and why. This mirrors how a
QA-minded cleaning pass should be documented, not just "fixed."
"""

import csv
import json
import re
from datetime import datetime

INPUT_FILE = "raw_data.csv"
CLEANED_FILE = "cleaned_data.csv"
ISSUES_LOG_FILE = "issues_log.csv"
STATS_FILE = "before_after_statistics.json"

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RATING_WORD_MAP = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
DATE_FORMATS = ["%Y-%m-%d", "%m/%d/%Y", "%d-%b-%Y", "%B %d, %Y"]

# Known plausible price ceilings per category, used only to flag outliers
# (kept in sync with generate_raw_data.py's price ranges, x2 headroom)
CATEGORY_PRICE_CEILING = {
    "Electronics": 400, "Home & Kitchen": 300, "Clothing": 180, "Books": 60,
    "Sports & Outdoors": 240, "Beauty": 120, "Toys": 140, "Office Supplies": 400,
}

issues_log = []


def log_issue(order_id, field, issue, original_value, action):
    issues_log.append({
        "order_id": order_id, "field": field, "issue": issue,
        "original_value": original_value, "action": action,
    })


def clean_name(order_id, raw_name):
    cleaned = " ".join(raw_name.split()).title()
    if cleaned != raw_name:
        log_issue(order_id, "customer_name", "whitespace_or_casing", raw_name, "standardized")
    return cleaned


def clean_email(order_id, raw_email):
    email = raw_email.strip()
    if email == "":
        log_issue(order_id, "email", "missing", raw_email, "flagged_invalid")
        return "", False
    if email != raw_email:
        log_issue(order_id, "email", "whitespace", raw_email, "trimmed")
    if not EMAIL_PATTERN.match(email):
        log_issue(order_id, "email", "invalid_format", raw_email, "flagged_invalid")
        return email, False
    return email, True


def clean_rating(order_id, raw_rating):
    val = raw_rating.strip().lower()
    if val == "":
        log_issue(order_id, "rating", "missing", raw_rating, "flagged_invalid")
        return "", False
    if val in RATING_WORD_MAP:
        log_issue(order_id, "rating", "word_number", raw_rating, f"converted_to_{RATING_WORD_MAP[val]}")
        val = RATING_WORD_MAP[val]
    else:
        try:
            val = int(val)
        except ValueError:
            log_issue(order_id, "rating", "non_numeric", raw_rating, "flagged_invalid")
            return "", False
    if val < 1 or val > 5:
        log_issue(order_id, "rating", "out_of_range", raw_rating, "flagged_invalid")
        return str(val), False
    return str(val), True


def clean_date(order_id, raw_date):
    val = raw_date.strip()
    if val == "":
        log_issue(order_id, "order_date", "missing", raw_date, "flagged_invalid")
        return "", False
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(val, fmt)
            standardized = parsed.strftime("%Y-%m-%d")
            if fmt != "%Y-%m-%d":
                log_issue(order_id, "order_date", "inconsistent_format", raw_date, f"standardized_to_{standardized}")
            return standardized, True
        except ValueError:
            continue
    log_issue(order_id, "order_date", "unparseable", raw_date, "flagged_invalid")
    return "", False


def clean_price(order_id, raw_price, category):
    val = raw_price.strip()
    original = val
    val = val.replace("USD", "").replace("$", "").replace(",", "").strip()
    try:
        num = float(val)
    except ValueError:
        log_issue(order_id, "price", "unparseable", raw_price, "flagged_invalid")
        return "", False

    if original != raw_price.strip() and original != val:
        pass  # symbol stripping is logged below in one combined entry
    if raw_price.strip() != f"{num:.2f}":
        log_issue(order_id, "price", "non_numeric_format", raw_price, f"standardized_to_{num:.2f}")

    if num <= 0:
        log_issue(order_id, "price", "invalid_non_positive", raw_price, "flagged_invalid")
        return f"{num:.2f}", False

    ceiling = CATEGORY_PRICE_CEILING.get(category, 500)
    if num > ceiling:
        log_issue(order_id, "price", "outlier_high", raw_price, "flagged_outlier")
        return f"{num:.2f}", False

    return f"{num:.2f}", True


def clean_review_text(order_id, raw_text):
    cleaned = " ".join(raw_text.split())
    if cleaned != raw_text.strip():
        log_issue(order_id, "review_text", "whitespace", raw_text, "standardized")
    has_text = len(cleaned) > 0
    if not has_text:
        log_issue(order_id, "review_text", "missing", raw_text, "flagged_missing")
    return cleaned, has_text


def main():
    with open(INPUT_FILE, newline="", encoding="utf-8") as f:
        raw_rows = list(csv.DictReader(f))

    initial_count = len(raw_rows)

    # --- Pass 1: field-level cleaning ---
    cleaned_rows = []
    for row in raw_rows:
        oid = row["order_id"]
        name = clean_name(oid, row["customer_name"])
        email, email_valid = clean_email(oid, row["email"])
        rating, rating_valid = clean_rating(oid, row["rating"])
        date, date_valid = clean_date(oid, row["order_date"])
        price, price_valid = clean_price(oid, row["price"], row["product_category"])
        review_text, has_review_text = clean_review_text(oid, row["review_text"])

        cleaned_rows.append({
            "order_id": oid,
            "customer_name": name,
            "email": email,
            "email_valid": email_valid,
            "product_category": row["product_category"],
            "product": row["product"],
            "rating": rating,
            "rating_valid": rating_valid,
            "order_date": date,
            "order_date_valid": date_valid,
            "price": price,
            "price_valid": price_valid,
            "review_text": review_text,
            "has_review_text": has_review_text,
            "is_duplicate": False,
            "duplicate_type": "",
        })

    # --- Pass 2: exact duplicate detection (same order_id appearing more than once) ---
    seen_order_ids = {}
    exact_dupe_count = 0
    deduped_rows = []
    for row in cleaned_rows:
        oid = row["order_id"]
        if oid in seen_order_ids:
            exact_dupe_count += 1
            log_issue(oid, "order_id", "exact_duplicate_row", oid, "dropped_kept_first_occurrence")
            continue
        seen_order_ids[oid] = True
        deduped_rows.append(row)

    # --- Pass 3: near-duplicate detection (same customer+category+product+date, different order_id) ---
    signature_map = {}
    near_dupe_count = 0
    for row in deduped_rows:
        sig = (row["customer_name"], row["product_category"], row["product"], row["order_date"])
        if sig in signature_map:
            row["is_duplicate"] = True
            row["duplicate_type"] = "near_duplicate"
            near_dupe_count += 1
            log_issue(row["order_id"], "order_id", "near_duplicate",
                      f"matches order {signature_map[sig]}", "flagged_for_manual_review")
        else:
            signature_map[sig] = row["order_id"]

    final_count = len(deduped_rows)

    # --- Write cleaned_data.csv ---
    fieldnames = ["order_id", "customer_name", "email", "email_valid", "product_category",
                  "product", "rating", "rating_valid", "order_date", "order_date_valid",
                  "price", "price_valid", "review_text", "has_review_text",
                  "is_duplicate", "duplicate_type"]
    with open(CLEANED_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(deduped_rows)

    # --- Write issues_log.csv ---
    with open(ISSUES_LOG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["order_id", "field", "issue", "original_value", "action"])
        writer.writeheader()
        writer.writerows(issues_log)

    # --- Before/after stats ---
    def completeness(rows, field):
        non_empty = sum(1 for r in rows if r.get(field, "").strip() != "")
        return round(100 * non_empty / len(rows), 1) if rows else 0.0

    before_completeness = {
        field: completeness(raw_rows, field)
        for field in ["customer_name", "email", "rating", "order_date", "price", "review_text"]
    }

    invalid_counts_before = {
        "invalid_or_missing_email": sum(1 for r in cleaned_rows if not r["email_valid"]),
        "invalid_or_missing_rating": sum(1 for r in cleaned_rows if not r["rating_valid"]),
        "invalid_or_missing_date": sum(1 for r in cleaned_rows if not r["order_date_valid"]),
        "invalid_or_outlier_price": sum(1 for r in cleaned_rows if not r["price_valid"]),
        "missing_review_text": sum(1 for r in cleaned_rows if not r["has_review_text"]),
    }

    issue_type_counts = {}
    for issue in issues_log:
        key = issue["issue"]
        issue_type_counts[key] = issue_type_counts.get(key, 0) + 1

    stats = {
        "initial_row_count": initial_count,
        "final_row_count": final_count,
        "exact_duplicates_removed": exact_dupe_count,
        "near_duplicates_flagged": near_dupe_count,
        "total_issue_instances_logged": len(issues_log),
        "rows_with_at_least_one_issue": len({i["order_id"] for i in issues_log}),
        "field_completeness_before_pct": before_completeness,
        "invalid_field_counts_after_cleaning_attempt": invalid_counts_before,
        "issue_type_breakdown": dict(sorted(issue_type_counts.items(), key=lambda x: -x[1])),
    }

    with open(STATS_FILE, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
