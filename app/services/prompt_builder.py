from app.utils.outline import extract_outline
from app.utils.text import normalize_whitespace
from app.utils.tokens import count_tokens, truncate_to_tokens

# README/docs: head only — description is always at the top
_README_TOKEN_CAP = 1_000
# Configs: head only — name, deps, scripts are always at the top
_CONFIG_TOKEN_CAP = 2_000
# Code: outline extraction + safety cap
_CODE_TOKEN_CAP = 3_000

_DOC_EXTS = {".md", ".rst", ".txt"}
_CONFIG_EXTS = {".toml", ".json", ".yaml", ".yml", ".cfg", ".ini", ".conf"}


_STRUCTURE_TOKEN_CAP = 500

# Source directories worth showing at full depth
_DEEP_DIRS = {
    "src/", "app/", "lib/", "cmd/", "internal/", "pkg/",
    "packages/", "crates/", "sources/", "core/", "modules/",
}


def build_compact_structure(tree_paths: list[str]) -> str:
    """
    Hybrid structure:
    - Source dirs (src/, lib/, cmd/, etc.) — full depth
    - Everything else — top-2 levels only
    Falls back to top-1 if still too large.
    """
    dirs: set[str] = set()
    for p in tree_paths:
        parts = p.split("/")
        if len(parts) == 1:
            continue  # root-level file, skip
        root = parts[0].lower() + "/"
        if root in _DEEP_DIRS:
            # full depth for source dirs
            for i in range(1, len(parts)):
                dirs.add("/".join(parts[:i]) + "/")
        else:
            # top-2 for everything else
            dirs.add(parts[0] + "/")
            if len(parts) > 2:
                dirs.add(parts[0] + "/" + parts[1] + "/")

    result = "\n".join(sorted(dirs))
    if count_tokens(result) <= _STRUCTURE_TOKEN_CAP:
        return result

    # fallback: top-1 only
    top1 = "\n".join(sorted({p.split("/")[0] + "/" for p in tree_paths if "/" in p}))
    return truncate_to_tokens(top1, _STRUCTURE_TOKEN_CAP)


def _prepare_file(path: str, content: str) -> str:
    """Condense a file's content based on its type."""
    content = normalize_whitespace(content)
    ext = "." + path.lower().rsplit(".", 1)[-1] if "." in path else ""

    if ext in _DOC_EXTS:
        return truncate_to_tokens(content, _README_TOKEN_CAP)

    if ext in _CONFIG_EXTS:
        # configs: head only — deps and metadata are always at the top
        return truncate_to_tokens(content, _CONFIG_TOKEN_CAP)

    # code: outline (imports + signatures), then safety cap
    content = extract_outline(path, content)
    return truncate_to_tokens(content, _CODE_TOKEN_CAP)


def build_prompt(
    repo_url: str,
    description: str,
    structure: str,
    files: dict[str, str],
    max_tokens_total: int,
) -> str:
    lines: list[str] = []
    lines.append(f"Repository: {repo_url}")
    if description:
        lines.append(f"Description (from GitHub): {description}")
    lines.append(f"\nDirectory structure:\n{structure}\n")
    lines.append("Selected source files:\n")

    instructions = (
        "\nTask: analyze the repository above and return ONLY valid JSON with these keys:\n"
        '  "summary": one paragraph describing what the project does and who it is for,\n'
        '  "structure": one paragraph describing how the code is organized,\n'
        '  "technologies": array of up to 10 key runtime libraries and frameworks\n'
        "    (only runtime/core deps — e.g. urllib3, certifi, fastapi. NOT build tools, NOT the repo itself).\n"
        "No markdown fences, no explanation outside the JSON."
    )

    static = "\n".join(lines) + instructions
    budget = max_tokens_total - count_tokens(static)

    file_blocks: list[str] = []
    for path, content in files.items():
        snippet = _prepare_file(path, content)
        block = f"--- {path} ---\n{snippet}\n"
        block_tokens = count_tokens(block)
        if block_tokens > budget:
            continue  # skip, try next file (smaller one might still fit)
        file_blocks.append(block)
        budget -= block_tokens

    lines.extend(file_blocks)
    lines.append(instructions)
    return "\n".join(lines)
