"""Quick test runner — no web server needed.

Usage:
    python run.py
    python run.py https://github.com/psf/requests
"""
import json
import sys

from app.core.logging import configure_logging
from app.services.summarizer import summarize_repo

configure_logging(debug=True)

url = sys.argv[1] if len(sys.argv) > 1 else "https://github.com/psf/requests"
print(f"\n=== Summarizing: {url} ===\n")

result = summarize_repo(url)
print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))
