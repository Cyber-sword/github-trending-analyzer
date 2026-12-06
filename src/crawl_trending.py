# -*- coding: utf-8 -*-
"""
GitHub Trending crawler - verified, runnable script.

Target site : https://github.com/trending
Purpose     : collect metadata of trending repositories across languages and
              time windows for later cleaning and visualization.

Stack       : requests + lxml + csv
Run         : python src/crawl_trending.py
Output      : data/repos_raw.csv (utf-8-sig, Excel friendly)

Dimensions:
  - Language   : Python / JavaScript / Java / Go / Rust / TypeScript / C++ / ...
  - Window     : daily / weekly / monthly
  - Metrics    : rank, total stars, total forks, new stars, language, description
"""
import csv
import os
import re
import time
from collections import Counter

import requests
from lxml import etree

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8",
}
BASE = "https://github.com/trending/{lang}?since={since}"

LANGS = [
    ("python", "Python"), ("javascript", "JavaScript"), ("java", "Java"),
    ("go", "Go"), ("rust", "Rust"), ("typescript", "TypeScript"),
    ("c%2B%2B", "C++"), ("c", "C"), ("php", "PHP"), ("shell", "Shell"),
    ("html", "HTML"), ("css", "CSS"), ("kotlin", "Kotlin"),
    ("swift", "Swift"), ("ruby", "Ruby"),
]
SINCES = [("daily", "Daily"), ("weekly", "Weekly"), ("monthly", "Monthly")]

FIELDS = ["board_language", "time_window", "board", "rank", "repo_full_name",
          "owner", "repo_name", "description", "language", "stars", "forks",
          "period_stars", "repo_url"]


def parse_int(text):
    """Convert '73,001' / '4,355 stars this week' into an integer, or None."""
    if not text:
        return None
    match = re.search(r"\d[\d,]*", str(text))
    return int(match.group().replace(",", "")) if match else None


def fetch(session, url, retries=3):
    """GET a page with retry/backoff; return HTML text or None."""
    for i in range(retries):
        try:
            response = session.get(url, headers=HEADERS, timeout=20)
            if response.status_code == 200 and len(response.content) > 10000:
                return response.text
            print("  [warn] HTTP %s, retry %d/%d" % (response.status_code, i + 1, retries))
            if response.status_code == 429:
                time.sleep(6)
        except Exception as exc:
            print("  [warn] %s, retry %d/%d" % (type(exc).__name__, i + 1, retries))
        time.sleep(1.5 + i)
    return None


def parse_page(html, lang_name, since_name, board):
    """Extract one trending page into a list of CSV rows."""
    tree = etree.HTML(html)
    articles = tree.xpath('//article[contains(@class,"Box-row")]')
    rows = []
    for rank, article in enumerate(articles, 1):
        hrefs = article.xpath("./h2/a/@href")
        repo_full = article.xpath("normalize-space(string(./h2/a))")
        desc = article.xpath("normalize-space(string(./p))")
        language = article.xpath(
            'normalize-space(string(.//span[@itemprop="programmingLanguage"]))')
        stars = article.xpath(
            'normalize-space(string(.//a[contains(@href,"stargazers")]))')
        forks = article.xpath(
            'normalize-space(string(.//a[contains(@href,"forks")]))')
        period = article.xpath(
            'normalize-space(string(.//span[contains(@class,"float-sm-right")]))')

        owner, _, project = repo_full.partition("/")
        owner, project = owner.strip(), project.strip()
        link = "https://github.com" + hrefs[0] if hrefs else ""
        rows.append([
            lang_name, since_name, board, rank,
            "%s/%s" % (owner, project), owner, project,
            desc, language,
            parse_int(stars) if parse_int(stars) is not None else "",
            parse_int(forks) if parse_int(forks) is not None else "",
            parse_int(period) if parse_int(period) is not None else "",
            link,
        ])
    return rows


def main():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(root, "data", "repos_raw.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    session = requests.Session()
    all_rows = []

    for lang_slug, lang_name in LANGS:
        for since_key, since_name in SINCES:
            board = "%s-%s" % (lang_name, since_name)
            url = BASE.format(lang=lang_slug, since=since_key)
            html = fetch(session, url)
            if not html:
                print("[FAIL] %s" % board)
                continue
            rows = parse_page(html, lang_name, since_name, board)
            print("[OK] %-20s %2d rows" % (board, len(rows)))
            all_rows.extend(rows)
            time.sleep(0.5)

    # Deduplicate by (board, repository URL)
    seen, unique = set(), []
    for row in all_rows:
        key = (row[2], row[12])
        if key in seen:
            continue
        seen.add(key)
        unique.append(row)

    with open(out, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDS)
        writer.writerows(unique)

    print("\n===== Crawl verification =====")
    print("CSV output : %s" % out)
    print("Boards requested : %d (%d languages x %d windows)" %
          (len(LANGS) * len(SINCES), len(LANGS), len(SINCES)))
    print("Raw rows : %d / unique rows : %d" % (len(all_rows), len(unique)))
    print("Fields : %d columns" % len(FIELDS))
    print("Language distribution : %s" % dict(Counter(r[0] for r in unique)))
    print("Window distribution : %s" % dict(Counter(r[1] for r in unique)))
    print("Field completeness:")
    for index, name in enumerate(FIELDS):
        filled = sum(1 for r in unique if str(r[index]).strip() != "")
        print("  %-16s %4d/%-4d  %.1f%%" %
              (name, filled, len(unique), 100.0 * filled / len(unique)))
    print("Numeric field summary:")
    for index, name in [(9, "stars"), (10, "forks"), (11, "period_stars")]:
        values = [float(r[index]) for r in unique if str(r[index]).strip() != ""]
        if values:
            print("  %-16s min=%-10.0f max=%-10.0f mean=%.1f" %
                  (name, min(values), max(values), sum(values) / len(values)))
    print("Top 5 by stars:")
    for row in sorted(unique, key=lambda x: float(x[9]) if str(x[9]).strip() else 0,
                      reverse=True)[:5]:
        print("  %-42s %8s stars  %s" % (row[4][:42], row[9], row[0]))
    print("First sample : %s" % (unique[0][:9] if unique else "no data"))


if __name__ == "__main__":
    main()
