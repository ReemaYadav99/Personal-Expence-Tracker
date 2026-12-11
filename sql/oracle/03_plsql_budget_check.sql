-- ============================================================================
-- 03_plsql_budget_check.sql
-- PL/SQL Budget Breach Engine: Package, Stored Procedure, Function, & Trigger
-- ============================================================================

CREATE OR REPLACE PACKAGE PKG_EXPENSE_AUDIT AS
    -- Evaluates monthly category spend against DIM_BUDGET and writes to BUDGET_ALERT_LOG.
    -- Pass NULL to audit all available YEAR_MONTH periods.
    PROCEDURE SP_CHECK_MONTHLY_BUDGET (
        p_year_month IN VARCHAR2 DEFAULT NULL
    );

    -- Evaluates a single (YEAR_MONTH, CATEGORY_ID) pair (used by trigger and ad-hoc checks).
    PROCEDURE SP_CHECK_CATEGORY_BUDGET (
        p_year_month  IN VARCHAR2,
        p_category_id IN NUMBER
    );

    -- Returns 'OK', 'WARNING', 'BREACH', or 'NO_BUDGET'.
    FUNCTION FN_GET_BUDGET_STATUS (
        p_year_month  IN VARCHAR2,
        p_category_id IN NUMBER
    ) RETURN VARCHAR2;
END PKG_EXPENSE_AUDIT;
/

CREATE OR REPLACE PACKAGE BODY PKG_EXPENSE_AUDIT AS

    FUNCTION FN_GET_BUDGET_STATUS (
        p_year_month  IN VARCHAR2,
        p_category_id IN NUMBER
    ) RETURN VARCHAR2 IS
        v_net_spend     NUMBER(12, 2) := 0;
        v_budget_limit  NUMBER(12, 2);
        v_warning_pct   NUMBER(5, 2);
        v_util_pct      NUMBER(7, 2);
    BEGIN
        SELECT BUDGET_LIMIT, WARNING_PCT
          INTO v_budget_limit, v_warning_pct
          FROM DIM_BUDGET
         WHERE YEAR_MONTH  = p_year_month
           AND CATEGORY_ID = p_category_id;

        SELECT NVL(SUM(NET_AMOUNT), 0)
          INTO v_net_spend
          FROM FACT_EXPENSES
         WHERE YEAR_MONTH  = p_year_month
           AND CATEGORY_ID = p_category_id;

        IF v_budget_limit = 0 THEN
            RETURN CASE WHEN v_net_spend > 0 THEN 'BREACH' ELSE 'OK' END;
        END IF;

        v_util_pct := ROUND((v_net_spend / v_budget_limit) * 100, 2);

        IF v_util_pct > 100 THEN
            RETURN 'BREACH';
        ELSIF v_util_pct >= v_warning_pct THEN
            RETURN 'WARNING';
        ELSE
            RETURN 'OK';
        END IF;
    EXCEPTION
        WHEN NO_DATA_FOUND THEN
            RETURN 'NO_BUDGET';
    END FN_GET_BUDGET_STATUS;

    PROCEDURE SP_CHECK_CATEGORY_BUDGET (
        p_year_month  IN VARCHAR2,
        p_category_id IN NUMBER
    ) IS
        v_cat_name      DIM_CATEGORY.CATEGORY_NAME%TYPE;
        v_net_spend     NUMBER(12, 2);
        v_budget_limit  NUMBER(12, 2);
        v_warning_pct   NUMBER(5, 2);
        v_variance      NUMBER(12, 2);
        v_util_pct      NUMBER(7, 2);
        v_status        VARCHAR2(15);
        v_msg           VARCHAR2(400);
    BEGIN
        SELECT c.CATEGORY_NAME, b.BUDGET_LIMIT, b.WARNING_PCT
          INTO v_cat_name, v_budget_limit, v_warning_pct
          FROM DIM_BUDGET b
          JOIN DIM_CATEGORY c ON c.CATEGORY_ID = b.CATEGORY_ID
         WHERE b.YEAR_MONTH  = p_year_month
           AND b.CATEGORY_ID = p_category_id;

        SELECT NVL(SUM(NET_AMOUNT), 0)
          INTO v_net_spend
          FROM FACT_EXPENSES
         WHERE YEAR_MONTH  = p_year_month
           AND CATEGORY_ID = p_category_id;

        v_variance := ROUND(v_budget_limit - v_net_spend, 2);
        v_util_pct := CASE
                          WHEN v_budget_limit > 0 THEN ROUND((v_net_spend / v_budget_limit) * 100, 2)
                          ELSE CASE WHEN v_net_spend > 0 THEN 999.99 ELSE 0 END
                      END;

        IF v_util_pct > 100 THEN
            v_status := 'BREACH';
            v_msg := 'BUDGET BREACH [' || p_year_month || ' | ' || v_cat_name || ']: Net spend $'
                     || TO_CHAR(v_net_spend, 'FM999,990.00') || ' exceeded limit $'
                     || TO_CHAR(v_budget_limit, 'FM999,990.00') || ' (' || TO_CHAR(v_util_pct, 'FM990.00') || '%).';
        ELSIF v_util_pct >= v_warning_pct THEN
            v_status := 'WARNING';
            v_msg := 'BUDGET WARNING [' || p_year_month || ' | ' || v_cat_name || ']: Utilization at '
                     || TO_CHAR(v_util_pct, 'FM990.00') || '% ($'
                     || TO_CHAR(v_net_spend, 'FM999,990.00') || ' / $'
                     || TO_CHAR(v_budget_limit, 'FM999,990.00') || ').';
        ELSE
            v_status := 'OK';
            v_msg := 'Within budget [' || p_year_month || ' | ' || v_cat_name || ']: '
                     || TO_CHAR(v_util_pct, 'FM990.00') || '% utilized.';
        END IF;

        DELETE FROM BUDGET_ALERT_LOG
         WHERE YEAR_MONTH  = p_year_month
           AND CATEGORY_ID = p_category_id;

        INSERT INTO BUDGET_ALERT_LOG (
            YEAR_MONTH, CATEGORY_ID, NET_SPEND, BUDGET_LIMIT,
            VARIANCE_AMT, UTILIZATION_PCT, ALERT_STATUS, ALERT_MESSAGE
        ) VALUES (
            p_year_month, p_category_id, v_net_spend, v_budget_limit,
            v_variance, v_util_pct, v_status, v_msg
        );

        IF v_status IN ('BREACH', 'WARNING') THEN
            DBMS_OUTPUT.PUT_LINE(v_msg);
        END IF;
    EXCEPTION
        WHEN NO_DATA_FOUND THEN
            NULL; -- Category has no configured budget for this month
    END SP_CHECK_CATEGORY_BUDGET;

    PROCEDURE SP_CHECK_MONTHLY_BUDGET (
        p_year_month IN VARCHAR2 DEFAULT NULL
    ) IS
        v_breaches NUMBER := 0;
        v_warnings NUMBER := 0;
    BEGIN
        FOR rec IN (
            SELECT YEAR_MONTH, CATEGORY_ID
              FROM DIM_BUDGET
             WHERE p_year_month IS NULL OR YEAR_MONTH = p_year_month
             ORDER BY YEAR_MONTH, CATEGORY_ID
        ) LOOP
            SP_CHECK_CATEGORY_BUDGET(rec.YEAR_MONTH, rec.CATEGORY_ID);
        END LOOP;

        SELECT SUM(CASE WHEN ALERT_STATUS = 'BREACH'  THEN 1 ELSE 0 END),
               SUM(CASE WHEN ALERT_STATUS = 'WARNING' THEN 1 ELSE 0 END)
          INTO v_breaches, v_warnings
          FROM BUDGET_ALERT_LOG
         WHERE p_year_month IS NULL OR YEAR_MONTH = p_year_month;

        DBMS_OUTPUT.PUT_LINE(
            'Audit complete. Breaches flagged: ' || NVL(v_breaches, 0)
            || ' | Warnings flagged: ' || NVL(v_warnings, 0)
        );
    END SP_CHECK_MONTHLY_BUDGET;

