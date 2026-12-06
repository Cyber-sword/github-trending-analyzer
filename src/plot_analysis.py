# -*- coding: utf-8 -*-
"""
GitHub trending analysis - chart generation script.

Generates all 15 PNG charts in one run, grouped into three folders:
  docs/images/01_overview   - CSV previews (fig 2.1 - 2.3)
  docs/images/02_cleaning   - cleaning process (fig 3.1 - 3.6)
  docs/images/03_analysis   - analytical charts (fig 4.1 - 4.6)

Stack : pandas + matplotlib (+ optional seaborn / wordcloud with fallbacks)
Run   : python src/plot_analysis.py
Input : data/repos_raw.csv
"""
import collections
import io
import math
import os
import re

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")  # headless rendering
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle
from PIL import Image, ImageStat

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE_DIR, "data", "repos_raw.csv")
OUT_DIR = os.path.join(BASE_DIR, "docs", "images")

# Optional CJK font registration (English labels work with the default font too).
FONT_PATH = "C:/Windows/Fonts/simhei.ttf"
if os.path.exists(FONT_PATH):
    font_manager.fontManager.addfont(FONT_PATH)
    plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 160
plt.rcParams["savefig.dpi"] = 160
DPI = 160

try:
    import seaborn as sns
except ImportError:
    sns = None
try:
    from wordcloud import WordCloud
except ImportError:
    WordCloud = None

F_NAMES = {
    "2-1": "01_overview/fig_2_1_raw_data_first.png",
    "2-2": "01_overview/fig_2_2_raw_data_middle.png",
    "2-3": "01_overview/fig_2_3_raw_data_last.png",
    "3-1": "02_cleaning/fig_3_1_read_and_dropna.png",
    "3-2": "02_cleaning/fig_3_2_df_info.png",
    "3-3": "02_cleaning/fig_3_3_field_summary.png",
    "3-4": "02_cleaning/fig_3_4_head_tail.png",
    "3-5": "02_cleaning/fig_3_5_top10_by_stars.png",
    "3-6": "02_cleaning/fig_3_6_tail8_by_new_stars.png",
    "4-1": "03_analysis/fig_4_1_top10_by_stars.png",
    "4-2": "03_analysis/fig_4_2_language_distribution.png",
    "4-3": "03_analysis/fig_4_3_language_window_heatmap.png",
    "4-4": "03_analysis/fig_4_4_description_wordcloud.png",
    "4-5": "03_analysis/fig_4_5_stars_vs_forks.png",
    "4-6": "03_analysis/fig_4_6_star_range_counts.png",
}
EXPECTED = list(F_NAMES.values())


