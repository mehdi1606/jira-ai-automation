from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache


class Settings(BaseSettings):
    # Jira
    jira_url: str = Field(..., env="JIRA_URL")
    jira_email: str = Field(..., env="JIRA_EMAIL")
    jira_token: str = Field(..., env="JIRA_TOKEN")
    jira_project_key: str = Field(default="EN", env="JIRA_PROJECT_KEY")

    # Claude / Anthropic
    anthropic_api_key: str = Field(..., env="ANTHROPIC_API_KEY")
    claude_model_prod: str = Field(default="claude-sonnet-4-20250514", env="CLAUDE_MODEL_PROD")
    claude_model_test: str = Field(default="claude-haiku-4-5-20251001", env="CLAUDE_MODEL_TEST")

    # Scheduler
    polling_hour_1: int = Field(default=9, env="POLLING_HOUR_1")
    polling_hour_2: int = Field(default=17, env="POLLING_HOUR_2")

    # Logging
    log_level: str = Field(default="INFO", env="LOG_LEVEL")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