END PKG_EXPENSE_AUDIT;
/

-- Compound trigger prevents ORA-04091 mutating table errors during multi-row loads
CREATE OR REPLACE TRIGGER TRG_FACT_EXPENSE_BUDGET_CHECK
FOR INSERT OR UPDATE ON FACT_EXPENSES
COMPOUND TRIGGER
    TYPE t_key_rec IS RECORD (
        year_month  VARCHAR2(7),
        category_id NUMBER(10)
    );
    TYPE t_key_tab IS TABLE OF t_key_rec INDEX BY PLS_INTEGER;
    g_affected t_key_tab;

    AFTER EACH ROW IS
        v_idx PLS_INTEGER := g_affected.COUNT + 1;
    BEGIN
        g_affected(v_idx).year_month  := :NEW.YEAR_MONTH;
        g_affected(v_idx).category_id := :NEW.CATEGORY_ID;
    END AFTER EACH ROW;

    AFTER STATEMENT IS
    BEGIN
        FOR i IN 1 .. g_affected.COUNT LOOP
            PKG_EXPENSE_AUDIT.SP_CHECK_CATEGORY_BUDGET(
                g_affected(i).year_month,
                g_affected(i).category_id
            );
        END LOOP;
        g_affected.DELETE;
    END AFTER STATEMENT;
END TRG_FACT_EXPENSE_BUDGET_CHECK;
/

-- Execute full budget audit across all loaded months
SET SERVEROUTPUT ON;
BEGIN
    PKG_EXPENSE_AUDIT.SP_CHECK_MONTHLY_BUDGET(NULL);
END;
/
