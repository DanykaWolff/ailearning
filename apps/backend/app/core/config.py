from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    # 应用
    APP_NAME: str = "EduPlay API"
    DEBUG: bool = False

    # 数据库（MySQL 8.0+）
    # 格式：mysql+aiomysql://user:pass@host:3306/db?charset=utf8mb4
    DATABASE_URL: str

    # JWT
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24小时

    # CORS（允许的前端域名）
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]

    # AI 服务
    AI_API_KEY: str = ""
    AI_API_BASE_URL: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
    )


settings = Settings()  # type: ignore[call-arg]
