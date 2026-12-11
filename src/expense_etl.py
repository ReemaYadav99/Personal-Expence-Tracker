"""Python ETL, expense categorisation, and monthly reconciliation pipeline.

Reads raw banking CSV transactions and budget targets, normalizes dirty dates
and currency strings, deduplicates TXN_IDs, categorises expenses via a
deterministic rule engine (preserving Uncategorised rows), isolates refunds,
flags month-end boundary dates, and reconciles monthly totals 100% against
the deduplicated source.
"""

from __future__ import annotations

import calendar
import json
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"

CATEGORY_METADATA: dict[str, tuple[int, str, str]] = {
    "Housing & Rent": (1, "Essential", "Y"),
    "Groceries & Dining": (2, "Essential", "Y"),
    "Utilities & Telecom": (3, "Essential", "Y"),
    "Transport & Fuel": (4, "Essential", "Y"),
    "Healthcare & Insurance": (5, "Essential", "Y"),
    "Banking Fees & Interest": (6, "Financial", "N"),
    "Subscriptions & Digital": (7, "Discretionary", "N"),
    "Shopping & Retail": (8, "Discretionary", "N"),
    "Travel & Leisure": (9, "Discretionary", "N"),
    "Uncategorised": (10, "Review", "N"),
}

# Ordered keyword rules; matched against normalized merchant description.
CATEGORY_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("Housing & Rent", ("APARTMENTS", "RENT", "PROPERTY MGMT", "HOA FEE", "MORTGAGE")),
    (
        "Groceries & Dining",
        (
            "WHOLE FOODS",
            "TRADER JOE",
            "STARBUCKS",
            "CHIPOTLE",
            "PANERA",
            "FRESH MARKET",
            "GROCERY",
            "CAFE",
            "RESTAURANT",
        ),
    ),
    (
        "Utilities & Telecom",
        ("CONEDISON", "ELECTRIC", "VERIZON", "FIBER", "INTERNET", "WATER & SEWER", "UTILITY"),
    ),
    ("Transport & Fuel", ("SHELL OIL", "CHEVRON", "GAS", "UBER", "TRANSIT", "FUEL", "LYFT")),
    ("Healthcare & Insurance", ("CVS PHARMACY", "BLUECROSS", "HEALTH", "DENTAL", "MEDICAL", "CLINIC")),
    (
        "Banking Fees & Interest",
        ("OVERDRAFT", "WIRE TRANSFER FEE", "INTEREST CHARGE", "ATM SURCHARGE", "BANK FEE"),
    ),
    ("Subscriptions & Digital", ("NETFLIX", "SPOTIFY", "APPLE CLOUD", "ADOBE", "STREAMING")),
    ("Shopping & Retail", ("AMAZON", "TARGET", "BEST BUY", "WALMART", "RETAIL")),
    ("Travel & Leisure", ("DELTA AIR", "AIRLINE", "MARRIOTT", "HOTEL", "AMC THEATRES", "FLIGHT")),
]


@dataclass(frozen=True)
class ParsedAmount:
    txn_type: str
    gross_amount: float
    refund_amount: float
    net_amount: float


def parse_flexible_date(value: Any) -> datetime:
    """Parse mixed bank export date strings into a Python datetime."""
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unsupported date format: {value!r}")


def parse_currency_amount(value: Any) -> float:
    """Clean currency symbols, commas, and codes into a signed float."""
    text = str(value).strip().upper()
    text = re.sub(r"USD|\$|,", "", text).strip()
    return round(float(text), 2)


def normalize_merchant(value: Any) -> str:
    """Normalize merchant text by uppercasing and collapsing whitespace."""
    text = re.sub(r"\s+", " ", str(value).strip().upper())
    return text


def categorise_merchant(merchant_clean: str) -> tuple[str, str]:
    """Categorise a normalized merchant descriptor deterministically.

    Strips refund/reversal prefixes before keyword matching so refunds credit
    back to their underlying spend category. Returns (category_name, is_uncategorised).
    """
    match_text = re.sub(r"^(REFUND|REVERSAL CREDIT|REVERSAL)\s*-\s*", "", merchant_clean).strip()
    for category_name, keywords in CATEGORY_RULES:
        if any(kw in match_text for kw in keywords):
            return category_name, "N"
    return "Uncategorised", "Y"


