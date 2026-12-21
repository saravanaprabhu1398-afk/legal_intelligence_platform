"""Runtime configuration, read from environment variables prefixed ``LIP_``."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LIP_", env_file=".env", extra="ignore")

    environment: str = "local"
    database_url: str = "postgresql+psycopg://lip:lip@localhost:5432/lip"

    # MCP transport security (DNS-rebinding protection). Host entries ending in ":*" match any port.
    # Set explicitly per environment, e.g. LIP_MCP_ALLOWED_HOSTS='["api.example.in"]'.
    mcp_allowed_hosts: list[str] = Field(
        default_factory=lambda: ["localhost", "localhost:*", "127.0.0.1", "127.0.0.1:*"]
    )
    mcp_allowed_origins: list[str] = Field(default_factory=list)


@lru_cache
def get_settings() -> Settings:
    return Settings()
