from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", extra="ignore")

    APP_NAME: str = "TDAI"
    DEBUG: bool = False
    USE_MOCKS: bool = True
    DATABASE_URL: str = "postgresql+asyncpg://tdai:tdai_pass@localhost:5432/tdai_db"
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8000
    AUTHENTIK_URL: str = ""
    AUTHENTIK_CLIENT_ID: str = ""
    AUTHENTIK_CLIENT_SECRET: str = ""

    # Phase 2 — LLM (OpenAI-compatible provider)
    LLM_BASE_URL: str = "http://localhost:11434/v1"
    LLM_MODEL_NAME: str = "qwen3:8b"
    LLM_API_KEY: str = "ollama"
    LLM_TEMPERATURE: float = 0.2

    # Phase 2 — Embeddings (OpenAI-compatible provider)
    EMBEDDING_BASE_URL: str = "http://localhost:11434/v1"
    EMBEDDING_MODEL_NAME: str = "nomic-embed-text"
    EMBEDDING_API_KEY: str = "ollama"

    # Phase 2 — ChromaDB / RAG
    CHROMA_COLLECTION: str = "tourism_faqs"
    RAG_TOP_K: int = 4

    # Phase 2 — Tool API keys
    TAVILY_API_KEY: str = ""
    SERPAPI_API_KEY: str = ""

    # Observability — Langfuse (optional)
    LANGFUSE_PUBLIC_KEY: str = ""
    LANGFUSE_SECRET_KEY: str = ""
    LANGFUSE_BASE_URL: str = "https://cloud.langfuse.com"

    # Phase 3 — PDF extraction
    VLM_OCR_MODEL: str = "glm4v"
    PDF_UPLOAD_DIR: str = "/tmp/tdai_uploads"


settings = Settings()