def classify_amounts(raw_amount: float, raw_txn_type: str) -> ParsedAmount:
    """Compute unsigned gross/refund amounts and signed net amount."""
    txn_type = str(raw_txn_type).strip().upper()
    if raw_amount < 0 or txn_type in {"REFUND", "CREDIT", "REVERSAL"}:
        abs_amt = round(abs(raw_amount), 2)
        return ParsedAmount(
            txn_type="REFUND",
            gross_amount=0.0,
            refund_amount=abs_amt,
            net_amount=round(-abs_amt, 2),
        )
    abs_amt = round(abs(raw_amount), 2)
    return ParsedAmount(
        txn_type="DEBIT",
        gross_amount=abs_amt,
        refund_amount=0.0,
        net_amount=abs_amt,
    )


def is_month_end_timestamp(txn_dt: datetime, post_dt: datetime) -> str:
    """Flag transactions occurring on a month's final day or settling next month."""
    last_day = calendar.monthrange(txn_dt.year, txn_dt.month)[1]
    txn_ym = txn_dt.strftime("%Y-%m")
    post_ym = post_dt.strftime("%Y-%m")
    if txn_dt.day == last_day or post_ym != txn_ym:
        return "Y"
    return "N"


def build_dim_date(dates: pd.Series) -> pd.DataFrame:
    """Construct DIM_DATE rows covering all transaction and posting dates."""
    unique_dates = sorted({d.date() for d in dates})
    records = []
    for d in unique_dates:
        last_day = calendar.monthrange(d.year, d.month)[1]
        records.append(
            {
                "DATE_KEY": int(d.strftime("%Y%m%d")),
                "FULL_DATE": d.strftime("%Y-%m-%d"),
                "YEAR_MONTH": d.strftime("%Y-%m"),
                "YEAR_NUM": d.year,
                "MONTH_NUM": d.month,
                "MONTH_NAME": d.strftime("%b"),
                "QUARTER_NUM": (d.month - 1) // 3 + 1,
                "DAY_OF_MONTH": d.day,
                "IS_WEEKEND": "Y" if d.weekday() >= 5 else "N",
                "IS_MONTH_END": "Y" if d.day == last_day else "N",
            }
        )
    return pd.DataFrame(records)


