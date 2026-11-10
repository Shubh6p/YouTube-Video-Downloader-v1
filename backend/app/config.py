"""Application configuration loaded from environment variables and .env file."""

from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with defaults suitable for local development."""

    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DOWNLOAD_DIR: Path = Path("./downloads")
    TEMP_DIR: Path = Path("./temp")
    LOG_DIR: Path = Path("./logs")
    MAX_CONCURRENT_DOWNLOADS: int = 2
    FFMPEG_PATH: str = ""
    OPEN_BROWSER: bool = True
    LOG_LEVEL: str = "INFO"
    APP_VERSION: str = "1.0.0"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }

    def resolve_paths(self) -> None:
        """Resolve all paths and create directories if they don't exist."""
        self.DOWNLOAD_DIR = self.DOWNLOAD_DIR.expanduser().resolve()
        self.TEMP_DIR = self.TEMP_DIR.expanduser().resolve()
        self.LOG_DIR = self.LOG_DIR.expanduser().resolve()

        self.DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.TEMP_DIR.mkdir(parents=True, exist_ok=True)
        self.LOG_DIR.mkdir(parents=True, exist_ok=True)


settings = Settings()

