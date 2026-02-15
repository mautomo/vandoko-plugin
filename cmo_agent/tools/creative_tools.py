"""Gemini creative tools exposed as MCP tools for the Claude agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from claude_code_sdk import tool, create_sdk_mcp_server

from cmo_agent.config import load_config
from cmo_agent.integrations.gemini import GeminiCreativeEngine


def _get_engine() -> GeminiCreativeEngine:
    return GeminiCreativeEngine(config=load_config())


@tool(
    name="generate_marketing_image",
    description=(
        "Generate a marketing image using Google Imagen. Provide a detailed prompt "
        "describing the desired image. Supports different aspect ratios for various "
        "marketing formats (social, banner, story)."
    ),
)
async def generate_marketing_image(
    prompt: str,
    aspect_ratio: str = "1:1",
    num_images: int = 1,
    output_name: str = "marketing_image",
) -> str:
    """Generate a marketing image."""
    engine = _get_engine()
    config = load_config()
    output_dir = config.ensure_output_dir() / "images"

    images = await engine.generate_image(
        prompt=prompt,
        output_path=output_dir,
        num_images=num_images,
        aspect_ratio=aspect_ratio,
    )

    paths = []
    for i, img in enumerate(images):
        path = output_dir / f"{output_name}_{i}.png"
        img.save(path)
        paths.append(str(path))

    return json.dumps({"generated_images": paths, "prompt": prompt, "count": len(paths)})


@tool(
    name="generate_marketing_video",
    description=(
        "Generate a marketing video using Google Veo. Provide a detailed prompt "
        "describing the desired video content. Videos are typically 5-8 seconds."
    ),
)
async def generate_marketing_video(
    prompt: str,
    aspect_ratio: str = "16:9",
    duration_seconds: int = 8,
    output_name: str = "marketing_video",
) -> str:
    """Generate a marketing video."""
    engine = _get_engine()
    config = load_config()
    output_dir = config.ensure_output_dir() / "videos"
    output_path = output_dir / f"{output_name}.mp4"

    video = await engine.generate_video(
        prompt=prompt,
        output_path=output_path,
        aspect_ratio=aspect_ratio,
        duration_seconds=duration_seconds,
    )

    return json.dumps({
        "video_path": str(video.output_path),
        "prompt": prompt,
        "aspect_ratio": aspect_ratio,
    })


@tool(
    name="generate_ad_creative_set",
    description=(
        "Generate a complete set of ad creatives for a product or campaign. "
        "Automatically creates images in multiple formats: social square (1:1), "
        "web banner (16:9), and story/reel (9:16)."
    ),
)
async def generate_ad_creative_set(
    product_name: str,
    description: str,
    style: str = "professional",
    formats: list[str] | None = None,
) -> str:
    """Generate ad creatives in multiple formats."""
    engine = _get_engine()
    results = await engine.generate_ad_creative(
        product_name=product_name,
        description=description,
        style=style,
        formats=formats,
    )

    output: dict[str, Any] = {}
    for fmt, images in results.items():
        output[fmt] = [str(img.output_path) for img in images if img.output_path]

    return json.dumps({
        "product": product_name,
        "style": style,
        "creatives": output,
    }, indent=2)


@tool(
    name="generate_promo_video",
    description=(
        "Generate a promotional video for a product or campaign. "
        "Creates a professional-quality video with cinematic style."
    ),
)
async def generate_promo_video(
    product_name: str,
    description: str,
    style: str = "cinematic",
    aspect_ratio: str = "16:9",
) -> str:
    """Generate a promotional video."""
    engine = _get_engine()
    video = await engine.generate_promo_video(
        product_name=product_name,
        description=description,
        style=style,
        aspect_ratio=aspect_ratio,
    )

    return json.dumps({
        "product": product_name,
        "video_path": str(video.output_path),
        "style": style,
    })


def create_creative_mcp_server() -> Any:
    """Create an MCP server with all creative tools registered."""
    return create_sdk_mcp_server(
        tools=[
            generate_marketing_image,
            generate_marketing_video,
            generate_ad_creative_set,
            generate_promo_video,
        ]
    )
