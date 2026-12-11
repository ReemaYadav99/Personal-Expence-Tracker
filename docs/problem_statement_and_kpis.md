# Problem Statement & KPI Definitions

**Domain:** Banking & Personal Finance Analytics  
**Project:** Personal Expense Tracker and Budget Dashboard  
**Tech Stack:** Python (ETL, Categorisation, Reconciliation, QA), Oracle SQL & PL/SQL (Star Schema, Budget Breach Engine, Analytical Views), Power BI / Interactive Dashboard (Executive Slicers & Drill-Down)

---

## 1. Problem Statement

Retail banking customers and personal finance analysts routinely struggle to turn raw multi-account bank and card transaction exports into reliable, budget-governed financial insights. Raw banking CSV feeds contain:
- Inconsistent merchant descriptors, mixed date formats, currency symbols, and duplicate settlement records.
- Uncategorised POS/ACH debits that distort category spend shares if silently dropped or misclassified.
- Refund and reversal entries that inflate gross spend if not netted properly against outflows.
- Month-end boundary transactions (e.g., `2026-01-31 23:54` settling on `2026-02-01`) that cause mismatches between operational dashboards and monthly ledger statements.
- Absence of automated, database-enforced budget breach controls prior to reporting.

### Business Objective
Build an end-to-end, audit-reconciled **Personal Expense Tracker and Budget Dashboard** that:
1. Standardises, deduplicates, and deterministically categorises raw banking transactions in **Python**, explicitly flagging `Uncategorised` items and isolating `Refund` credits.
2. Persists cleansed facts and dimensions in an **Oracle Star Schema** and enforces monthly category budget thresholds via a **PL/SQL budget-check procedure and trigger**, logging `WARNING` (≥ 80%) and `BREACH` (> 100%) alerts.
3. Reconciles 100% of monthly net totals from raw CSV → Python cleaned output → Oracle SQL views → BI Dashboard.
4. Delivers interactive executive visuals (Category Pie/Donut, Monthly Spend vs. Budget Trend Line, KPI cards, slicers, and transaction drill-down).

---

## 2. Key Performance Indicators (KPIs)

| KPI ID | KPI Name | Business Formula / Definition | Grain | Target / Alert Rule |
|---|---|---|---|---|
| **KPI-01** | **Gross Spend** | $\sum \text{Amount}$ where `TXN_TYPE = 'DEBIT'` | Month / Category / Account | Tracked before refunds |
| **KPI-02** | **Refund Credits** | $\sum |\text{Amount}|$ where `TXN_TYPE = 'REFUND'` | Month / Category | Audited separately; must reduce Net Spend |
| **KPI-03** | **Net Monthly Spend** | $\text{Gross Spend} - \text{Refund Credits}$ (`SUM(NET_AMOUNT)`) | Month / Category | Must reconcile 100% with source CSV net total |
| **KPI-04** | **Monthly Budget Allocation** | Planned monthly cap from `DIM_BUDGET.BUDGET_LIMIT` | Month / Category | Governance baseline |
| **KPI-05** | **Budget Variance ($)** | $\text{Budget Limit} - \text{Net Monthly Spend}$ | Month / Category | `< 0` indicates budget overrun |
| **KPI-06** | **Budget Utilization (%)** | $(\text{Net Monthly Spend} / \text{Budget Limit}) \times 100$ | Month / Category | `< 80%` OK; `80%–100%` WARNING; `> 100%` BREACH |
| **KPI-07** | **Budget Breach Count** | Count of `(Year-Month, Category)` pairs flagged `BREACH` by PL/SQL | Month | Target = `0` breaches |
| **KPI-08** | **MoM Spend Growth (%)** | $\frac{\text{Net Spend}_t - \text{Net Spend}_{t-1}}{\text{Net Spend}_{t-1}} \times 100$ | Month | Flag spikes `> +15%` MoM |
| **KPI-09** | **Category Spend Share (%)** | $\frac{\text{Category Net Spend}}{\text{Total Net Spend}} \times 100$ | Month / All-time | Visualized in Category Pie / Donut |
| **KPI-10** | **Uncategorised Rate (%)** | $\frac{\text{Uncategorised Txn Count}}{\text{Total Valid Txn Count}} \times 100$ | Month / Batch | Governance SLA `< 5%` |
| **KPI-11** | **Reconciliation Variance ($)** | $|\text{Source Net Total} - \text{Warehouse Net Total}|$ | Month | Must equal `0.00` (Acceptance Criterion) |

---

## 3. Measurable Acceptance Criteria Mapping

1. **Monthly Totals Match Source:** Every `YEAR_MONTH` row in `monthly_reconciliation.csv` and Oracle `VW_MONTHLY_SPEND_RECON` has `RECON_DIFF = 0.00` against deduplicated source CSV net totals.
2. **Budget Breach Flagged by PL/SQL:** `PKG_EXPENSE_AUDIT.SP_CHECK_MONTHLY_BUDGET` evaluates every `(YEAR_MONTH, CATEGORY_ID)` against `DIM_BUDGET` and inserts `BREACH` / `WARNING` rows into `BUDGET_ALERT_LOG`.
3. **Edge-Case Coverage:** Automated tests verify handling of (a) `Uncategorised` transactions, (b) `REFUND` entries reducing net spend, and (c) month-end boundary timestamps (`23:54`–`23:59` on the last day of the month) assigned by `TXN_DATE` rather than delayed `POST_DATE`.
4. **Dashboard Visualizations:** Category Pie/Donut chart, Monthly Spend Trend Line vs. Budget, KPI summary cards, interactive slicers (`Month`, `Category`, `Account`, `Txn Type`), and drill-down table.
