from app.utils.outline import extract_outline
from app.utils.text import normalize_whitespace
from app.utils.tokens import count_tokens, truncate_to_tokens

# README/docs: only the first N tokens matter (description is always at the top)
_README_TOKEN_CAP = 1_000
# Safety cap for any single file after outline extraction
_FILE_TOKEN_CAP = 3_000

_DOC_EXTS = {".md", ".rst", ".txt"}


def build_compact_structure(tree_paths: list[str]) -> str:
    """Produce a compact directory tree string (top 2 levels)."""
    entries: set[str] = set()
    for p in tree_paths:
        parts = p.split("/")
        entries.add(parts[0] if len(parts) == 1 else parts[0] + "/")
        if len(parts) >= 2:
            entries.add(parts[0] + "/" + parts[1] + ("/" if len(parts) > 2 else ""))
    return "\n".join(sorted(entries))


def _prepare_file(path: str, content: str) -> str:
    """Condense a file's content based on its type."""
    content = normalize_whitespace(content)
    ext = "." + path.lower().rsplit(".", 1)[-1] if "." in path else ""

    if ext in _DOC_EXTS:
        # README and docs: head only — description is always at the top
        return truncate_to_tokens(content, _README_TOKEN_CAP)

    # Code and configs: outline extraction, then safety cap
    content = extract_outline(path, content)
    return truncate_to_tokens(content, _FILE_TOKEN_CAP)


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
        '  "extra_technologies": array of libraries, frameworks, and tools found in the code\n'
        "    (e.g. from imports, pyproject.toml, package.json — NOT programming languages, NOT vague words).\n"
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
