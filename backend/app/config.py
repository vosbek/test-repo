from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM Provider
    llm_provider: Literal["anthropic", "bedrock"] = "anthropic"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # AWS Bedrock
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-sonnet-4-6-20251001-v2:0"
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"

    # Embeddings
    embedding_provider: Literal["anthropic", "bedrock", "openai"] = "bedrock"
    openai_api_key: str = ""

    # GitHub
    github_token: str = ""

    # Storage
    data_dir: str = "./data"
    chroma_persist_dir: str = "./data/chroma"
    repos_dir: str = "./data/repos"
    db_path: str = "./data/deepwiki.db"

    # App
    cors_origins: list[str] = ["http://localhost:3000"]
    max_repo_size_mb: int = 500
    max_concurrent_jobs: int = 3


settings = Settings()
