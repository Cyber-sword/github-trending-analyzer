# GitHub Trending 数据分析器

一个端到端、可复现的数据流水线：从 [GitHub Trending](https://github.com/trending) 采集热门开源项目数据，完成数据清洗，并生成 15 张分析图表。项目使用 Python 编写，核心依赖 `requests`、`lxml`、`pandas`、`matplotlib`；`seaborn` 与 `wordcloud` 为可选依赖，缺失时自动降级为纯 `matplotlib` 实现，保证脚本独立可运行。

**语言：** [English](README.md) · [简体中文](README_zh.md)
**许可证：** Apache-2.0

---

## 1. 项目功能

| 阶段 | 脚本 | 产出 |
| --- | --- | --- |
| 1. 爬取 | [`src/crawl_trending.py`](src/crawl_trending.py) | `data/repos_raw.csv` |
| 2. 清洗 | [`src/clean_data.py`](src/clean_data.py) | `data/repos_clean.csv` |
| 3. 可视化 | [`src/plot_analysis.py`](src/plot_analysis.py) | `docs/images/` 下 15 张 PNG |

数据覆盖三个维度：

- **语言维度** —— 15 个语言榜单：Python、JavaScript、Java、Go、Rust、TypeScript、C++、C、PHP、Shell、HTML、CSS、Kotlin、Swift、Ruby。
- **时间维度** —— 日榜、周榜、月榜。
- **指标维度** —— 榜内排名、Star 总数、Fork 总数、本期新增 Star、主要编程语言、项目描述。

仓库内附带的 CSV 快照为 **原始 688 行 → 清洗后 678 行 → 按仓库去重 517 个项目**（采集时点数据），因此无需重新爬取即可离线复现全部图表。

---

## 2. 快速部署

### 环境要求

- Python 3.9 及以上（在 Python 3.13 上测试通过）
- 依赖包：`requests`、`lxml`、`pandas`、`numpy`、`matplotlib`、`pillow`
- 可选：`seaborn`、`wordcloud`（缺失时脚本自动降级）

### 安装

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

### 运行

```bash
# 第一步：爬取 GitHub Trending（需要网络，写入 data/repos_raw.csv）
python src/crawl_trending.py

# 第二步：清洗数据（写入 data/repos_clean.csv，并打印统计信息）
python src/clean_data.py

# 第三步：生成全部 15 张图表到 docs/images/
python src/plot_analysis.py
```

第二、三步可直接离线运行，使用仓库自带的 CSV 数据。

**爬取说明：** 脚本采用礼貌抓取策略（每次请求间隔 0.5 秒，遇到 HTTP 429 会退避重试）。重新运行会覆盖 `data/repos_raw.csv`，图表数值会随新快照变化；如需保留原结果，请先备份 CSV。

---

## 3. 项目结构

```
github-trending-analyzer/
├── src/
│   ├── crawl_trending.py      # GitHub Trending 爬虫
│   ├── clean_data.py          # pandas 清洗与统计
│   └── plot_analysis.py       # 15 张图表生成 + 自检
├── notebooks/
│   ├── data_cleaning.ipynb    # 逐步清洗演示
│   └── visualization.ipynb    # 逐步可视化演示
├── data/
│   ├── repos_raw.csv          # 原始快照（688 行）
│   └── repos_clean.csv        # 清洗快照（678 行）
├── docs/
│   └── images/                # 图表目录（见第 4 节）
├── requirements.txt
├── LICENSE                    # Apache-2.0
├── README.md                  # 英文文档
└── README_zh.md               # 中文文档
```

---

## 4. 图表索引

所有图片按两级目录组织在 [`docs/images/`](docs/images/) 下，点击分类或单张图片即可查看。

| 分类 | 索引 | 图表 |
| --- | --- | --- |
| 原始数据预览 | [01_overview](docs/images/01_overview/) | [2.1](docs/images/01_overview/fig_2_1_raw_data_first.png) · [2.2](docs/images/01_overview/fig_2_2_raw_data_middle.png) · [2.3](docs/images/01_overview/fig_2_3_raw_data_last.png) |
| 清洗过程 | [02_cleaning](docs/images/02_cleaning/) | [3.1](docs/images/02_cleaning/fig_3_1_read_and_dropna.png) · [3.2](docs/images/02_cleaning/fig_3_2_df_info.png) · [3.3](docs/images/02_cleaning/fig_3_3_field_summary.png) · [3.4](docs/images/02_cleaning/fig_3_4_head_tail.png) · [3.5](docs/images/02_cleaning/fig_3_5_top10_by_stars.png) · [3.6](docs/images/02_cleaning/fig_3_6_tail8_by_new_stars.png) |
| 分析图表 | [03_analysis](docs/images/03_analysis/) | [4.1](docs/images/03_analysis/fig_4_1_top10_by_stars.png) · [4.2](docs/images/03_analysis/fig_4_2_language_distribution.png) · [4.3](docs/images/03_analysis/fig_4_3_language_window_heatmap.png) · [4.4](docs/images/03_analysis/fig_4_4_description_wordcloud.png) · [4.5](docs/images/03_analysis/fig_4_5_stars_vs_forks.png) · [4.6](docs/images/03_analysis/fig_4_6_star_range_counts.png) |

示例图 —— Star 总数 Top10 项目：

![Star 总数 Top10 项目](docs/images/03_analysis/fig_4_1_top10_by_stars.png)

---

## 5. 数据字段

`repos_raw.csv` 与 `repos_clean.csv` 结构一致，共 13 列：

| 字段 | 含义 |
| --- | --- |
| `board_language` | 来源语言榜单 |
| `time_window` | `Daily` / `Weekly` / `Monthly` |
| `board` | 榜单组合标签，如 `Python-Daily` |
| `rank` | 榜内排名 |
| `repo_full_name` | `owner/repo` 仓库全名 |
| `owner`、`repo_name` | 仓库所有者与项目名 |
| `description` | 公开的项目描述 |
| `language` | GitHub 标注的主要语言 |
| `stars`、`forks` | Star 总数 / Fork 总数 |
| `period_stars` | 时间窗内新增 Star |
| `repo_url` | 公开的 GitHub 链接 |

---

## 6. 设计说明

- **健壮解析** —— `fetch()` 对请求失败和 HTTP 429 做退避重试；`parse_int()` 安全处理千分位与非数字文本；缺失值写为空单元格，不会导致运行中断。
- **确定性图表** —— 词云固定 `random_state=42`，重复生成结果一致。
- **优雅降级** —— `seaborn`、`wordcloud` 均为可选，缺失时使用等价的 `matplotlib` 实现。
- **内置自检** —— `plot_analysis.py` 在退出前校验 15 张 PNG 是否全部存在、大于 10 KB 且非空白。
- **仅含公开数据** —— 数据集全部来自公开的 GitHub 仓库元信息，不包含任何凭据、个人信息或私有路径。

---

## 7. 许可证

本项目采用 Apache License 2.0，详见 [LICENSE](LICENSE)。