def save_fig(fig, name):
    """Save a figure at fixed DPI into its subfolder and close it."""
    path = os.path.join(OUT_DIR, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fig.savefig(path, dpi=DPI, bbox_inches=None)
    plt.close(fig)
    return path


EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")


def clip(value, n):
    """Truncate a cell to n characters so tables stay readable."""
    text = "" if pd.isna(value) else str(value)
    text = EMOJI_RE.sub("", text)
    return text if len(text) <= n else text[:n] + "..."


# ---------------------------------------------------------------------------
# 1. Load and clean data
# ---------------------------------------------------------------------------
df_raw = pd.read_csv(CSV_PATH, encoding="utf-8-sig")
N_RAW = len(df_raw)
df = df_raw.dropna()
N_DROPNA = len(df)
df = df.drop_duplicates()
N_DEDUP = len(df)
# One repository may appear on several boards; dedupe by full name for project-level stats.
df_repo = df.drop_duplicates(subset="repo_full_name")

info_buf = io.StringIO()
df.info(buf=info_buf)
INFO_TEXT = info_buf.getvalue()

print("=" * 64)
print("Cleaning pipeline: read_csv -> dropna -> drop_duplicates")
print(f"Raw rows len(df)            = {N_RAW}")
print(f"Rows after dropna           = {N_DROPNA}")
print(f"Rows after drop_duplicates  = {N_DEDUP}")
print(f"Unique repositories         = {len(df_repo)}")
print(f"Rows with empty description = {int(df_raw['description'].isna().sum())}")
print("=" * 64)


# ---------------------------------------------------------------------------
# 2. Plotting helpers
# ---------------------------------------------------------------------------
def style_table(tbl, n_rows, n_cols, fontsize, scale_y=1.30):
    """Blue header, striped rows, uniform font size."""
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(fontsize)
    if scale_y:
        tbl.scale(1, scale_y)
    for j in range(n_cols):
        cell = tbl[0, j]
        cell.set_facecolor("#4472C4")
        cell.set_text_props(color="white", weight="bold")
    for i in range(1, n_rows + 1):
        for j in range(n_cols):
            if i % 2 == 0:
                tbl[i, j].set_facecolor("#EEF3FB")
            tbl[i, j].set_edgecolor("#D9E2F3")


def render_table_png(rows, cols, name, title, subtitle="", widths=None,
                     fontsize=7, figsize=(22, 10)):
    """Render a single table image (CSV page preview)."""
    fig, ax = plt.subplots(figsize=figsize, dpi=DPI)
    ax.axis("off")
    ax.set_title(title, fontsize=16, fontweight="bold", pad=12)
    if subtitle:
        ax.text(0.5, 0.975, subtitle, transform=ax.transAxes, ha="center",
                va="top", fontsize=9.5, color="#555555")
    tbl = ax.table(cellText=rows, colLabels=cols, cellLoc="center",
                   colLoc="center", colWidths=widths,
                   bbox=[0.005, 0.02, 0.99, 0.86])
    style_table(tbl, len(rows), len(cols), fontsize, scale_y=None)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    return save_fig(fig, name)


def render_text_png(lines, name, title, subtitle="", figsize=(11, 8), fontsize=12.5):
    """Render a text image that mimics console output."""
    fig, ax = plt.subplots(figsize=figsize, dpi=DPI)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_title(title, fontsize=16, fontweight="bold", pad=12)
    if subtitle:
        ax.text(0.5, 0.965, subtitle, transform=ax.transAxes, ha="center",
                va="top", fontsize=10, color="#555555")
    ax.add_patch(Rectangle((0.02, 0.03), 0.96, 0.86, transform=ax.transAxes,
                           facecolor="#F7F9FC", edgecolor="#C9D6EA",
                           linewidth=1.2, zorder=0))
    ax.text(0.05, 0.86, "\n".join(lines), transform=ax.transAxes,
            ha="left", va="top", fontsize=fontsize, color="#1A1A1A",
            linespacing=1.65, zorder=1)
    return save_fig(fig, name)


def render_tables_png(sections, name, title, figsize=(20, 12)):
    """Stack several tables vertically (head/tail, top10/tail8)."""
    count = len(sections)
    fig, axes = plt.subplots(count, 1, figsize=figsize, dpi=DPI)
    if count == 1:
        axes = [axes]
    fig.suptitle(title, fontsize=16, fontweight="bold")
    for ax, section in zip(axes, sections):
        ax.axis("off")
        ax.set_title(section["subtitle"], fontsize=11.5, loc="left",
                     color="#333333", pad=4)
        tbl = ax.table(cellText=section["rows"], colLabels=section["cols"],
                       cellLoc="center", colLoc="center",
                       colWidths=section.get("widths"), loc="center")
        style_table(tbl, len(section["rows"]), len(section["cols"]),
                    section.get("fontsize", 8))
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return save_fig(fig, name)


# ---------------------------------------------------------------------------
# 3. Figs 2.1 - 2.3: CSV previews rendered as tables
# ---------------------------------------------------------------------------
CSV_COLS = list(df_raw.columns)
CSV_WIDTHS = [0.060, 0.045, 0.075, 0.045, 0.115, 0.070, 0.085,
              0.210, 0.060, 0.050, 0.050, 0.055, 0.075]
CLIP_N = {"description": 34, "repo_full_name": 24, "repo_url": 28,
          "owner": 14, "repo_name": 18, "board": 14}
PAGE_SIZE = 15
mid_start = (N_RAW - PAGE_SIZE) // 2

PAGES = [
    ("2-1", "Fig 2.1 - Raw CSV (First Page)", df_raw.iloc[0:PAGE_SIZE],
     f"Raw CSV first block, rows 1-{PAGE_SIZE}"),
    ("2-2", "Fig 2.2 - Raw CSV (Middle Page)",
     df_raw.iloc[mid_start:mid_start + PAGE_SIZE],
     f"Raw CSV middle block, rows {mid_start + 1}-{mid_start + PAGE_SIZE}"),
    ("2-3", "Fig 2.3 - Raw CSV (Last Page)", df_raw.iloc[N_RAW - PAGE_SIZE:N_RAW],
     f"Raw CSV last block, rows {N_RAW - PAGE_SIZE + 1}-{N_RAW}"),
]

for key, title, page, subtitle in PAGES:
    rows = []
    for idx, (_, row) in enumerate(page.iterrows()):
        values = [str(int(page.index[idx]) + 1)]
        for col in CSV_COLS:
            values.append(clip(row[col], CLIP_N.get(col, 16)))
        rows.append(values)
    render_table_png(
        rows, ["Row"] + CSV_COLS, F_NAMES[key], title,
        subtitle=f"{subtitle} | total {N_RAW} rows x {len(CSV_COLS)} cols | long text truncated",
        widths=[0.030] + CSV_WIDTHS, fontsize=6.3, figsize=(24, 10))
    print(f"Generated {F_NAMES[key]} ({subtitle})")


# ---------------------------------------------------------------------------
# 4. Figs 3.1 - 3.6: cleaning process output
# ---------------------------------------------------------------------------
render_text_png(
    [
        '>>> df = pd.read_csv("data/repos_raw.csv")',
        '>>> len(df)                    # raw row count',
        f"{N_RAW}",
        "",
        '>>> df = df.dropna()           # drop rows with empty description',
        ">>> len(df)",
        f"{N_DROPNA}",
        "",
        '>>> df = df.drop_duplicates() # drop duplicate rows',
        ">>> len(df)",
        f"{N_DEDUP}",
        "",
        f"Note: raw {N_RAW} rows, empty descriptions "
        f"{int(df_raw['description'].isna().sum())} rows;",
        f"after dropna {N_DROPNA} rows, after drop_duplicates {N_DEDUP} rows;",
        "no fully duplicated rows were found.",
    ],
    F_NAMES["3-1"], "Fig 3.1 - Read, Missing Values and Duplicates",
    subtitle="Pipeline: read_csv -> dropna -> drop_duplicates")

render_text_png(
    INFO_TEXT.splitlines(),
    F_NAMES["3-2"], "Fig 3.2 - df.info() Output",
    subtitle=f"Cleaned DataFrame: {N_DEDUP} rows x {df.shape[1]} cols",
    figsize=(12, 9), fontsize=11.5)

field_rows = [[col, str(int(df[col].count())), str(df[col].dtype),
               "Integer" if pd.api.types.is_integer_dtype(df[col]) else "Text"]
              for col in df.columns]
render_table_png(
    field_rows, ["Field", "Non-null", "Dtype", "Kind"],
    F_NAMES["3-3"], "Fig 3.3 - Field Summary",
    subtitle=f"Total {df.shape[1]} fields, every field populated with {N_DEDUP} values",
    widths=[0.30, 0.20, 0.25, 0.25], fontsize=10, figsize=(11, 9))

SHOW4 = ["board_language", "time_window", "repo_name", "stars", "forks", "period_stars"]
W4 = [0.14, 0.10, 0.34, 0.14, 0.14, 0.14]
head_rows = [[clip(v, 24) for v in row] for row in
             df[SHOW4].head(5).astype(str).values.tolist()]
tail_rows = [[clip(v, 24) for v in row] for row in
             df[SHOW4].tail(5).astype(str).values.tolist()]
render_tables_png(
    [
        dict(subtitle="df.head(5): cleaned first 5 rows", rows=head_rows,
             cols=SHOW4, widths=W4, fontsize=8.5),
        dict(subtitle="df.tail(5): cleaned last 5 rows", rows=tail_rows,
             cols=SHOW4, widths=W4, fontsize=8.5),
    ],
    F_NAMES["3-4"], "Fig 3.4 - First and Last 5 Rows", figsize=(17, 8))

top10_rows = [[clip(v, 26) for v in row] for row in
              df.sort_values("stars", ascending=False)
                .head(10)[["repo_full_name", "repo_name", "language",
                           "stars", "forks"]].astype(str).values.tolist()]
render_table_png(
    top10_rows, ["repo_full_name", "repo_name", "language", "stars", "forks"],
    F_NAMES["3-5"], "Fig 3.5 - Top 10 Sorted by Total Stars",
    subtitle='df.sort_values("stars", ascending=False).head(10)',
    widths=[0.30, 0.22, 0.14, 0.17, 0.17], fontsize=9, figsize=(17, 8))

tail8_rows = [[clip(v, 26) for v in row] for row in
              df.sort_values("period_stars", ascending=False)
                .tail(8)[["repo_full_name", "repo_name", "time_window",
                          "period_stars", "stars"]].astype(str).values.tolist()]
render_table_png(
    tail8_rows, ["repo_full_name", "repo_name", "time_window", "period_stars", "stars"],
    F_NAMES["3-6"], "Fig 3.6 - Bottom 8 Sorted by New Stars",
    subtitle='df.sort_values("period_stars", ascending=False).tail(8)',
    widths=[0.32, 0.22, 0.12, 0.18, 0.16], fontsize=9, figsize=(17, 7))
print("Generated 6 cleaning-process figures (3.1-3.6)")


# ---------------------------------------------------------------------------
# 5. Fig 4.1: horizontal bar - top 10 by total stars
# ---------------------------------------------------------------------------
top10 = df_repo.sort_values("stars", ascending=False).head(10)
fig, ax = plt.subplots(figsize=(12, 7), dpi=DPI)
colors = ["#FF6B6B", "#FFA500", "#7FFFD4"] * 4
ax.barh(range(len(top10)), top10["stars"], color=colors[:len(top10)],
        edgecolor="#666666", linewidth=0.5)
ax.set_yticks(range(len(top10)))
ax.set_yticklabels(top10["repo_full_name"], fontsize=10)
ax.invert_yaxis()
ax.set_xlabel("Total Stars", fontsize=12)
ax.set_ylabel("Repository", fontsize=12)
ax.set_title("Top 10 Open-Source Projects by Total Stars", fontsize=15, fontweight="bold")
ax.set_xlim(0, top10["stars"].max() * 1.16)
for i, value in enumerate(top10["stars"]):
    ax.text(value + top10["stars"].max() * 0.012, i, f"{int(value):,}",
            va="center", ha="left", fontsize=9.5)
ax.grid(axis="x", alpha=0.3)
plt.tight_layout()
save_fig(fig, F_NAMES["4-1"])
print(f"Fig 4.1 Top1: {top10.iloc[0]['repo_full_name']}, stars={int(top10.iloc[0]['stars'])}")


# ---------------------------------------------------------------------------
# 6. Fig 4.2: pie - share of records by language
# ---------------------------------------------------------------------------
lang_counts = df["board_language"].value_counts()
lang_pct = (lang_counts / len(df) * 100).round(2)
fig, ax = plt.subplots(figsize=(10, 8.5), dpi=DPI)
wedges, texts, autotexts = ax.pie(
    lang_counts.values,
    labels=[f"{i} ({c})" for i, c in zip(lang_counts.index, lang_counts.values)],
    autopct="%1.2f%%", startangle=140, pctdistance=0.80, labeldistance=1.06,
    textprops={"fontsize": 8.5},
    wedgeprops={"edgecolor": "white", "linewidth": 0.8})
for text in autotexts:
    text.set_fontsize(7.5)
ax.set_title("Repository Count by Language", fontsize=15, fontweight="bold")
ax.axis("equal")
plt.tight_layout()
save_fig(fig, F_NAMES["4-2"])
print(f"Fig 4.2 top language: {lang_counts.index[0]} "
      f"{int(lang_counts.iloc[0])} rows / {lang_pct.iloc[0]:.2f}%")


# ---------------------------------------------------------------------------
# 7. Fig 4.3: heatmap - language x window, mean new stars
# ---------------------------------------------------------------------------
WINDOWS = ["Daily", "Weekly", "Monthly"]
pivot = df.pivot_table(index="board_language", columns="time_window",
                       values="period_stars", aggfunc="mean")[WINDOWS]
fig, ax = plt.subplots(figsize=(9.5, 11), dpi=DPI)
if sns is not None:
    sns.heatmap(pivot, annot=True, fmt=".1f", cmap="YlOrRd", ax=ax,
                annot_kws={"size": 7.5}, linewidths=0.5, linecolor="white",
                cbar_kws={"label": "Average New Stars"})
else:
    im = ax.imshow(pivot.values, cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index)
    vmax = pivot.values.max()
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            val = pivot.values[i, j]
            ax.text(j, i, f"{val:.1f}", ha="center", va="center", fontsize=7.5,
                    color="white" if val > vmax * 0.62 else "#333333")
    cb = fig.colorbar(im, ax=ax)
    cb.set_label("Average New Stars")
ax.set_xlabel("Time Window", fontsize=12)
ax.set_ylabel("Board Language", fontsize=12)
ax.set_title("Avg. New Stars by Language and Time Window", fontsize=15, fontweight="bold")
plt.xticks(rotation=0)
plt.yticks(rotation=0)
plt.tight_layout()
save_fig(fig, F_NAMES["4-3"])
pvs = pivot.stack()
print(f"Fig 4.3 max cell: {pvs.idxmax()} = {pvs.max():.1f}; "
      f"min cell: {pvs.idxmin()} = {pvs.min():.1f}")


# ---------------------------------------------------------------------------
# 8. Fig 4.4: word cloud from English descriptions
# ---------------------------------------------------------------------------
STOP_WORDS = set("""a an the and or of to in for on with by is are be as at from
that this it its into your you we our their they them can will more other than
then which who what when where how all any not no but if via one two new do does
did done have has had he her him his she me my myself itself themselves there
these those same so some such only own out over under up down off again further
once very just also s t don now using use uses used based get gets make makes
made let like without within across per i'd we're you're it's don't""".split())

word_freq = collections.Counter()
for text in df["description"].astype(str):
    for word in re.findall(r"[A-Za-z][A-Za-z0-9_+.\-]{1,}", text.lower()):
        if word not in STOP_WORDS and len(word) > 1:
            word_freq[word] += 1

assert word_freq, "Empty frequency dictionary"
assert sum(word_freq.values()) > 0, "Zero total frequency"
print(f"Fig 4.4 frequency dictionary OK: {sum(word_freq.values())} words, "
      f"{len(word_freq)} distinct; top 10 = {word_freq.most_common(10)}")

TOP_WORDS = 110
freq_items = word_freq.most_common(TOP_WORDS)

fig, ax = plt.subplots(figsize=(12, 7), dpi=DPI)
ax.set_title("Word Cloud of Repository Descriptions", fontsize=15, fontweight="bold", pad=10)

if WordCloud is not None:
    wc = WordCloud(font_path=FONT_PATH if os.path.exists(FONT_PATH) else None,
                   width=1400, height=800, background_color="white",
                   max_words=TOP_WORDS, colormap="viridis", prefer_horizontal=0.85,
                   relative_scaling=0.5, random_state=42).generate_from_frequencies(dict(word_freq))
    ax.imshow(wc, interpolation="bilinear")
    ax.axis("off")
else:
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    pos = ax.get_position()
    ax_w_px = fig.get_figwidth() * fig.dpi * pos.width
    ax_h_px = fig.get_figheight() * fig.dpi * pos.height
    fp_base = FONT_PATH if os.path.exists(FONT_PATH) else None
    cmax, cmin = freq_items[0][1], freq_items[-1][1]
    denom = (cmax - cmin) if cmax > cmin else 1
    placed = []
    for idx, (word, count) in enumerate(freq_items):
        t = (count - cmin) / denom
        fs = 9 + 33 * t
        fp = FontProperties(fname=fp_base, size=fs)
        try:
            wpx, hpx, _ = renderer.get_text_width_height_descent(word, fp, ismath=False)
        except Exception:
            wpx = len(word) * fs * 0.62 * fig.dpi / 72
            hpx = fs * 1.3 * fig.dpi / 72
        rw, rh = wpx / ax_w_px, hpx / ax_h_px
        color = plt.cm.viridis(0.08 + 0.82 * t)
        for k in range(260):
            ang = idx * 2.399 + k * 0.27
            rad = 0.02 + 0.60 * math.sqrt(k / 260)
            x = 0.5 + rad * math.cos(ang) * 1.50
            y = 0.5 + rad * math.sin(ang) * 1.02
            rect = (x - rw / 2, y - rh / 2, x + rw / 2, y + rh / 2)
            if rect[0] < 0.005 or rect[2] > 0.995 or rect[1] < 0.02 or rect[3] > 0.98:
                continue
            clash = any(not (rect[2] < p[0] or rect[0] > p[2] or
                             rect[3] < p[1] or rect[1] > p[3]) for p in placed)
            if clash:
                continue
            ax.text(x, y, word, color=color, fontsize=fs, ha="center",
                    va="center", fontproperties=fp, alpha=0.92)
            placed.append(rect)
            break

plt.tight_layout()
save_fig(fig, F_NAMES["4-4"])
print(f"Fig 4.4 rendered {len(placed) if WordCloud is None else TOP_WORDS} words")


# ---------------------------------------------------------------------------
# 9. Fig 4.5: scatter - stars vs forks
# ---------------------------------------------------------------------------
corr = df["stars"].corr(df["forks"])
fig, ax = plt.subplots(figsize=(9, 7), dpi=DPI)
sc = ax.scatter(df["stars"], df["forks"], c=df["stars"],
                cmap="viridis_r", s=26, alpha=0.78, edgecolors="none")
cb = fig.colorbar(sc, ax=ax)
cb.set_label("Total Stars", fontsize=11)
ax.set_xlabel("Total Stars", fontsize=12)
ax.set_ylabel("Total Forks", fontsize=12)
ax.set_title("Stars vs. Forks Scatter Plot", fontsize=15, fontweight="bold")
ax.grid(alpha=0.3)
ax.text(0.02, 0.97, f"Pearson r = {corr:.3f}   n = {len(df)}",
        transform=ax.transAxes, ha="left", va="top", fontsize=10.5,
        bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                  edgecolor="#BBBBBB", alpha=0.9))
