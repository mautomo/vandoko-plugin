"""Content creation pipeline combining RAG research, Claude copy, and Gemini visuals."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmo_agent.config import AgentConfig
from cmo_agent.integrations.claude_client import CMOAgentClient
from cmo_agent.integrations.gemini import GeminiCreativeEngine
from cmo_agent.integrations.notebooklm import NotebookLMRAG


@dataclass
class ContentPiece:
    """A single content deliverable with text and optional visuals."""

    title: str
    content_type: str  # blog, social, email, ad, landing_page
    body: str
    images: list[Path] = field(default_factory=list)
    video: Path | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "content_type": self.content_type,
            "body": self.body,
            "images": [str(p) for p in self.images],
            "video": str(self.video) if self.video else None,
            "metadata": self.metadata,
        }


@dataclass
class ContentBrief:
    """Content creation brief with research context."""

    topic: str
    content_type: str
    target_audience: str
    key_messages: list[str]
    tone: str = "professional"
    research_context: str = ""
    brand_guidelines: str = ""


@dataclass
class ContentPipeline:
    """End-to-end content creation pipeline.

    Pipeline stages:
    1. Research: Query NotebookLM knowledge base for topic context
    2. Brief: Generate a content brief with key messages and structure
    3. Draft: Use Claude to write the content copy
    4. Visuals: Generate supporting images/video via Gemini
    5. Package: Assemble the final content piece
    """

    config: AgentConfig
    claude: CMOAgentClient | None = None
    gemini: GeminiCreativeEngine | None = None
    rag: NotebookLMRAG | None = None

    def __post_init__(self) -> None:
        if self.claude is None:
            self.claude = CMOAgentClient(config=self.config)
        if self.gemini is None:
            self.gemini = GeminiCreativeEngine(config=self.config)
        if self.rag is None:
            self.rag = NotebookLMRAG(config=self.config)

    async def research_topic(
        self,
        knowledge_base_id: str,
        topic: str,
    ) -> str:
        """Pull research context from a NotebookLM knowledge base."""
        assert self.rag is not None
        result = await self.rag.query_notebook(
            knowledge_base_id,
            f"Provide a comprehensive summary of {topic} including key facts, "
            f"statistics, trends, and expert insights that would be useful for "
            f"creating marketing content.",
        )
        return result.answer

    async def generate_brief(self, brief: ContentBrief) -> str:
        """Generate a detailed content brief using Claude."""
        assert self.claude is not None
        prompt = (
            f"Create a detailed content brief for the following:\n"
            f"- Topic: {brief.topic}\n"
            f"- Type: {brief.content_type}\n"
            f"- Audience: {brief.target_audience}\n"
            f"- Key Messages: {', '.join(brief.key_messages)}\n"
            f"- Tone: {brief.tone}\n"
        )
        if brief.research_context:
            prompt += f"\nResearch Context:\n{brief.research_context}\n"
        if brief.brand_guidelines:
            prompt += f"\nBrand Guidelines:\n{brief.brand_guidelines}\n"

        prompt += (
            "\nProduce a structured brief with: headline options, outline, "
            "key talking points, CTA suggestions, and visual direction."
        )

        return await self.claude.query_simple(prompt)

    async def draft_content(self, brief: ContentBrief, detailed_brief: str) -> str:
        """Draft the content copy using Claude."""
        assert self.claude is not None
        prompt = (
            f"Write {brief.content_type} content based on this brief:\n\n"
            f"{detailed_brief}\n\n"
            f"Topic: {brief.topic}\n"
            f"Audience: {brief.target_audience}\n"
            f"Tone: {brief.tone}\n\n"
            f"Write the complete, publish-ready content."
        )
        return await self.claude.query_simple(prompt)

    async def generate_visuals(
        self,
        brief: ContentBrief,
        include_video: bool = False,
    ) -> tuple[list[Path], Path | None]:
        """Generate visual assets using Gemini."""
        assert self.gemini is not None
        output_dir = self.config.ensure_output_dir() / "content" / brief.content_type

        # Determine image format based on content type
        format_map = {
            "social": "1:1",
            "blog": "16:9",
            "email": "16:9",
            "ad": "1:1",
            "landing_page": "16:9",
            "story": "9:16",
        }
        aspect_ratio = format_map.get(brief.content_type, "16:9")

        image_prompt = (
            f"Marketing image for {brief.topic}. "
            f"Target audience: {brief.target_audience}. "
            f"Style: {brief.tone}, clean, professional marketing design."
        )

        images = await self.gemini.generate_image(
            prompt=image_prompt,
            output_path=output_dir,
            aspect_ratio=aspect_ratio,
        )
        image_paths = [img.output_path for img in images if img.output_path]

        video_path: Path | None = None
        if include_video:
            video = await self.gemini.generate_video(
                prompt=(
                    f"Short promotional video for {brief.topic}. "
                    f"Style: {brief.tone}. Engaging and professional."
                ),
                output_path=output_dir / "promo.mp4",
                aspect_ratio=aspect_ratio if aspect_ratio in ("16:9", "9:16") else "16:9",
            )
            video_path = video.output_path

        return image_paths, video_path

    async def create_content(
        self,
        brief: ContentBrief,
        knowledge_base_id: str | None = None,
        include_visuals: bool = True,
        include_video: bool = False,
    ) -> ContentPiece:
        """Execute the full content creation pipeline.

        Args:
            brief: Content creation brief.
            knowledge_base_id: Optional NotebookLM notebook for research context.
            include_visuals: Whether to generate images.
            include_video: Whether to generate video.

        Returns:
            Complete ContentPiece with text and visual assets.
        """
        # Stage 1: Research
        if knowledge_base_id:
            brief.research_context = await self.research_topic(
                knowledge_base_id, brief.topic
            )

        # Stage 2: Brief
        detailed_brief = await self.generate_brief(brief)

        # Stage 3: Draft
        body = await self.draft_content(brief, detailed_brief)

        # Stage 4: Visuals
        images: list[Path] = []
        video: Path | None = None
        if include_visuals:
            images, video = await self.generate_visuals(brief, include_video)

        # Stage 5: Package
        return ContentPiece(
            title=brief.topic,
            content_type=brief.content_type,
            body=body,
            images=images,
            video=video,
            metadata={
                "audience": brief.target_audience,
                "tone": brief.tone,
                "key_messages": brief.key_messages,
                "knowledge_base_id": knowledge_base_id,
            },
        )
