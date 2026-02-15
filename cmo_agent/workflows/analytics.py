"""Analytics and reporting workflow for campaign performance analysis."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmo_agent.config import AgentConfig
from cmo_agent.integrations.bright_data import BrightDataScraper
from cmo_agent.integrations.claude_client import CMOAgentClient
from cmo_agent.integrations.notebooklm import NotebookLMRAG


@dataclass
class PerformanceMetric:
    """A single performance metric with context."""

    name: str
    value: float
    unit: str = ""
    benchmark: float | None = None
    trend: str = ""  # up, down, flat


@dataclass
class AnalyticsReport:
    """Campaign or channel analytics report."""

    title: str
    period: str
    metrics: list[PerformanceMetric]
    insights: list[str]
    recommendations: list[str]
    raw_data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "period": self.period,
            "metrics": [
                {
                    "name": m.name,
                    "value": m.value,
                    "unit": m.unit,
                    "benchmark": m.benchmark,
                    "trend": m.trend,
                }
                for m in self.metrics
            ],
            "insights": self.insights,
            "recommendations": self.recommendations,
        }

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2, default=str))
        return path


@dataclass
class AnalyticsWorkflow:
    """Analytics workflow for marketing performance analysis.

    Combines:
    - Bright Data for scraping competitor metrics and benchmarks
    - NotebookLM for querying historical performance knowledge bases
    - Claude for generating insights and recommendations
    """

    config: AgentConfig
    claude: CMOAgentClient | None = None
    scraper: BrightDataScraper | None = None
    rag: NotebookLMRAG | None = None

    def __post_init__(self) -> None:
        if self.claude is None:
            self.claude = CMOAgentClient(config=self.config)
        if self.scraper is None:
            self.scraper = BrightDataScraper(config=self.config)
        if self.rag is None:
            self.rag = NotebookLMRAG(config=self.config)

    async def analyze_performance(
        self,
        campaign_name: str,
        metrics_data: dict[str, Any],
        period: str = "",
        knowledge_base_id: str | None = None,
    ) -> AnalyticsReport:
        """Analyze campaign performance data and generate insights.

        Args:
            campaign_name: Name of the campaign being analyzed.
            metrics_data: Raw metrics data (channel -> metric -> value).
            period: Reporting period description.
            knowledge_base_id: Optional notebook with historical data.

        Returns:
            AnalyticsReport with metrics, insights, and recommendations.
        """
        assert self.claude is not None

        # Parse metrics
        parsed_metrics: list[PerformanceMetric] = []
        for channel, channel_metrics in metrics_data.items():
            if isinstance(channel_metrics, dict):
                for metric_name, value in channel_metrics.items():
                    parsed_metrics.append(
                        PerformanceMetric(
                            name=f"{channel}/{metric_name}",
                            value=float(value) if isinstance(value, (int, float)) else 0,
                        )
                    )

        # Get historical context from knowledge base if available
        historical_context = ""
        if knowledge_base_id and self.rag is not None:
            result = await self.rag.query_notebook(
                knowledge_base_id,
                f"What are the historical performance benchmarks and trends for "
                f"campaigns similar to {campaign_name}?",
            )
            historical_context = result.answer

        # Generate analysis using Claude
        prompt = (
            f"Analyze the following marketing campaign performance data:\n\n"
            f"Campaign: {campaign_name}\n"
            f"Period: {period}\n\n"
            f"Metrics:\n{json.dumps(metrics_data, indent=2)}\n"
        )
        if historical_context:
            prompt += f"\nHistorical Context:\n{historical_context}\n"

        prompt += (
            "\nProvide your analysis in this exact JSON format:\n"
            '{"insights": ["insight1", "insight2", ...], '
            '"recommendations": ["rec1", "rec2", ...]}\n\n'
            "Focus on actionable insights and specific optimization recommendations."
        )

        analysis_text = await self.claude.query_simple(prompt)

        # Parse Claude's response
        insights: list[str] = []
        recommendations: list[str] = []
        try:
            # Try to extract JSON from the response
            for line in analysis_text.split("\n"):
                line = line.strip()
                if line.startswith("{"):
                    parsed = json.loads(line)
                    insights = parsed.get("insights", [])
                    recommendations = parsed.get("recommendations", [])
                    break
            else:
                # If no JSON found, try parsing the whole response
                parsed = json.loads(analysis_text)
                insights = parsed.get("insights", [])
                recommendations = parsed.get("recommendations", [])
        except (json.JSONDecodeError, ValueError):
            insights = [analysis_text]

        report = AnalyticsReport(
            title=f"Performance Report: {campaign_name}",
            period=period,
            metrics=parsed_metrics,
            insights=insights,
            recommendations=recommendations,
            raw_data=metrics_data,
        )

        # Save the report
        output_path = (
            self.config.ensure_output_dir()
            / "reports"
            / f"{campaign_name.lower().replace(' ', '_')}_report.json"
        )
        report.save(output_path)

        return report

    async def benchmark_competitors(
        self,
        competitor_urls: list[str],
        metrics_to_track: list[str] | None = None,
    ) -> dict[str, Any]:
        """Scrape competitor websites to gather benchmark data.

        Args:
            competitor_urls: URLs of competitor sites to analyze.
            metrics_to_track: Specific metrics to extract.

        Returns:
            Dict of competitor benchmarks.
        """
        assert self.scraper is not None
        results = await self.scraper.scrape_competitor_pages(competitor_urls)
        return {
            "competitors": [r.to_dict() for r in results],
            "urls_analyzed": len(competitor_urls),
        }

    async def generate_executive_summary(
        self,
        reports: list[AnalyticsReport],
    ) -> str:
        """Generate an executive summary from multiple analytics reports."""
        assert self.claude is not None

        reports_data = json.dumps(
            [r.to_dict() for r in reports],
            indent=2,
            default=str,
        )

        prompt = (
            f"Create an executive summary for the CMO based on these reports:\n\n"
            f"{reports_data}\n\n"
            f"The summary should include:\n"
            f"1. Top-line performance overview\n"
            f"2. Key wins and areas of concern\n"
            f"3. Strategic recommendations for the next period\n"
            f"4. Budget reallocation suggestions\n"
            f"\nKeep it concise and action-oriented."
        )

        return await self.claude.query_simple(prompt)
