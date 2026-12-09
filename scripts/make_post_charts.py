"""Charts for the Layer 1 LinkedIn post: the transpacific imbalance (queries A + D).

Usage: python scripts/make_post_charts.py   (after load_t100.py)
Writes charts/01_transpacific_tonnes.png and charts/02_freighter_load_factor.png
"""
from pathlib import Path
import duckdb
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "charts"
OUT.mkdir(exist_ok=True)

EAST, WEST = "#2a9d8f", "#e76f51"   # teal = APAC -> US, terracotta = US -> APAC
PARTIAL_ALPHA = 0.45                # 2026 is Jan-Aug only
SOURCE = "Source: US DOT / BTS T-100 Segment, all carriers. International flights to/from the US. 2026 = Jan-Aug."

sns.set_theme(style="whitegrid", context="talk", font_scale=0.8)

con = duckdb.connect(str(ROOT / "cargo.duckdb"), read_only=True)
SCOPE = """(origin_country = 'US') <> (dest_country = 'US')
           AND (origin_region = 'Asia-Pacific' OR dest_region = 'Asia-Pacific')"""
tonnes = con.execute(f"""
    SELECT year,
           SUM(CASE WHEN dest_country = 'US' THEN freight_kg END) / 1e9   AS east_mt,
           SUM(CASE WHEN origin_country = 'US' THEN freight_kg END) / 1e9 AS west_mt
    FROM stg_t100 WHERE {SCOPE} GROUP BY year ORDER BY year""").fetchall()
lf = con.execute(f"""
    SELECT year,
           SUM(CASE WHEN dest_country = 'US' THEN freight_kg + mail_kg END)
             / SUM(CASE WHEN dest_country = 'US' THEN payload_kg END) * 100   AS east_lf,
           SUM(CASE WHEN origin_country = 'US' THEN freight_kg + mail_kg END)
             / SUM(CASE WHEN origin_country = 'US' THEN payload_kg END) * 100 AS west_lf
    FROM stg_t100 WHERE {SCOPE} AND operating_model = 'freighter'
    GROUP BY year ORDER BY year""").fetchall()
con.close()


def x_positions(years, gap):
    """Categorical x with an extra gap after 2020 (2021-23 not loaded)."""
    return [i + (gap if y >= 2024 else 0) for i, y in enumerate(years)]


def tick_label(y):
    return f"{y}\n(Jan-Aug)" if y == 2026 else str(y)


# --- Chart 1: tonnes each way + ratio ----------------------------------------
years = [r[0] for r in tonnes]
xs = x_positions(years, gap=0.6)
w = 0.38
fig, ax = plt.subplots(figsize=(10, 7), dpi=120)
for x, (y, east, west) in zip(xs, tonnes):
    alpha = PARTIAL_ALPHA if y == 2026 else 1.0
    ax.bar(x - w / 2, east, w, color=EAST, alpha=alpha,
           label="Asia-Pacific → US (eastbound)" if y == years[0] else None)
    ax.bar(x + w / 2, west, w, color=WEST, alpha=alpha,
           label="US → Asia-Pacific (westbound)" if y == years[0] else None)
    ax.text(x - w / 2, east + 0.05, f"{east:.1f}", ha="center", va="bottom", fontsize=11)
    ax.text(x + w / 2, west + 0.05, f"{west:.1f}", ha="center", va="bottom", fontsize=11)
    ax.text(x, max(r[1] for r in tonnes) * 1.12, f"{east / west:.1f} : 1",
            ha="center", fontsize=13, fontweight="bold")
ax.set_xticks(xs, [tick_label(y) for y in years])
ax.set_ylim(0, max(r[1] for r in tonnes) * 1.22)
ax.set_ylabel("Freight, million tonnes")
ax.set_title("Air freight between the US and Asia-Pacific: eastbound vs westbound", loc="left")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, frameon=False)
ax.grid(axis="x", visible=False)
fig.text(0.01, 0.01, SOURCE, fontsize=8.5, color="#555555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "01_transpacific_tonnes.png")

# --- Chart 2: freighter weight load factor each way --------------------------
years = [r[0] for r in lf]
xs = x_positions(years, gap=0.3)
fig, ax = plt.subplots(figsize=(10, 7), dpi=120)
for idx, color, name in ((1, EAST, "Asia-Pacific → US (eastbound)"),
                         (2, WEST, "US → Asia-Pacific (westbound)")):
    vals = [r[idx] for r in lf]
    pre = [(x, v) for x, y, v in zip(xs, years, vals) if y <= 2020]
    post = [(x, v) for x, y, v in zip(xs, years, vals) if y >= 2024]
    ax.plot(*zip(*pre), color=color, marker="o", linewidth=2.5, markersize=8, label=name)
    ax.plot(*zip(*post), color=color, marker="o", linewidth=2.5, markersize=8)
    ax.plot([pre[-1][0], post[0][0]], [pre[-1][1], post[0][1]], color=color,
            linewidth=1.5, linestyle=":")
    for x, v in zip(xs, vals):
        ax.annotate(f"{v:.0f}%", (x, v), xytext=(0, 10), textcoords="offset points",
                    ha="center", fontsize=11)
ax.set_xticks(xs, [tick_label(y) for y in years])
ax.set_ylim(0, 100)
ax.set_ylabel("Weight load factor, %")
ax.set_title("Freighters only: weight load factor = (freight + mail) / payload", loc="left")
ax.legend(loc="lower left", frameon=True)
fig.text(0.01, 0.01, SOURCE + " Dotted line: 2021-23 not loaded.", fontsize=8.5, color="#555555")
fig.tight_layout(rect=(0, 0.03, 1, 1))
fig.savefig(OUT / "02_freighter_load_factor.png")
print(f"Saved to {OUT}")
