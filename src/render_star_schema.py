"""Render a visual Star Schema ER Diagram PNG for documentation and demo video."""

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT_DIR / "docs" / "star_schema_diagram.png"


def draw_table_box(
    ax: plt.Axes,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    subtitle: str,
    columns: list[str],
    header_color: str,
) -> None:
    box = patches.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.02",
        facecolor="#F8FAFC", edgecolor="#334155", linewidth=1.6, zorder=2
    )
    ax.add_patch(box)
    hdr_h = 0.085
    hdr = patches.FancyBboxPatch(
        (x, y + h - hdr_h), w, hdr_h, boxstyle="round,pad=0.015,rounding_size=0.02",
        facecolor=header_color, edgecolor="#334155", linewidth=1.4, zorder=3
    )
    ax.add_patch(hdr)
    ax.text(x + w / 2, y + h - 0.032, title, ha="center", va="center",
            fontsize=11, fontweight="bold", color="white", zorder=4)
    ax.text(x + w / 2, y + h - 0.065, subtitle, ha="center", va="center",
            fontsize=7.8, color="#E2E8F0", zorder=4)

    start_y = y + h - hdr_h - 0.03
    step = (h - hdr_h - 0.04) / max(len(columns), 1)
    for i, col in enumerate(columns):
        ax.text(x + 0.015, start_y - i * step, col, ha="left", va="top",
                fontsize=8.1, family="monospace", color="#0F172A", zorder=4)


def render_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(14, 8.5), dpi=180)
    ax.set_xlim(0, 1.4)
    ax.set_ylim(0, 0.95)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(
        0.70, 0.915,
        "Personal Expense Tracker — Banking & Finance Star Schema (Oracle SQL)",
        ha="center", va="center", fontsize=15, fontweight="bold", color="#0F172A"
    )
    ax.text(
        0.70, 0.882,
        "Grain: 1 Deduplicated Bank/Card Transaction Line | PL/SQL Budget Breach Governance",
        ha="center", va="center", fontsize=10, color="#475569"
    )

    # Center Fact Table
    draw_table_box(
        ax, 0.48, 0.25, 0.44, 0.56,
        "FACT_EXPENSES", "Central Transaction Fact Table",
        [
            "PK  EXPENSE_SK        NUMBER",
            "UK  TXN_ID            VARCHAR2(40)",
            "FK  DATE_KEY          NUMBER (YYYYMMDD)",
            "    POST_DATE_KEY     NUMBER",
            "    YEAR_MONTH        VARCHAR2(7)",
            "FK  CATEGORY_ID       NUMBER",
            "FK  ACCOUNT_ID        NUMBER",
            "    MERCHANT_CLEAN    VARCHAR2(150)",
            "    TXN_TYPE          DEBIT | REFUND",
            "    GROSS_AMOUNT      NUMBER(12,2)",
            "    REFUND_AMOUNT     NUMBER(12,2)",
            "    NET_AMOUNT        NUMBER(12,2)",
            "    IS_UNCATEGORISED  CHAR(1) Y/N",
            "    IS_MONTH_END_BND  CHAR(1) Y/N",
        ],
        header_color="#1E3A8A",
    )

    # Top-Left: DIM_DATE
    draw_table_box(
        ax, 0.04, 0.52, 0.34, 0.31,
        "DIM_DATE", "Calendar & Month-End Boundary",
        [
            "PK  DATE_KEY       NUMBER",
            "    FULL_DATE      DATE",
            "    YEAR_MONTH     VARCHAR2(7)",
            "    QUARTER_NUM    NUMBER",
            "    IS_WEEKEND     CHAR(1)",
            "    IS_MONTH_END   CHAR(1)",
        ],
        header_color="#0F766E",
    )

    # Bottom-Left: DIM_ACCOUNT
    draw_table_box(
        ax, 0.04, 0.11, 0.34, 0.30,
        "DIM_ACCOUNT", "Bank & Card Instruments",
        [
            "PK  ACCOUNT_ID     NUMBER",
            "UK  ACCOUNT_CODE   VARCHAR2(20)",
            "    ACCOUNT_NAME   VARCHAR2(80)",
            "    ACCOUNT_TYPE   VARCHAR2(30)",
            "    INSTITUTION    VARCHAR2(80)",
            "    CURRENCY       VARCHAR2(3)",
        ],
        header_color="#0F766E",
    )

    # Top-Right: DIM_CATEGORY
    draw_table_box(
        ax, 1.02, 0.54, 0.34, 0.28,
        "DIM_CATEGORY", "Expense Taxonomy",
        [
            "PK  CATEGORY_ID    NUMBER",
            "UK  CATEGORY_NAME  VARCHAR2(50)",
            "    CATEGORY_GROUP VARCHAR2(30)",
            "    IS_ESSENTIAL   CHAR(1)",
        ],
        header_color="#0F766E",
    )

    # Middle-Right: DIM_BUDGET
    draw_table_box(
        ax, 1.02, 0.29, 0.34, 0.21,
        "DIM_BUDGET", "Monthly Category Caps",
        [
            "PK  BUDGET_ID      NUMBER",
            "    YEAR_MONTH     VARCHAR2(7)",
            "FK  CATEGORY_ID    NUMBER",
            "    BUDGET_LIMIT   NUMBER(12,2)",
        ],
        header_color="#B45309",
    )

    # Bottom-Right: BUDGET_ALERT_LOG
    draw_table_box(
        ax, 1.02, 0.04, 0.34, 0.21,
        "BUDGET_ALERT_LOG", "PL/SQL Breach Audit Table",
        [
            "PK  ALERT_ID       NUMBER",
            "    YEAR_MONTH     VARCHAR2(7)",
            "FK  CATEGORY_ID    NUMBER",
            "    ALERT_STATUS   OK|WARNING|BREACH",
        ],
        header_color="#B91C1C",
    )

    # Relationship lines
    arrow_kw = dict(arrowstyle="-|>", color="#475569", lw=1.8, mutation_scale=14)
    ax.annotate("", xy=(0.48, 0.65), xytext=(0.38, 0.67), arrowprops=arrow_kw)
    ax.text(0.43, 0.685, "1:N", fontsize=8.5, fontweight="bold", color="#1E293B", ha="center")

    ax.annotate("", xy=(0.48, 0.32), xytext=(0.38, 0.26), arrowprops=arrow_kw)
    ax.text(0.43, 0.31, "1:N", fontsize=8.5, fontweight="bold", color="#1E293B", ha="center")

    ax.annotate("", xy=(0.92, 0.63), xytext=(1.02, 0.67), arrowprops=arrow_kw)
    ax.text(0.97, 0.675, "1:N", fontsize=8.5, fontweight="bold", color="#1E293B", ha="center")

    ax.annotate("", xy=(1.19, 0.50), xytext=(1.19, 0.54), arrowprops=arrow_kw)
    ax.annotate("", xy=(1.19, 0.25), xytext=(1.19, 0.29), arrowprops=arrow_kw)
    ax.annotate("", xy=(1.02, 0.14), xytext=(0.92, 0.35),
                arrowprops=dict(arrowstyle="-|>", color="#B91C1C", lw=1.6, ls="--", mutation_scale=13))
    ax.text(0.955, 0.21, "PL/SQL\nTrigger", fontsize=7.8, color="#B91C1C", ha="center", fontweight="bold")

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    plt.tight_layout()
    plt.savefig(OUT_PATH, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return OUT_PATH


if __name__ == "__main__":
    p = render_diagram()
    print(f"Rendered: {p}")
