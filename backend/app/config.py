"""Application configuration from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "SafeCare"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    SUPABASE_URL: str = ""
    SUPABASE_HTTP_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_BUCKET: str = "Uploads"

    JWT_SECRET_KEY: str = "safe-care-jwt-secret-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_MINUTES: int = 60

    N8N_WEBHOOK_BASE: str = ""
    N8N_WEBHOOK_SECRET: str = "n8n-secret-abc123"
    N8N_API_HEADER_NAME: str = "x-n8n-api-key"

    LITELLM_PROXY_URL: str = ""
    LITELLM_API_KEY: str = ""
    LLM_MODEL: str = "gemini/gemini-2.5-flash"
    IMAGE_GEN_MODEL: str = "gemini/imagen-4.0-fast-generate-001"
    LITELLM_EMBEDDING_MODEL: str = "text-embedding-3-large"

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/auth/google/callback"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
