"""Configuration management for the CMO automation agent."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings


class AgentConfig(BaseSettings):
    """Central configuration loaded from environment variables and .env file."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    # Claude Agent SDK
    anthropic_api_key: str = Field(default="", alias="ANTHROPIC_API_KEY")
    agent_model: str = Field(default="claude-sonnet-4-5-20250514", alias="CMO_AGENT_MODEL")
    agent_max_turns: int = Field(default=50, alias="CMO_AGENT_MAX_TURNS")
    enable_agent_teams: bool = Field(default=True)

    # Bright Data
    bright_data_api_token: str = Field(default="", alias="BRIGHT_DATA_API_TOKEN")
    bright_data_browser_auth: str = Field(default="", alias="BRIGHT_DATA_BROWSER_AUTH")

    # Gemini
    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_use_vertex: bool = Field(default=False, alias="GOOGLE_GENAI_USE_VERTEXAI")
    gcp_project: str = Field(default="", alias="GOOGLE_CLOUD_PROJECT")
    gcp_location: str = Field(default="us-central1", alias="GOOGLE_CLOUD_LOCATION")

    # NotebookLM
    notebooklm_profile: str = Field(default="default", alias="NOTEBOOKLM_PROFILE")

    # Output
    output_dir: Path = Field(default=Path("./output"), alias="CMO_AGENT_OUTPUT_DIR")

    def ensure_output_dir(self) -> Path:
        self.output_dir.mkdir(parents=True, exist_ok=True)
        return self.output_dir

    @property
    def env_vars_for_teams(self) -> dict[str, str]:
        """Return environment variables needed to enable experimental agent teams."""
        env = {}
        if self.enable_agent_teams:
            env["CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS"] = "1"
        if self.anthropic_api_key:
            env["ANTHROPIC_API_KEY"] = self.anthropic_api_key
        return env


def load_config() -> AgentConfig:
    """Load configuration from environment and .env file."""
    return AgentConfig()  # type: ignore[call-arg]
