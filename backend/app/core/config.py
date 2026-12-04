from pathlib import Path
import secrets
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="C_ARENA_",
        env_file=str(BASE_DIR / ".env"),
        extra="ignore",
    )

    APP_NAME: str = "C-Arena"
    API_PREFIX: str = "/api"
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 720  # 12 hours

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'c_arena.db').as_posix()}"

    DEFAULT_TEST_DURATION_MINUTES: int = 60
    QUESTIONS_PER_TEST: int = 5

    # Judge configuration: "auto", "docker", or "windows_sandbox"
    JUDGE_MODE: str = "auto"
    DOCKER_IMAGE: str = "c-arena-judge:latest"
    GCC_PATH: str = ""  # Empty = auto-detect 64-bit MinGW-w64 first, then PATH / C:\MinGW\bin\gcc.exe
    COMPILE_TIMEOUT_SECONDS: float = 10.0
    EXECUTION_TIMEOUT_SECONDS: float = 2.0
    MEMORY_LIMIT_MB: int = 128
    MAX_SOURCE_BYTES: int = 65536
    MAX_OUTPUT_BYTES: int = 65536

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
