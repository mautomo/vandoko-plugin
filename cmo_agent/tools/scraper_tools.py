"""Bright Data scraper tools exposed as MCP tools for the Claude agent."""

from __future__ import annotations

import json
from typing import Any

from claude_code_sdk import tool, create_sdk_mcp_server

from cmo_agent.config import load_config
from cmo_agent.integrations.bright_data import BrightDataScraper


def _get_scraper() -> BrightDataScraper:
    return BrightDataScraper(config=load_config())


@tool(
    name="scrape_url",
    description=(
        "Scrape a single URL to extract its content. Returns structured data "
        "from the page. Useful for competitive intelligence, market research, "
        "and content analysis."
    ),
)
async def scrape_url(url: str) -> str:
    """Scrape a URL and return its content."""
    scraper = _get_scraper()
    result = await scraper.scrape_url(url)
    return json.dumps(result.to_dict(), indent=2, default=str)


@tool(
    name="scrape_multiple_urls",
    description=(
        "Scrape multiple URLs concurrently. Useful for batch competitor analysis "
        "or gathering data from multiple sources at once."
    ),
)
async def scrape_multiple_urls(urls: list[str]) -> str:
    """Scrape multiple URLs concurrently."""
    scraper = _get_scraper()
    results = await scraper.scrape_urls(urls)
    return json.dumps([r.to_dict() for r in results], indent=2, default=str)


@tool(
    name="search_google",
    description=(
        "Search Google for a query and return structured results including titles, "
        "URLs, and snippets. Useful for market research and trend analysis."
    ),
)
async def search_google(
    query: str,
    num_results: int = 10,
    location: str | None = None,
) -> str:
    """Search Google and return structured results."""
    scraper = _get_scraper()
    results = await scraper.search_google(query, num_results, location)
    return json.dumps(results, indent=2, default=str)


@tool(
    name="research_topic",
    description=(
        "Research a marketing topic by searching Google, then scraping the top "
        "results for detailed content. Returns search results and scraped content."
    ),
)
async def research_topic(topic: str, num_sources: int = 10) -> str:
    """Research a topic end-to-end: search + scrape."""
    scraper = _get_scraper()
    result = await scraper.research_topic(topic, num_sources)
    return json.dumps(result, indent=2, default=str)


@tool(
    name="scrape_competitor_sites",
    description=(
        "Scrape competitor websites for competitive intelligence. Provide "
        "a list of competitor URLs to analyze their messaging, pricing, and positioning."
    ),
)
async def scrape_competitor_sites(competitor_urls: list[str]) -> str:
    """Scrape competitor websites."""
    scraper = _get_scraper()
    results = await scraper.scrape_competitor_pages(competitor_urls)
    return json.dumps([r.to_dict() for r in results], indent=2, default=str)


@tool(
    name="scrape_social_profiles",
    description=(
        "Scrape social media profiles to analyze content strategy, engagement, "
        "and audience. Specify the platform and profile URLs."
    ),
)
async def scrape_social_profiles(platform: str, profile_urls: list[str]) -> str:
    """Scrape social media profiles."""
    scraper = _get_scraper()
    results = await scraper.scrape_social_profiles(platform, profile_urls)
    return json.dumps([r.to_dict() for r in results], indent=2, default=str)


def create_scraper_mcp_server() -> Any:
    """Create an MCP server with all scraper tools registered."""
    return create_sdk_mcp_server(
        tools=[
            scrape_url,
            scrape_multiple_urls,
            search_google,
            research_topic,
            scrape_competitor_sites,
            scrape_social_profiles,
        ]
    )
