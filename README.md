# GitHub Trending Analyzer

An end-to-end, reproducible data pipeline that collects trending repositories from
[GitHub Trending](https://github.com/trending), cleans the raw data, and produces
15 analytical charts. Written in Python with `requests`, `lxml`, `pandas` and
`matplotlib`; optional `seaborn` and `wordcloud` are used when available, with
built-in fallbacks so the project runs anywhere.

**Language:** [English](README.md) · [简体中文](README_zh.md)
**License:** Apache-2.0

---

## 1. What this project does

| Stage | Script | Output |
| --- | --- | --- |
| 1. Crawl | [`src/crawl_trending.py`](src/crawl_trending.py) | `data/repos_raw.csv` |
| 2. Clean | [`src/clean_data.py`](src/clean_data.py) | `data/repos_clean.csv` |
| 3. Visualize | [`src/plot_analysis.py`](src/plot_analysis.py) | 15 PNG files in `docs/images/` |

The pipeline covers three dimensions:

- **Languages** – 15 boards: Python, JavaScript, Java, Go, Rust, TypeScript, C++, C, PHP, Shell, HTML, CSS, Kotlin, Swift, Ruby.
- **Time windows** – daily, weekly and monthly charts.
- **Metrics** – rank, total stars, total forks, new stars in the period, primary language and description.

The committed CSV snapshots contain **688 raw rows → 678 cleaned rows → 517 unique repositories** (as captured on the crawl date), so the whole analysis can be reproduced offline without re-crawling.

---

## 2. Quick start

### Requirements

- Python 3.9 or newer (tested on Python 3.13)
- Packages: `requests`, `lxml`, `pandas`, `numpy`, `matplotlib`, `pillow`
- Optional: `seaborn`, `wordcloud` (the code falls back to pure `matplotlib` if missing)

### Install

```bash
git clone https://github.com/<your-account>/github-trending-analyzer.git
cd github-trending-analyzer
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
pip install -r requirements.txt
```

### Run

```bash
# Step 1 - crawl GitHub Trending (network required; writes data/repos_raw.csv)
python src/crawl_trending.py

# Step 2 - clean the data (writes data/repos_clean.csv and prints statistics)
python src/clean_data.py

# Step 3 - generate all 15 charts into docs/images/
python src/plot_analysis.py
```

Steps 2 and 3 work fully offline with the CSV files already included in this repository.

**Note on crawling:** the script respects polite delays (0.5 s between pages, with retry/backoff on HTTP 429). Re-running it overwrites `data/repos_raw.csv` with a fresh snapshot, so chart numbers will differ from the committed examples. Keep a copy of the CSV if you want to preserve the original results.

---

## 3. Project structure

```
github-trending-analyzer/
├── src/
│   ├── crawl_trending.py      # GitHub Trending crawler
│   ├── clean_data.py          # pandas cleaning + statistics
│   └── plot_analysis.py       # 15-chart generator with self-check
├── notebooks/
│   ├── data_cleaning.ipynb    # step-by-step cleaning notebook
│   └── visualization.ipynb    # step-by-step charting notebook
├── data/
│   ├── repos_raw.csv          # raw crawl snapshot (688 rows)
│   └── repos_clean.csv        # cleaned snapshot (678 rows)
├── docs/
│   └── images/                # chart gallery (see section 4)
├── requirements.txt
├── LICENSE                    # Apache-2.0
├── README.md                  # English documentation
└── README_zh.md               # Chinese documentation
```

---

## 4. Chart gallery

All figures are served from a two-level index under [`docs/images/`](docs/images/).
Click a category or an individual figure to view it.

| Category | Index | Figures |
| --- | --- | --- |
| Raw data preview | [01_overview](docs/images/01_overview/) | [2.1](docs/images/01_overview/fig_2_1_raw_data_first.png) · [2.2](docs/images/01_overview/fig_2_2_raw_data_middle.png) · [2.3](docs/images/01_overview/fig_2_3_raw_data_last.png) |
| Cleaning process | [02_cleaning](docs/images/02_cleaning/) | [3.1](docs/images/02_cleaning/fig_3_1_read_and_dropna.png) · [3.2](docs/images/02_cleaning/fig_3_2_df_info.png) · [3.3](docs/images/02_cleaning/fig_3_3_field_summary.png) · [3.4](docs/images/02_cleaning/fig_3_4_head_tail.png) · [3.5](docs/images/02_cleaning/fig_3_5_top10_by_stars.png) · [3.6](docs/images/02_cleaning/fig_3_6_tail8_by_new_stars.png) |
| Analysis | [03_analysis](docs/images/03_analysis/) | [4.1](docs/images/03_analysis/fig_4_1_top10_by_stars.png) · [4.2](docs/images/03_analysis/fig_4_2_language_distribution.png) · [4.3](docs/images/03_analysis/fig_4_3_language_window_heatmap.png) · [4.4](docs/images/03_analysis/fig_4_4_description_wordcloud.png) · [4.5](docs/images/03_analysis/fig_4_5_stars_vs_forks.png) · [4.6](docs/images/03_analysis/fig_4_6_star_range_counts.png) |

Embedded example — Top 10 projects by total stars:

![Top 10 repositories by total stars](docs/images/03_analysis/fig_4_1_top10_by_stars.png)

---

## 5. Data schema

`repos_raw.csv` / `repos_clean.csv` share the same 13 columns:

| Column | Meaning |
| --- | --- |
| `board_language` | Language board the entry came from |
| `time_window` | `Daily`, `Weekly` or `Monthly` |
| `board` | Combined board label, e.g. `Python-Daily` |
| `rank` | Position within that board |
| `repo_full_name` | `owner/repo` |
| `owner`, `repo_name` | Repository owner and name |
| `description` | Public repository description |
| `language` | Primary language reported by GitHub |
| `stars`, `forks` | Total stars / forks |
| `period_stars` | Stars gained in the time window |
| `repo_url` | Public GitHub URL |

---

## 6. Design notes

- **Robust parsing** – `fetch()` retries with backoff on failures and HTTP 429; `parse_int()` safely handles commas and non-numeric text; missing values become empty cells rather than crashing the run.
- **Deterministic charts** – the word cloud uses `random_state=42`, so regenerated figures are stable.
- **Graceful degradation** – `seaborn` and `wordcloud` are optional; equivalent `matplotlib` implementations keep the script standalone.
- **Built-in self-check** – `plot_analysis.py` verifies that all 15 PNGs exist, exceed 10 KB and are non-blank before exiting.
- **Public data only** – the dataset consists solely of public GitHub repository metadata; no credentials, personal data or private paths are stored in this repository.

---

## 7. License

Distributed under the Apache License 2.0. See [LICENSE](LICENSE).
