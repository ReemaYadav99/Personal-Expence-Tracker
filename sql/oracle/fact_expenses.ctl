-- ============================================================================
-- fact_expenses.ctl
-- SQL*Loader Control File for Bulk Loading data/processed/fact_expenses.csv
-- Usage: sqlldr userid=user/pass@db control=sql/oracle/fact_expenses.ctl log=fact_load.log
-- ============================================================================
OPTIONS (SKIP=1, ERRORS=10, DIRECT=TRUE)
LOAD DATA
INFILE '../../data/processed/fact_expenses.csv'
TRUNCATE
INTO TABLE FACT_EXPENSES
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    EXPENSE_SK             INTEGER EXTERNAL,
    TXN_ID                 CHAR,
    DATE_KEY               INTEGER EXTERNAL,
    POST_DATE_KEY          INTEGER EXTERNAL,
    YEAR_MONTH             CHAR,
    CATEGORY_ID            INTEGER EXTERNAL,
    ACCOUNT_ID             INTEGER EXTERNAL,
    MERCHANT_RAW           CHAR,
    MERCHANT_CLEAN         CHAR,
    TXN_TYPE               CHAR,
    GROSS_AMOUNT           DECIMAL EXTERNAL,
    REFUND_AMOUNT          DECIMAL EXTERNAL,
    NET_AMOUNT             DECIMAL EXTERNAL,
    IS_UNCATEGORISED       CHAR,
    IS_MONTH_END_BOUNDARY  CHAR,
    SOURCE_FILE            CHAR
)
