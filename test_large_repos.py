"""
Stress test: run summarizer on large/popular GitHub repositories.
Results are saved to reports/ as JSON for later comparison.

Usage:
    python test_large_repos.py
    python test_large_repos.py --count 10 --sort stars
    python test_large_repos.py --count 5 --sort size
    python test_large_repos.py --repos https://github.com/owner/repo ...
"""
import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

from app.core.logging import configure_logging
from app.services.summarizer import summarize_repo

configure_logging(debug=False)

REPORTS_DIR = Path(__file__).parent / "reports"


def fetch_top_repos(sort: str = "stars", count: int = 20) -> list[dict]:
    """Fetch top repos from GitHub search API."""
    token = os.getenv("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    query = "stars:>10000" if sort == "stars" else "size:>200000 stars:>1000"
    url = (
        f"https://api.github.com/search/repositories"
        f"?q={query}&sort={sort}&order=desc&per_page={min(count, 50)}"
    )
    r = requests.get(url, headers=headers, timeout=15)
    r.raise_for_status()
    return r.json()["items"][:count]


def repos_from_urls(urls: list[str]) -> list[dict]:
    """Build minimal repo dicts from bare GitHub URLs (no API call)."""
    return [{"html_url": u, "stargazers_count": 0, "size": 0} for u in urls]


def run_tests(repos: list[dict]) -> list[dict]:
    """Run summarizer on each repo, return list of result dicts."""
    results = []
    passed = failed = 0

    for i, repo in enumerate(repos, 1):
        url = repo["html_url"]
        stars = repo["stargazers_count"]
        size_kb = repo["size"]
        print(f"\n[{i}/{len(repos)}] {url} ({stars:,} stars, {size_kb:,} KB)")

        start = time.time()
        record: dict = {"url": url, "stars": stars, "size_kb": size_kb}
        try:
            result = summarize_repo(url)
            elapsed = time.time() - start

            print(f"  OK  {elapsed:.1f}s")
            print(f"  summary:      {result.summary[:100]}...")
            print(f"  technologies: {result.technologies}")
            print(f"  structure:    {result.structure[:80]}...")

            record.update(
                ok=True,
                elapsed=round(elapsed, 2),
                summary=result.summary,
                technologies=result.technologies,
                structure=result.structure,
                error=None,
            )
            passed += 1

        except Exception as e:
            elapsed = time.time() - start
            print(f"  FAIL {elapsed:.1f}s — {type(e).__name__}: {e}")
            record.update(
                ok=False,
                elapsed=round(elapsed, 2),
                summary=None,
                technologies=None,
                structure=None,
                error=f"{type(e).__name__}: {e}",
            )
            failed += 1

        results.append(record)

    print(f"\n{'='*50}")
    print(f"Results: {passed} passed, {failed} failed out of {len(repos)}")
    return results


def save_report(results: list[dict], label: str) -> Path:
    REPORTS_DIR.mkdir(exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = REPORTS_DIR / f"{ts}_{label}.json"

    passed = sum(1 for r in results if r["ok"])
    elapsed_list = [r["elapsed"] for r in results]

    report = {
        "meta": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "label": label,
            "passed": passed,
            "failed": len(results) - passed,
            "total": len(results),
            "total_elapsed": round(sum(elapsed_list), 1),
            "avg_elapsed": round(sum(elapsed_list) / len(elapsed_list), 1) if elapsed_list else 0,
        },
        "results": results,
    }
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"\nReport saved: {path}")
    return path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--sort", choices=["stars", "size"], default="stars")
    parser.add_argument("--repos", nargs="+", metavar="URL",
                        help="test specific repos instead of fetching top N")
    args = parser.parse_args()

    if args.repos:
        repos = repos_from_urls(args.repos)
        label = f"custom_{len(repos)}"
        print(f"Testing {len(repos)} specific repo(s)...")
    else:
        print(f"Fetching top {args.count} repos by {args.sort}...")
        repos = fetch_top_repos(sort=args.sort, count=args.count)
        label = f"{args.sort}_{args.count}"
        print(f"Got {len(repos)} repos:")
        for r in repos:
            print(f"  {r['full_name']} ({r['stargazers_count']:,} stars, {r['size']:,} KB)")

    print("\nStarting tests...")
    results = run_tests(repos)
    save_report(results, label)
