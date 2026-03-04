import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.core.settings import settings
from app.models.schemas import SummarizeResponse
from app.services.file_selector import select_files
from app.services.github_client import GitHubClient
from app.services.llm_client import LLMClient, parse_llm_json
from app.services.prompt_builder import build_compact_structure, build_prompt
from app.utils.tokens import count_tokens
from app.utils.url import parse_github_repo

log = logging.getLogger(__name__)

# Languages from GitHub API that aren't useful as "technologies"
_LANG_NOISE = {"makefile", "shell", "batchfile", "powershell", "cmake", "m4"}

# Terms that LLM sometimes returns but aren't real technologies
_TECH_NOISE = {
    "requests", "pyproject.toml", "setup.py", "setup.cfg", "build", "n/a", "none",
    # Python stdlib modules
    "os", "sys", "re", "io", "json", "csv", "math", "time", "logging", "typing",
    "datetime", "pathlib", "collections", "itertools", "functools", "subprocess",
    "threading", "multiprocessing", "argparse", "unittest", "hashlib", "base64",
    "urllib", "http", "socket", "ssl", "struct", "copy", "random", "string",
}

_MAX_TECHNOLOGIES = 20


def summarize_repo(github_url: str) -> SummarizeResponse:
    owner, repo = parse_github_repo(github_url)
    log.info("=== summarizing %s/%s ===", owner, repo)

    gh = GitHubClient(token=settings.github_token)

    # 1. Metadata
    meta = gh.get_meta(owner, repo)
    log.info("languages: %s", meta.languages)

    # 2. File tree → select
    tree = gh.get_tree(owner, repo, meta.default_branch)
    all_paths = [f.path for f in tree if f.path]
    structure_str = build_compact_structure(all_paths)

    selected_paths = select_files(tree, max_files=settings.max_files)
    log.info("selected files (%d):", len(selected_paths))
    for p in selected_paths:
        log.info("  %s", p)

    # 3. Fetch file contents in parallel.
    #
    # I considered batching via GitHub GraphQL API (fetch N files in one request)
    # to minimize the number of HTTP calls. However, since I don't know upfront
    # exactly how many files will fit the token budget, I'd still need to over-fetch.
    # For now, parallel requests with a thread pool give most of the latency benefit
    # with much simpler code. GraphQL batching is a worthwhile future optimization.
    files_text: dict[str, str] = {}

    def _fetch(path: str) -> tuple[str, str | None]:
        return path, gh.get_file_text(owner, repo, meta.default_branch, path)

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(_fetch, p): p for p in selected_paths}
        for future in as_completed(futures):
            path, content = future.result()
            if content:
                files_text[path] = content

    # restore priority order (as_completed gives arbitrary order)
    files_text = {p: files_text[p] for p in selected_paths if p in files_text}

    # 4. Build prompt
    prompt = build_prompt(
        repo_url=github_url,
        description=meta.description,
        structure=structure_str,
        files=files_text,
        max_tokens_total=settings.max_tokens_total,
    )
    prompt_tokens = count_tokens(prompt)
    log.info("prompt: %d tokens / %d chars", prompt_tokens, len(prompt))
    log.debug("--- prompt sent to LLM ---\n%s\n--- end prompt ---", prompt)

    # 5. Call LLM
    llm = LLMClient(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
    )
    raw = llm.complete_json(prompt)
    log.info("--- raw LLM response ---\n%s\n--- end response ---", raw)
    data = parse_llm_json(raw)

    # 6. Merge technologies: languages (filtered) + LLM extras (filtered)
    seen: set[str] = set()
    technologies: list[str] = []
    languages = [l for l in meta.languages if l.lower() not in _LANG_NOISE]
    extras = [t for t in (data.get("technologies") or []) if t.lower() not in _TECH_NOISE]

    for t in languages + extras:
        t = str(t).strip()
        tl = t.lower()
        if not t:
            continue
        # skip exact duplicates and versioned variants ("Python 3" when "python" already present)
        if tl in seen or any(tl.startswith(s + " ") or tl.startswith(s + "/") for s in seen):
            continue
        seen.add(tl)
        technologies.append(t)
        if len(technologies) >= _MAX_TECHNOLOGIES:
            break

    log.info("technologies: %s", technologies)

    return SummarizeResponse(
        summary=data.get("summary", "").strip(),
        technologies=technologies,
        structure=data.get("structure", structure_str).strip(),
    )
