# Personal Expense Tracker and Budget Dashboard

**Domain:** Banking & Personal Finance  
**Core Stack:** Python · Oracle SQL & PL/SQL · Power BI (DAX / Power Query M + Offline Interactive HTML BI)

![Executive Dashboard](dashboard/executive_dashboard.png)

---

## 1. Project Overview

This repository implements an end-to-end **Personal Expense Tracker and Budget Governance System** designed for retail banking and personal finance analytics. Raw multi-account bank and card transaction exports are cleansed and categorised in **Python**, loaded into a **Kimball Star Schema** with automated **Oracle PL/SQL budget breach detection**, reconciled 100% against source monthly totals (`$0.00` variance), and surfaced through an interactive **BI Dashboard** with slicers and drill-down.

### Measurable Acceptance Criteria — Verified Results

| Acceptance Criterion | Verification Result | Evidence |
|---|---|---|
| **Monthly totals match source** | `6 / 6` months (`2026-01` to `2026-06`) `RECON_DIFF = $0.00` (`MATCHED`) | [monthly_reconciliation.csv](data/processed/monthly_reconciliation.csv) |
| **Budget breach flagged by PL/SQL** | `21` `BREACH` (>100%) and `23` `WARNING` (≥80%) alerts flagged | [03_plsql_budget_check.sql](sql/oracle/03_plsql_budget_check.sql), [budget_alert_log.csv](data/processed/budget_alert_log.csv) |
| **Uncategorised expense test case** | `14` unmatched POS/ACH rows (`5.93%`) tagged `Uncategorised` (`IS_UNCATEGORISED='Y'`) | [test_expense_tracker.py](tests/test_expense_tracker.py) |
| **Refund entries test case** | `13` refund credits (`-$530.00`) separated and netted against gross spend | [data_quality_report.md](docs/data_quality_report.md) |
| **Month-end boundary dates** | `6` late-night (`23:55`) month-end txns bucketed by `TXN_DATE` vs next-month `POST_DATE` | [test_expense_tracker.py](tests/test_expense_tracker.py) |
| **Category pie & trend line dashboard** | Donut/Pie chart, Monthly Spend vs Budget Trend Line, KPI cards, slicers & drill-down | [expense_dashboard.html](dashboard/expense_dashboard.html), [POWERBI_BUILD_GUIDE.md](powerbi/POWERBI_BUILD_GUIDE.md) |

---

## 2. Star Schema Architecture

![Star Schema ER Diagram](docs/star_schema_diagram.png)

Full schema specifications and Mermaid ERD are available in [docs/star_schema_diagram.md](docs/star_schema_diagram.md) and KPI definitions in [docs/problem_statement_and_kpis.md](docs/problem_statement_and_kpis.md).

---

## 3. Repository Structure

```text
Personal-Expence-Tracker/
├── data/
│   ├── raw/
│   │   ├── raw_bank_transactions.csv       # 239 synthetic dirty banking rows (Jan–Jun 2026)
│   │   └── monthly_budgets.csv             # Monthly category caps & 80% warning thresholds
│   └── processed/
│       ├── cleaned_expenses.csv            # 236 deduplicated, categorised rows
│       ├── dim_date.csv / dim_category.csv / dim_account.csv / dim_budget.csv
│       ├── fact_expenses.csv               # Star-schema fact export
│       ├── monthly_reconciliation.csv      # 100% source-to-target monthly reconciliation
│       ├── budget_alert_log.csv            # Executed SQL budget check output
│       └── expense_warehouse.db            # Local SQLite verification warehouse
├── notebooks/
│   └── expense_categorisation_eda.ipynb    # Interactive Python ETL & edge-case walkthrough
├── sql/oracle/
│   ├── 01_ddl_star_schema.sql              # Oracle tables, constraints & indexes
│   ├── 02_load_data.sql                    # SQL*Plus seed script generated from processed CSVs
│   ├── 03_plsql_budget_check.sql           # PKG_EXPENSE_AUDIT & compound trigger
│   ├── 04_analytical_queries_and_views.sql # Views & window-function analytics
│   └── fact_expenses.ctl                   # SQL*Loader bulk control file
├── powerbi/
│   ├── measures.dax                        # Complete DAX KPI & budget status library
│   ├── power_query_m.pq                    # Power Query M ingestion script
│   ├── banking_finance_theme.json          # Executive theme JSON
│   └── POWERBI_BUILD_GUIDE.md              # Step-by-step .pbix assembly guide
├── dashboard/
│   ├── executive_dashboard.png             # High-DPI static dashboard overview
│   └── expense_dashboard.html              # Offline interactive BI dashboard (slicers + drill-down)
├── demo/
│   └── expense_tracker_demo.mp4            # Annotated 720p project walkthrough video
├── docs/
│   ├── problem_statement_and_kpis.md
│   ├── star_schema_diagram.md / .png
│   ├── data_quality_report.md
│   └── insights_summary.md
├── src/
│   ├── generate_sample_data.py
│   ├── expense_etl.py
│   ├── export_oracle_seed_sql.py
│   ├── verify_sql_and_budget.py
│   ├── render_star_schema.py
│   ├── generate_reports.py
│   ├── build_dashboard.py
│   └── create_demo_video.py
└── tests/
    └── test_expense_tracker.py             # 6 automated pytest checks
```

---

## 4. Quick Start (Run Locally)

```bash
pip install -r requirements.txt

# 1. Generate raw banking CSV & budget targets
python src/generate_sample_data.py

# 2. Run Python ETL, categorisation & monthly reconciliation
python src/expense_etl.py

# 3. Generate Oracle SQL*Plus seed script & run local SQL warehouse budget audit
python src/export_oracle_seed_sql.py
python src/verify_sql_and_budget.py

# 4. Generate DQ & Insights reports, dashboards, and demo video
python src/generate_reports.py
python src/build_dashboard.py
python src/create_demo_video.py

# 5. Run automated test suite
pytest -v
```

Open [dashboard/expense_dashboard.html](dashboard/expense_dashboard.html) in any browser for interactive filtering by **Month**, **Category**, **Account**, **Transaction Type**, and **Governance Flags**.

---

## 5. Oracle Database & Power BI Desktop Execution

- **Oracle Database (19c / 21c / 23ai XE):** Execute the scripts in order inside SQL*Plus or Oracle SQL Developer:
  ```sql
  @sql/oracle/01_ddl_star_schema.sql
  @sql/oracle/02_load_data.sql
  @sql/oracle/03_plsql_budget_check.sql
  @sql/oracle/04_analytical_queries_and_views.sql
  ```
  *(Note: Local verification on this Windows host executed equivalent SQL schema/views/budget checks via Python `sqlite3` because Oracle Database is not installed locally.)*

- **Power BI Desktop (`.pbix`):** Because `.pbix` is a proprietary Microsoft binary format requiring Power BI Desktop (`PBIDesktop.exe`), follow [powerbi/POWERBI_BUILD_GUIDE.md](powerbi/POWERBI_BUILD_GUIDE.md) to import `data/processed/*.csv` (or Oracle tables), apply `powerbi/banking_finance_theme.json`, paste `powerbi/measures.dax`, and save `Personal_Expense_Tracker.pbix`.
