"""CMO Agent orchestrator — the top-level marketing automation controller."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmo_agent.config import AgentConfig, load_config
from cmo_agent.integrations.bright_data import BrightDataScraper
from cmo_agent.integrations.claude_client import CMOAgentClient
from cmo_agent.integrations.gemini import GeminiCreativeEngine
from cmo_agent.integrations.notebooklm import NotebookLMRAG
from cmo_agent.tools.creative_tools import create_creative_mcp_server
from cmo_agent.tools.rag_tools import create_rag_mcp_server
from cmo_agent.tools.scraper_tools import create_scraper_mcp_server
from cmo_agent.workflows.analytics import AnalyticsReport, AnalyticsWorkflow
from cmo_agent.workflows.campaign_manager import CampaignManager, CampaignPlan
from cmo_agent.workflows.content_pipeline import ContentBrief, ContentPipeline, ContentPiece
from cmo_agent.workflows.market_research import MarketResearchReport, MarketResearchWorkflow


@dataclass
class CMOAgent:
    """Top-level CMO Marketing Automation Agent.

    Orchestrates all marketing capabilities through a unified interface:
    - Market research and competitive intelligence (Bright Data + NotebookLM)
    - Content creation pipeline (Claude + NotebookLM + Gemini)
    - Campaign planning and execution (all integrations)
    - Performance analytics and reporting (Claude + data)

    Powered by Claude Agent SDK with experimental team features for
    multi-agent coordination across specialized marketing roles.
    """

    config: AgentConfig

    # Integration clients
    claude: CMOAgentClient | None = None
    scraper: BrightDataScraper | None = None
    rag: NotebookLMRAG | None = None
    gemini: GeminiCreativeEngine | None = None

    # Workflow orchestrators
    research_workflow: MarketResearchWorkflow | None = None
    content_pipeline: ContentPipeline | None = None
    campaign_manager: CampaignManager | None = None
    analytics_workflow: AnalyticsWorkflow | None = None

    def __post_init__(self) -> None:
        # Initialize integrations
        self.claude = CMOAgentClient(config=self.config)
        self.scraper = BrightDataScraper(config=self.config)
        self.rag = NotebookLMRAG(config=self.config)
        self.gemini = GeminiCreativeEngine(config=self.config)

        # Initialize workflows with shared integrations
        self.research_workflow = MarketResearchWorkflow(
            config=self.config,
            scraper=self.scraper,
            rag=self.rag,
        )
        self.content_pipeline = ContentPipeline(
            config=self.config,
            claude=self.claude,
            gemini=self.gemini,
            rag=self.rag,
        )
        self.campaign_manager = CampaignManager(
            config=self.config,
            claude=self.claude,
            content_pipeline=self.content_pipeline,
            gemini=self.gemini,
        )
        self.analytics_workflow = AnalyticsWorkflow(
            config=self.config,
            claude=self.claude,
            scraper=self.scraper,
            rag=self.rag,
        )

    async def start_interactive_session(self) -> None:
        """Start a full interactive CMO agent session with all MCP tools.

        This launches a Claude Agent SDK session with custom MCP servers
        providing scraper, RAG, and creative tools — plus experimental
        agent teams for multi-role coordination.
        """
        assert self.claude is not None
        mcp_servers = [
            create_scraper_mcp_server(),
            create_rag_mcp_server(),
            create_creative_mcp_server(),
        ]
        await self.claude.start_session(mcp_servers=mcp_servers)

    async def close(self) -> None:
        """Clean up all integration connections."""
        if self.claude:
            await self.claude.close_session()
        if self.scraper:
            await self.scraper.close()

    # ── High-level workflow entry points ──────────────────────────────

    async def run_market_research(
        self,
        topic: str,
        competitor_urls: list[str] | None = None,
        competitor_names: list[str] | None = None,
        questions: list[str] | None = None,
    ) -> MarketResearchReport:
        """Execute a complete market research workflow."""
        assert self.research_workflow is not None
        report = await self.research_workflow.research_market(
            topic=topic,
            competitor_urls=competitor_urls,
            competitor_names=competitor_names,
            research_questions=questions,
        )
        output_path = (
            self.config.ensure_output_dir()
            / "research"
            / f"{topic.lower().replace(' ', '_')}_research.json"
        )
        report.save(output_path)
        return report

    async def create_content(
        self,
        topic: str,
        content_type: str,
        target_audience: str,
        key_messages: list[str],
        tone: str = "professional",
        knowledge_base_id: str | None = None,
        include_visuals: bool = True,
        include_video: bool = False,
    ) -> ContentPiece:
        """Create a complete content piece with copy and visuals."""
        assert self.content_pipeline is not None
        brief = ContentBrief(
            topic=topic,
            content_type=content_type,
            target_audience=target_audience,
            key_messages=key_messages,
            tone=tone,
        )
        return await self.content_pipeline.create_content(
            brief=brief,
            knowledge_base_id=knowledge_base_id,
            include_visuals=include_visuals,
            include_video=include_video,
        )

    async def plan_campaign(
        self,
        product_name: str,
        objective: str,
        target_audience: str,
        key_messages: list[str],
        budget: float = 0.0,
        start_date: str = "",
        end_date: str = "",
        knowledge_base_id: str | None = None,
    ) -> CampaignPlan:
        """Plan and produce a complete marketing campaign."""
        assert self.campaign_manager is not None
        return await self.campaign_manager.plan_campaign(
            product_name=product_name,
            objective=objective,
            target_audience=target_audience,
            key_messages=key_messages,
            budget=budget,
            start_date=start_date,
            end_date=end_date,
            knowledge_base_id=knowledge_base_id,
        )

    async def analyze_campaign(
        self,
        campaign_name: str,
        metrics_data: dict[str, Any],
        period: str = "",
        knowledge_base_id: str | None = None,
    ) -> AnalyticsReport:
        """Analyze campaign performance and generate insights."""
        assert self.analytics_workflow is not None
        return await self.analytics_workflow.analyze_performance(
            campaign_name=campaign_name,
            metrics_data=metrics_data,
            period=period,
            knowledge_base_id=knowledge_base_id,
        )

    async def generate_creatives(
        self,
        product_name: str,
        description: str,
        style: str = "professional",
    ) -> dict[str, Any]:
        """Generate ad creatives (images + video) for a product."""
        assert self.campaign_manager is not None
        return await self.campaign_manager.generate_campaign_creatives(
            product_name=product_name,
            description=description,
            style=style,
        )

    async def chat(self, message: str) -> str:
        """Send a free-form message to the CMO agent for ad-hoc tasks."""
        assert self.claude is not None
        return await self.claude.query_simple(message)


def create_agent(config: AgentConfig | None = None) -> CMOAgent:
    """Factory function to create a configured CMO agent."""
    if config is None:
        config = load_config()
    return CMOAgent(config=config)
