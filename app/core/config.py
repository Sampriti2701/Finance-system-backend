import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    SECRET_KEY: str = "default-secret-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    DATABASE_URL: str = "sqlite:////tmp/finance.db" if os.environ.get("VERCEL") else "sqlite:///./finance.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()
