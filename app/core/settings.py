from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    github_token: str | None = None
    # accepts NEBIUS_API_KEY or LLM_API_KEY from env / .env
    llm_api_key: str | None = Field(
        default=None,
        validation_alias=AliasChoices("LLM_API_KEY", "NEBIUS_API_KEY"),
    )
    llm_model: str = "Qwen/Qwen3-235B-A22B-Instruct-2507"
    llm_base_url: str = "https://api.tokenfactory.nebius.com/v1"

    # --- file selection ---
    max_files: int = 40

    # --- token budgets ---
    # Qwen3-235B context = 262k tokens; 60k gives rich context while staying well within limits
    max_tokens_total: int = 60_000
    readme_token_cap: int = 1_000   # READMEs: head only
    config_token_cap: int = 2_000   # manifests / configs: head only
    code_token_cap: int = 3_000     # source files: outline + cap
    structure_token_cap: int = 500  # directory tree block

    # --- output ---
    max_technologies: int = 20


settings = Settings()
