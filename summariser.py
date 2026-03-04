import os
import re
import requests
from pathlib import Path


IGNORED_PATTERNS = [
    r"node_modules/",
    r"\.git/",
    r"__pycache__/",
    r"\.lock$",
    r"package-lock\.json$",
    r"yarn\.lock$",
    r"\.(png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot|mp4|mp3|zip|tar|gz|bin|exe|pdf)$",
    r"dist/",
    r"build/",
    r"\.min\.js$",
    r"\.map$",
]


def parse_github_url(url: str) -> tuple[str, str]:
    """Extract owner and repo name from a GitHub URL."""
    match = re.match(r"https?://github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$", url)
    if not match:
        raise ValueError(f"Invalid GitHub URL: {url}")
    return match.group(1), match.group(2)


def fetch_repo_tree(owner: str, repo: str, token: str | None = None) -> list[dict]:
    """Fetch the full file tree of a repo using GitHub API."""
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    # Get default branch
    repo_info = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}",
        headers=headers,
        timeout=10,
    )
    repo_info.raise_for_status()
    default_branch = repo_info.json()["default_branch"]

    # Get full tree recursively
    tree_resp = requests.get(
        f"https://api.github.com/repos/{owner}/{repo}/git/trees/{default_branch}?recursive=1",
        headers=headers,
        timeout=30,
    )
    tree_resp.raise_for_status()
    return tree_resp.json().get("tree", [])


def filter_files(tree: list[dict]) -> list[dict]:
    """Keep only relevant text files, skip binaries/generated/noise."""
    result = []
    for item in tree:
        if item["type"] != "blob":
            continue
        path = item["path"]
        if any(re.search(pat, path) for pat in IGNORED_PATTERNS):
            continue
        result.append(item)
    return result


def fetch_file_content(owner: str, repo: str, path: str, token: str | None = None) -> str | None:
    """Fetch raw content of a single file."""
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    url = f"https://raw.githubusercontent.com/{owner}/{repo}/HEAD/{path}"
    resp = requests.get(url, headers=headers, timeout=10)
    if resp.status_code != 200:
        return None
    try:
        return resp.text
    except Exception:
        return None


def build_context(owner: str, repo: str, files: list[dict], token: str | None = None, max_chars: int = 60_000) -> str:
    """Concatenate file contents into a single context string, respecting a char budget."""
    parts = []
    total = 0
    for f in files:
        content = fetch_file_content(owner, repo, f["path"], token)
        if content is None:
            continue
        snippet = f"### {f['path']}\n{content}\n"
        if total + len(snippet) > max_chars:
            break
        parts.append(snippet)
        total += len(snippet)
    return "\n".join(parts)


def call_llm(context: str) -> dict:
    """Send context to LLM and get structured summary. TODO: implement."""
    raise NotImplementedError("LLM call not implemented yet")


def summarize(github_url: str) -> dict:
    """Main entry point: URL -> summary dict."""
    token = os.environ.get("GITHUB_TOKEN")

    owner, repo = parse_github_url(github_url)
    tree = fetch_repo_tree(owner, repo, token)
    files = filter_files(tree)
    context = build_context(owner, repo, files, token)
    result = call_llm(context)
    return result


if __name__ == "__main__":
    url = "https://github.com/psf/requests"
    print(f"Testing with: {url}\n")

    owner, repo = parse_github_url(url)
    print(f"Parsed: owner={owner}, repo={repo}")

    tree = fetch_repo_tree(owner, repo)
    print(f"Total files in tree: {len(tree)}")

    files = filter_files(tree)
    print(f"After filtering: {len(files)} files")

    context = build_context(owner, repo, files, max_chars=5_000)
    print(f"Context length: {len(context)} chars")
    print("\n--- Context preview (first 500 chars) ---")
    print(context[:500])
