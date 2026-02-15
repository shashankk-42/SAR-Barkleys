"""
SAR Narrative Generator - Application Configuration
Central configuration using Pydantic Settings for type-safe env var loading.
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Literal
from functools import lru_cache


class Settings(BaseSettings):
    """Application-wide settings loaded from environment variables."""

    # ---- Database ----
    database_url: str = Field(
        default="sqlite:///./sar_generator.db",
        description="Database connection string"
    )

    # ---- LLM Configuration ----
    llm_provider: Literal["ollama", "openai", "bedrock"] = Field(
        default="ollama",
        description="LLM provider to use"
    )
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "anthropic.claude-3-sonnet-20240229-v1:0"

    # ---- Embedding ----
    embedding_provider: Literal["local", "openai"] = "local"
    embedding_model: str = "all-MiniLM-L6-v2"

    # ---- Security ----
    secret_key: str = "change-this-to-a-strong-random-key-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # ---- ChromaDB ----
    chroma_persist_dir: str = "./chroma_db"

    # ---- Application ----
    app_name: str = "SAR Narrative Generator"
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    streamlit_port: int = 8501

    # ---- Multi-Agent Pipeline (v2) ----
    enable_multi_agent: bool = Field(
        default=True,
        description="Enable v2 multi-agent SAR generation pipeline"
    )
    investigator_model: str = Field(
        default="",
        description="Override model for Investigator agent (empty = use ollama_model)"
    )
    narrator_model: str = Field(
        default="",
        description="Override model for Narrator agent (empty = use ollama_model)"
    )
    grader_model: str = Field(
        default="",
        description="Override model for Grader agent (empty = use ollama_model)"
    )
    overseer_model: str = Field(
        default="",
        description="Override model for Overseer agent (empty = use ollama_model)"
    )
    g1_filing_threshold: float = Field(
        default=7.0,
        description="Minimum G1 score for narrative to be filing-ready"
    )
    max_agent_retries: int = Field(
        default=2,
        description="Max LLM call retries per agent before fallback"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Cached settings instance - singleton pattern."""
    return Settings()
