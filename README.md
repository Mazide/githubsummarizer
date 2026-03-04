# GitHub Repo Summarizer

A service that accepts a GitHub repository URL and returns a human-readable project summary, technology stack, and code structure description. Uses the GitHub API for metadata extraction and an LLM for text generation.

## How it works

1. Fetches repository metadata (languages, topics) from the GitHub API
2. Downloads the file tree, filters out binaries and noise (node_modules, lock files, etc.)
3. Selects the most informative files (README, manifests, entrypoints) by priority score
4. Sends the context to an LLM to generate `summary` and `structure`
5. Merges languages from the GitHub API with libraries discovered by the LLM into `technologies`

## Installation

```bash
git clone <repo-url>
cd githubsummarizer

python3 -m venv .venv
source .venv/bin/activate

pip install -e .
```

## Configuration

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

```env
GITHUB_TOKEN=github_pat_...      # optional, but without it you get 60 req/h instead of 5000
NEBIUS_API_KEY=v1...             # or LLM_API_KEY for other providers
LLM_MODEL=Qwen/Qwen3-30B-A3B-Instruct-2507
LLM_BASE_URL=https://api.tokenfactory.nebius.com/v1
```

Environment variables exported in `~/.zshrc` are picked up automatically — `.env` is optional.

## Running

**Without a web server (for development):**

```bash
python3 run.py
# or with a specific repo:
python3 run.py https://github.com/fastapi/fastapi
```

**As an API server:**

```bash
python3 -m uvicorn app.main:app --reload --port 8000
```

Example request:

```bash
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"github_url": "https://github.com/psf/requests"}'
```

Example response:

```json
{
  "summary": "Requests is a widely-used Python library...",
  "technologies": ["Python", "urllib3", "certifi", "pytest", "..."],
  "structure": "The project follows a standard Python package layout..."
}
```

## Model choice

The default model is `Qwen/Qwen3-235B-A22B-Instruct-2507` via Nebius Token Factory. It's a Mixture-of-Experts model — 235B total parameters but only 22B active per token, which keeps latency reasonable ($0.20/$0.60 per 1M tokens). Its 262k context window is far larger than our ~60k prompt budget, leaving plenty of headroom. Strong instruction following makes it reliable for structured JSON output. For a faster and cheaper alternative, switch to `Qwen/Qwen3-30B-A3B-Instruct-2507` in `.env`.

The service works with any OpenAI-compatible provider — just update `LLM_BASE_URL` and `LLM_API_KEY`. All tunable parameters (model, token budgets, file limits) are in `app/core/settings.py` and can be overridden via `.env`.

## Large repository handling

- Files are scored by importance (README > manifests > entrypoints > source files), top 40 are selected
- Each file is condensed by type: READMEs to ~1k tokens, configs to ~2k, code via outline extraction + 3k cap
- Total prompt is capped at ~60k tokens
- Binaries, `node_modules`, `dist`, `build`, and lock files are excluded automatically