plt.tight_layout()
save_fig(fig, F_NAMES["4-5"])
print(f"Fig 4.5 Star-Fork Pearson r = {corr:.3f}, n = {len(df)}")


# ---------------------------------------------------------------------------
# 10. Fig 4.6: line - project count per star range
# ---------------------------------------------------------------------------
BINS = [0, 10000, 20000, 30000, 50000, 100000, 200000, 1000000]
LABELS = ["0-10k", "10-20k", "20-30k", "30-50k", "50-100k", "100-200k", "200k+"]
star_bin = pd.cut(df_repo["stars"], bins=BINS, labels=LABELS, right=False)
bin_counts = star_bin.value_counts().sort_index()

fig, ax = plt.subplots(figsize=(11, 6.5), dpi=DPI)
ax.plot(range(len(bin_counts)), bin_counts.values, marker="o",
        markersize=8, linewidth=2.2, color="#4472C4",
        markerfacecolor="#FF6B6B", markeredgecolor="#8B0000")
for i, count in enumerate(bin_counts.values):
    ax.text(i, count + bin_counts.values.max() * 0.025, str(int(count)),
            ha="center", va="bottom", fontsize=10.5, fontweight="bold")
ax.set_xticks(range(len(bin_counts)))
ax.set_xticklabels([str(x) for x in bin_counts.index], rotation=30, fontsize=10)
ax.set_xlabel("Total Stars Range", fontsize=12)
ax.set_ylabel("Projects (unique repositories)", fontsize=12)
ax.set_title("Project Count by Star Range", fontsize=15, fontweight="bold")
ax.set_ylim(0, bin_counts.values.max() * 1.18)
ax.grid(alpha=0.3)
plt.tight_layout()
save_fig(fig, F_NAMES["4-6"])
print(f"Fig 4.6 counts: {dict((str(k), int(v)) for k, v in bin_counts.items())}, "
      f"total {int(bin_counts.sum())} projects")