def run_etl(
    raw_txn_path: Path | None = None,
    raw_budget_path: Path | None = None,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    """Execute full cleaning, categorisation, star-schema build, and reconciliation."""
    raw_txn_path = raw_txn_path or (RAW_DIR / "raw_bank_transactions.csv")
    raw_budget_path = raw_budget_path or (RAW_DIR / "monthly_budgets.csv")
    output_dir = output_dir or PROCESSED_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(raw_txn_path, dtype=str)
    budget_df = pd.read_csv(raw_budget_path)
    raw_row_count = len(raw_df)

    # Parse raw fields on full raw dataset first so source reconciliation is exact.
    raw_df["PARSED_AMOUNT"] = raw_df["AMOUNT"].apply(parse_currency_amount)
    raw_df["PARSED_TXN_DT"] = raw_df["TXN_DATE"].apply(parse_flexible_date)
    raw_df["PARSED_POST_DT"] = raw_df["POST_DATE"].apply(parse_flexible_date)
    raw_df["YEAR_MONTH"] = raw_df["PARSED_TXN_DT"].dt.strftime("%Y-%m")

    # Deduplicate by TXN_ID (keeping first settlement export record)
    dedup_df = raw_df.drop_duplicates(subset=["TXN_ID"], keep="first").copy()
    duplicates_removed = raw_row_count - len(dedup_df)

    # Compute source monthly totals on deduplicated raw input
    source_monthly = (
        dedup_df.assign(
            SIGNED_SRC_AMT=dedup_df.apply(
                lambda r: classify_amounts(r["PARSED_AMOUNT"], r["TXN_TYPE"]).net_amount, axis=1
            )
        )
        .groupby("YEAR_MONTH", as_index=False)
        .agg(
            SOURCE_TXN_COUNT=("TXN_ID", "count"),
            SOURCE_NET_TOTAL=("SIGNED_SRC_AMT", "sum"),
        )
    )
    source_monthly["SOURCE_NET_TOTAL"] = source_monthly["SOURCE_NET_TOTAL"].round(2)

    # Transform & categorise
    cleaned_records: list[dict[str, Any]] = []
    for idx, row in dedup_df.reset_index(drop=True).iterrows():
        txn_dt: datetime = row["PARSED_TXN_DT"]
        post_dt: datetime = row["PARSED_POST_DT"]
        merchant_clean = normalize_merchant(row["MERCHANT_DESC"])
        category_name, is_uncat = categorise_merchant(merchant_clean)
        amounts = classify_amounts(row["PARSED_AMOUNT"], row["TXN_TYPE"])
        boundary_flag = is_month_end_timestamp(txn_dt, post_dt)

        cleaned_records.append(
            {
                "EXPENSE_SK": idx + 1,
                "TXN_ID": row["TXN_ID"].strip(),
                "TXN_TIMESTAMP": txn_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "TXN_DATE": txn_dt.strftime("%Y-%m-%d"),
                "POST_DATE": post_dt.strftime("%Y-%m-%d"),
                "DATE_KEY": int(txn_dt.strftime("%Y%m%d")),
                "POST_DATE_KEY": int(post_dt.strftime("%Y%m%d")),
                "YEAR_MONTH": txn_dt.strftime("%Y-%m"),
                "ACCOUNT_CODE": row["ACCOUNT_CODE"].strip(),
                "ACCOUNT_NAME": row["ACCOUNT_NAME"].strip(),
                "ACCOUNT_TYPE": row["ACCOUNT_TYPE"].strip(),
                "INSTITUTION": row["INSTITUTION"].strip(),
                "CURRENCY": row["CURRENCY"].strip(),
                "MERCHANT_RAW": row["MERCHANT_DESC"],
                "MERCHANT_CLEAN": merchant_clean,
                "CATEGORY_ID": CATEGORY_METADATA[category_name][0],
                "CATEGORY_NAME": category_name,
                "CATEGORY_GROUP": CATEGORY_METADATA[category_name][1],
                "TXN_TYPE": amounts.txn_type,
                "GROSS_AMOUNT": amounts.gross_amount,
                "REFUND_AMOUNT": amounts.refund_amount,
                "NET_AMOUNT": amounts.net_amount,
                "IS_UNCATEGORISED": is_uncat,
                "IS_MONTH_END_BOUNDARY": boundary_flag,
                "SOURCE_FILE": raw_txn_path.name,
            }
        )

    cleaned_df = pd.DataFrame(cleaned_records).sort_values(["TXN_TIMESTAMP", "TXN_ID"]).reset_index(drop=True)
    cleaned_df["EXPENSE_SK"] = range(1, len(cleaned_df) + 1)

    # Dimension tables
    dim_category = pd.DataFrame(
        [
            {
                "CATEGORY_ID": cid,
                "CATEGORY_NAME": cname,
                "CATEGORY_GROUP": cgroup,
                "IS_ESSENTIAL": is_ess,
            }
            for cname, (cid, cgroup, is_ess) in CATEGORY_METADATA.items()
        ]
    ).sort_values("CATEGORY_ID")

    dim_account = (
        cleaned_df[["ACCOUNT_CODE", "ACCOUNT_NAME", "ACCOUNT_TYPE", "INSTITUTION", "CURRENCY"]]
        .drop_duplicates()
        .sort_values("ACCOUNT_CODE")
        .reset_index(drop=True)
    )
    dim_account.insert(0, "ACCOUNT_ID", range(1, len(dim_account) + 1))

    all_dates = pd.concat([dedup_df["PARSED_TXN_DT"], dedup_df["PARSED_POST_DT"]], ignore_index=True)
    dim_date = build_dim_date(all_dates)

    budget_df = budget_df.copy()
    budget_df["CATEGORY_ID"] = budget_df["CATEGORY_NAME"].map(lambda c: CATEGORY_METADATA[c][0])
    dim_budget = budget_df[["YEAR_MONTH", "CATEGORY_ID", "CATEGORY_NAME", "BUDGET_LIMIT", "WARNING_PCT"]].copy()
    dim_budget.insert(0, "BUDGET_ID", range(1, len(dim_budget) + 1))

    # Fact table normalized keys
    acct_map = dict(zip(dim_account["ACCOUNT_CODE"], dim_account["ACCOUNT_ID"]))
    fact_expenses = cleaned_df.assign(ACCOUNT_ID=cleaned_df["ACCOUNT_CODE"].map(acct_map))[
        [
            "EXPENSE_SK",
            "TXN_ID",
            "DATE_KEY",
            "POST_DATE_KEY",
            "YEAR_MONTH",
            "CATEGORY_ID",
            "ACCOUNT_ID",
            "MERCHANT_RAW",
            "MERCHANT_CLEAN",
            "TXN_TYPE",
            "GROSS_AMOUNT",
            "REFUND_AMOUNT",
            "NET_AMOUNT",
            "IS_UNCATEGORISED",
            "IS_MONTH_END_BOUNDARY",
            "SOURCE_FILE",
        ]
    ]

    # Monthly reconciliation check
    target_monthly = cleaned_df.groupby("YEAR_MONTH", as_index=False).agg(
        PROCESSED_TXN_COUNT=("TXN_ID", "count"),
        GROSS_SPEND=("GROSS_AMOUNT", "sum"),
        REFUND_CREDITS=("REFUND_AMOUNT", "sum"),
        PROCESSED_NET_TOTAL=("NET_AMOUNT", "sum"),
        UNCATEGORISED_COUNT=("IS_UNCATEGORISED", lambda s: int((s == "Y").sum())),
        BOUNDARY_TXN_COUNT=("IS_MONTH_END_BOUNDARY", lambda s: int((s == "Y").sum())),
    )
    for col in ("GROSS_SPEND", "REFUND_CREDITS", "PROCESSED_NET_TOTAL"):
        target_monthly[col] = target_monthly[col].round(2)

    recon_df = source_monthly.merge(target_monthly, on="YEAR_MONTH", how="outer")
    recon_df["RECON_DIFF"] = (recon_df["SOURCE_NET_TOTAL"] - recon_df["PROCESSED_NET_TOTAL"]).round(2)
    recon_df["RECON_STATUS"] = recon_df["RECON_DIFF"].apply(lambda d: "MATCHED" if abs(d) < 0.005 else "MISMATCH")

    # Save processed outputs
    cleaned_df.to_csv(output_dir / "cleaned_expenses.csv", index=False)
    dim_category.to_csv(output_dir / "dim_category.csv", index=False)
    dim_account.to_csv(output_dir / "dim_account.csv", index=False)
    dim_date.to_csv(output_dir / "dim_date.csv", index=False)
    dim_budget.to_csv(output_dir / "dim_budget.csv", index=False)
    fact_expenses.to_csv(output_dir / "fact_expenses.csv", index=False)
    recon_df.to_csv(output_dir / "monthly_reconciliation.csv", index=False)

    metrics = {
        "raw_row_count": raw_row_count,
        "duplicates_removed": duplicates_removed,
        "clean_row_count": len(cleaned_df),
        "uncategorised_count": int((cleaned_df["IS_UNCATEGORISED"] == "Y").sum()),
        "uncategorised_pct": round(float((cleaned_df["IS_UNCATEGORISED"] == "Y").mean() * 100), 2),
        "refund_count": int((cleaned_df["TXN_TYPE"] == "REFUND").sum()),
        "refund_total": round(float(cleaned_df["REFUND_AMOUNT"].sum()), 2),
        "month_end_boundary_count": int((cleaned_df["IS_MONTH_END_BOUNDARY"] == "Y").sum()),
        "gross_spend_total": round(float(cleaned_df["GROSS_AMOUNT"].sum()), 2),
        "net_spend_total": round(float(cleaned_df["NET_AMOUNT"].sum()), 2),
        "all_months_reconciled": bool((recon_df["RECON_STATUS"] == "MATCHED").all()),
    }
    (output_dir / "etl_metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    summary = run_etl()
    print(json.dumps(summary, indent=2))
