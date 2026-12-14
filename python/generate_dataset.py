"""Generate a realistic US retail Superstore-style raw CSV dataset.

Produces 9,800 valid transaction lines across ~4,900 orders (2015-01-03 to
2018-12-30) plus 20 controlled data-quality anomalies (null keys, exact
duplicates, non-positive amounts, and malformed dates) so the ETL pipeline
can be audited against all required test cases.
"""

import csv
import os
import random
from datetime import datetime, timedelta

RAW_PATH = os.path.join("data", "raw_sales.csv")

REGIONS = {
    "West": {
        "weight": 0.32,
        "locations": [
            ("Los Angeles", "California", "90036"),
            ("San Francisco", "California", "94110"),
            ("Seattle", "Washington", "98103"),
            ("Denver", "Colorado", "80219"),
            ("Phoenix", "Arizona", "85023"),
            ("Portland", "Oregon", "97206"),
        ],
    },
    "East": {
        "weight": 0.29,
        "locations": [
            ("New York City", "New York", "10024"),
            ("Philadelphia", "Pennsylvania", "19140"),
            ("Boston", "Massachusetts", "02116"),
            ("Newark", "New Jersey", "07102"),
            ("Baltimore", "Maryland", "21215"),
        ],
    },
    "Central": {
        "weight": 0.22,
        "locations": [
            ("Chicago", "Illinois", "60623"),
            ("Houston", "Texas", "77041"),
            ("Dallas", "Texas", "75217"),
            ("Detroit", "Michigan", "48227"),
            ("Minneapolis", "Minnesota", "55407"),
        ],
    },
    "South": {
        "weight": 0.17,
        "locations": [
            ("Atlanta", "Georgia", "30318"),
            ("Miami", "Florida", "33180"),
            ("Charlotte", "North Carolina", "28205"),
            ("Nashville", "Tennessee", "37211"),
            ("Richmond", "Virginia", "23223"),
        ],
    },
}

