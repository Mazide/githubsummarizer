from app.utils.text import normalize_whitespace, truncate_middle


def build_compact_structure(tree_paths: list[str]) -> str:
    """Produce a compact directory tree string (top 2 levels)."""
    entries: set[str] = set()
    for p in tree_paths:
        parts = p.split("/")
        entries.add(parts[0] if len(parts) == 1 else parts[0] + "/")
        if len(parts) >= 2:
            entries.add(parts[0] + "/" + parts[1] + ("/" if len(parts) > 2 else ""))
    return "\n".join(sorted(entries))


def build_prompt(
    repo_url: str,
    description: str,
    structure: str,
    files: dict[str, str],
    max_chars_per_file: int,
    max_chars_total: int,
) -> str:
    lines: list[str] = []
    lines.append(f"Repository: {repo_url}")
    if description:
        lines.append(f"Description (from GitHub): {description}")
    lines.append(f"\nDirectory structure:\n{structure}\n")
    lines.append("Selected source files:\n")

    budget = max_chars_total
    for path, content in files.items():
        content = normalize_whitespace(content)
        snippet = truncate_middle(content, max_chars_per_file)
        block = f"--- {path} ---\n{snippet}\n"
        if budget - len(block) < 0:
            break
        lines.append(block)
        budget -= len(block)

    lines.append(
        "\nTask: analyze the repository above and return ONLY valid JSON with these keys:\n"
        '  "summary": one paragraph describing what the project does and who it is for,\n'
        '  "structure": one paragraph describing how the code is organized,\n'
        '  "extra_technologies": array of libraries, frameworks, and tools found in the code\n'
        "    (e.g. from imports, pyproject.toml, package.json — NOT programming languages, NOT vague words).\n"
        "No markdown fences, no explanation outside the JSON."
    )
    return "\n".join(lines)
