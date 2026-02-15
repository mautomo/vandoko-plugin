"""Market research workflow combining Bright Data scraping and NotebookLM RAG."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cmo_agent.config import AgentConfig
from cmo_agent.integrations.bright_data import BrightDataScraper
from cmo_agent.integrations.notebooklm import NotebookLMRAG


@dataclass
class CompetitorProfile:
    """Structured competitor analysis profile."""

    name: str
    url: str
    scraped_data: Any
    analysis: str = ""


@dataclass
class MarketResearchReport:
    """Complete market research deliverable."""

    topic: str
    competitors: list[CompetitorProfile]
    market_insights: list[dict[str, Any]]
    knowledge_base_id: str
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic": self.topic,
            "competitors": [
                {"name": c.name, "url": c.url, "analysis": c.analysis}
                for c in self.competitors
            ],
            "market_insights": self.market_insights,
            "knowledge_base_id": self.knowledge_base_id,
            "summary": self.summary,
        }

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, default=str))
        return path


@dataclass
class MarketResearchWorkflow:
    """Orchestrates market research combining web scraping and RAG.

    Pipeline:
    1. Scrape competitor websites and industry sources via Bright Data
    2. Create a NotebookLM knowledge base from scraped content
    3. Query the knowledge base for structured insights
    4. Produce a market research report
    """

    config: AgentConfig
    scraper: BrightDataScraper | None = None
    rag: NotebookLMRAG | None = None

    def __post_init__(self) -> None:
        if self.scraper is None:
            self.scraper = BrightDataScraper(config=self.config)
        if self.rag is None:
            self.rag = NotebookLMRAG(config=self.config)

    async def analyze_competitors(
        self,
        competitor_urls: list[str],
        competitor_names: list[str] | None = None,
    ) -> list[CompetitorProfile]:
        """Scrape and profile competitor websites."""
        assert self.scraper is not None
        names = competitor_names or [f"Competitor {i+1}" for i in range(len(competitor_urls))]
        results = await self.scraper.scrape_competitor_pages(competitor_urls)

        profiles = []
        for name, url, result in zip(names, competitor_urls, results):
            profiles.append(
                CompetitorProfile(name=name, url=url, scraped_data=result.data)
            )
        return profiles

    async def research_market(
        self,
        topic: str,
        competitor_urls: list[str] | None = None,
        competitor_names: list[str] | None = None,
        research_questions: list[str] | None = None,
    ) -> MarketResearchReport:
        """Execute a full market research workflow.

        Args:
            topic: The market/industry topic to research.
            competitor_urls: URLs of competitor websites to analyze.
            competitor_names: Names corresponding to competitor URLs.
            research_questions: Specific questions to answer from the knowledge base.

        Returns:
            A complete MarketResearchReport.
        """
        assert self.scraper is not None
        assert self.rag is not None

        # Step 1: Research the topic via search + scraping
        topic_research = await self.scraper.research_topic(topic, num_sources=10)

        # Step 2: Analyze competitors if provided
        competitors: list[CompetitorProfile] = []
        if competitor_urls:
            competitors = await self.analyze_competitors(competitor_urls, competitor_names)

        # Step 3: Build a NotebookLM knowledge base from all gathered data
        source_urls = [
            r.get("url", r.get("link", ""))
            for r in topic_research.get("search_results", [])
            if r
        ]
        source_urls = [u for u in source_urls if u]

        texts = []
        for source in topic_research.get("scraped_sources", []):
            if source.get("status") == "success" and source.get("data"):
                texts.append({
                    "title": f"Source: {source['url']}",
                    "content": str(source["data"])[:50000],  # Truncate large pages
                })
        for comp in competitors:
            if comp.scraped_data:
                texts.append({
                    "title": f"Competitor: {comp.name}",
                    "content": str(comp.scraped_data)[:50000],
                })

        kb_id = await self.rag.create_knowledge_base(
            title=f"Market Research: {topic}",
            urls=source_urls[:20],  # NotebookLM source limits
            texts=texts[:30],
        )

        # Step 4: Query the knowledge base for insights
        default_questions = [
            f"What are the key market trends in {topic}?",
            f"Who are the main players in {topic} and what are their strategies?",
            f"What are the growth opportunities in {topic}?",
            f"What are the risks and challenges in {topic}?",
        ]
        questions = research_questions or default_questions
        insights = await self.rag.research_query(kb_id, questions)

        market_insights = [
            {"question": q, "answer": r.answer, "sources": r.sources}
            for q, r in zip(questions, insights)
        ]

        return MarketResearchReport(
            topic=topic,
            competitors=competitors,
            market_insights=market_insights,
            knowledge_base_id=kb_id,
        )