PRODUCTS = [
    # Technology (higher ticket prices)
    ("TEC-CO-10004722", "Technology", "Copiers", "Canon imageCLASS 2200 Advanced Copier", 2400.0, 5600.0, 1.4),
    ("TEC-MA-10002412", "Technology", "Machines", "Cisco TelePresence System EX90 Videoconferencing Unit", 1800.0, 3800.0, 0.9),
    ("TEC-CO-10001449", "Technology", "Copiers", "Hewlett Packard LaserJet 3310 Copier", 650.0, 1950.0, 1.5),
    ("TEC-MA-10004125", "Technology", "Machines", "Cubify CubeX 3D Printer Double Head Print", 1100.0, 2900.0, 1.0),
    ("TEC-MA-10000418", "Technology", "Machines", "HP Designjet T520 Inkjet Large Format Printer - 24\" Color", 950.0, 2450.0, 1.1),
    ("TEC-PH-10001530", "Technology", "Phones", "Logitech P710e Mobile Speakerphone", 140.0, 480.0, 2.2),
    ("TEC-PH-10002033", "Technology", "Phones", "Apple iPhone 7 Plus 128GB", 420.0, 1180.0, 2.4),
    ("TEC-PH-10002885", "Technology", "Phones", "Samsung Galaxy S8 Unlocked", 350.0, 980.0, 2.3),
    ("TEC-AC-10003033", "Technology", "Accessories", "Logitech Wireless Performance Mouse MX", 65.0, 260.0, 3.0),
    ("TEC-AC-10001772", "Technology", "Accessories", "Plantronics CS510 Over-the-Head Monaural Headset", 120.0, 420.0, 2.5),

    # Furniture (mid-high ticket prices)
    ("FUR-CH-10002024", "Furniture", "Chairs", "HON 5400 Series Task Chairs for Big and Tall", 420.0, 1450.0, 1.8),
    ("FUR-TA-10003473", "Furniture", "Tables", "Chromcraft Round Conference Tables", 380.0, 1280.0, 1.7),
    ("FUR-BO-10001798", "Furniture", "Bookcases", "Bush Somerset Collection Bookcase", 210.0, 740.0, 2.2),
    ("FUR-CH-10004287", "Furniture", "Chairs", "Global Troy Executive Leather Low-Back Tilter", 320.0, 1100.0, 2.0),
    ("FUR-TA-10000577", "Furniture", "Tables", "Bretford Rectangular Conference Table Tops", 290.0, 980.0, 1.9),
    ("FUR-FU-10001487", "Furniture", "Furnishings", "Eldon Expressions Wood and Plastic Desk Accessories", 35.0, 185.0, 3.2),
    ("FUR-FU-10002505", "Furniture", "Furnishings", "DAX Wood Document Frame", 28.0, 140.0, 3.3),
    ("FUR-BO-10004834", "Furniture", "Bookcases", "Riverside Palais Royal Lawyers Bookcase", 440.0, 1320.0, 1.5),

    # Office Supplies (high volume, lower-to-mid ticket + a few high-end binders)
    ("OFF-BI-10003527", "Office Supplies", "Binders", "Fellowes PB500 Electric Punch Plastic Comb Binding Machine with Manual Bind", 480.0, 1480.0, 1.8),
    ("OFF-BI-10001359", "Office Supplies", "Binders", "GBC DocuBind TL300 Electric Binding System", 360.0, 1120.0, 2.0),
    ("OFF-BI-10004995", "Office Supplies", "Binders", "GBC Ibimaster 500 Manual ProClick Binding System", 320.0, 990.0, 2.1),
    ("OFF-BI-10003925", "Office Supplies", "Binders", "GBC DocuBind P400 Electric Binding System", 390.0, 1180.0, 1.9),
    ("OFF-SU-10000151", "Office Supplies", "Supplies", "High Speed Automatic Electric Letter Opener", 450.0, 1350.0, 1.5),
    ("OFF-ST-10000760", "Office Supplies", "Storage", "Fellowes Bankers Box Stor/File", 45.0, 240.0, 4.5),
    ("OFF-PA-10002365", "Office Supplies", "Paper", "Xerox 1967 Recycled Multi-Use Copy Paper", 18.0, 110.0, 6.5),
    ("OFF-PA-10001970", "Office Supplies", "Paper", "Xerox 1881 Standard Laser Paper", 14.0, 88.0, 6.5),
    ("OFF-AR-10002833", "Office Supplies", "Art", "Newell 322 Colored Pencils", 12.0, 68.0, 6.0),
    ("OFF-EN-10001509", "Office Supplies", "Envelopes", "Poly String Tie Envelopes", 16.0, 84.0, 5.5),
    ("OFF-FA-10003467", "Office Supplies", "Fasteners", "Alliance Big Bands Rubber Bands", 8.0, 42.0, 5.5),
    ("OFF-LA-10002762", "Office Supplies", "Labels", "Avery 485 Address Labels", 14.0, 72.0, 5.5),
]

SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SEGMENT_WEIGHTS = [0.52, 0.30, 0.18]
SHIP_MODES = ["Standard Class", "Second Class", "First Class", "Same Day"]
SHIP_WEIGHTS = [0.60, 0.19, 0.15, 0.06]

FIRST_NAMES = [
    "Claire", "Darrin", "Sean", "Brosina", "Andrew", "Irene", "Harold", "Pete",
    "Alejandro", "Zuschuss", "Ken", "Sandra", "Emily", "Eric", "Gene", "Matt",
    "Kunst", "Maria", "Stewart", "Natalie", "Karen", "David", "Rachel", "Sophia",
]
LAST_NAMES = [
    "Gute", "Van Huff", "O'Donnell", "Hoffman", "Allen", "Maddox", "Pawlan",
    "Kriz", "Grove", "Donatelli", "Black", "Flanagan", "Phan", "Barreto",
    "Hale", "Collister", "Miller", "Etezadi", "Carmichael", "Webber", "Daniels",
]


def pick_order_date(rng: random.Random) -> datetime:
    """Sample a date between 2015-01-03 and 2018-12-30 with YoY growth & Q4 peak."""
    year = rng.choices([2015, 2016, 2017, 2018], weights=[0.20, 0.21, 0.26, 0.33], k=1)[0]
    month = rng.choices(
        list(range(1, 13)),
        weights=[0.055, 0.050, 0.075, 0.070, 0.075, 0.078, 0.072, 0.078, 0.112, 0.095, 0.125, 0.115],
        k=1,
    )[0]
    if month == 2:
        max_day = 28
    elif month in (4, 6, 9, 11):
        max_day = 30
    else:
        max_day = 31
    min_day = 3 if (year == 2015 and month == 1) else 1
    if year == 2018 and month == 12:
        max_day = 30
    day = rng.randint(min_day, max_day)
    return datetime(year, month, day)


