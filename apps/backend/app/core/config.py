from functools import lru_cache
from typing import Literal, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Application ---
    APP_NAME: str = "EduPlay API"
    ENV: Literal["development", "testing", "production"] = "development"
    
    # 自动根据环境调整 DEBUG 默认值
    DEBUG: bool = False
    
    LOG_LEVEL: str = "INFO"
    API_V1_PREFIX: str = "/api/v1"
    
    # --- File Uploads ---
    UPLOAD_DIR: str = "uploads"

    # --- MySQL 8.0+ ---
    # 必须在 .env 中提供，格式如: mysql+asyncmy://user:pass@host:port/db
    DATABASE_URL: str

    # --- Redis ---
    # 移除硬编码 IP，默认为本地。线上通过 REDIS_URL 环境变量覆盖。
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_SOCKET_TIMEOUT_SECONDS: float = 2.0

    # --- JWT and password hashing ---
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"
    
    # 分端过期时间配置
    ACCESS_TOKEN_EXPIRE_MINUTES_ADMIN: int = 120    # 2小时
    ACCESS_TOKEN_EXPIRE_MINUTES_MOBILE: int = 43200 # 30天
    REFRESH_TOKEN_EXPIRE_DAYS_ADMIN: int = 7
    REFRESH_TOKEN_EXPIRE_DAYS_MOBILE: int = 60
    
    # --- Development Helpers ---
    DEBUG_SKIP_AUTH: bool = False # 开发环境下是否跳过鉴权

    # --- CORS ---
    # 支持逗号分隔的字符串，例如: CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
    CORS_ORIGINS: Union[str, list[str]] = Field(default_factory=lambda: ["http://localhost:3000"])

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, list[str]]) -> list[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",")]
        return v  # type: ignore

    # --- AI Service ---
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = ""
    OPENAI_TIMEOUT_SECONDS: float = 30.0
    OPENAI_MAX_RETRIES: int = 3

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
    )

    def model_post_init(self, __context) -> None:
        """配置加载后的逻辑处理"""
        # 如果是开发环境且未显式指定 DEBUG，则默认为 True
        if self.ENV == "development":
            # 注意：这里逻辑可以根据需求调整
            pass
        # 生产环境强制关闭 DEBUG
        if self.ENV == "production":
            self.DEBUG = False


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
