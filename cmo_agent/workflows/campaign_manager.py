"""Campaign management workflow for planning and executing marketing campaigns."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from cmo_agent.config import AgentConfig
from cmo_agent.integrations.claude_client import CMOAgentClient
from cmo_agent.integrations.gemini import GeminiCreativeEngine
from cmo_agent.workflows.content_pipeline import ContentBrief, ContentPipeline, ContentPiece


@dataclass
class CampaignChannel:
    """A channel within a campaign (e.g., social, email, paid search)."""

    name: str
    content_types: list[str]
    budget_pct: float = 0.0
    kpis: list[str] = field(default_factory=list)


@dataclass
class CampaignPlan:
    """Complete campaign plan produced by the agent."""

    name: str
    objective: str
    target_audience: str
    channels: list[CampaignChannel]
    key_messages: list[str]
    start_date: str
    end_date: str
    total_budget: float = 0.0
    content_pieces: list[ContentPiece] = field(default_factory=list)
    strategy_doc: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "objective": self.objective,
            "target_audience": self.target_audience,
            "channels": [
                {
                    "name": c.name,
                    "content_types": c.content_types,
                    "budget_pct": c.budget_pct,
                    "kpis": c.kpis,
                }
                for c in self.channels
            ],
            "key_messages": self.key_messages,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "total_budget": self.total_budget,
            "content_count": len(self.content_pieces),
        }

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        output = self.to_dict()
        output["strategy_doc"] = self.strategy_doc
        output["content_pieces"] = [cp.to_dict() for cp in self.content_pieces]
        path.write_text(json.dumps(output, indent=2, default=str))
        return path


@dataclass
class CampaignManager:
    """Orchestrates end-to-end campaign planning and execution.

    Capabilities:
    - Generate campaign strategy using Claude
    - Plan multi-channel content calendars
    - Produce all content assets via the content pipeline
    - Generate ad creatives via Gemini
    - Output campaign packages ready for execution
    """

    config: AgentConfig
    claude: CMOAgentClient | None = None
    content_pipeline: ContentPipeline | None = None
    gemini: GeminiCreativeEngine | None = None

    def __post_init__(self) -> None:
        if self.claude is None:
            self.claude = CMOAgentClient(config=self.config)
        if self.content_pipeline is None:
            self.content_pipeline = ContentPipeline(config=self.config)
        if self.gemini is None:
            self.gemini = GeminiCreativeEngine(config=self.config)

    async def generate_strategy(
        self,
        product_name: str,
        objective: str,
        target_audience: str,
        budget: float = 0.0,
        channels: list[str] | None = None,
        competitive_context: str = "",
    ) -> str:
        """Generate a campaign strategy document using Claude."""
        assert self.claude is not None
        prompt = (
            f"Create a comprehensive marketing campaign strategy:\n\n"
            f"Product/Brand: {product_name}\n"
            f"Objective: {objective}\n"
            f"Target Audience: {target_audience}\n"
            f"Budget: ${budget:,.2f}\n"
            f"Channels: {', '.join(channels or ['social', 'email', 'paid search'])}\n"
        )
        if competitive_context:
            prompt += f"\nCompetitive Context:\n{competitive_context}\n"

        prompt += (
            "\n\nInclude:\n"
            "1. Executive summary\n"
            "2. Target audience personas\n"
            "3. Channel strategy and budget allocation\n"
            "4. Key messages and positioning\n"
            "5. Content calendar outline\n"
            "6. KPIs and success metrics\n"
            "7. Timeline and milestones\n"
        )

        return await self.claude.query_simple(prompt)

    async def plan_campaign(
        self,
        product_name: str,
        objective: str,
        target_audience: str,
        key_messages: list[str],
        channels: list[CampaignChannel] | None = None,
        start_date: str = "",
        end_date: str = "",
        budget: float = 0.0,
        knowledge_base_id: str | None = None,
    ) -> CampaignPlan:
        """Plan a complete marketing campaign.

        Args:
            product_name: Product or brand name.
            objective: Campaign objective.
            target_audience: Target audience description.
            key_messages: Core messages for the campaign.
            channels: List of campaign channels with specs.
            start_date: Campaign start date (YYYY-MM-DD).
            end_date: Campaign end date (YYYY-MM-DD).
            budget: Total campaign budget.
            knowledge_base_id: Optional NotebookLM notebook for research context.

        Returns:
            Complete CampaignPlan with strategy and content assets.
        """
        if channels is None:
            channels = [
                CampaignChannel(
                    name="social_media",
                    content_types=["social"],
                    budget_pct=40.0,
                    kpis=["engagement_rate", "reach", "clicks"],
                ),
                CampaignChannel(
                    name="email",
                    content_types=["email"],
                    budget_pct=20.0,
                    kpis=["open_rate", "click_rate", "conversions"],
                ),
                CampaignChannel(
                    name="paid_search",
                    content_types=["ad"],
                    budget_pct=30.0,
                    kpis=["ctr", "cpc", "roas"],
                ),
                CampaignChannel(
                    name="content_marketing",
                    content_types=["blog"],
                    budget_pct=10.0,
                    kpis=["organic_traffic", "time_on_page", "leads"],
                ),
            ]

        today = date.today().isoformat()
        start = start_date or today

        # Generate campaign strategy
        strategy = await self.generate_strategy(
            product_name=product_name,
            objective=objective,
            target_audience=target_audience,
            budget=budget,
            channels=[c.name for c in channels],
        )

        # Generate content for each channel
        assert self.content_pipeline is not None
        content_pieces: list[ContentPiece] = []

        for channel in channels:
            for content_type in channel.content_types:
                brief = ContentBrief(
                    topic=f"{product_name} - {objective}",
                    content_type=content_type,
                    target_audience=target_audience,
                    key_messages=key_messages,
                )
                piece = await self.content_pipeline.create_content(
                    brief=brief,
                    knowledge_base_id=knowledge_base_id,
                    include_visuals=content_type in ("social", "blog", "ad", "landing_page"),
                    include_video=content_type == "social",
                )
                content_pieces.append(piece)

        plan = CampaignPlan(
            name=f"{product_name} - {objective}",
            objective=objective,
            target_audience=target_audience,
            channels=channels,
            key_messages=key_messages,
            start_date=start,
            end_date=end_date,
            total_budget=budget,
            content_pieces=content_pieces,
            strategy_doc=strategy,
        )

        # Save the campaign plan
        output_path = (
            self.config.ensure_output_dir()
            / "campaigns"
            / f"{product_name.lower().replace(' ', '_')}_campaign.json"
        )
        plan.save(output_path)

        return plan

    async def generate_campaign_creatives(
        self,
        product_name: str,
        description: str,
        style: str = "professional",
    ) -> dict[str, Any]:
        """Generate all ad creatives for a campaign using Gemini."""
        assert self.gemini is not None
        creatives = await self.gemini.generate_ad_creative(
            product_name=product_name,
            description=description,
            style=style,
        )

        video = await self.gemini.generate_promo_video(
            product_name=product_name,
            description=description,
            style=style,
        )

        return {
            "images": {
                fmt: [str(img.output_path) for img in imgs if img.output_path]
                for fmt, imgs in creatives.items()
            },
            "video": str(video.output_path) if video.output_path else None,
        }
