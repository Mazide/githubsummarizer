from urllib.parse import urlparse


def parse_github_repo(url: str) -> tuple[str, str]:
    """
    Accepts:
      https://github.com/owner/repo
      https://github.com/owner/repo.git
      https://github.com/owner/repo/
    Returns: (owner, repo)
    """
    u = urlparse(url)
    if u.netloc.lower() not in ("github.com", "www.github.com"):
        raise ValueError("Only github.com URLs are supported")

    parts = [p for p in u.path.split("/") if p]
    if len(parts) < 2:
        raise ValueError("Invalid GitHub repo URL — expected /owner/repo")

    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    return owner, repo
