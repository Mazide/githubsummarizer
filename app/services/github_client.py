import logging
from dataclasses import dataclass

import requests

log = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"
GITHUB_RAW = "https://raw.githubusercontent.com"


class GitHubAPIError(RuntimeError):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


@dataclass(frozen=True)
class RepoFile:
    path: str
    type: str   # "blob" | "tree"
    size: int | None = None


@dataclass(frozen=True)
class RepoMeta:
    default_branch: str
    description: str
    languages: list[str]   # ordered by bytes desc
    topics: list[str]


class GitHubClient:
    def __init__(self, token: str | None = None, timeout_s: int = 20):
        self.token = token
        self.timeout_s = timeout_s

    def _headers(self) -> dict:
        h = {"Accept": "application/vnd.github+json"}
        if self.token:
            h["Authorization"] = f"Bearer {self.token}"
        return h

    def _get(self, url: str, extra_headers: dict | None = None, **kwargs) -> requests.Response:
        headers = {**self._headers(), **(extra_headers or {})}
        try:
            r = requests.get(url, headers=headers, timeout=self.timeout_s, **kwargs)
        except requests.RequestException as e:
            raise RuntimeError("Failed to reach GitHub API") from e

        if r.status_code == 429:
            raise GitHubAPIError(429, "GitHub API rate limit exceeded — set GITHUB_TOKEN to get 5000 req/h")
        if r.status_code == 403:
            raise GitHubAPIError(403, "Access to this repository is forbidden")
        if r.status_code == 404:
            raise GitHubAPIError(404, "Repository not found or inaccessible")
        r.raise_for_status()
        return r

    def get_meta(self, owner: str, repo: str) -> RepoMeta:
        """Fetch repo info + languages + topics in 3 parallel-ish calls."""
        log.debug("fetching repo meta for %s/%s", owner, repo)

        repo_data = self._get(f"{GITHUB_API}/repos/{owner}/{repo}").json()
        default_branch = repo_data.get("default_branch") or "main"
        description = repo_data.get("description") or ""

        langs_data = self._get(f"{GITHUB_API}/repos/{owner}/{repo}/languages").json()
        # sorted by bytes desc (API already returns in this order, but let's be explicit)
        languages = sorted(langs_data, key=lambda k: langs_data[k], reverse=True)

        topics_data = self._get(
            f"{GITHUB_API}/repos/{owner}/{repo}/topics",
            extra_headers={"Accept": "application/vnd.github.mercy-preview+json"},
        ).json()
        topics = topics_data.get("names", [])

        log.debug("branch=%s languages=%s topics=%s", default_branch, languages, topics)
        return RepoMeta(
            default_branch=default_branch,
            description=description,
            languages=languages,
            topics=topics,
        )

    def get_tree(self, owner: str, repo: str, branch: str) -> list[RepoFile]:
        log.debug("fetching tree %s/%s @ %s", owner, repo, branch)
        try:
            data = self._get(
                f"{GITHUB_API}/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
            ).json()
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code in (500, 502):
                log.warning("recursive tree failed (%s) — retrying without recursive", e.response.status_code)
                data = self._get(
                    f"{GITHUB_API}/repos/{owner}/{repo}/git/trees/{branch}"
                ).json()
            else:
                raise

        tree = data.get("tree", [])
        if data.get("truncated"):
            log.warning(
                "GitHub tree is truncated (%d entries shown) — very large repo, proceeding with partial tree",
                len(tree),
            )

        result = [
            RepoFile(path=item["path"], type=item["type"], size=item.get("size"))
            for item in tree
            if item.get("path")
        ]
        log.debug("tree: %d items", len(result))
        return result

    def get_file_text(self, owner: str, repo: str, branch: str, path: str) -> str | None:
        url = f"{GITHUB_RAW}/{owner}/{repo}/{branch}/{path}"
        try:
            r = requests.get(url, headers=self._headers(), timeout=self.timeout_s)
        except requests.RequestException as e:
            raise RuntimeError("Failed to fetch repository files from GitHub") from e

        if r.status_code == 404:
            return None
        if r.status_code == 429:
            raise GitHubAPIError(429, "GitHub API rate limit exceeded — set GITHUB_TOKEN to get 5000 req/h")
        if r.status_code == 403:
            raise GitHubAPIError(403, "Access to this repository is forbidden")
        r.raise_for_status()
        try:
            return r.text
        except Exception:
            return None
