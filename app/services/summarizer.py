import logging

from app.core.settings import settings
from app.models.schemas import SummarizeResponse
from app.services.file_selector import select_files
from app.services.github_client import GitHubClient
from app.services.llm_client import LLMClient, parse_llm_json
from app.services.prompt_builder import build_compact_structure, build_prompt
from app.utils.url import parse_github_repo

log = logging.getLogger(__name__)


def summarize_repo(github_url: str) -> SummarizeResponse:
    owner, repo = parse_github_repo(github_url)
    log.info("summarizing %s/%s", owner, repo)

    gh = GitHubClient(token=settings.github_token)

    # 1. Metadata — languages come straight from GitHub API (accurate, free)
    meta = gh.get_meta(owner, repo)

    # 2. File tree → filter → select best files
    tree = gh.get_tree(owner, repo, meta.default_branch, max_entries=settings.max_tree_entries)
    all_paths = [f.path for f in tree if f.path]
    structure_str = build_compact_structure(all_paths)

    selected_paths = select_files(tree, max_files=settings.max_files)
    log.info("selected %d files for context", len(selected_paths))

    # 3. Fetch file contents
    files_text: dict[str, str] = {}
    for path in selected_paths:
        content = gh.get_file_text(owner, repo, meta.default_branch, path)
        if content:
            files_text[path] = content

    # 4. Build prompt and call LLM (only for summary + structure description)
    prompt = build_prompt(
        repo_url=github_url,
        description=meta.description,
        structure=structure_str,
        files=files_text,
        max_chars_per_file=settings.max_chars_per_file,
        max_chars_total=settings.max_chars_total,
    )
    log.debug("prompt length: %d chars", len(prompt))

    llm = LLMClient(
        api_key=settings.llm_api_key,
        model=settings.llm_model,
        base_url=settings.llm_base_url,
    )
    raw = llm.complete_json(prompt)
    data = parse_llm_json(raw)

    # merge: languages from API + libraries found by LLM, deduplicated, order preserved
    seen: set[str] = set()
    technologies: list[str] = []
    for t in meta.languages + (data.get("extra_technologies") or []):
        t = str(t).strip()
        if t and t.lower() not in seen:
            seen.add(t.lower())
            technologies.append(t)

    return SummarizeResponse(
        summary=data.get("summary", "").strip(),
        technologies=technologies,
        structure=data.get("structure", structure_str).strip(),
    )
