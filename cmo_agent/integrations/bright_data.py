"""Bright Data scraper integration for market research and competitive intelligence."""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from brightdata import BrightDataClient, SyncBrightDataClient

from cmo_agent.config import AgentConfig


@dataclass
class ScrapeResult:
    """Structured result from a Bright Data scrape operation."""

    url: str
    data: Any
    status: str
    timing_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "url": self.url,
            "data": self.data,
            "status": self.status,
            "timing_ms": self.timing_ms,
        }


@dataclass
class BrightDataScraper:
    """Bright Data scraper client for market research data collection.

    Supports scraping competitor websites, social media platforms,
    search engines, and structured data extraction from major platforms.
    """

    config: AgentConfig
    _client: BrightDataClient | None = field(default=None, init=False, repr=False)

    async def _get_client(self) -> BrightDataClient:
        if self._client is None:
            self._client = BrightDataClient()
        return self._client

    async def scrape_url(
        self,
        url: str,
        fallback_to_browser: bool = True,
    ) -> ScrapeResult:
        """Scrape a single URL and return structured data."""
        client = await self._get_client()
        async with client:
            result = await client.scrape_url(
                url=url,
                fallback_to_browser_api=fallback_to_browser,
            )
            return ScrapeResult(
                url=url,
                data=result.data,
                status="success",
                timing_ms=getattr(result, "total_time_ms", None),
            )

    async def scrape_urls(
        self,
        urls: list[str],
        fallback_to_browser: bool = True,
    ) -> list[ScrapeResult]:
        """Scrape multiple URLs concurrently."""
        client = await self._get_client()
        async with client:
            tasks = [
                client.scrape_url(url=url, fallback_to_browser_api=fallback_to_browser)
                for url in urls
            ]
            raw_results = await asyncio.gather(*tasks, return_exceptions=True)

        results: list[ScrapeResult] = []
        for url, raw in zip(urls, raw_results):
            if isinstance(raw, Exception):
                results.append(ScrapeResult(url=url, data=str(raw), status="error"))
            else:
                results.append(
                    ScrapeResult(
                        url=url,
                        data=raw.data,
                        status="success",
                        timing_ms=getattr(raw, "total_time_ms", None),
                    )
                )
        return results

    async def search_google(
        self,
        query: str,
        num_results: int = 10,
        location: str | None = None,
    ) -> list[dict[str, Any]]:
        """Search Google via Bright Data and return structured results."""
        client = await self._get_client()
        async with client:
            results = await client.search.google(
                query=query,
                num_results=num_results,
                location=location,
            )
            return results if isinstance(results, list) else [results]

    async def scrape_competitor_pages(
        self,
        competitor_urls: list[str],
    ) -> list[ScrapeResult]:
        """Scrape competitor websites for competitive intelligence."""
        return await self.scrape_urls(competitor_urls)

    async def scrape_social_profiles(
        self,
        platform: str,
        profile_urls: list[str],
    ) -> list[ScrapeResult]:
        """Scrape social media profiles for audience and content analysis."""
        return await self.scrape_urls(profile_urls, fallback_to_browser=True)

    async def research_topic(
        self,
        topic: str,
        num_sources: int = 10,
    ) -> dict[str, Any]:
        """Research a marketing topic by searching and scraping top results."""
        search_results = await self.search_google(topic, num_results=num_sources)
        urls = [r.get("url", r.get("link", "")) for r in search_results if r]
        urls = [u for u in urls if u][:num_sources]

        scraped = await self.scrape_urls(urls)
        return {
            "topic": topic,
            "search_results": search_results,
            "scraped_sources": [s.to_dict() for s in scraped],
            "source_count": len(scraped),
        }

    def save_results(self, results: list[ScrapeResult], output_path: Path) -> Path:
        """Save scrape results to a JSON file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        data = [r.to_dict() for r in results]
        output_path.write_text(json.dumps(data, indent=2, default=str))
        return output_path

    async def close(self) -> None:
        self._client = None
