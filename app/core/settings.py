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

    max_files: int = 20
    # Qwen3-235B context = 32k tokens, reserve ~2k for overhead + ~2k for response
    max_tokens_total: int = 22_000
    max_tree_entries: int = 50_000


settings = Settings()
