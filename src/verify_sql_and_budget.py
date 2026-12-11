"""Local SQLite Star-Schema & Budget-Check Execution Engine.

Mirrors the Oracle DDL, analytical views, and PKG_EXPENSE_AUDIT.SP_CHECK_MONTHLY_BUDGET
logic locally via Python's built-in sqlite3 module so SQL reconciliation and
budget breach flagging are executed and verified on machines without Oracle XE.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DB_PATH = PROCESSED_DIR / "expense_warehouse.db"


def build_and_verify_warehouse(processed_dir: Path | None = None, db_path: Path | None = None) -> dict[str, pd.DataFrame]:
    processed_dir = processed_dir or PROCESSED_DIR
    db_path = db_path or DB_PATH
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")

        # Load star schema tables
        for name in ("dim_date", "dim_category", "dim_account", "dim_budget", "fact_expenses"):
            df = pd.read_csv(processed_dir / f"{name}.csv")
            df.to_sql(name.upper(), conn, if_exists="replace", index=False)

        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS BUDGET_ALERT_LOG (
                ALERT_ID INTEGER PRIMARY KEY AUTOINCREMENT,
                YEAR_MONTH TEXT NOT NULL,
                CATEGORY_ID INTEGER NOT NULL,
                NET_SPEND REAL NOT NULL,
                BUDGET_LIMIT REAL NOT NULL,
                VARIANCE_AMT REAL NOT NULL,
                UTILIZATION_PCT REAL NOT NULL,
                ALERT_STATUS TEXT NOT NULL,
                ALERT_MESSAGE TEXT NOT NULL
            );

            CREATE VIEW IF NOT EXISTS VW_MONTHLY_SPEND_RECON AS
            SELECT
                YEAR_MONTH,
                COUNT(*) AS TXN_COUNT,
                ROUND(SUM(GROSS_AMOUNT), 2) AS GROSS_SPEND,
                ROUND(SUM(REFUND_AMOUNT), 2) AS REFUND_CREDITS,
                ROUND(SUM(NET_AMOUNT), 2) AS NET_MONTHLY_SPEND,
                SUM(CASE WHEN IS_UNCATEGORISED = 'Y' THEN 1 ELSE 0 END) AS UNCATEGORISED_TXN_COUNT,
                SUM(CASE WHEN IS_MONTH_END_BOUNDARY = 'Y' THEN 1 ELSE 0 END) AS MONTH_END_BOUNDARY_TXNS
            FROM FACT_EXPENSES
            GROUP BY YEAR_MONTH;

            CREATE VIEW IF NOT EXISTS VW_BUDGET_VARIANCE AS
            SELECT
                b.YEAR_MONTH,
                c.CATEGORY_ID,
                c.CATEGORY_NAME,
                c.CATEGORY_GROUP,
                ROUND(b.BUDGET_LIMIT, 2) AS BUDGET_LIMIT,
                ROUND(COALESCE(SUM(f.GROSS_AMOUNT), 0), 2) AS GROSS_SPEND,
                ROUND(COALESCE(SUM(f.REFUND_AMOUNT), 0), 2) AS REFUND_CREDITS,
                ROUND(COALESCE(SUM(f.NET_AMOUNT), 0), 2) AS NET_SPEND,
                ROUND(b.BUDGET_LIMIT - COALESCE(SUM(f.NET_AMOUNT), 0), 2) AS BUDGET_VARIANCE,
                ROUND((COALESCE(SUM(f.NET_AMOUNT), 0) / NULLIF(b.BUDGET_LIMIT, 0)) * 100.0, 2) AS UTILIZATION_PCT,
                CASE
                    WHEN (COALESCE(SUM(f.NET_AMOUNT), 0) / NULLIF(b.BUDGET_LIMIT, 0)) * 100.0 > 100.0 THEN 'BREACH'
                    WHEN (COALESCE(SUM(f.NET_AMOUNT), 0) / NULLIF(b.BUDGET_LIMIT, 0)) * 100.0 >= b.WARNING_PCT THEN 'WARNING'
                    ELSE 'OK'
                END AS BUDGET_STATUS
            FROM DIM_BUDGET b
            JOIN DIM_CATEGORY c ON c.CATEGORY_ID = b.CATEGORY_ID
            LEFT JOIN FACT_EXPENSES f
                   ON f.YEAR_MONTH = b.YEAR_MONTH
                  AND f.CATEGORY_ID = b.CATEGORY_ID
            GROUP BY b.YEAR_MONTH, c.CATEGORY_ID, c.CATEGORY_NAME, c.CATEGORY_GROUP, b.BUDGET_LIMIT, b.WARNING_PCT;
            """
        )

        # Populate BUDGET_ALERT_LOG using exact equivalent of SP_CHECK_MONTHLY_BUDGET
        variance_df = pd.read_sql_query("SELECT * FROM VW_BUDGET_VARIANCE ORDER BY YEAR_MONTH, CATEGORY_ID", conn)
        alert_rows = []
        for _, r in variance_df.iterrows():
            status = r["BUDGET_STATUS"]
            if status == "BREACH":
                msg = (
                    f"BUDGET BREACH [{r['YEAR_MONTH']} | {r['CATEGORY_NAME']}]: "
                    f"Net spend ${r['NET_SPEND']:,.2f} exceeded limit ${r['BUDGET_LIMIT']:,.2f} "
                    f"({r['UTILIZATION_PCT']:.2f}%)."
                )
            elif status == "WARNING":
                msg = (
                    f"BUDGET WARNING [{r['YEAR_MONTH']} | {r['CATEGORY_NAME']}]: "
                    f"Utilization at {r['UTILIZATION_PCT']:.2f}% (${r['NET_SPEND']:,.2f} / ${r['BUDGET_LIMIT']:,.2f})."
                )
            else:
                msg = (
                    f"Within budget [{r['YEAR_MONTH']} | {r['CATEGORY_NAME']}]: "
                    f"{r['UTILIZATION_PCT']:.2f}% utilized."
                )
            alert_rows.append(
                (
                    r["YEAR_MONTH"],
                    int(r["CATEGORY_ID"]),
                    float(r["NET_SPEND"]),
                    float(r["BUDGET_LIMIT"]),
                    float(r["BUDGET_VARIANCE"]),
                    float(r["UTILIZATION_PCT"]),
                    status,
                    msg,
                )
            )

        conn.executemany(
            """
            INSERT INTO BUDGET_ALERT_LOG (
                YEAR_MONTH, CATEGORY_ID, NET_SPEND, BUDGET_LIMIT,
                VARIANCE_AMT, UTILIZATION_PCT, ALERT_STATUS, ALERT_MESSAGE
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            alert_rows,
        )
        conn.commit()

        sql_recon_df = pd.read_sql_query("SELECT * FROM VW_MONTHLY_SPEND_RECON ORDER BY YEAR_MONTH", conn)
        alerts_df = pd.read_sql_query(
            """
            SELECT l.ALERT_ID, l.YEAR_MONTH, c.CATEGORY_NAME, l.NET_SPEND, l.BUDGET_LIMIT,
                   l.VARIANCE_AMT, l.UTILIZATION_PCT, l.ALERT_STATUS, l.ALERT_MESSAGE
            FROM BUDGET_ALERT_LOG l
            JOIN DIM_CATEGORY c ON c.CATEGORY_ID = l.CATEGORY_ID
            ORDER BY l.YEAR_MONTH, l.UTILIZATION_PCT DESC
            """,
            conn,
        )

        variance_df.to_csv(processed_dir / "monthly_budget_variance.csv", index=False)
        alerts_df.to_csv(processed_dir / "budget_alert_log.csv", index=False)

        return {
            "sql_recon": sql_recon_df,
            "variance": variance_df,
            "alerts": alerts_df,
        }
    finally:
        conn.close()


if __name__ == "__main__":
    results = build_and_verify_warehouse()
    breaches = results["alerts"][results["alerts"]["ALERT_STATUS"] == "BREACH"]
    warnings = results["alerts"][results["alerts"]["ALERT_STATUS"] == "WARNING"]
    print(f"SQLite Warehouse built: {DB_PATH}")
    print(f"Breaches flagged: {len(breaches)} | Warnings flagged: {len(warnings)}")
    print("\n--- Breaches ---")
    print(breaches[["YEAR_MONTH", "CATEGORY_NAME", "NET_SPEND", "BUDGET_LIMIT", "UTILIZATION_PCT"]].to_string(index=False))
    print("\n--- Warnings ---")
    print(warnings[["YEAR_MONTH", "CATEGORY_NAME", "NET_SPEND", "BUDGET_LIMIT", "UTILIZATION_PCT"]].to_string(index=False))
