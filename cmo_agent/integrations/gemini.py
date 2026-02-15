"""Google Gemini SDK integration for image and video generation."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

from cmo_agent.config import AgentConfig


@dataclass
class GeneratedImage:
    """Result from an image generation request."""

    prompt: str
    image_data: Any
    output_path: Path | None = None

    def save(self, path: Path) -> Path:
        """Save the generated image to disk."""
        path.parent.mkdir(parents=True, exist_ok=True)
        self.image_data.save(str(path))
        self.output_path = path
        return path


@dataclass
class GeneratedVideo:
    """Result from a video generation request."""

    prompt: str
    video_data: Any
    output_path: Path | None = None

    def save(self, path: Path) -> Path:
        """Save the generated video to disk."""
        path.parent.mkdir(parents=True, exist_ok=True)
        self.video_data.save(str(path))
        self.output_path = path
        return path


@dataclass
class GeminiCreativeEngine:
    """Google Gemini integration for marketing creative generation.

    Uses Imagen models for image generation and Veo models for video generation
    via the google-genai SDK.
    """

    config: AgentConfig
    image_model: str = "imagen-4.0-generate-001"
    video_model: str = "veo-3.0-generate-001"
    _client: genai.Client | None = field(default=None, init=False, repr=False)

    def _get_client(self) -> genai.Client:
        if self._client is None:
            if self.config.gemini_use_vertex:
                self._client = genai.Client(
                    vertexai=True,
                    project=self.config.gcp_project,
                    location=self.config.gcp_location,
                )
            else:
                self._client = genai.Client(api_key=self.config.gemini_api_key)
        return self._client

    async def generate_image(
        self,
        prompt: str,
        output_path: Path | None = None,
        num_images: int = 1,
        aspect_ratio: str | None = None,
        mime_type: str = "image/png",
    ) -> list[GeneratedImage]:
        """Generate marketing images using Imagen.

        Args:
            prompt: Description of the image to generate.
            output_path: Directory to save images to.
            num_images: Number of image variants to generate.
            aspect_ratio: Aspect ratio (e.g., "16:9", "1:1", "9:16").
            mime_type: Output format.

        Returns:
            List of GeneratedImage objects.
        """
        client = self._get_client()

        config = types.GenerateImagesConfig(
            number_of_images=num_images,
            output_mime_type=mime_type,
            include_rai_reason=True,
        )
        if aspect_ratio:
            config.aspect_ratio = aspect_ratio

        response = await asyncio.to_thread(
            client.models.generate_images,
            model=self.image_model,
            prompt=prompt,
            config=config,
        )

        results: list[GeneratedImage] = []
        for i, gen_image in enumerate(response.generated_images):
            img = GeneratedImage(prompt=prompt, image_data=gen_image.image)
            if output_path:
                ext = "png" if "png" in mime_type else "jpeg"
                save_path = output_path / f"image_{i}.{ext}"
                img.save(save_path)
            results.append(img)

        return results

    async def generate_video(
        self,
        prompt: str,
        output_path: Path | None = None,
        aspect_ratio: str = "16:9",
        duration_seconds: int = 8,
        poll_interval: int = 10,
        poll_timeout: int = 600,
    ) -> GeneratedVideo:
        """Generate a marketing video using Veo.

        Args:
            prompt: Description of the video to generate.
            output_path: Path to save the video file.
            aspect_ratio: Video aspect ratio ("16:9" or "9:16").
            duration_seconds: Video duration in seconds.
            poll_interval: Seconds between status checks.
            poll_timeout: Max seconds to wait for generation.

        Returns:
            GeneratedVideo object.
        """
        client = self._get_client()

        config = types.GenerateVideosConfig(
            aspect_ratio=aspect_ratio,
            number_of_videos=1,
            duration_seconds=duration_seconds,
        )

        operation = await asyncio.to_thread(
            client.models.generate_videos,
            model=self.video_model,
            prompt=prompt,
            config=config,
        )

        # Poll until video generation completes
        elapsed = 0
        while not operation.done:
            if elapsed >= poll_timeout:
                raise TimeoutError(f"Video generation timed out after {poll_timeout}s")
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval
            operation = await asyncio.to_thread(
                client.operations.get, operation
            )

        generated = operation.response.generated_videos[0]

        # Download the video file
        await asyncio.to_thread(client.files.download, file=generated.video)

        video = GeneratedVideo(prompt=prompt, video_data=generated.video)
        if output_path:
            video.save(output_path)

        return video

    async def generate_ad_creative(
        self,
        product_name: str,
        description: str,
        style: str = "professional",
        formats: list[str] | None = None,
    ) -> dict[str, list[GeneratedImage]]:
        """Generate a set of ad creatives for different formats.

        Args:
            product_name: Name of the product/brand.
            description: Product/campaign description.
            style: Visual style (professional, playful, bold, minimal).
            formats: List of formats to generate (e.g., ["social_square", "banner", "story"]).

        Returns:
            Dict mapping format names to generated images.
        """
        if formats is None:
            formats = ["social_square", "banner", "story"]

        format_specs: dict[str, dict[str, str]] = {
            "social_square": {"aspect_ratio": "1:1", "suffix": "social media post"},
            "banner": {"aspect_ratio": "16:9", "suffix": "web banner advertisement"},
            "story": {"aspect_ratio": "9:16", "suffix": "story/reel format"},
            "thumbnail": {"aspect_ratio": "16:9", "suffix": "video thumbnail"},
        }

        output_dir = self.config.ensure_output_dir() / "ad_creatives" / product_name.lower().replace(" ", "_")
        results: dict[str, list[GeneratedImage]] = {}

        for fmt in formats:
            spec = format_specs.get(fmt, format_specs["social_square"])
            prompt = (
                f"{style.capitalize()} {spec['suffix']} for {product_name}. "
                f"{description}. High quality marketing creative, clean design."
            )
            images = await self.generate_image(
                prompt=prompt,
                output_path=output_dir / fmt,
                aspect_ratio=spec["aspect_ratio"],
            )
            results[fmt] = images

        return results

    async def generate_promo_video(
        self,
        product_name: str,
        description: str,
        style: str = "cinematic",
        aspect_ratio: str = "16:9",
    ) -> GeneratedVideo:
        """Generate a promotional video for a product or campaign.

        Args:
            product_name: Name of the product/brand.
            description: Description of what the video should show.
            style: Visual style for the video.
            aspect_ratio: Video aspect ratio.

        Returns:
            GeneratedVideo object.
        """
        prompt = (
            f"{style.capitalize()} promotional video for {product_name}. "
            f"{description}. Professional marketing quality, engaging visuals."
        )

        output_dir = self.config.ensure_output_dir() / "videos"
        output_path = output_dir / f"{product_name.lower().replace(' ', '_')}_promo.mp4"

        return await self.generate_video(
            prompt=prompt,
            output_path=output_path,
            aspect_ratio=aspect_ratio,
        )
