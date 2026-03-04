from app.services.github_client import RepoFile
from app.utils.text import is_binary_path

IGNORE_DIR_PREFIXES = (
    "node_modules/", "dist/", "build/", "target/", ".venv/", "venv/",
    ".git/", "__pycache__/", ".next/", ".cache/", "coverage/", ".eggs/",
    "vendor/",
)

# High-value files (higher score = fetched first)
PRIORITY = {
    # READMEs
    "readme.md": 1000, "readme.rst": 990, "readme.txt": 980,
    # Manifests
    "pyproject.toml": 700, "requirements.txt": 680, "setup.py": 660, "setup.cfg": 650,
    "package.json": 700, "go.mod": 700, "cargo.toml": 700, "pom.xml": 700,
    "build.gradle": 680, "gemfile": 680, "composer.json": 680,
    # Entrypoints
    "main.py": 500, "app.py": 490, "server.py": 480, "wsgi.py": 470, "asgi.py": 470,
    "main.go": 500, "main.ts": 490, "index.ts": 480, "index.js": 470,
    # Config / CI
    "dockerfile": 400, "docker-compose.yml": 390, "docker-compose.yaml": 390,
    "makefile": 350, ".env.example": 300,
}

# Files where only one instance makes sense (root-level wins)
_ONE_PER_REPO = {"makefile", "dockerfile", "docker-compose.yml", "docker-compose.yaml",
                 "readme.md", "readme.rst", "readme.txt"}

SOURCE_DIR_BONUS = {"src/", "app/", "cmd/", "internal/", "lib/", "core/"}


def _ignored(path: str) -> bool:
    lower = path.lower()
    return lower.startswith(IGNORE_DIR_PREFIXES) or is_binary_path(lower)


def _score(f: RepoFile) -> int:
    path = f.path
    base = path.split("/")[-1].lower()
    score = PRIORITY.get(base, 0)

    # source directory bonus
    for prefix in SOURCE_DIR_BONUS:
        if path.lower().startswith(prefix):
            score += 40
            break

    # prefer shallower paths
    depth = path.count("/")
    score += max(0, 20 - depth * 4)

    return score


def select_files(tree: list[RepoFile], max_files: int) -> list[str]:
    candidates = [f for f in tree if f.type == "blob" and f.path and not _ignored(f.path)]
    candidates.sort(key=lambda f: (-_score(f), len(f.path)))

    seen_one_per_repo: set[str] = set()
    result: list[str] = []
    for f in candidates:
        base = f.path.split("/")[-1].lower()
        if base in _ONE_PER_REPO:
            if base in seen_one_per_repo:
                continue
            seen_one_per_repo.add(base)
        result.append(f.path)
        if len(result) >= max_files:
            break
    return result