# ---------------------------------------------------------------------------
# 11. Key figures summary
# ---------------------------------------------------------------------------
print("=" * 64)
print("[Fig 4.1] Top 10 unique repositories by stars:")
for i, (_, row) in enumerate(top10.iterrows(), 1):
    print(f"  {i:2d}. {row['repo_full_name']:<38} stars={int(row['stars']):>7} "
          f"forks={int(row['forks']):>6} lang={row['language']}")
print("[Fig 4.2] Record count and share by language:")
for key, value in lang_counts.items():
    print(f"  {key:<12} {int(value):>3} rows  {lang_pct[key]:>5.2f}%")
print("[Fig 4.3] Mean new stars by language x window:")
print(pivot.round(1).to_string())
print("[Fig 4.4] Top 10 words:", word_freq.most_common(10))
print("[Fig 4.5] Pearson r =", round(corr, 3),
      "; stars range", int(df["stars"].min()), "~", int(df["stars"].max()),
      "; forks range", int(df["forks"].min()), "~", int(df["forks"].max()))
print("[Fig 4.6] Projects per bin:",
      {str(k): int(v) for k, v in bin_counts.items()})
print("=" * 64)


# ---------------------------------------------------------------------------
# 12. Self-check: existence / size > 10KB / non-blank
# ---------------------------------------------------------------------------
def check_images():
    print("=" * 64)
    print("Self-check (exists / >10KB / non-blank)")
    all_ok = True
    for name in EXPECTED:
        path = os.path.join(OUT_DIR, name)
        exists = os.path.isfile(path)
        kb = os.path.getsize(path) / 1024 if exists else 0
        non_blank, detail = False, ""
        if exists:
            image = Image.open(path).convert("RGB")
            stat = ImageStat.Stat(image)
            std = sum(stat.stddev) / 3
            spread = max(stat.extrema[i][1] - stat.extrema[i][0] for i in range(3))
            non_blank = (std > 3.0) and (spread > 30)
            detail = f"std={std:.1f} spread={int(spread)} size={image.size}"
        ok = exists and kb > 10 and non_blank
        all_ok = all_ok and ok
        print(f'  [{"OK" if ok else "FAIL"}] {name:<46} '
              f"{kb:>8.1f} KB  exists={exists} >10KB={kb > 10} "
              f"non-blank={non_blank}  {detail}")
    print(f"Total {len(EXPECTED)} images; self-check "
          f"{'all passed' if all_ok else 'failed items exist'}")
    print("=" * 64)
    return all_ok


if __name__ == "__main__":
    if not check_images():
        raise SystemExit("Self-check failed; see the items above")
