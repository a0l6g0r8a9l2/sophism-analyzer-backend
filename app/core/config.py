from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://sophism:password@postgres:5432/sophism"
    REDIS_URL: str = "redis://redis:6379/0"
    EXT_ID_DEV: str = "abcdefghijklmnopabcdefghijklmnop"
    EXT_ID_PROD: str = "zyxwvutsrqponmlkzyxwvutsrqponmlk"
    APP_ENV: str = "production"
    LOG_LEVEL: str = "info"

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
