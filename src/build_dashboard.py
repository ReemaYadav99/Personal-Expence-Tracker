"""Build Executive Static PNG Dashboard and Interactive Offline HTML Dashboard."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
DASHBOARD_DIR = ROOT_DIR / "dashboard"

PALETTE = [
    "#1E3A8A",
    "#0F766E",
    "#D97706",
    "#DC2626",
    "#4F46E5",
    "#059669",
    "#7C3AED",
    "#EA580C",
    "#0284C7",
    "#64748B",
]


def render_executive_png(
    cleaned: pd.DataFrame,
    recon: pd.DataFrame,
    budget: pd.DataFrame,
    alerts: pd.DataFrame,
    out_path: Path,
) -> Path:
    fig = plt.figure(figsize=(16, 10.2), dpi=180)
    fig.patch.set_facecolor("#F8FAFC")
    gs = fig.add_gridspec(3, 2, height_ratios=[0.55, 1.45, 1.35], hspace=0.40, wspace=0.48)

    # Top KPI Banner
    ax_kpi = fig.add_subplot(gs[0, :])
    ax_kpi.axis("off")
    ax_kpi.text(
        0.0, 0.90,
        "Personal Expense Tracker & Budget Governance Dashboard (Jan – Jun 2026)",
        fontsize=17, fontweight="bold", color="#0F172A",
    )
    ax_kpi.text(
        0.0, 0.66,
        "Domain: Banking & Finance  |  Reconciled Python ETL + Oracle SQL / PL-SQL Budget Check + Interactive BI",
        fontsize=10.5, color="#475569",
    )

    net_total = float(cleaned["NET_AMOUNT"].sum())
    budget_total = float(budget["BUDGET_LIMIT"].sum())
    util_pct = net_total / budget_total * 100.0
    refund_total = float(cleaned["REFUND_AMOUNT"].sum())
    uncat_cnt = int((cleaned["IS_UNCATEGORISED"] == "Y").sum())
    breach_cnt = int((alerts["ALERT_STATUS"] == "BREACH").sum())

    kpis = [
        ("6-Month Net Spend", f"${net_total:,.2f}", "#1E3A8A"),
        ("6-Month Budget Cap", f"${budget_total:,.2f}", "#0F766E"),
        ("Overall Utilization", f"{util_pct:.1f}%", "#D97706" if util_pct >= 80 else "#059669"),
        ("Refund Credits", f"${refund_total:,.2f}", "#0284C7"),
        ("Uncategorised Txns", f"{uncat_cnt} ({uncat_cnt/len(cleaned)*100:.1f}%)", "#7C3AED"),
        ("PL/SQL Breaches", f"{breach_cnt} Alerts", "#DC2626"),
    ]
    card_w = 0.155
    for i, (label, val, col) in enumerate(kpis):
        x0 = i * 0.168
        rect = plt.Rectangle((x0, 0.02), card_w, 0.50, facecolor="#FFFFFF", edgecolor="#CBD5E1", linewidth=1.2)
        ax_kpi.add_patch(rect)
        top_bar = plt.Rectangle((x0, 0.47), card_w, 0.05, facecolor=col, edgecolor=col)
        ax_kpi.add_patch(top_bar)
        ax_kpi.text(x0 + 0.01, 0.34, label, fontsize=8.8, color="#475569", fontweight="bold")
        ax_kpi.text(x0 + 0.01, 0.12, val, fontsize=12.5, color="#0F172A", fontweight="bold")

    # Panel 1: Category Pie / Donut Chart
    ax_pie = fig.add_subplot(gs[1, 0])
    cat_df = (
        cleaned.groupby("CATEGORY_NAME", as_index=False)["NET_AMOUNT"]
        .sum()
        .sort_values("NET_AMOUNT", ascending=False)
    )
    top_cats = cat_df.head(6).copy()
    other_sum = float(cat_df.iloc[6:]["NET_AMOUNT"].sum())
    if other_sum > 0:
        top_cats = pd.concat(
            [top_cats, pd.DataFrame([{"CATEGORY_NAME": "Other Categories (4)", "NET_AMOUNT": other_sum}])],
            ignore_index=True,
        )
    wedges, texts, autotexts = ax_pie.pie(
        top_cats["NET_AMOUNT"],
        labels=top_cats["CATEGORY_NAME"],
        autopct="%1.1f%%",
        startangle=140,
        pctdistance=0.77,
        colors=PALETTE[: len(top_cats)],
        wedgeprops=dict(width=0.46, edgecolor="white", linewidth=1.5),
        textprops=dict(fontsize=8.8, color="#0F172A"),
    )
    for at in autotexts:
        at.set_fontsize(8.0)
        at.set_fontweight("bold")
        at.set_color("white")
    ax_pie.text(0, 0.05, f"${net_total:,.0f}", ha="center", va="center", fontsize=13, fontweight="bold", color="#0F172A")
    ax_pie.text(0, -0.14, "Net Spend", ha="center", va="center", fontsize=9, color="#64748B")
    ax_pie.set_title("Net Spend Share by Category (Donut)", fontsize=12, fontweight="bold", color="#0F172A", pad=10)

    # Panel 2: Monthly Spend Trend Line vs Budget Threshold
    ax_trend = fig.add_subplot(gs[1, 1])
    monthly_budget = budget.groupby("YEAR_MONTH", as_index=False)["BUDGET_LIMIT"].sum()
    trend_df = recon.merge(monthly_budget, on="YEAR_MONTH")
    x = np.arange(len(trend_df))
    ax_trend.bar(x, trend_df["GROSS_SPEND"], width=0.45, color="#CBD5E1", label="Gross Spend", zorder=2)
    ax_trend.plot(
        x, trend_df["PROCESSED_NET_TOTAL"], marker="o", linewidth=2.8, markersize=7,
        color="#1E3A8A", label="Net Monthly Spend", zorder=4
    )
    ax_trend.plot(
        x, trend_df["BUDGET_LIMIT"], linestyle="--", linewidth=2.2,
        color="#DC2626", label="Monthly Budget Cap", zorder=3
    )
    for xi, val in zip(x, trend_df["PROCESSED_NET_TOTAL"]):
        ax_trend.annotate(f"${val:,.0f}", (xi, val), textcoords="offset points", xytext=(0, 9),
                          ha="center", fontsize=8.3, fontweight="bold", color="#1E3A8A")
    ax_trend.set_xticks(x)
    ax_trend.set_xticklabels(trend_df["YEAR_MONTH"], fontsize=9.5)
    ax_trend.yaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax_trend.set_ylim(0, max(trend_df["GROSS_SPEND"].max(), trend_df["BUDGET_LIMIT"].max()) * 1.18)
    ax_trend.grid(axis="y", linestyle=":", alpha=0.6)
    ax_trend.set_facecolor("#FFFFFF")
    ax_trend.legend(loc="lower right", fontsize=8.5, frameon=True)
    ax_trend.set_title("Monthly Spend Trend vs. Budget Threshold", fontsize=12, fontweight="bold", color="#0F172A", pad=10)

    # Panel 3: Peak Breach Month / Average Category Utilization (%)
    ax_util = fig.add_subplot(gs[2, 0])
    cat_util = (
        alerts.groupby("CATEGORY_NAME", as_index=False)
        .agg(NET_SPEND=("NET_SPEND", "sum"), BUDGET_LIMIT=("BUDGET_LIMIT", "sum"))
    )
    cat_util["UTIL_PCT"] = cat_util["NET_SPEND"] / cat_util["BUDGET_LIMIT"] * 100.0
    cat_util = cat_util.sort_values("UTIL_PCT", ascending=True)
    bar_colors = [
        "#DC2626" if u > 100 else ("#D97706" if u >= 80 else "#059669")
        for u in cat_util["UTIL_PCT"]
    ]
    bars = ax_util.barh(cat_util["CATEGORY_NAME"], cat_util["UTIL_PCT"], color=bar_colors, height=0.62)
    ax_util.axvline(100, color="#DC2626", linestyle="--", linewidth=1.4, label="100% Breach")
    ax_util.axvline(80, color="#D97706", linestyle=":", linewidth=1.3, label="80% Warning")
    for bar, u in zip(bars, cat_util["UTIL_PCT"]):
        ax_util.text(u + 1.5, bar.get_y() + bar.get_height() / 2, f"{u:.1f}%",
                     va="center", fontsize=8.3, fontweight="bold", color="#0F172A")
    ax_util.set_xlim(0, max(cat_util["UTIL_PCT"].max() * 1.18, 125))
    ax_util.set_facecolor("#FFFFFF")
    ax_util.grid(axis="x", linestyle=":", alpha=0.5)
    ax_util.legend(loc="lower right", fontsize=8.2, frameon=True)
    ax_util.set_title("6-Month Budget Utilization by Category (%)", fontsize=12, fontweight="bold", color="#0F172A", pad=10)

    # Panel 4: Spend by Account & Breach Count
    ax_acc = fig.add_subplot(gs[2, 1])
    acc_df = (
        cleaned.groupby("ACCOUNT_NAME", as_index=False)["NET_AMOUNT"]
        .sum()
        .sort_values("NET_AMOUNT", ascending=True)
    )
    bars2 = ax_acc.barh(acc_df["ACCOUNT_NAME"], acc_df["NET_AMOUNT"], color="#0F766E", height=0.52)
    for bar, val in zip(bars2, acc_df["NET_AMOUNT"]):
        ax_acc.text(val + 150, bar.get_y() + bar.get_height() / 2, f"${val:,.2f}",
                    va="center", fontsize=8.8, fontweight="bold", color="#0F172A")
    ax_acc.xaxis.set_major_formatter(mtick.StrMethodFormatter("${x:,.0f}"))
    ax_acc.set_xlim(0, acc_df["NET_AMOUNT"].max() * 1.22)
    ax_acc.set_facecolor("#FFFFFF")
    ax_acc.grid(axis="x", linestyle=":", alpha=0.5)
    ax_acc.set_title("Net Spend by Banking Account / Instrument", fontsize=12, fontweight="bold", color="#0F172A", pad=10)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_path


def build_interactive_html(
    cleaned: pd.DataFrame,
    budget: pd.DataFrame,
    alerts: pd.DataFrame,
    out_path: Path,
) -> Path:
    """Create a standalone, zero-dependency interactive HTML dashboard with slicers & drill-down."""
    txns_json = json.dumps(
        cleaned[
            [
                "TXN_ID",
                "TXN_DATE",
                "POST_DATE",
                "YEAR_MONTH",
                "CATEGORY_NAME",
                "ACCOUNT_NAME",
                "MERCHANT_CLEAN",
                "TXN_TYPE",
                "GROSS_AMOUNT",
                "REFUND_AMOUNT",
                "NET_AMOUNT",
                "IS_UNCATEGORISED",
                "IS_MONTH_END_BOUNDARY",
            ]
        ].to_dict(orient="records")
    )
    budgets_json = json.dumps(
        budget[["YEAR_MONTH", "CATEGORY_NAME", "BUDGET_LIMIT"]].to_dict(orient="records")
    )
    alerts_json = json.dumps(
        alerts[
            ["YEAR_MONTH", "CATEGORY_NAME", "NET_SPEND", "BUDGET_LIMIT", "VARIANCE_AMT", "UTILIZATION_PCT", "ALERT_STATUS"]
        ].to_dict(orient="records")
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Personal Expense Tracker &amp; Budget Dashboard</title>
<style>
  :root {{
    --bg: #f1f5f9; --card: #ffffff; --ink: #0f172a; --muted: #64748b;
    --navy: #1e3a8a; --teal: #0f766e; --amber: #d97706; --red: #dc2626; --green: #059669;
    --border: #e2e8f0;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--ink); }}
  header {{ background: linear-gradient(135deg, #0f172a, #1e3a8a); color: #fff; padding: 20px 28px; }}
  header h1 {{ margin: 0; font-size: 22px; font-weight: 700; }}
  header p {{ margin: 4px 0 0; font-size: 13px; color: #cbd5e1; }}
  .container {{ max-width: 1380px; margin: 0 auto; padding: 20px 24px 40px; }}
  .slicers {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 12px; background: var(--card); padding: 14px 16px; border-radius: 10px; border: 1px solid var(--border); margin-bottom: 18px; }}
  .slicer label {{ display: block; font-size: 11px; font-weight: 700; text-transform: uppercase; color: var(--muted); margin-bottom: 5px; }}
  .slicer select, .slicer button {{ width: 100%; padding: 8px 10px; border-radius: 6px; border: 1px solid #cbd5e1; font-size: 13px; background: #fff; color: var(--ink); }}
  .slicer button {{ background: var(--navy); color: #fff; border: none; cursor: pointer; font-weight: 600; margin-top: 19px; }}
  .slicer button:hover {{ opacity: 0.92; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: 12px; margin-bottom: 18px; }}
  .kpi {{ background: var(--card); border-radius: 10px; padding: 14px 16px; border: 1px solid var(--border); border-top: 4px solid var(--navy); }}
  .kpi .lbl {{ font-size: 12px; color: var(--muted); font-weight: 600; }}
  .kpi .val {{ font-size: 22px; font-weight: 700; margin-top: 4px; }}
  .charts {{ display: grid; grid-template-columns: 1fr 1.25fr; gap: 16px; margin-bottom: 18px; }}
  .card {{ background: var(--card); border-radius: 10px; padding: 16px 18px; border: 1px solid var(--border); }}
  .card h2 {{ margin: 0 0 12px; font-size: 15px; color: var(--ink); display: flex; justify-content: space-between; align-items: center; }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 8px 14px; margin-top: 10px; font-size: 12px; }}
  .legend-item {{ display: flex; align-items: center; gap: 5px; cursor: pointer; }}
  .swatch {{ width: 11px; height: 11px; border-radius: 2px; display: inline-block; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--border); }}
  th {{ background: #f8fafc; font-weight: 700; color: #334155; position: sticky; top: 0; }}
  .table-wrap {{ max-height: 320px; overflow-y: auto; border: 1px solid var(--border); border-radius: 8px; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }}
  .BREACH {{ background: #fee2e2; color: #991b1b; }}
  .WARNING {{ background: #fef3c7; color: #92400e; }}
  .OK {{ background: #dcfce7; color: #166534; }}
  .REFUND {{ background: #dbeafe; color: #1e40af; }}
  .FLAG {{ background: #ede9fe; color: #5b21b6; }}
  @media (max-width: 960px) {{ .charts {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<header>
  <h1>Personal Expense Tracker &amp; Budget Governance Dashboard</h1>
  <p>Banking &amp; Finance Analytics | Interactive Slicers, Category Pie, Spend Trend vs. Budget &amp; Transaction Drill-Down</p>
</header>
<div class="container">
  <div class="slicers">
    <div class="slicer"><label>Month (Year-Month)</label><select id="fMonth"><option value="ALL">All Months (Jan–Jun 2026)</option></select></div>
    <div class="slicer"><label>Category</label><select id="fCategory"><option value="ALL">All Categories</option></select></div>
    <div class="slicer"><label>Account</label><select id="fAccount"><option value="ALL">All Accounts</option></select></div>
    <div class="slicer"><label>Transaction Type</label><select id="fType"><option value="ALL">All (Debit + Refund)</option><option value="DEBIT">DEBIT Only</option><option value="REFUND">REFUND Only</option></select></div>
    <div class="slicer"><label>Governance Filter</label><select id="fFlag"><option value="ALL">All Transactions</option><option value="UNCAT">Uncategorised Only</option><option value="BOUNDARY">Month-End Boundary Only</option></select></div>
    <div class="slicer"><button onclick="resetFilters()">Reset All Slicers</button></div>
  </div>

  <div class="kpis">
    <div class="kpi" style="border-top-color:#1e3a8a"><div class="lbl">Net Spend</div><div class="val" id="kNet">$0.00</div></div>
    <div class="kpi" style="border-top-color:#0f766e"><div class="lbl">Budget Allocation</div><div class="val" id="kBudget">$0.00</div></div>
    <div class="kpi" style="border-top-color:#d97706"><div class="lbl">Budget Utilization</div><div class="val" id="kUtil">0.0%</div></div>
    <div class="kpi" style="border-top-color:#0284c7"><div class="lbl">Refund Credits</div><div class="val" id="kRefund">$0.00</div></div>
    <div class="kpi" style="border-top-color:#7c3aed"><div class="lbl">Uncategorised Txns</div><div class="val" id="kUncat">0</div></div>
    <div class="kpi" style="border-top-color:#dc2626"><div class="lbl">PL/SQL Breach Alerts</div><div class="val" id="kBreach">0</div></div>
  </div>

  <div class="charts">
    <div class="card">
      <h2><span>Category Spend Breakdown (Click Slice/Legend to Drill)</span></h2>
      <div style="display:flex;justify-content:center;"><svg id="pieSvg" width="320" height="270" viewBox="0 0 320 270"></svg></div>
      <div class="legend" id="pieLegend"></div>
    </div>
    <div class="card">
      <h2><span>Monthly Net Spend Trend Line vs. Budget Cap</span></h2>
      <svg id="lineSvg" width="100%" height="295" viewBox="0 0 640 295"></svg>
    </div>
  </div>

  <div class="card" style="margin-bottom:18px;">
    <h2><span>PL/SQL Budget Check Alerts (BREACH &amp; WARNING)</span><span id="alertCount" style="font-size:12px;color:#64748b;"></span></h2>
    <div class="table-wrap" style="max-height:230px;">
      <table>
        <thead><tr><th>Month</th><th>Category</th><th>Net Spend</th><th>Budget Limit</th><th>Variance</th><th>Utilization</th><th>Status</th></tr></thead>
        <tbody id="alertBody"></tbody>
      </table>
    </div>
  </div>

  <div class="card">
    <h2><span>Transaction Drill-Down Ledger</span><span id="txnCount" style="font-size:12px;color:#64748b;"></span></h2>
    <div class="table-wrap">
      <table>
        <thead><tr><th>TXN ID</th><th>Txn Date</th><th>Post Date</th><th>Category</th><th>Account</th><th>Merchant</th><th>Type</th><th>Net Amount</th><th>Flags</th></tr></thead>
        <tbody id="txnBody"></tbody>
      </table>
    </div>
  </div>
</div>

<script>
const TXNS = {txns_json};
const BUDGETS = {budgets_json};
const ALERTS = {alerts_json};
const COLORS = ["#1E3A8A","#0F766E","#D97706","#DC2626","#4F46E5","#059669","#7C3AED","#EA580C","#0284C7","#64748B"];

const fmt = v => (v < 0 ? "-$" + Math.abs(v).toLocaleString("en-US", {{minimumFractionDigits:2, maximumFractionDigits:2}}) : "$" + v.toLocaleString("en-US", {{minimumFractionDigits:2, maximumFractionDigits:2}}));

function initSlicers() {{
  const months = [...new Set(TXNS.map(t => t.YEAR_MONTH))].sort();
  const cats = [...new Set(TXNS.map(t => t.CATEGORY_NAME))].sort();
  const accs = [...new Set(TXNS.map(t => t.ACCOUNT_NAME))].sort();
  for (const m of months) document.getElementById("fMonth").add(new Option(m, m));
  for (const c of cats) document.getElementById("fCategory").add(new Option(c, c));
  for (const a of accs) document.getElementById("fAccount").add(new Option(a, a));
  ["fMonth","fCategory","fAccount","fType","fFlag"].forEach(id => document.getElementById(id).addEventListener("change", render));
}}

function resetFilters() {{
  ["fMonth","fCategory","fAccount","fType","fFlag"].forEach(id => document.getElementById(id).value = "ALL");
  render();
}}

function drillCategory(cat) {{
  const sel = document.getElementById("fCategory");
  sel.value = sel.value === cat ? "ALL" : cat;
  render();
}}

function renderPie(filtered) {{
  const svg = document.getElementById("pieSvg");
  const leg = document.getElementById("pieLegend");
  svg.innerHTML = ""; leg.innerHTML = "";
  const map = new Map();
  filtered.forEach(t => map.set(t.CATEGORY_NAME, (map.get(t.CATEGORY_NAME) || 0) + t.NET_AMOUNT));
  const entries = [...map.entries()].filter(e => e[1] > 0).sort((a,b) => b[1] - a[1]);
  const total = entries.reduce((s,e) => s + e[1], 0);
  if (!total) {{
    svg.innerHTML = '<text x="160" y="135" text-anchor="middle" fill="#64748b">No positive net spend</text>';
    return;
  }}
  let angle = -Math.PI / 2;
  const cx = 160, cy = 135, rOuter = 110, rInner = 56;
  entries.forEach(([cat, val], i) => {{
    const slice = (val / total) * Math.PI * 2;
    const x1 = cx + rOuter * Math.cos(angle), y1 = cy + rOuter * Math.sin(angle);
    const x2 = cx + rOuter * Math.cos(angle + slice), y2 = cy + rOuter * Math.sin(angle + slice);
    const x3 = cx + rInner * Math.cos(angle + slice), y3 = cy + rInner * Math.sin(angle + slice);
    const x4 = cx + rInner * Math.cos(angle), y4 = cy + rInner * Math.sin(angle);
    const large = slice > Math.PI ? 1 : 0;
    const col = COLORS[i % COLORS.length];
    const path = entries.length === 1
      ? `<circle cx="${{cx}}" cy="${{cy}}" r="${{rOuter}}" fill="${{col}}" /><circle cx="${{cx}}" cy="${{cy}}" r="${{rInner}}" fill="#fff" />`
      : `<path d="M ${{x1}} ${{y1}} A ${{rOuter}} ${{rOuter}} 0 ${{large}} 1 ${{x2}} ${{y2}} L ${{x3}} ${{y3}} A ${{rInner}} ${{rInner}} 0 ${{large}} 0 ${{x4}} ${{y4}} Z" fill="${{col}}" stroke="#fff" stroke-width="1.5" style="cursor:pointer" onclick="drillCategory('${{cat.replace(/'/g, "\\'")}}')"><title>${{cat}}: ${{fmt(val)}} (${{(val/total*100).toFixed(1)}}%)</title></path>`;
    svg.innerHTML += path;
    leg.innerHTML += `<span class="legend-item" onclick="drillCategory('${{cat.replace(/'/g, "\\'")}}')"><span class="swatch" style="background:${{col}}"></span>${{cat}} (${{(val/total*100).toFixed(1)}}%)</span>`;
    angle += slice;
  }});
  svg.innerHTML += `<text x="${{cx}}" y="${{cy-4}}" text-anchor="middle" font-size="14" font-weight="700" fill="#0f172a">${{fmt(total)}}</text><text x="${{cx}}" y="${{cy+14}}" text-anchor="middle" font-size="11" fill="#64748b">Net Spend</text>`;
}}

function renderLine(filtered, fCat) {{
  const svg = document.getElementById("lineSvg");
  const months = [...new Set(TXNS.map(t => t.YEAR_MONTH))].sort();
  const netByMonth = months.map(m => filtered.filter(t => t.YEAR_MONTH === m).reduce((s,t) => s + t.NET_AMOUNT, 0));
  const budByMonth = months.map(m => BUDGETS.filter(b => b.YEAR_MONTH === m && (fCat === "ALL" || b.CATEGORY_NAME === fCat)).reduce((s,b) => s + b.BUDGET_LIMIT, 0));
  const maxVal = Math.max(100, ...netByMonth, ...budByMonth) * 1.15;
  const padL = 62, padR = 24, padT = 24, padB = 40, W = 640, H = 295;
  const pw = W - padL - padR, ph = H - padT - padB;
  const xAt = i => padL + (months.length > 1 ? (i / (months.length - 1)) * pw : pw / 2);
  const yAt = v => padT + ph - (v / maxVal) * ph;

  let out = "";
  for (let g = 0; g <= 4; g++) {{
    const v = (maxVal / 4) * g, y = yAt(v);
    out += `<line x1="${{padL}}" y1="${{y}}" x2="${{W-padR}}" y2="${{y}}" stroke="#e2e8f0" stroke-dasharray="3 3" />`;
    out += `<text x="${{padL-8}}" y="${{y+4}}" text-anchor="end" font-size="11" fill="#64748b">$${{Math.round(v).toLocaleString()}}</text>`;
  }}
  const budPts = months.map((_, i) => `${{xAt(i)}},${{yAt(budByMonth[i])}}`).join(" ");
  const netPts = months.map((_, i) => `${{xAt(i)}},${{yAt(netByMonth[i])}}`).join(" ");
  out += `<polyline fill="none" stroke="#dc2626" stroke-width="2.2" stroke-dasharray="6 4" points="${{budPts}}" />`;
  out += `<polyline fill="none" stroke="#1e3a8a" stroke-width="3" points="${{netPts}}" />`;
  months.forEach((m, i) => {{
    const x = xAt(i), yn = yAt(netByMonth[i]), yb = yAt(budByMonth[i]);
    out += `<circle cx="${{x}}" cy="${{yn}}" r="4.5" fill="#1e3a8a" stroke="#fff" stroke-width="1.5"><title>${{m}} Net: ${{fmt(netByMonth[i])}}</title></circle>`;
    out += `<text x="${{x}}" y="${{yn-9}}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#1e3a8a">$${{Math.round(netByMonth[i]).toLocaleString()}}</text>`;
    out += `<circle cx="${{x}}" cy="${{yb}}" r="3" fill="#dc2626"><title>${{m}} Budget: ${{fmt(budByMonth[i])}}</title></circle>`;
    out += `<text x="${{x}}" y="${{H-14}}" text-anchor="middle" font-size="11.5" fill="#334155">${{m}}</text>`;
  }});
  out += `<rect x="${{W-215}}" y="6" width="10" height="3" fill="#1e3a8a"/><text x="${{W-200}}" y="11" font-size="11" fill="#0f172a">Net Spend</text>`;
  out += `<rect x="${{W-120}}" y="6" width="10" height="3" fill="#dc2626"/><text x="${{W-105}}" y="11" font-size="11" fill="#0f172a">Budget Cap</text>`;
  svg.innerHTML = out;
}}

function render() {{
  const fM = document.getElementById("fMonth").value;
  const fC = document.getElementById("fCategory").value;
  const fA = document.getElementById("fAccount").value;
  const fT = document.getElementById("fType").value;
  const fF = document.getElementById("fFlag").value;

  const filtered = TXNS.filter(t =>
    (fM === "ALL" || t.YEAR_MONTH === fM) &&
    (fC === "ALL" || t.CATEGORY_NAME === fC) &&
    (fA === "ALL" || t.ACCOUNT_NAME === fA) &&
    (fT === "ALL" || t.TXN_TYPE === fT) &&
    (fF === "ALL" || (fF === "UNCAT" && t.IS_UNCATEGORISED === "Y") || (fF === "BOUNDARY" && t.IS_MONTH_END_BOUNDARY === "Y"))
  );

  const net = filtered.reduce((s, t) => s + t.NET_AMOUNT, 0);
  const refunds = filtered.reduce((s, t) => s + t.REFUND_AMOUNT, 0);
  const uncat = filtered.filter(t => t.IS_UNCATEGORISED === "Y").length;
  const bud = BUDGETS.filter(b => (fM === "ALL" || b.YEAR_MONTH === fM) && (fC === "ALL" || b.CATEGORY_NAME === fC)).reduce((s,b) => s + b.BUDGET_LIMIT, 0);
  const filteredAlerts = ALERTS.filter(a => (fM === "ALL" || a.YEAR_MONTH === fM) && (fC === "ALL" || a.CATEGORY_NAME === fC) && a.ALERT_STATUS !== "OK");
  const breaches = filteredAlerts.filter(a => a.ALERT_STATUS === "BREACH").length;

  document.getElementById("kNet").textContent = fmt(net);
  document.getElementById("kBudget").textContent = fmt(bud);
  document.getElementById("kUtil").textContent = (bud > 0 ? (net / bud * 100).toFixed(1) : "0.0") + "%";
  document.getElementById("kRefund").textContent = fmt(refunds);
  document.getElementById("kUncat").textContent = uncat;
  document.getElementById("kBreach").textContent = breaches;

  renderPie(filtered);
  renderLine(filtered, fC);

  document.getElementById("alertCount").textContent = `${{filteredAlerts.length}} alerts shown`;
  document.getElementById("alertBody").innerHTML = filteredAlerts.map(a =>
    `<tr><td>${{a.YEAR_MONTH}}</td><td>${{a.CATEGORY_NAME}}</td><td>${{fmt(a.NET_SPEND)}}</td><td>${{fmt(a.BUDGET_LIMIT)}}</td><td>${{fmt(a.VARIANCE_AMT)}}</td><td>${{a.UTILIZATION_PCT.toFixed(1)}}%</td><td><span class="badge ${{a.ALERT_STATUS}}">${{a.ALERT_STATUS}}</span></td></tr>`
  ).join("") || '<tr><td colspan="7" style="color:#64748b">No breaches or warnings for selection.</td></tr>';

  document.getElementById("txnCount").textContent = `${{filtered.length}} transactions shown`;
  document.getElementById("txnBody").innerHTML = filtered.map(t => {{
    const flags = [];
    if (t.IS_UNCATEGORISED === "Y") flags.push('<span class="badge FLAG">UNCATEGORISED</span>');
    if (t.IS_MONTH_END_BOUNDARY === "Y") flags.push('<span class="badge WARNING">MONTH-END</span>');
    return `<tr><td>${{t.TXN_ID}}</td><td>${{t.TXN_DATE}}</td><td>${{t.POST_DATE}}</td><td>${{t.CATEGORY_NAME}}</td><td>${{t.ACCOUNT_NAME}}</td><td>${{t.MERCHANT_CLEAN}}</td><td><span class="badge ${{t.TXN_TYPE === 'REFUND' ? 'REFUND' : 'OK'}}">${{t.TXN_TYPE}}</span></td><td style="font-weight:600">${{fmt(t.NET_AMOUNT)}}</td><td>${{flags.join(" ")}}</td></tr>`;
  }}).join("");
}}

initSlicers();
render();
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
    return out_path


def main() -> None:
    cleaned = pd.read_csv(PROCESSED_DIR / "cleaned_expenses.csv")
    recon = pd.read_csv(PROCESSED_DIR / "monthly_reconciliation.csv")
    budget = pd.read_csv(PROCESSED_DIR / "dim_budget.csv")
    alerts = pd.read_csv(PROCESSED_DIR / "budget_alert_log.csv")

    png_path = render_executive_png(cleaned, recon, budget, alerts, DASHBOARD_DIR / "executive_dashboard.png")
    html_path = build_interactive_html(cleaned, budget, alerts, DASHBOARD_DIR / "expense_dashboard.html")
    print(f"Generated PNG Dashboard: {png_path}")
    print(f"Generated HTML Dashboard: {html_path}")


if __name__ == "__main__":
    main()
