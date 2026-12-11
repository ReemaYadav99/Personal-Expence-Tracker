-- ============================================================================
-- 04_analytical_queries_and_views.sql
-- Executive Views & Analytical SQL Queries (Power BI & Audit Ready)
-- ============================================================================

-- 1. Monthly Spend & Reconciliation View
CREATE OR REPLACE VIEW VW_MONTHLY_SPEND_RECON AS
SELECT
    f.YEAR_MONTH,
    COUNT(*)                                                     AS TXN_COUNT,
    SUM(f.GROSS_AMOUNT)                                          AS GROSS_SPEND,
    SUM(f.REFUND_AMOUNT)                                         AS REFUND_CREDITS,
    SUM(f.NET_AMOUNT)                                            AS NET_MONTHLY_SPEND,
    SUM(CASE WHEN f.IS_UNCATEGORISED = 'Y' THEN 1 ELSE 0 END)    AS UNCATEGORISED_TXN_COUNT,
    SUM(CASE WHEN f.IS_MONTH_END_BOUNDARY = 'Y' THEN 1 ELSE 0 END) AS MONTH_END_BOUNDARY_TXNS
FROM FACT_EXPENSES f
GROUP BY f.YEAR_MONTH;

-- 2. Category Share & Essentiality View (for Pie / Donut & Slicers)
CREATE OR REPLACE VIEW VW_CATEGORY_SHARE AS
SELECT
    f.YEAR_MONTH,
    c.CATEGORY_ID,
    c.CATEGORY_NAME,
    c.CATEGORY_GROUP,
    c.IS_ESSENTIAL,
    COUNT(*)                                                     AS TXN_COUNT,
    SUM(f.GROSS_AMOUNT)                                          AS GROSS_SPEND,
    SUM(f.REFUND_AMOUNT)                                         AS REFUND_CREDITS,
    SUM(f.NET_AMOUNT)                                            AS NET_SPEND,
    ROUND(
        SUM(f.NET_AMOUNT) * 100.0 /
        NULLIF(SUM(SUM(f.NET_AMOUNT)) OVER (PARTITION BY f.YEAR_MONTH), 0),
        2
    )                                                            AS MONTHLY_SHARE_PCT
FROM FACT_EXPENSES f
JOIN DIM_CATEGORY c ON c.CATEGORY_ID = f.CATEGORY_ID
GROUP BY
    f.YEAR_MONTH,
    c.CATEGORY_ID,
    c.CATEGORY_NAME,
    c.CATEGORY_GROUP,
    c.IS_ESSENTIAL;

-- 3. Budget vs. Actual Variance & Breach Status View
CREATE OR REPLACE VIEW VW_BUDGET_VARIANCE AS
SELECT
    b.YEAR_MONTH,
    c.CATEGORY_ID,
    c.CATEGORY_NAME,
    c.CATEGORY_GROUP,
    b.BUDGET_LIMIT,
    NVL(SUM(f.GROSS_AMOUNT), 0)                                  AS GROSS_SPEND,
    NVL(SUM(f.REFUND_AMOUNT), 0)                                 AS REFUND_CREDITS,
    NVL(SUM(f.NET_AMOUNT), 0)                                    AS NET_SPEND,
    ROUND(b.BUDGET_LIMIT - NVL(SUM(f.NET_AMOUNT), 0), 2)         AS BUDGET_VARIANCE,
    ROUND(
        (NVL(SUM(f.NET_AMOUNT), 0) / NULLIF(b.BUDGET_LIMIT, 0)) * 100,
        2
    )                                                            AS UTILIZATION_PCT,
    CASE
        WHEN (NVL(SUM(f.NET_AMOUNT), 0) / NULLIF(b.BUDGET_LIMIT, 0)) * 100 > 100 THEN 'BREACH'
        WHEN (NVL(SUM(f.NET_AMOUNT), 0) / NULLIF(b.BUDGET_LIMIT, 0)) * 100 >= b.WARNING_PCT THEN 'WARNING'
        ELSE 'OK'
    END                                                          AS BUDGET_STATUS
FROM DIM_BUDGET b
JOIN DIM_CATEGORY c ON c.CATEGORY_ID = b.CATEGORY_ID
LEFT JOIN FACT_EXPENSES f
       ON f.YEAR_MONTH  = b.YEAR_MONTH
      AND f.CATEGORY_ID = b.CATEGORY_ID
GROUP BY
    b.YEAR_MONTH,
    c.CATEGORY_ID,
    c.CATEGORY_NAME,
    c.CATEGORY_GROUP,
    b.BUDGET_LIMIT,
    b.WARNING_PCT;

