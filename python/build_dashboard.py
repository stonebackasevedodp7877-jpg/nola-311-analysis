"""Draw a one-page summary image (dashboard/dashboard.png) from the cleaned data.

Usage:  python3 python/build_dashboard.py      Needs: pandas, matplotlib
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from decimal import ROUND_HALF_UP, Decimal  # noqa: E402


def r1(x):
    """Round half up to 1 decimal, the same way MySQL ROUND() does."""
    return Decimal(str(x)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
df = pd.read_csv(os.path.join(ROOT, "data", "clean", "nola311_clean.csv"), low_memory=False)
BLUE, ORANGE, INK, MUTED, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK})

fig, axes = plt.subplots(2, 2, figsize=(15, 9.5))
fig.suptitle("New Orleans 311 service requests, 2024-2025 (188,919 requests)",
             fontsize=16, fontweight="bold", x=0.02, ha="left")


def tidy(ax, grid_axis="x"):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


# 1. Top 10 types
ax = axes[0, 0]
top = df["request_type"].value_counts().head(10)[::-1]
ax.barh(top.index, top.values, color=BLUE, height=0.6)
for y, v in enumerate(top.values):
    ax.text(v + 800, y, f"{v:,}", va="center", fontsize=9, color=INK)
ax.set_title("Trash and recycling is more than half of all requests", loc="left", fontweight="bold")
ax.set_xlim(0, top.max() * 1.15)
tidy(ax)

# 2. Monthly trend
ax = axes[0, 1]
m = df.groupby(["created_year", df["created_month"].str[5:7].astype(int)]).size().unstack(0)
ax.plot(m.index, m[2024], color=BLUE, linewidth=2, marker="o", markersize=5, label="2024")
ax.plot(m.index, m[2025], color=ORANGE, linewidth=2, marker="o", markersize=5, label="2025")
ax.set_xticks(range(1, 13), ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"])
ax.set_ylim(0, m.values.max() * 1.15)
ax.set_title("Requests per month: 2025 was 10.4% lower than 2024", loc="left", fontweight="bold")
ax.legend(frameon=False, loc="lower left")
sep = m.loc[9, 2024]
ax.annotate("Sep 2024: Hurricane Francine", xy=(9, sep), xytext=(5.2, sep * 1.06),
            fontsize=9, color=MUTED, arrowprops={"arrowstyle": "-", "color": MUTED})
tidy(ax, "y")

# 3. Median days to close
ax = axes[1, 0]
ok = df[df["close_quality"] == "ok"]
types = df["request_type"].value_counts().head(10).index
med = ok[ok["request_type"].isin(types)].groupby("request_type")["days_to_close"].median().sort_values()
ax.barh(med.index[::-1], med.values[::-1], color=BLUE, height=0.6)
for y, v in enumerate(med.values[::-1]):
    ax.text(v + 6, y, f"{r1(v)}", va="center", fontsize=9, color=INK)
ax.set_title("Median days to close: from 3 days (trash) to over a year", loc="left", fontweight="bold")
ax.set_xlabel("Median days from request to close (closed requests with a valid date)")
ax.set_xlim(0, med.max() * 1.15)
tidy(ax)

# 4. Outcomes
ax = axes[1, 1]
order = ["Resolved", "Invalid / no action", "Still open", "Referred elsewhere", "Duplicate",
         "Closed, no result recorded", "Needs more information"]
oc = df["outcome"].value_counts().reindex(order)
pct = 100 * oc / len(df)
ax.barh(order[::-1], pct.values[::-1], color=BLUE, height=0.6)
for y, (v, n) in enumerate(zip(pct.values[::-1], oc.values[::-1])):
    ax.text(v + 0.8, y, f"{r1(v)}%  ({n:,})", va="center", fontsize=9, color=INK)
ax.set_title("Only 6 in 10 requests end as resolved", loc="left", fontweight="bold")
ax.set_xlabel("% of all requests")
ax.set_xlim(0, 80)
tidy(ax)

fig.text(0.02, 0.01, "Source: City of New Orleans open data, 311 OPCD Calls (dataset 2jgv-pqrq), downloaded 2026-12-11. "
         "Close times corrected for a 5-6 hour shift; see README.", fontsize=8.5, color=MUTED)
fig.tight_layout(rect=(0, 0.03, 1, 0.95))
out = os.path.join(ROOT, "dashboard", "dashboard.png")
fig.savefig(out, dpi=130, facecolor="white")
print("Saved", out)