def main() -> None:
    rng = random.Random(42)
    os.makedirs(os.path.dirname(RAW_PATH), exist_ok=True)

    customers = []
    for idx in range(1, 795):
        fname = rng.choice(FIRST_NAMES)
        lname = rng.choice(LAST_NAMES)
        prefix = (fname[0] + lname[0]).upper()
        customers.append((f"{prefix}-{10000 + idx}", f"{fname} {lname}", rng.choices(SEGMENTS, weights=SEGMENT_WEIGHTS, k=1)[0]))

    region_names = list(REGIONS.keys())
    region_weights = [REGIONS[r]["weight"] for r in region_names]
    product_weights = [p[6] for p in PRODUCTS]

    headers = [
        "Row ID", "Order ID", "Order Date", "Ship Date", "Ship Mode",
        "Customer ID", "Customer Name", "Segment", "Country", "City",
        "State", "Postal Code", "Region", "Product ID", "Category",
        "Sub-Category", "Product Name", "Sales",
    ]

    valid_rows = []
    row_id = 1
    order_seq = 100001
    target_valid_rows = 9800

    while len(valid_rows) < target_valid_rows:
        order_date = pick_order_date(rng)
        ship_mode = rng.choices(SHIP_MODES, weights=SHIP_WEIGHTS, k=1)[0]
        ship_lag = {"Same Day": 0, "First Class": rng.randint(1, 3), "Second Class": rng.randint(2, 5), "Standard Class": rng.randint(4, 7)}[ship_mode]
        ship_date = order_date + timedelta(days=ship_lag)
        order_id = f"CA-{order_date.year}-{order_seq}"
        order_seq += 1

        cust_id, cust_name, segment = rng.choice(customers)
        region = rng.choices(region_names, weights=region_weights, k=1)[0]
        city, state, postal = rng.choice(REGIONS[region]["locations"])

        # Each order has 1-4 line items (avg ~2.0 -> ~4,900 distinct orders)
        remaining = target_valid_rows - len(valid_rows)
        n_items = min(remaining, rng.choices([1, 2, 3, 4], weights=[0.36, 0.35, 0.20, 0.09], k=1)[0])
        chosen_products = rng.sample(PRODUCTS, k=n_items)

        for prod_id, category, subcat, prod_name, p_min, p_max, _ in chosen_products:
            # Slight seasonal boost in Q4
            q4_mult = 1.12 if order_date.month in (9, 10, 11, 12) else 1.0
            sales_val = round(rng.uniform(p_min, p_max) * q4_mult, 2)
            valid_rows.append([
                row_id,
                order_id,
                order_date.strftime("%d/%m/%Y"),
                ship_date.strftime("%d/%m/%Y"),
                ship_mode,
                cust_id,
                cust_name,
                segment,
                "United States",
                city,
                state,
                postal,
                region,
                prod_id,
                category,
                subcat,
                prod_name,
                f"{sales_val:.2f}",
            ])
            row_id += 1

    # Inject 20 controlled test-case dirty rows (5 null, 5 duplicates, 5 negative/zero, 5 bad dates)
    dirty_rows = []
    # 5 duplicate rows (exact copies of existing rows)
    for idx in [10, 250, 1200, 4500, 7800]:
        dirty_rows.append(list(valid_rows[idx]))

    # 5 null key rows
    for i in range(5):
        r = list(valid_rows[100 + i])
        r[0] = row_id + i
        if i % 2 == 0:
            r[1] = ""  # missing Order ID
        else:
            r[16] = ""  # missing Product Name
        dirty_rows.append(r)

    # 5 negative or zero sales rows
    for i, bad_amt in enumerate(["-145.50", "0.00", "-29.99", "-512.00", "0.00"]):
        r = list(valid_rows[200 + i])
        r[0] = row_id + 5 + i
        r[17] = bad_amt
        dirty_rows.append(r)

    # 5 malformed date rows
    for i, bad_date in enumerate(["32/13/2018", "invalid-date", "2018-99-99", "", "N/A"]):
        r = list(valid_rows[300 + i])
        r[0] = row_id + 10 + i
        r[2] = bad_date
        dirty_rows.append(r)

    all_rows = valid_rows + dirty_rows
    with open(RAW_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(all_rows)

    print(f"Generated {RAW_PATH}: {len(all_rows)} total rows ({len(valid_rows)} valid, {len(dirty_rows)} dirty test rows).")


if __name__ == "__main__":
    main()
