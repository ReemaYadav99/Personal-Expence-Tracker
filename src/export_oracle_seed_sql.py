"""Generate Oracle SQL*Plus data load script (sql/oracle/02_load_data.sql) from processed CSVs."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
ORACLE_LOAD_SQL = ROOT_DIR / "sql" / "oracle" / "02_load_data.sql"


def _sql_str(val: object) -> str:
    escaped = str(val).replace("'", "''")
    return f"'{escaped}'"


def generate_oracle_load_script() -> Path:
    dim_cat = pd.read_csv(PROCESSED_DIR / "dim_category.csv")
    dim_acc = pd.read_csv(PROCESSED_DIR / "dim_account.csv")
    dim_date = pd.read_csv(PROCESSED_DIR / "dim_date.csv")
    dim_budget = pd.read_csv(PROCESSED_DIR / "dim_budget.csv")
    fact = pd.read_csv(PROCESSED_DIR / "fact_expenses.csv")

    lines = [
        "-- ============================================================================",
        "-- 02_load_data.sql",
        "-- Auto-generated Oracle SQL*Plus Seed Script from data/processed/*.csv",
        "-- ============================================================================",
        "SET DEFINE OFF;",
        "",
        "-- 1. Load DIM_CATEGORY",
    ]
    for _, r in dim_cat.iterrows():
        lines.append(
            f"INSERT INTO DIM_CATEGORY (CATEGORY_ID, CATEGORY_NAME, CATEGORY_GROUP, IS_ESSENTIAL) "
            f"VALUES ({int(r['CATEGORY_ID'])}, {_sql_str(r['CATEGORY_NAME'])}, {_sql_str(r['CATEGORY_GROUP'])}, {_sql_str(r['IS_ESSENTIAL'])});"
        )

    lines.append("\n-- 2. Load DIM_ACCOUNT")
    for _, r in dim_acc.iterrows():
        lines.append(
            f"INSERT INTO DIM_ACCOUNT (ACCOUNT_ID, ACCOUNT_CODE, ACCOUNT_NAME, ACCOUNT_TYPE, INSTITUTION, CURRENCY) "
            f"VALUES ({int(r['ACCOUNT_ID'])}, {_sql_str(r['ACCOUNT_CODE'])}, {_sql_str(r['ACCOUNT_NAME'])}, "
            f"{_sql_str(r['ACCOUNT_TYPE'])}, {_sql_str(r['INSTITUTION'])}, {_sql_str(r['CURRENCY'])});"
        )

    lines.append("\n-- 3. Load DIM_DATE")
    for _, r in dim_date.iterrows():
        lines.append(
            f"INSERT INTO DIM_DATE (DATE_KEY, FULL_DATE, YEAR_MONTH, YEAR_NUM, MONTH_NUM, MONTH_NAME, QUARTER_NUM, DAY_OF_MONTH, IS_WEEKEND, IS_MONTH_END) "
            f"VALUES ({int(r['DATE_KEY'])}, TO_DATE({_sql_str(r['FULL_DATE'])}, 'YYYY-MM-DD'), {_sql_str(r['YEAR_MONTH'])}, "
            f"{int(r['YEAR_NUM'])}, {int(r['MONTH_NUM'])}, {_sql_str(r['MONTH_NAME'])}, {int(r['QUARTER_NUM'])}, "
            f"{int(r['DAY_OF_MONTH'])}, {_sql_str(r['IS_WEEKEND'])}, {_sql_str(r['IS_MONTH_END'])});"
        )

    lines.append("\n-- 4. Load DIM_BUDGET")
    for _, r in dim_budget.iterrows():
        lines.append(
            f"INSERT INTO DIM_BUDGET (BUDGET_ID, YEAR_MONTH, CATEGORY_ID, BUDGET_LIMIT, WARNING_PCT) "
            f"VALUES ({int(r['BUDGET_ID'])}, {_sql_str(r['YEAR_MONTH'])}, {int(r['CATEGORY_ID'])}, "
            f"{float(r['BUDGET_LIMIT']):.2f}, {float(r['WARNING_PCT']):.2f});"
        )

    lines.append("\n-- 5. Load FACT_EXPENSES")
    for _, r in fact.iterrows():
        lines.append(
            f"INSERT INTO FACT_EXPENSES (EXPENSE_SK, TXN_ID, DATE_KEY, POST_DATE_KEY, YEAR_MONTH, CATEGORY_ID, ACCOUNT_ID, "
            f"MERCHANT_RAW, MERCHANT_CLEAN, TXN_TYPE, GROSS_AMOUNT, REFUND_AMOUNT, NET_AMOUNT, IS_UNCATEGORISED, IS_MONTH_END_BOUNDARY, SOURCE_FILE) "
            f"VALUES ({int(r['EXPENSE_SK'])}, {_sql_str(r['TXN_ID'])}, {int(r['DATE_KEY'])}, {int(r['POST_DATE_KEY'])}, "
            f"{_sql_str(r['YEAR_MONTH'])}, {int(r['CATEGORY_ID'])}, {int(r['ACCOUNT_ID'])}, "
            f"{_sql_str(r['MERCHANT_RAW'])}, {_sql_str(r['MERCHANT_CLEAN'])}, {_sql_str(r['TXN_TYPE'])}, "
            f"{float(r['GROSS_AMOUNT']):.2f}, {float(r['REFUND_AMOUNT']):.2f}, {float(r['NET_AMOUNT']):.2f}, "
            f"{_sql_str(r['IS_UNCATEGORISED'])}, {_sql_str(r['IS_MONTH_END_BOUNDARY'])}, {_sql_str(r['SOURCE_FILE'])});"
        )

    lines.append("\nCOMMIT;\n")
    ORACLE_LOAD_SQL.write_text("\n".join(lines), encoding="utf-8")
    return ORACLE_LOAD_SQL


if __name__ == "__main__":
    p = generate_oracle_load_script()
    print(f"Generated Oracle load script: {p}")
