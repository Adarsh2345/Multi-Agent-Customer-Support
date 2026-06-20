"""Central configuration loaded from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Google AI
    google_api_key: str = Field(..., alias="GOOGLE_API_KEY")
    gemini_model: str = Field("gemini-2.0-flash", alias="GEMINI_MODEL")
    embedding_model: str = Field("models/embedding-001", alias="EMBEDDING_MODEL")

    # Qdrant
    qdrant_url: str = Field("http://localhost:6333", alias="QDRANT_URL")
    qdrant_api_key: str = Field("", alias="QDRANT_API_KEY")
    qdrant_collection: str = Field("support_kb", alias="QDRANT_COLLECTION")

    # Supabase
    supabase_url: str = Field(..., alias="SUPABASE_URL")
    supabase_service_key: str = Field(..., alias="SUPABASE_SERVICE_KEY")

    # Slack
    slack_bot_token: str = Field("", alias="SLACK_BOT_TOKEN")
    slack_escalation_channel: str = Field("#support-escalations", alias="SLACK_ESCALATION_CHANNEL")

    # RAG
    chunk_size: int = Field(500, alias="CHUNK_SIZE")
    chunk_overlap: int = Field(50, alias="CHUNK_OVERLAP")
    retrieval_top_k: int = Field(5, alias="RETRIEVAL_TOP_K")
    retrieval_score_threshold: float = Field(0.75, alias="RETRIEVAL_SCORE_THRESHOLD")
    resolver_confidence_threshold: float = Field(0.7, alias="RESOLVER_CONFIDENCE_THRESHOLD")

    # Memory
    max_history_turns: int = Field(10, alias="MAX_HISTORY_TURNS")

    # LangSmith
    langchain_tracing_v2: str = Field("false", alias="LANGCHAIN_TRACING_V2")
    langchain_api_key: str = Field("", alias="LANGCHAIN_API_KEY")
    langchain_project: str = Field("Customer-Agent-Project", alias="LANGCHAIN_PROJECT")

    # App
    app_host: str = Field("0.0.0.0", alias="APP_HOST")
    app_port: int = Field(8000, alias="APP_PORT")
    log_level: str = Field("INFO", alias="LOG_LEVEL")


settings = Settings()
