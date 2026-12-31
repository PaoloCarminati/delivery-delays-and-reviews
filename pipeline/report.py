"""Step 5 - Report: export the tables and draw the charts."""
import csv

import matplotlib

matplotlib.use("Agg")  # draw to files, without opening windows
import matplotlib.pyplot as plt

from pipeline.settings import IMAGES, POWER_BI, RESULTS

BLUE, ORANGE, LIGHT_BLUE = "#257de0", "#f47230", "#b6d5f8"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"

ANSWERS = {
    "score_by_delay": "delay_id",
    "score_by_review_moment": "delay_id, customer_situation",
    "late_by_month": "year_month",
    "late_by_state": "deliveries DESC",
}
STAR_SCHEMA = ["fact_deliveries", "dim_delay", "dim_state", "dim_date"]

plt.rcParams.update({
    "font.size": 11, "text.color": INK, "axes.edgecolor": GRID,
    "axes.labelcolor": MUTED, "xtick.color": INK, "ytick.color": MUTED,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "savefig.dpi": 200, "savefig.facecolor": "white",
})


def save_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def export_table(con, folder, table, order="ALL"):
    result = con.execute(f"SELECT * FROM {table} ORDER BY {order}")
    save_csv(folder / f"{table}.csv", [column[0] for column in result.description], result.fetchall())


def finish(fig, ax, title, subtitle, name):
    """Same look for every chart."""
    ax.set_yticks([])
    ax.tick_params(length=0)
    fig.suptitle(title, x=0.03, ha="left", fontsize=14, fontweight="bold")
    fig.text(0.03, 0.9, subtitle, color=MUTED, fontsize=10.5, va="top")
    fig.tight_layout(rect=(0, 0, 1, 0.88))
    fig.savefig(IMAGES / name)
    plt.close(fig)


def label_bars(ax, bars):
    for bar in bars:
        ax.annotate(f"{bar.get_height():.0f}%", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 4), textcoords="offset points", ha="center")


def draw_delay(con):
    groups, low = zip(*con.execute(
        "SELECT delay_group, low_score_pct FROM score_by_delay ORDER BY delay_id").fetchall())
    fig, ax = plt.subplots(figsize=(8, 4.6))
    label_bars(ax, ax.bar(groups, low, width=0.6, color=[LIGHT_BLUE, BLUE, BLUE, BLUE]))
    finish(fig, ax, "The longer the delay, the lower the score",
           "% of reviews with 1 or 2 stars, by delivery delay", "score_by_delay.png")


def draw_review_moment(con):
    """Only the two groups with enough reviews on both sides."""
    low = {(group, situation): value for group, situation, value in con.execute(
        "SELECT delay_group, customer_situation, low_score_pct FROM score_by_review_moment").fetchall()}
    groups = ["1-3 days late", "4-7 days late"]
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for shift, situation, color in [(-0.19, "Parcel received", BLUE), (0.19, "Still waiting", ORANGE)]:
        heights = [low[group, situation] for group in groups]
        label_bars(ax, ax.bar([x + shift for x in range(2)], heights, width=0.36, color=color, label=situation))
    ax.set_xticks(range(2), groups)
    ax.set_ylim(0, 92)
    ax.legend(frameon=False, loc="upper left", ncols=2)
    finish(fig, ax, "Customers still waiting give more low scores",
           "% of reviews with 1 or 2 stars, by situation when the review was requested", "review_moment.png")


def draw_months(con):
    """Only the months with enough orders: from January 2017 to August 2018."""
    months, late = zip(*con.execute("""
        SELECT year_month, late_pct FROM late_by_month
        WHERE year_month BETWEEN '2017-01' AND '2018-08' ORDER BY 1
    """).fetchall())
    fig, ax = plt.subplots(figsize=(10, 4.6))
    bars = ax.bar(range(len(months)), late, width=0.7, color=[BLUE if value > 10 else LIGHT_BLUE for value in late])
    label_bars(ax, bars)
    ax.set_xticks(range(len(months)), [f"{month[5:]}\n{month[:4]}" if month[5:] == "01" else month[5:] for month in months])
    finish(fig, ax, "Three difficult months: November 2017, February and March 2018",
           "% of deliveries after the promised date, by month of purchase", "late_by_month.png")


def build_report(con):
    IMAGES.mkdir(exist_ok=True)
    for table, order in ANSWERS.items():
        export_table(con, RESULTS, table, order)
    for table in STAR_SCHEMA:
        export_table(con, POWER_BI, table)
    draw_delay(con)
    draw_review_moment(con)
    draw_months(con)
