"""Automated pytest suite covering key test cases & acceptance criteria."""

from __future__ import annotations

import json
from pathlib import Path
import pandas as pd
import pytest

from src.expense_etl import (
    categorise_merchant,
    classify_amounts,
    parse_currency_amount,
    parse_flexible_date,
    run_etl,
)
from src.verify_sql_and_budget import build_and_verify_warehouse

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"


@pytest.fixture(scope="module")
def pipeline_outputs(tmp_path_factory: pytest.TempPathFactory):
    out_dir = tmp_path_factory.mktemp("processed")
    db_file = out_dir / "test_warehouse.db"
    metrics = run_etl(output_dir=out_dir)
    sql_results = build_and_verify_warehouse(processed_dir=out_dir, db_path=db_file)
    return {
        "out_dir": out_dir,
        "metrics": metrics,
        "cleaned": pd.read_csv(out_dir / "cleaned_expenses.csv"),
        "recon": pd.read_csv(out_dir / "monthly_reconciliation.csv"),
        "sql_recon": sql_results["sql_recon"],
        "alerts": sql_results["alerts"],
        "variance": sql_results["variance"],
    }


def test_dirty_parsing_and_deduplication(pipeline_outputs):
    metrics = pipeline_outputs["metrics"]
    assert metrics["raw_row_count"] == 239
    assert metrics["duplicates_removed"] == 3
    assert metrics["clean_row_count"] == 236
    assert parse_currency_amount("$1,245.50") == 1245.50
    assert parse_currency_amount("USD 45.00") == 45.00
    assert parse_flexible_date("31/01/2026").strftime("%Y-%m-%d") == "2026-01-31"


def test_uncategorised_expense_handling(pipeline_outputs):
    cleaned = pipeline_outputs["cleaned"]
    uncat = cleaned[cleaned["IS_UNCATEGORISED"] == "Y"]
    assert len(uncat) == 14
    assert set(uncat["CATEGORY_NAME"]) == {"Uncategorised"}
    assert "POS TXN #99482 UNKNOWN VENDOR" in set(uncat["MERCHANT_CLEAN"])

    cat, flag = categorise_merchant("UNKNOWN LOCAL BAZAAR 991")
    assert cat == "Uncategorised"
    assert flag == "Y"


def test_refund_entries_reduce_net_spend(pipeline_outputs):
    cleaned = pipeline_outputs["cleaned"]
    refunds = cleaned[cleaned["TXN_TYPE"] == "REFUND"]
    assert len(refunds) == 13
    assert (refunds["GROSS_AMOUNT"] == 0.0).all()
    assert (refunds["REFUND_AMOUNT"] > 0.0).all()
    assert (refunds["NET_AMOUNT"] < 0.0).all()
    assert round(float(refunds["REFUND_AMOUNT"].sum()), 2) == 530.00

    # Verify May 2026 Travel & Leisure: $365 + $240 - $125 refund = $480.00
    may_travel = cleaned[(cleaned["YEAR_MONTH"] == "2026-05") & (cleaned["CATEGORY_NAME"] == "Travel & Leisure")]
    assert round(float(may_travel["NET_AMOUNT"].sum()), 2) == 480.00

    parsed = classify_amounts(-45.0, "REFUND")
    assert parsed.txn_type == "REFUND"
    assert parsed.net_amount == -45.0


def test_month_end_boundary_dates(pipeline_outputs):
    cleaned = pipeline_outputs["cleaned"]
    boundary = cleaned[cleaned["IS_MONTH_END_BOUNDARY"] == "Y"]
    assert len(boundary) == 6

    # Jan 31 23:55 with Feb 01 POST_DATE must belong to 2026-01, NOT 2026-02
    jan_bnd = boundary[boundary["TXN_DATE"] == "2026-01-31"]
    assert len(jan_bnd) == 1
    assert jan_bnd.iloc[0]["YEAR_MONTH"] == "2026-01"
    assert jan_bnd.iloc[0]["POST_DATE"] == "2026-02-01"


def test_monthly_totals_match_source_and_sql_warehouse(pipeline_outputs):
    recon = pipeline_outputs["recon"]
    sql_recon = pipeline_outputs["sql_recon"]

    assert (recon["RECON_STATUS"] == "MATCHED").all()
    assert (recon["RECON_DIFF"].abs() < 0.005).all()

    merged = recon.merge(sql_recon, on="YEAR_MONTH", suffixes=("_CSV", "_SQL"))
    assert len(merged) == 6
    assert ((merged["PROCESSED_NET_TOTAL"] - merged["NET_MONTHLY_SPEND"]).abs() < 0.005).all()


def test_budget_breach_and_warning_flagging(pipeline_outputs):
    alerts = pipeline_outputs["alerts"]
    breaches = alerts[alerts["ALERT_STATUS"] == "BREACH"]
    warnings = alerts[alerts["ALERT_STATUS"] == "WARNING"]

    assert len(breaches) > 0
    assert len(warnings) > 0

    # Intentional March Groceries & Dining breach ($1,251.72 vs $650.00)
    mar_groc = breaches[(breaches["YEAR_MONTH"] == "2026-03") & (breaches["CATEGORY_NAME"] == "Groceries & Dining")]
    assert len(mar_groc) == 1
    assert mar_groc.iloc[0]["UTILIZATION_PCT"] > 100.0

    # Intentional May Travel & Leisure breach ($480.00 net after refund vs $300.00)
    may_trv = breaches[(breaches["YEAR_MONTH"] == "2026-05") & (breaches["CATEGORY_NAME"] == "Travel & Leisure")]
    assert len(may_trv) == 1
    assert may_trv.iloc[0]["NET_SPEND"] == 480.0