-- 4. Month-End Boundary Settlement Audit View
CREATE OR REPLACE VIEW VW_MONTH_END_BOUNDARY_AUDIT AS
SELECT
    f.TXN_ID,
    d_txn.FULL_DATE   AS TXN_DATE,
    d_post.FULL_DATE  AS POST_DATE,
    f.YEAR_MONTH      AS BUCKETED_YEAR_MONTH,
    d_post.YEAR_MONTH AS POSTED_YEAR_MONTH,
    c.CATEGORY_NAME,
    a.ACCOUNT_NAME,
    f.MERCHANT_CLEAN,
    f.NET_AMOUNT
FROM FACT_EXPENSES f
JOIN DIM_DATE d_txn      ON d_txn.DATE_KEY  = f.DATE_KEY
JOIN DIM_DATE d_post     ON d_post.DATE_KEY = f.POST_DATE_KEY
JOIN DIM_CATEGORY c      ON c.CATEGORY_ID   = f.CATEGORY_ID
JOIN DIM_ACCOUNT a       ON a.ACCOUNT_ID    = f.ACCOUNT_ID
WHERE f.IS_MONTH_END_BOUNDARY = 'Y';

-- 5. Refund & Reversal Audit View
CREATE OR REPLACE VIEW VW_REFUND_AUDIT AS
SELECT
    f.YEAR_MONTH,
    f.TXN_ID,
    d.FULL_DATE       AS TXN_DATE,
    c.CATEGORY_NAME,
    a.ACCOUNT_NAME,
    f.MERCHANT_CLEAN,
    f.REFUND_AMOUNT,
    f.NET_AMOUNT
FROM FACT_EXPENSES f
JOIN DIM_DATE d     ON d.DATE_KEY    = f.DATE_KEY
JOIN DIM_CATEGORY c ON c.CATEGORY_ID = f.CATEGORY_ID
JOIN DIM_ACCOUNT a  ON a.ACCOUNT_ID  = f.ACCOUNT_ID
WHERE f.TXN_TYPE = 'REFUND';

-- ============================================================================
-- Analytical Queries (Window Functions & Governance Checks)
-- ============================================================================

-- Q1: Monthly Spend Trend with MoM Growth (%) and Rolling 3-Month Average
SELECT
    YEAR_MONTH,
    GROSS_SPEND,
    REFUND_CREDITS,
    NET_MONTHLY_SPEND,
    LAG(NET_MONTHLY_SPEND) OVER (ORDER BY YEAR_MONTH) AS PREV_MONTH_SPEND,
    ROUND(
        (NET_MONTHLY_SPEND - LAG(NET_MONTHLY_SPEND) OVER (ORDER BY YEAR_MONTH)) * 100.0
        / NULLIF(LAG(NET_MONTHLY_SPEND) OVER (ORDER BY YEAR_MONTH), 0),
        2
    ) AS MOM_GROWTH_PCT,
    ROUND(
        AVG(NET_MONTHLY_SPEND) OVER (ORDER BY YEAR_MONTH ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),
        2
    ) AS ROLLING_3M_AVG
FROM VW_MONTHLY_SPEND_RECON
ORDER BY YEAR_MONTH;

-- Q2: All Budget Breaches & Warnings Flagged by PL/SQL Engine
SELECT
    l.YEAR_MONTH,
    c.CATEGORY_NAME,
    l.NET_SPEND,
    l.BUDGET_LIMIT,
    l.VARIANCE_AMT,
    l.UTILIZATION_PCT,
    l.ALERT_STATUS,
    l.ALERT_MESSAGE
FROM BUDGET_ALERT_LOG l
JOIN DIM_CATEGORY c ON c.CATEGORY_ID = l.CATEGORY_ID
WHERE l.ALERT_STATUS IN ('BREACH', 'WARNING')
ORDER BY l.YEAR_MONTH, l.UTILIZATION_PCT DESC;

-- Q3: Account / Payment Instrument Spend Mix
SELECT
    a.ACCOUNT_NAME,
    a.ACCOUNT_TYPE,
    a.INSTITUTION,
    COUNT(*)             AS TXN_COUNT,
    SUM(f.GROSS_AMOUNT)  AS GROSS_SPEND,
    SUM(f.REFUND_AMOUNT) AS REFUNDS,
    SUM(f.NET_AMOUNT)    AS NET_SPEND
FROM FACT_EXPENSES f
JOIN DIM_ACCOUNT a ON a.ACCOUNT_ID = f.ACCOUNT_ID
GROUP BY a.ACCOUNT_NAME, a.ACCOUNT_TYPE, a.INSTITUTION
ORDER BY NET_SPEND DESC;
