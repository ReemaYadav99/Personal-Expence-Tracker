# Executive Financial Insights Summary (Jan 2026 – Jun 2026)

## 1. Headline Financial Metrics

- **6-Month Net Spend:** **$22,756.43** across **236** valid banking transactions (after **$530.00** in refund credits).
- **Peak Spend Month:** **2026-03** at **$4,467.31** (driven by Grocery & Retail spikes).
- **Lowest Spend Month:** **2026-04** at **$3,256.66**.
- **Top Two Spend Categories:** **Housing & Rent** (**$9,300.00**, **40.87%**) and **Groceries & Dining** (**$4,432.76**, **19.48%**), together accounting for **60.35%** of total net spend.
- **Budget Governance Alerts:** **21** category-month **BREACH** alerts (>100% of budget) and **23** **WARNING** alerts (80%–100%) flagged by the automated SQL/PL-SQL budget engine.

---

## 2. Category Spend Breakdown (6-Month Cumulative)

| CATEGORY_NAME | TXN_COUNT | GROSS_SPEND | REFUNDS | NET_SPEND | SHARE_PCT |
| --- | --- | --- | --- | --- | --- |
| Housing & Rent | 6 | 9,300.00 | 0.00 | 9,300.00 | 40.87 |
| Groceries & Dining | 80 | 4,567.76 | 135.00 | 4,432.76 | 19.48 |
| Shopping & Retail | 32 | 2,773.00 | 270.00 | 2,503.00 | 11.00 |
| Transport & Fuel | 36 | 1,619.59 | 0.00 | 1,619.59 | 7.12 |
| Healthcare & Insurance | 12 | 1,528.21 | 0.00 | 1,528.21 | 6.72 |
| Utilities & Telecom | 18 | 1,492.83 | 0.00 | 1,492.83 | 6.56 |
| Uncategorised | 14 | 613.50 | 0.00 | 613.50 | 2.70 |
| Travel & Leisure | 6 | 729.45 | 125.00 | 604.45 | 2.66 |
| Banking Fees & Interest | 13 | 332.27 | 0.00 | 332.27 | 1.46 |
| Subscriptions & Digital | 19 | 329.82 | 0.00 | 329.82 | 1.45 |

---

## 3. Top Budget Breaches Flagged by PL/SQL Engine

| YEAR_MONTH | CATEGORY_NAME | NET_SPEND | BUDGET_LIMIT | VARIANCE_AMT | UTILIZATION_PCT |
| --- | --- | --- | --- | --- | --- |
| 2026-06 | Shopping & Retail | 673.36 | 320.00 | -353.36 | 210.42 |
| 2026-03 | Shopping & Retail | 673.05 | 320.00 | -353.05 | 210.33 |
| 2026-03 | Groceries & Dining | 1,251.72 | 650.00 | -601.72 | 192.57 |
| 2026-05 | Travel & Leisure | 480.00 | 300.00 | -180.00 | 160.00 |
| 2026-05 | Banking Fees & Interest | 88.97 | 60.00 | -28.97 | 148.28 |
| 2026-01 | Transport & Fuel | 320.02 | 240.00 | -80.02 | 133.34 |
| 2026-06 | Uncategorised | 130.25 | 100.00 | -30.25 | 130.25 |
| 2026-03 | Uncategorised | 130.25 | 100.00 | -30.25 | 130.25 |
| 2026-04 | Transport & Fuel | 284.35 | 240.00 | -44.35 | 118.48 |
| 2026-06 | Groceries & Dining | 759.46 | 650.00 | -109.46 | 116.84 |

---

## 4. Funding Account Mix

| ACCOUNT_NAME | ACCOUNT_TYPE | TXN_COUNT | NET_SPEND |
| --- | --- | --- | --- |
| Apex Checking Account | Checking | 39 | 11,918.24 |
| Sapphire Rewards Card | Credit Card | 110 | 6,625.77 |
| Metro Everyday Debit | Debit Card | 44 | 2,656.79 |
| FinPay Digital Wallet | Digital Wallet | 43 | 1,555.63 |

---

## 5. Actionable Recommendations

1. **Tighten Discretionary Retail & Dining Controls:** `Shopping & Retail` breached **210%** of its `$320` cap in both March and June, while `Groceries & Dining` hit **192.57%** (`$1,251.72` vs `$650.00`) in March. Setting mid-month SMS triggers at the `80% WARNING` threshold can prevent end-of-month overruns.
2. **Recalibrate Transport & Fuel Cap:** `Transport & Fuel` breached its `$240.00` monthly budget in **all 6 months** (`$242.27`–`$320.02`), indicating an unrealistic baseline rather than one-off overspending. Raising the budget to `$300.00` aligns governance with actual commuting needs.
3. **Eliminate Uncategorised Blind Spots:** `14` transactions (`$613.50`) remain `Uncategorised` (`5.93%`), breaching the `5%` data-governance SLA and breaching the `$100` `Uncategorised` budget cap in March & June. Enriching merchant MCC codes in the Python rule table will eliminate review leakage.
4. **Monitor Banking Fees:** `Banking Fees & Interest` breached in May (`$88.97` vs `$60.00`) and triggered warnings in Feb–Apr. Consolidating checking balances and enabling autopay avoids avoidable overdraft and interest charges.
