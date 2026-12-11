# Star Schema Data Model & ER Diagram

## 1. Architecture Overview

The warehouse follows a classic **Kimball Star Schema** tailored for banking & personal expense governance:
- **Fact Table:** `FACT_EXPENSES` (grain: **one deduplicated, posted/settled banking transaction line item**)
- **Dimension Tables:**
  - `DIM_DATE`: Calendar & month-end boundary intelligence (`DATE_KEY` `YYYYMMDD`, `YEAR_MONTH`, `IS_MONTH_END`, `QUARTER`)
  - `DIM_CATEGORY`: Standardized banking/finance taxonomy (`CATEGORY_ID`, `CATEGORY_NAME`, `CATEGORY_GROUP`, `IS_ESSENTIAL`)
  - `DIM_ACCOUNT`: Funding instrument (`ACCOUNT_ID`, `ACCOUNT_NAME`, `ACCOUNT_TYPE`, `INSTITUTION`, `CURRENCY`)
  - `DIM_BUDGET`: Monthly category budget limits (`BUDGET_ID`, `YEAR_MONTH`, `CATEGORY_ID`, `BUDGET_LIMIT`, `WARNING_PCT`)
- **Governance / Audit Table:**
  - `BUDGET_ALERT_LOG`: Populated by Oracle PL/SQL (`PKG_EXPENSE_AUDIT.SP_CHECK_MONTHLY_BUDGET` and `TRG_FACT_EXPENSE_BUDGET_CHECK`) whenever monthly net spend reaches `WARNING` (≥ 80%) or `BREACH` (> 100%).

---

## 2. Entity-Relationship Diagram (Mermaid)

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_EXPENSES : "TXN_DATE_KEY"
    DIM_CATEGORY ||--o{ FACT_EXPENSES : "CATEGORY_ID"
    DIM_ACCOUNT ||--o{ FACT_EXPENSES : "ACCOUNT_ID"
    DIM_CATEGORY ||--o{ DIM_BUDGET : "CATEGORY_ID"
    DIM_CATEGORY ||--o{ BUDGET_ALERT_LOG : "CATEGORY_ID"

    DIM_DATE {
        NUMBER DATE_KEY PK "YYYYMMDD"
        DATE FULL_DATE
        VARCHAR2 YEAR_MONTH "YYYY-MM"
        NUMBER YEAR_NUM
        NUMBER MONTH_NUM
        VARCHAR2 MONTH_NAME
        NUMBER QUARTER_NUM
        NUMBER DAY_OF_MONTH
        CHAR IS_WEEKEND "Y/N"
        CHAR IS_MONTH_END "Y/N"
    }

    DIM_CATEGORY {
        NUMBER CATEGORY_ID PK
        VARCHAR2 CATEGORY_NAME UK
        VARCHAR2 CATEGORY_GROUP "Essential / Discretionary / Financial / Review"
        CHAR IS_ESSENTIAL "Y/N"
    }

    DIM_ACCOUNT {
        NUMBER ACCOUNT_ID PK
        VARCHAR2 ACCOUNT_CODE UK
        VARCHAR2 ACCOUNT_NAME
        VARCHAR2 ACCOUNT_TYPE "Checking / Credit Card / Debit Card / Digital Wallet"
        VARCHAR2 INSTITUTION
        VARCHAR2 CURRENCY "USD"
    }

    DIM_BUDGET {
        NUMBER BUDGET_ID PK
        VARCHAR2 YEAR_MONTH
        NUMBER CATEGORY_ID FK
        NUMBER BUDGET_LIMIT
        NUMBER WARNING_PCT "Default 80"
    }

    FACT_EXPENSES {
        NUMBER EXPENSE_SK PK
        VARCHAR2 TXN_ID UK "Source Transaction ID"
        NUMBER DATE_KEY FK
        NUMBER POST_DATE_KEY
        VARCHAR2 YEAR_MONTH "Derived from TXN_DATE"
        NUMBER CATEGORY_ID FK
        NUMBER ACCOUNT_ID FK
        VARCHAR2 MERCHANT_RAW
        VARCHAR2 MERCHANT_CLEAN
        VARCHAR2 TXN_TYPE "DEBIT or REFUND"
        NUMBER GROSS_AMOUNT "Positive for DEBIT, 0 for REFUND"
        NUMBER REFUND_AMOUNT "Positive for REFUND, 0 for DEBIT"
        NUMBER NET_AMOUNT "Signed: +DEBIT / -REFUND"
        CHAR IS_UNCATEGORISED "Y/N"
        CHAR IS_MONTH_END_BOUNDARY "Y/N"
        VARCHAR2 SOURCE_FILE
        TIMESTAMP LOADED_AT
    }

    BUDGET_ALERT_LOG {
        NUMBER ALERT_ID PK
        VARCHAR2 YEAR_MONTH
        NUMBER CATEGORY_ID FK
        NUMBER NET_SPEND
        NUMBER BUDGET_LIMIT
        NUMBER UTILIZATION_PCT
        VARCHAR2 ALERT_STATUS "OK / WARNING / BREACH"
        VARCHAR2 ALERT_MESSAGE
        TIMESTAMP CHECKED_AT
    }
```

---

## 3. Design Decisions for Banking & Finance Accuracy

1. **Transaction Date vs. Posting Date (`DATE_KEY` vs. `POST_DATE_KEY`):**  
   Monthly reporting buckets expenses by `TXN_DATE` (`YEAR_MONTH`) so a purchase at `2026-01-31 23:54` belongs to `2026-01`, even if card settlement posts on `2026-02-01`. `IS_MONTH_END_BOUNDARY = 'Y'` highlights cross-month settlements for reconciliation audits.
2. **Refund Representation (`GROSS_AMOUNT`, `REFUND_AMOUNT`, `NET_AMOUNT`):**  
   Storing both unsigned component columns and signed `NET_AMOUNT` eliminates sign confusion in DAX/SQL aggregations and guarantees `SUM(NET_AMOUNT) = SUM(GROSS_AMOUNT) - SUM(REFUND_AMOUNT)`.
3. **Uncategorised Governance:**  
   Unmatched merchants map to a dedicated `Uncategorised` dimension member (`CATEGORY_GROUP = 'Review'`) rather than being dropped or forced into `'Other'`, preserving 100% financial reconciliation while exposing data-quality debt.
