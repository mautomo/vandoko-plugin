"""Claude Agent SDK client with experimental team features for CMO orchestration."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

from claude_code_sdk import ClaudeSDKClient, ClaudeAgentOptions, query
from claude_code_sdk.types import Message

from cmo_agent.config import AgentConfig


CMO_SYSTEM_PROMPT = """\
You are a world-class Chief Marketing Officer (CMO) AI agent. You orchestrate
marketing strategy, competitive intelligence, content creation, campaign management,
and performance analytics.

You have access to the following capabilities:
- **Market Research**: Scrape competitor websites, social media, and industry reports
  using Bright Data for real-time competitive intelligence.
- **Knowledge Management**: Store, retrieve, and query marketing knowledge bases
  via NotebookLM for grounded, citation-backed insights.
- **Creative Generation**: Generate marketing images and videos using Google Gemini's
  Imagen and Veo models for ad creatives, social posts, and brand content.
- **Campaign Orchestration**: Plan, execute, and analyze multi-channel marketing
  campaigns with data-driven optimization.

When executing tasks:
1. Always ground decisions in data from market research and RAG knowledge.
2. Produce actionable deliverables — briefs, creatives, reports, not just analysis.
3. Track campaign metrics and recommend optimizations.
4. Maintain brand voice consistency across all generated content.
"""


@dataclass
class TeamAgentSpec:
    """Specification for a member of the agent team."""

    name: str
    role: str
    system_prompt: str


# Agent team member definitions for the experimental multi-agent feature
TEAM_AGENTS: list[TeamAgentSpec] = [
    TeamAgentSpec(
        name="research_analyst",
        role="Market Research Analyst",
        system_prompt=(
            "You are a market research analyst. You specialize in competitive intelligence, "
            "market sizing, trend analysis, and audience segmentation. Use Bright Data tools "
            "to scrape and analyze market data. Produce structured research briefs."
        ),
    ),
    TeamAgentSpec(
        name="content_strategist",
        role="Content Strategist",
        system_prompt=(
            "You are a content strategist. You plan editorial calendars, define content pillars, "
            "write copy, and manage content workflows. Use NotebookLM for research-backed content "
            "and Gemini for visual assets. Produce content briefs and finished copy."
        ),
    ),
    TeamAgentSpec(
        name="creative_director",
        role="Creative Director",
        system_prompt=(
            "You are a creative director. You conceptualize and produce visual marketing assets "
            "including ad images, social media graphics, and promotional videos. Use Gemini's "
            "Imagen for images and Veo for videos. Maintain brand consistency."
        ),
    ),
    TeamAgentSpec(
        name="campaign_manager",
        role="Campaign Manager",
        system_prompt=(
            "You are a campaign manager. You plan multi-channel campaigns, set KPIs, manage "
            "budgets, and analyze performance data. Coordinate with research, content, and "
            "creative teams. Produce campaign plans and performance reports."
        ),
    ),
]


@dataclass
class CMOAgentClient:
    """Orchestrator client wrapping Claude Agent SDK with team experimental features.

    Uses ClaudeSDKClient for full-featured interactive sessions with custom tools,
    and enables CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1 for multi-agent coordination.
    """

    config: AgentConfig
    _client: ClaudeSDKClient | None = field(default=None, init=False, repr=False)

    def _get_agent_options(
        self,
        system_prompt: str | None = None,
        mcp_servers: list[Any] | None = None,
    ) -> ClaudeAgentOptions:
        """Build agent options with team features enabled."""
        env = self.config.env_vars_for_teams
        # Merge any existing env vars
        merged_env = {**os.environ, **env}

        options = ClaudeAgentOptions(
            model=self.config.agent_model,
            system_prompt=system_prompt or CMO_SYSTEM_PROMPT,
            max_turns=self.config.agent_max_turns,
            environment=merged_env,
        )
        if mcp_servers:
            options.mcp_servers = mcp_servers
        return options

    async def query_simple(self, prompt: str) -> str:
        """Quick one-shot query using the lightweight query() interface."""
        response_parts: list[str] = []
        async for message in query(
            prompt=prompt,
            options=self._get_agent_options(),
        ):
            if isinstance(message, Message) and hasattr(message, "content"):
                for block in message.content:
                    if hasattr(block, "text"):
                        response_parts.append(block.text)
        return "\n".join(response_parts)

    async def start_session(
        self,
        mcp_servers: list[Any] | None = None,
    ) -> ClaudeSDKClient:
        """Start a full interactive session with custom tools and team features."""
        options = self._get_agent_options(mcp_servers=mcp_servers)
        self._client = ClaudeSDKClient(options)
        await self._client.connect()
        return self._client

    async def send_message(self, message: str) -> list[Message]:
        """Send a message in an active session and collect responses."""
        if not self._client:
            raise RuntimeError("No active session. Call start_session() first.")
        await self._client.query(message)
        messages: list[Message] = []
        async for msg in self._client.receive_messages():
            messages.append(msg)
        return messages

    async def close_session(self) -> None:
        """Disconnect the active session."""
        if self._client:
            await self._client.disconnect()
            self._client = None

    def get_team_specs(self) -> list[TeamAgentSpec]:
        """Return the team agent specifications for multi-agent coordination."""
        return TEAM_AGENTS
