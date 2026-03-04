"""
Stress test: run summarizer on large/popular GitHub repositories.
Usage:
    python test_large_repos.py
    python test_large_repos.py --count 10 --sort stars
    python test_large_repos.py --count 5 --sort size
"""
import argparse
import json
import os
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv()

from app.core.logging import configure_logging
from app.services.summarizer import summarize_repo

configure_logging(debug=False)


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


def run_tests(repos: list[dict]) -> None:
    passed = failed = 0

    for i, repo in enumerate(repos, 1):
        url = repo["html_url"]
        stars = repo["stargazers_count"]
        size_kb = repo["size"]
        print(f"\n[{i}/{len(repos)}] {url} ({stars:,} stars, {size_kb:,} KB)")

        start = time.time()
        try:
            result = summarize_repo(url)
            elapsed = time.time() - start

            print(f"  OK  {elapsed:.1f}s")
            print(f"  summary:      {result.summary[:100]}...")
            print(f"  technologies: {result.technologies}")
            print(f"  structure:    {result.structure[:80]}...")
            passed += 1

        except Exception as e:
            elapsed = time.time() - start
            print(f"  FAIL {elapsed:.1f}s — {type(e).__name__}: {e}")
            failed += 1

    print(f"\n{'='*50}")
    print(f"Results: {passed} passed, {failed} failed out of {len(repos)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--sort", choices=["stars", "size"], default="stars")
    args = parser.parse_args()

    print(f"Fetching top {args.count} repos by {args.sort}...")
    repos = fetch_top_repos(sort=args.sort, count=args.count)
    print(f"Got {len(repos)} repos:")
    for r in repos:
        print(f"  {r['full_name']} ({r['stargazers_count']:,} stars, {r['size']:,} KB)")

    print("\nStarting tests...")
    run_tests(repos)
