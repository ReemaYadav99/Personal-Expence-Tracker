"""Generate realistic banking & finance sample expense CSV and monthly budgets.

Includes intentional data-quality scenarios and test cases:
1. Uncategorised expenses (ambiguous POS/ACH merchant strings)
2. Refund / reversal entries (credit inflows reducing net category spend)
3. Month-end boundary dates (last day of month 23:45-23:59 with next-month POST_DATE)
4. Dirty formatting (mixed date formats, currency symbols, extra spaces, duplicates)
"""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"

ACCOUNTS = [
    ("ACC-CHK-01", "Apex Checking Account", "Checking", "Apex National Bank", "USD"),
    ("ACC-CRD-02", "Sapphire Rewards Card", "Credit Card", "Apex National Bank", "USD"),
    ("ACC-DBT-03", "Metro Everyday Debit", "Debit Card", "Metro Trust Bank", "USD"),
    ("ACC-WLT-04", "FinPay Digital Wallet", "Digital Wallet", "FinPay Corp", "USD"),
]

# Monthly budget limits per category (USD)
CATEGORY_BUDGETS = {
    "Housing & Rent": 1650.00,
    "Groceries & Dining": 650.00,
    "Utilities & Telecom": 260.00,
    "Transport & Fuel": 240.00,
    "Healthcare & Insurance": 280.00,
    "Banking Fees & Interest": 60.00,
    "Subscriptions & Digital": 110.00,
    "Shopping & Retail": 320.00,
    "Travel & Leisure": 300.00,
    "Uncategorised": 100.00,
}

# Merchant templates per category: (merchant_text, min_amt, max_amt, preferred_accounts)
MERCHANT_CATALOG = {
    "Housing & Rent": [
        ("OAKWOOD APARTMENTS RENT ACH", 1550.00, 1550.00, ["ACC-CHK-01"]),
        ("CITY PROPERTY MGMT HOA FEE", 85.00, 95.00, ["ACC-CHK-01"]),
    ],
    "Groceries & Dining": [
        ("WHOLE FOODS MARKET #104", 42.00, 145.00, ["ACC-CRD-02", "ACC-DBT-03"]),
        ("TRADER JOE'S #219", 35.00, 118.00, ["ACC-CRD-02", "ACC-DBT-03"]),
        ("STARBUCKS COFFEE #8841", 5.25, 16.80, ["ACC-WLT-04", "ACC-CRD-02"]),
        ("CHIPOTLE MEXICAN GRILL", 13.50, 34.00, ["ACC-CRD-02", "ACC-WLT-04"]),
        ("PANERA BREAD CAFE #33", 12.00, 29.50, ["ACC-DBT-03", "ACC-WLT-04"]),
        ("FRESH MARKET SUPERSTORE", 55.00, 132.00, ["ACC-CRD-02"]),
    ],
    "Utilities & Telecom": [
        ("CONEDISON ELECTRIC UTILITY", 88.00, 148.00, ["ACC-CHK-01"]),
        ("VERIZON WIRELESS AUTOPAY", 68.00, 75.00, ["ACC-CRD-02", "ACC-CHK-01"]),
        ("METRO FIBER INTERNET", 59.99, 59.99, ["ACC-CHK-01"]),
        ("CITY WATER & SEWER BILL", 32.00, 46.00, ["ACC-CHK-01"]),
    ],
    "Transport & Fuel": [
        ("SHELL OIL STATION #4092", 36.00, 68.00, ["ACC-CRD-02", "ACC-DBT-03"]),
        ("CHEVRON GAS & MART", 34.00, 64.00, ["ACC-DBT-03"]),
        ("UBER TRIP HELP.UBER.COM", 14.00, 44.00, ["ACC-WLT-04", "ACC-CRD-02"]),
        ("METRO TRANSIT PASS", 33.00, 55.00, ["ACC-DBT-03", "ACC-WLT-04"]),
    ],
    "Healthcare & Insurance": [
        ("CVS PHARMACY #7721", 18.00, 72.00, ["ACC-CRD-02", "ACC-DBT-03"]),
        ("BLUECROSS HEALTH PREMIUM", 185.00, 185.00, ["ACC-CHK-01"]),
        ("CITY DENTAL CLINIC", 45.00, 130.00, ["ACC-CRD-02"]),
    ],
    "Banking Fees & Interest": [
        ("OVERDRAFT / WIRE TRANSFER FEE", 15.00, 35.00, ["ACC-CHK-01"]),
        ("CREDIT CARD INTEREST CHARGE", 18.00, 42.00, ["ACC-CRD-02"]),
        ("FOREIGN ATM SURCHARGE", 4.50, 9.00, ["ACC-DBT-03"]),
    ],
    "Subscriptions & Digital": [
        ("NETFLIX.COM STREAMING", 15.99, 22.99, ["ACC-CRD-02", "ACC-WLT-04"]),
        ("SPOTIFY USA PREMIUM", 11.99, 11.99, ["ACC-WLT-04"]),
        ("APPLE CLOUD STORAGE", 9.99, 9.99, ["ACC-CRD-02"]),
        ("ADOBE CREATIVE CLOUD", 22.99, 54.99, ["ACC-CRD-02"]),
    ],
    "Shopping & Retail": [
        ("AMAZON MARKETPLACE PMTS", 24.00, 165.00, ["ACC-CRD-02", "ACC-WLT-04"]),
        ("TARGET SUPERSTORE #0912", 28.00, 128.00, ["ACC-CRD-02", "ACC-DBT-03"]),
        ("BEST BUY ELECTRONICS", 45.00, 220.00, ["ACC-CRD-02"]),
    ],
    "Travel & Leisure": [
        ("DELTA AIR LINES TICKET", 190.00, 410.00, ["ACC-CRD-02"]),
        ("MARRIOTT HOTELS STAY", 145.00, 295.00, ["ACC-CRD-02"]),
        ("AMC THEATRES TICKETS", 18.00, 46.00, ["ACC-WLT-04"]),
    ],
}

