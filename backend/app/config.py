from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import Literal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: Literal["anthropic", "bedrock"] = "anthropic"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-sonnet-4-6-20251001-v2:0"
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"
    embedding_provider: Literal["anthropic", "bedrock", "openai"] = "bedrock"
    openai_api_key: str = ""
    github_token: str = ""
    data_dir: str = "./data"
    chroma_persist_dir: str = "./data/chroma"
    repos_dir: str = "./data/repos"
    db_path: str = "./data/deepwiki.db"
    cors_origins: list[str] = ["http://localhost:3000"]
    max_repo_size_mb: int = 500
    max_concurrent_jobs: int = 3

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: object) -> object:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v


settings = Settings()
