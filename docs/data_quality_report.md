# Data-Quality & Reconciliation Audit Report

**Source File:** `data/raw/raw_bank_transactions.csv`  
**Warehouse Target:** `data/processed/fact_expenses.csv` & `expense_warehouse.db` / Oracle `FACT_EXPENSES`

---

## 1. Ingestion & Cleansing Summary

| Quality Check | Measured Result | Status |
|---|---|---|
| Raw Records Extracted | 239 | PASS |
| Exact Duplicate `TXN_ID` Removed | 3 | PASS |
| Deduplicated Valid Transactions Loaded | 236 | PASS |
| Dirty Currency & Date Parsing Failures | 0 | PASS |
| Uncategorised Transactions Flagged | 14 (5.93%) | MONITOR (> 5% SLA) |
| Refund / Reversal Entries Isolated | 13 ($530.00) | PASS |
| Month-End Boundary Transactions Audited | 6 | PASS |
| Gross Spend Total | $23,286.43 | PASS |
| Net Spend Total (`Gross - Refunds`) | $22,756.43 | PASS |
| All Months Reconciled (`RECON_DIFF = 0.00`) | True | PASS |

---

## 2. Monthly Source-to-Target Reconciliation Proof

| YEAR_MONTH | SOURCE_TXN_COUNT | PROCESSED_TXN_COUNT | GROSS_SPEND | REFUND_CREDITS | PROCESSED_NET_TOTAL | UNCATEGORISED_COUNT | BOUNDARY_TXN_COUNT | RECON_DIFF | RECON_STATUS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-01 | 38 | 38 | 3,606.11 | 67.50 | 3,538.61 | 2 | 1 | 0.00 | MATCHED |
| 2026-02 | 38 | 38 | 3,594.41 | 67.50 | 3,526.91 | 2 | 1 | 0.00 | MATCHED |
| 2026-03 | 41 | 41 | 4,534.81 | 67.50 | 4,467.31 | 3 | 1 | 0.00 | MATCHED |
| 2026-04 | 38 | 38 | 3,324.16 | 67.50 | 3,256.66 | 2 | 1 | 0.00 | MATCHED |
| 2026-05 | 41 | 41 | 4,170.91 | 192.50 | 3,978.41 | 2 | 1 | 0.00 | MATCHED |
| 2026-06 | 40 | 40 | 4,056.03 | 67.50 | 3,988.53 | 3 | 1 | 0.00 | MATCHED |

---

## 3. Edge-Case Verification Findings

1. **Uncategorised Expenses (14 rows):**  
   Ambiguous bank strings (`POS TXN #99482 UNKNOWN VENDOR`, `MISC ACH DEBIT 7721`, `CARD PURCHASE 4410 PENDING`) were explicitly preserved in `Category = Uncategorised` (`IS_UNCATEGORISED = 'Y'`) rather than dropped. Uncategorised rate is **5.93%**, exceeding the 5.0% target SLA and triggering review action items.
2. **Refund & Reversal Credits (13 rows, $530.00):**  
   Refunds were cleanly separated into `REFUND_AMOUNT` with negative `NET_AMOUNT`, ensuring category net spend reflects true outflows (e.g., May 2026 `Travel & Leisure` gross `$605.00` minus `$125.00` airline refund = `$480.00` net).
3. **Month-End Boundary Timestamps (6 rows):**  
   Late-evening transactions on the final day of each month (`23:55:00`) whose `POST_DATE` rolled into the next calendar month were accurately bucketed to the transaction's `YEAR_MONTH` and tagged `IS_MONTH_END_BOUNDARY = 'Y'`.
