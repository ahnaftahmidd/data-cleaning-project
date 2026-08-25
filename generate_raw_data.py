"""
Generates raw_data.csv: a synthetic e-commerce order/review dataset with
deliberately injected, realistic data quality issues (missing values,
inconsistent formats, invalid entries, duplicates, outliers).

This is a self-generated synthetic dataset, not real customer data - built
this way so it's safe to share publicly and so the issue types are known
and reproducible (random.seed makes the output deterministic). See the
project README for why synthetic data is used here.
"""

import csv
import random
import datetime

random.seed(42)

FIRST_NAMES = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda",
               "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
               "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Nancy", "Daniel", "Lisa",
               "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra"]
LAST_NAMES = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
              "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
              "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
              "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson"]
DOMAINS = ["gmail.com", "yahoo.com", "outlook.com", "hotmail.com"]

CATEGORIES = {
    "Electronics": (["Wireless Earbuds", "Bluetooth Speaker", "Laptop Stand", "USB-C Hub", "Smart Watch"], (15, 200)),
    "Home & Kitchen": (["Blender", "Air Fryer", "Coffee Maker", "Cutting Board Set", "Knife Set"], (10, 150)),
    "Clothing": (["Running Shoes", "Denim Jacket", "Wool Sweater", "Yoga Pants", "Rain Jacket"], (15, 90)),
    "Books": (["Mystery Novel", "Cookbook", "Self-Help Guide", "History Book", "Sci-Fi Novel"], (8, 30)),
    "Sports & Outdoors": (["Yoga Mat", "Camping Tent", "Water Bottle", "Hiking Backpack", "Resistance Bands"], (10, 120)),
    "Beauty": (["Face Serum", "Shampoo Set", "Makeup Brush Kit", "Moisturizer", "Sunscreen"], (8, 60)),
    "Toys": (["Building Blocks", "Puzzle Set", "Remote Control Car", "Board Game", "Plush Toy"], (10, 70)),
    "Office Supplies": (["Desk Organizer", "Notebook Set", "Ergonomic Chair", "Standing Desk", "Wireless Mouse"], (10, 200)),
}

REVIEW_TEXTS = [
    "Great product, exactly as described.", "Works well, happy with the purchase.",
    "Good value for money.", "Arrived on time and in good condition.",
    "Not bad, does what it says.", "Quality could be better honestly.",
    "Would buy again.", "Exceeded my expectations.",
    "A bit disappointed with the quality.", "Perfect for my needs.",
    "Easy to use and set up.", "Decent product overall.",
    "Fast shipping, well packaged.", "Better than I expected.",
    "Average product, nothing special.",
]

HEADERS = ["order_id", "customer_name", "email", "product_category", "product",
           "rating", "order_date", "price", "review_text"]


def random_date():
    start = datetime.date(2023, 1, 1)
    end = datetime.date(2024, 12, 31)
    delta = (end - start).days
    return start + datetime.timedelta(days=random.randint(0, delta))


def make_base_row(order_id):
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    category = random.choice(list(CATEGORIES.keys()))
    products, price_range = CATEGORIES[category]
    product = random.choice(products)

    # --- customer_name (whitespace / casing issues) ---
    r = random.random()
    if r < 0.06:
        customer_name = f"  {first}   {last}  "
    elif r < 0.11:
        customer_name = f"{first} {last}".upper()
    elif r < 0.16:
        customer_name = f"{first} {last}".lower()
    else:
        customer_name = f"{first} {last}"

    # --- email (missing / malformed / whitespace) ---
    base_email = f"{first.lower()}.{last.lower()}@{random.choice(DOMAINS)}"
    r = random.random()
    if r < 0.08:
        email = ""
    elif r < 0.13:
        email = base_email.replace("@", "")
    elif r < 0.18:
        email = base_email.split(".")[0] + "@" + base_email.split("@")[1].split(".")[0]
    elif r < 0.22:
        email = " " + base_email + " "
    else:
        email = base_email

    # --- rating (invalid / out of range / word / missing) ---
    r = random.random()
    if r < 0.04:
        rating = "0"
    elif r < 0.08:
        rating = "6"
    elif r < 0.11:
        rating = "five"
    elif r < 0.13:
        rating = ""
    else:
        rating = str(random.randint(1, 5))

    # --- order_date (inconsistent formats / missing / invalid) ---
    d = random_date()
    r = random.random()
    if r < 0.15:
        order_date = d.strftime("%m/%d/%Y")
    elif r < 0.25:
        order_date = d.strftime("%d-%b-%Y")
    elif r < 0.32:
        order_date = d.strftime("%B %d, %Y")
    elif r < 0.36:
        order_date = ""
    elif r < 0.38:
        order_date = "13/45/2023"
    else:
        order_date = d.strftime("%Y-%m-%d")

    # --- price (symbols / outliers / negative) ---
    low, high = price_range
    base_price = round(random.uniform(low, high), 2)
    r = random.random()
    if r < 0.08:
        price = f"${base_price:.2f}"
    elif r < 0.14:
        price = f"USD {base_price:.2f}"
    elif r < 0.17:
        price = f"{base_price * 45:.2f}"       # outlier - unrealistically high
    elif r < 0.19:
        price = f"-{base_price:.2f}"           # invalid negative price
    else:
        price = f"{base_price:.2f}"

    # --- review_text (missing / whitespace) ---
    r = random.random()
    if r < 0.08:
        review_text = ""
    elif r < 0.12:
        review_text = "   " + random.choice(REVIEW_TEXTS) + "   "
    else:
        review_text = random.choice(REVIEW_TEXTS)

    return {
        "order_id": order_id, "customer_name": customer_name, "email": email,
        "product_category": category, "product": product, "rating": rating,
        "order_date": order_date, "price": price, "review_text": review_text,
    }


def main():
    rows = []
    order_id = 1000
    for _ in range(150):
        rows.append(make_base_row(order_id))
        order_id += 1

    # Exact duplicates: same order_id + identical row, simulating an export bug
    exact_dupe_sources = random.sample(rows, 10)
    exact_dupes = [dict(r) for r in exact_dupe_sources]  # same order_id on purpose

    # Near-duplicates: same customer/product/date, new order_id, slightly different
    # rating/review - simulating an accidental resubmission
    near_dupe_sources = random.sample(rows, 10)
    near_dupes = []
    for src in near_dupe_sources:
        nd = dict(src)
        nd["order_id"] = order_id
        order_id += 1
        nd["rating"] = str(random.randint(1, 5))
        nd["review_text"] = random.choice(REVIEW_TEXTS)
        near_dupes.append(nd)

    all_rows = rows + exact_dupes + near_dupes
    random.shuffle(all_rows)

    with open("raw_data.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Wrote {len(all_rows)} rows to raw_data.csv")
    print(f"  base rows: {len(rows)}, exact duplicates: {len(exact_dupes)}, near duplicates: {len(near_dupes)}")


if __name__ == "__main__":
    main()