MONTHS = [
    (2026, 1, 31),
    (2026, 2, 28),
    (2026, 3, 31),
    (2026, 4, 30),
    (2026, 5, 31),
    (2026, 6, 30),
]


def _format_dirty_date(dt: datetime, rng: random.Random) -> str:
    style = rng.choice(["iso_dt", "iso", "dmy", "iso_dt"])
    if style == "iso":
        return dt.strftime("%Y-%m-%d")
    if style == "dmy":
        return dt.strftime("%d/%m/%Y")
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _format_dirty_amount(amount: float, rng: random.Random) -> str:
    style = rng.choice(["plain", "dollar", "usd", "comma"])
    if style == "dollar":
        return f"${amount:,.2f}"
    if style == "usd":
        return f"USD {amount:.2f}"
    if style == "comma":
        return f"{amount:,.2f}"
    return f"{amount:.2f}"


def generate_dataset(seed: int = 42) -> tuple[Path, Path]:
    """Generate raw_bank_transactions.csv and monthly_budgets.csv."""
    rng = random.Random(seed)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, str]] = []
    txn_seq = 1001

    account_lookup = {a[0]: a for a in ACCOUNTS}

    for year, month, last_day in MONTHS:
        ym = f"{year:04d}-{month:02d}"

        # 1. Fixed monthly recurring bills (Rent, Health Premium, Internet, Utilities)
        fixed_specs = [
            ("OAKWOOD APARTMENTS RENT ACH", 1550.00, "ACC-CHK-01", 1),
            ("BLUECROSS HEALTH PREMIUM", 185.00, "ACC-CHK-01", 5),
            ("METRO FIBER INTERNET", 59.99, "ACC-CHK-01", 8),
            ("CONEDISON ELECTRIC UTILITY", round(rng.uniform(92.0, 146.0), 2), "ACC-CHK-01", 12),
            ("VERIZON WIRELESS AUTOPAY", 72.50, "ACC-CRD-02", 14),
            ("SPOTIFY USA PREMIUM", 11.99, "ACC-WLT-04", 16),
            ("NETFLIX.COM STREAMING", 19.99, "ACC-CRD-02", 18),
            ("APPLE CLOUD STORAGE", 9.99, "ACC-CRD-02", 20),
        ]
        for merch, amt, acc_code, day in fixed_specs:
            dt = datetime(year, month, day, rng.randint(8, 18), rng.randint(0, 59), 0)
            post_dt = dt + timedelta(days=rng.choice([0, 1]))
            acc = account_lookup[acc_code]
            rows.append(
                {
                    "TXN_ID": f"TXN-{ym.replace('-', '')}-{txn_seq}",
                    "TXN_DATE": _format_dirty_date(dt, rng),
                    "POST_DATE": post_dt.strftime("%Y-%m-%d"),
                    "ACCOUNT_CODE": acc[0],
                    "ACCOUNT_NAME": acc[1],
                    "ACCOUNT_TYPE": acc[2],
                    "INSTITUTION": acc[3],
                    "MERCHANT_DESC": f"  {merch}  " if txn_seq % 4 == 0 else merch,
                    "TXN_TYPE": "DEBIT",
                    "AMOUNT": _format_dirty_amount(amt, rng),
                    "CURRENCY": acc[4],
                    "NOTES": "Recurring bill",
                }
            )
            txn_seq += 1

        # 2. Variable everyday transactions across categories
        variable_categories = [
            ("Groceries & Dining", 12),
            ("Transport & Fuel", 5),
            ("Shopping & Retail", 4),
            ("Healthcare & Insurance", 1),
            ("Banking Fees & Interest", 2),
        ]
        for cat, count in variable_categories:
            for _ in range(count):
                merch, lo, hi, acc_choices = rng.choice(MERCHANT_CATALOG[cat])
                amt = round(rng.uniform(lo, hi), 2)
                day = rng.randint(2, last_day - 2)
                dt = datetime(year, month, day, rng.randint(7, 22), rng.randint(0, 59), rng.randint(0, 59))
                post_dt = dt + timedelta(days=rng.choice([0, 1, 2]))
                acc = account_lookup[rng.choice(acc_choices)]
                rows.append(
                    {
                        "TXN_ID": f"TXN-{ym.replace('-', '')}-{txn_seq}",
                        "TXN_DATE": _format_dirty_date(dt, rng),
                        "POST_DATE": post_dt.strftime("%Y-%m-%d"),
                        "ACCOUNT_CODE": acc[0],
                        "ACCOUNT_NAME": acc[1],
                        "ACCOUNT_TYPE": acc[2],
                        "INSTITUTION": acc[3],
                        "MERCHANT_DESC": merch.lower() if txn_seq % 5 == 0 else merch,
                        "TXN_TYPE": "DEBIT",
                        "AMOUNT": _format_dirty_amount(amt, rng),
                        "CURRENCY": acc[4],
                        "NOTES": "Standard card/account spend",
                    }
                )
                txn_seq += 1

        # 3. Controlled intentional budget breaches & warnings
        if month == 3:
            # March: Intentional breach in Groceries & Dining + Shopping & Retail
            breach_items = [
                ("WHOLE FOODS MARKET #104", 195.00, "ACC-CRD-02", 19),
                ("FRESH MARKET SUPERSTORE", 160.00, "ACC-CRD-02", 24),
                ("BEST BUY ELECTRONICS", 285.00, "ACC-CRD-02", 21),
            ]
        elif month == 5:
            # May: Intentional Travel & Leisure breach + Banking Fees breach
            breach_items = [
                ("DELTA AIR LINES TICKET", 365.00, "ACC-CRD-02", 11),
                ("MARRIOTT HOTELS STAY", 240.00, "ACC-CRD-02", 13),
                ("OVERDRAFT / WIRE TRANSFER FEE", 45.00, "ACC-CHK-01", 22),
            ]
        elif month == 6:
            # June: Intentional Shopping & Retail breach + Subscriptions warning/breach
            breach_items = [
                ("BEST BUY ELECTRONICS", 310.00, "ACC-CRD-02", 15),
                ("ADOBE CREATIVE CLOUD", 78.00, "ACC-CRD-02", 17),
            ]
        else:
            breach_items = [
                ("AMC THEATRES TICKETS", round(rng.uniform(24.0, 48.0), 2), "ACC-WLT-04", 20),
            ]

        for merch, amt, acc_code, day in breach_items:
            dt = datetime(year, month, day, 15, 20, 0)
            post_dt = dt + timedelta(days=1)
            acc = account_lookup[acc_code]
            rows.append(
                {
                    "TXN_ID": f"TXN-{ym.replace('-', '')}-{txn_seq}",
                    "TXN_DATE": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "POST_DATE": post_dt.strftime("%Y-%m-%d"),
                    "ACCOUNT_CODE": acc[0],
                    "ACCOUNT_NAME": acc[1],
                    "ACCOUNT_TYPE": acc[2],
                    "INSTITUTION": acc[3],
                    "MERCHANT_DESC": merch,
                    "TXN_TYPE": "DEBIT",
                    "AMOUNT": f"${amt:,.2f}",
                    "CURRENCY": acc[4],
                    "NOTES": "High-value spend event",
                }
            )
            txn_seq += 1

        # 4. KEY TEST CASE A: Uncategorised expenses (ambiguous POS/ACH strings)
        uncat_merchants = [
            ("POS TXN #99482 UNKNOWN VENDOR", 48.75, "ACC-DBT-03", 10),
            ("MISC ACH DEBIT 7721", 39.50, "ACC-CHK-01", 23),
        ]
        if month in (3, 6):
            uncat_merchants.append(("CARD PURCHASE 4410 PENDING", 42.00, "ACC-CRD-02", 26))

        for merch, amt, acc_code, day in uncat_merchants:
            dt = datetime(year, month, day, 19, 15, 0)
            acc = account_lookup[acc_code]
            rows.append(
                {
                    "TXN_ID": f"TXN-{ym.replace('-', '')}-{txn_seq}",
                    "TXN_DATE": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "POST_DATE": (dt + timedelta(days=1)).strftime("%Y-%m-%d"),
                    "ACCOUNT_CODE": acc[0],
                    "ACCOUNT_NAME": acc[1],
                    "ACCOUNT_TYPE": acc[2],
                    "INSTITUTION": acc[3],
                    "MERCHANT_DESC": merch,
                    "TXN_TYPE": "DEBIT",
                    "AMOUNT": f"{amt:.2f}",
                    "CURRENCY": acc[4],
                    "NOTES": "Unrecognized merchant descriptor",
                }
            )
            txn_seq += 1

        # 5. KEY TEST CASE B: Refund / reversal entries (reduce net spend)
        refund_specs = [
            ("REFUND - AMAZON MARKETPLACE PMTS", -45.00, "ACC-CRD-02", 18),
            ("REVERSAL CREDIT - WHOLE FOODS MARKET", -22.50, "ACC-CRD-02", 25),
        ]
        if month == 5:
            refund_specs.append(("AIRLINE TICKET REFUND - DELTA AIR LINES", -125.00, "ACC-CRD-02", 27))
        for merch, amt, acc_code, day in refund_specs:
            dt = datetime(year, month, day, 11, 40, 0)
            acc = account_lookup[acc_code]
            rows.append(
                {
                    "TXN_ID": f"TXN-{ym.replace('-', '')}-{txn_seq}",
                    "TXN_DATE": dt.strftime("%Y-%m-%d %H:%M:%S"),
                    "POST_DATE": (dt + timedelta(days=1)).strftime("%Y-%m-%d"),
                    "ACCOUNT_CODE": acc[0],
                    "ACCOUNT_NAME": acc[1],
                    "ACCOUNT_TYPE": acc[2],
                    "INSTITUTION": acc[3],
                    "MERCHANT_DESC": merch,
                    "TXN_TYPE": "REFUND",
                    "AMOUNT": f"{amt:.2f}",
                    "CURRENCY": acc[4],
                    "NOTES": "Merchant refund / reversal credit",
                }
            )
            txn_seq += 1

        # 6. KEY TEST CASE C: Month-end boundary date (last day 23:54-23:59, posts next month!)
        boundary_dt = datetime(year, month, last_day, 23, 55, 0)
        next_month_post = boundary_dt + timedelta(days=1)
        acc = account_lookup["ACC-CRD-02"]
        rows.append(
            {
                "TXN_ID": f"TXN-{ym.replace('-', '')}-{txn_seq}",
                "TXN_DATE": boundary_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "POST_DATE": next_month_post.strftime("%Y-%m-%d"),
                "ACCOUNT_CODE": acc[0],
                "ACCOUNT_NAME": acc[1],
                "ACCOUNT_TYPE": acc[2],
                "INSTITUTION": acc[3],
                "MERCHANT_DESC": "SHELL OIL STATION #4092",
                "TXN_TYPE": "DEBIT",
                "AMOUNT": "54.20",
                "CURRENCY": acc[4],
                "NOTES": "Month-end boundary timestamp; posts next calendar month",
            }
        )
        txn_seq += 1

    # 7. Inject 3 exact duplicate rows to test deduplication in Python ETL
    for dup_idx in (5, 42, 110):
        dup_row = dict(rows[dup_idx])
        dup_row["NOTES"] = "Duplicate bank feed export row"
        rows.append(dup_row)

    # Write raw transactions CSV
    raw_txn_path = RAW_DIR / "raw_bank_transactions.csv"
    fieldnames = [
        "TXN_ID",
        "TXN_DATE",
        "POST_DATE",
        "ACCOUNT_CODE",
        "ACCOUNT_NAME",
        "ACCOUNT_TYPE",
        "INSTITUTION",
        "MERCHANT_DESC",
        "TXN_TYPE",
        "AMOUNT",
        "CURRENCY",
        "NOTES",
    ]
    with raw_txn_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    # Write monthly budgets CSV
    budget_path = RAW_DIR / "monthly_budgets.csv"
    budget_rows = []
    for year, month, _ in MONTHS:
        ym = f"{year:04d}-{month:02d}"
        for cat, limit in CATEGORY_BUDGETS.items():
            budget_rows.append(
                {
                    "YEAR_MONTH": ym,
                    "CATEGORY_NAME": cat,
                    "BUDGET_LIMIT": f"{limit:.2f}",
                    "WARNING_PCT": "80.0",
                }
            )
    with budget_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["YEAR_MONTH", "CATEGORY_NAME", "BUDGET_LIMIT", "WARNING_PCT"])
        writer.writeheader()
        writer.writerows(budget_rows)

    return raw_txn_path, budget_path


if __name__ == "__main__":
    txn_file, budget_file = generate_dataset()
    print(f"Generated: {txn_file}")
    print(f"Generated: {budget_file}")
