# Power BI Desktop Build Guide (`.pbix` Assembly)

> **Environment Note:** Microsoft Power BI Desktop (`PBIDesktop.exe`) is not installed in the current build environment, and `.pbix` is a proprietary compressed binary container. Rather than generating an invalid binary placeholder, this folder provides the complete, ready-to-import Power BI semantic model, Power Query M script, DAX measure library, and JSON theme, plus a fully functional offline HTML dashboard (`dashboard/expense_dashboard.html`) and executive PNG visuals (`dashboard/executive_dashboard.png`).

---

## Step-by-Step `.pbix` Creation in Power BI Desktop

1. **Load Star Schema Tables**
   - Open Power BI Desktop → **Get Data → Text/CSV** (or **Oracle Database** if connected to Oracle XE/19c).
   - Load all 6 tables from `data/processed/`:
     - `fact_expenses.csv`
     - `dim_date.csv`
     - `dim_category.csv`
     - `dim_account.csv`
     - `dim_budget.csv`
     - `budget_alert_log.csv`
   - Or paste `powerbi/power_query_m.pq` into **Advanced Editor** with `pDataFolder` pointing to `data/processed/`.

2. **Configure Star Schema Relationships (Model View)**
   - `DIM_DATE[DATE_KEY]` (1) → `FACT_EXPENSES[DATE_KEY]` (*)
   - `DIM_CATEGORY[CATEGORY_ID]` (1) → `FACT_EXPENSES[CATEGORY_ID]` (*)
   - `DIM_ACCOUNT[ACCOUNT_ID]` (1) → `FACT_EXPENSES[ACCOUNT_ID]` (*)
   - `DIM_CATEGORY[CATEGORY_ID]` (1) → `DIM_BUDGET[CATEGORY_ID]` (*)
   - `DIM_CATEGORY[CATEGORY_ID]` (1) → `BUDGET_ALERT_LOG[CATEGORY_ID]` (*)

3. **Apply Theme & Add DAX Measures**
   - **View → Themes → Browse for themes** → select `powerbi/banking_finance_theme.json`.
   - Create a `_Measures` table and paste every measure from `powerbi/measures.dax`.

4. **Build Report Canvas**
   - **Top Row (KPI Cards):** `Net Monthly Spend`, `Total Monthly Budget`, `Budget Utilization %`, `Refund Credits`, `Uncategorised Txn Count`, `Budget Breach Count`.
   - **Left Panel (Slicers):** `DIM_DATE[YEAR_MONTH]`, `DIM_CATEGORY[CATEGORY_NAME]`, `DIM_ACCOUNT[ACCOUNT_NAME]`, `FACT_EXPENSES[TXN_TYPE]`.
   - **Center-Left Visual (Category Pie / Donut):** Legend = `DIM_CATEGORY[CATEGORY_NAME]`, Values = `[Net Monthly Spend]`, Enable **Drill-down** (`CATEGORY_GROUP` → `CATEGORY_NAME` → `MERCHANT_CLEAN`).
   - **Center-Right Visual (Monthly Spend Trend Line):** Line & Clustered Column Chart with X-axis = `DIM_DATE[YEAR_MONTH]`, Column/Line Y-axis = `[Net Monthly Spend]` vs `[Total Monthly Budget]`.
   - **Bottom Table (Drill-Through / Transaction Detail):** `TXN_ID`, `TXN_DATE`, `MERCHANT_CLEAN`, `CATEGORY_NAME`, `ACCOUNT_NAME`, `TXN_TYPE`, `NET_AMOUNT`, `IS_UNCATEGORISED`, `IS_MONTH_END_BOUNDARY`, plus conditional formatting on `[Budget Status]`.

5. **Save** as `powerbi/Personal_Expense_Tracker.pbix`.
