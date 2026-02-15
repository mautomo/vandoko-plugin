"""NotebookLM CLI integration for RAG-based knowledge management."""

from __future__ import annotations

import asyncio
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cmo_agent.config import AgentConfig


@dataclass
class NotebookInfo:
    """Metadata about a NotebookLM notebook."""

    notebook_id: str
    title: str
    source_count: int = 0


@dataclass
class QueryResult:
    """Result from querying a NotebookLM notebook."""

    answer: str
    sources: list[dict[str, Any]]
    notebook_id: str


@dataclass
class NotebookLMRAG:
    """NotebookLM CLI wrapper for RAG infrastructure.

    Uses the `nlm` CLI tool (from notebooklm-mcp-cli) to manage notebooks,
    add sources, and query knowledge bases for grounded marketing insights.
    """

    config: AgentConfig
    _profile: str = field(default="default", init=False)

    def __post_init__(self) -> None:
        self._profile = self.config.notebooklm_profile

    def _run_nlm(self, *args: str, timeout: int = 120) -> subprocess.CompletedProcess[str]:
        """Execute an nlm CLI command."""
        cmd = ["nlm", "--profile", self._profile, *args]
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )

    async def _run_nlm_async(self, *args: str, timeout: int = 120) -> str:
        """Execute an nlm CLI command asynchronously."""
        cmd = ["nlm", "--profile", self._profile, *args]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        if proc.returncode != 0:
            raise RuntimeError(
                f"nlm command failed (exit {proc.returncode}): {stderr.decode()}"
            )
        return stdout.decode()

    async def list_notebooks(self) -> list[NotebookInfo]:
        """List all available notebooks."""
        output = await self._run_nlm_async("notebook", "list", "--json")
        try:
            notebooks_data = json.loads(output)
        except json.JSONDecodeError:
            return []

        return [
            NotebookInfo(
                notebook_id=nb.get("id", ""),
                title=nb.get("title", ""),
                source_count=nb.get("source_count", 0),
            )
            for nb in notebooks_data
        ]

    async def create_notebook(self, title: str) -> str:
        """Create a new notebook and return its ID."""
        output = await self._run_nlm_async("notebook", "create", "--title", title)
        # Parse the notebook ID from output
        for line in output.strip().split("\n"):
            if "id" in line.lower() or line.strip().startswith("{"):
                try:
                    data = json.loads(line.strip())
                    return data.get("id", data.get("notebook_id", line.strip()))
                except json.JSONDecodeError:
                    pass
        return output.strip()

    async def add_source_url(self, notebook_id: str, url: str) -> str:
        """Add a URL source to a notebook."""
        output = await self._run_nlm_async(
            "source", "add", "--notebook", notebook_id, "--url", url
        )
        return output.strip()

    async def add_source_text(self, notebook_id: str, text: str, title: str = "") -> str:
        """Add text content as a source to a notebook."""
        args = ["source", "add", "--notebook", notebook_id, "--text", text]
        if title:
            args.extend(["--title", title])
        output = await self._run_nlm_async(*args)
        return output.strip()

    async def add_source_file(self, notebook_id: str, file_path: Path) -> str:
        """Add a local file as a source to a notebook."""
        output = await self._run_nlm_async(
            "source", "add", "--notebook", notebook_id, "--file", str(file_path)
        )
        return output.strip()

    async def query_notebook(self, notebook_id: str, question: str) -> QueryResult:
        """Query a notebook with a question and get a grounded answer."""
        output = await self._run_nlm_async(
            "notebook", "query", "--notebook", notebook_id, "--query", question
        )
        try:
            data = json.loads(output)
            return QueryResult(
                answer=data.get("answer", output),
                sources=data.get("sources", []),
                notebook_id=notebook_id,
            )
        except json.JSONDecodeError:
            return QueryResult(
                answer=output.strip(),
                sources=[],
                notebook_id=notebook_id,
            )

    async def create_knowledge_base(
        self,
        title: str,
        urls: list[str] | None = None,
        texts: list[dict[str, str]] | None = None,
        files: list[Path] | None = None,
    ) -> str:
        """Create a notebook and populate it with multiple sources.

        Args:
            title: Notebook title.
            urls: List of URLs to add as sources.
            texts: List of dicts with 'title' and 'content' keys.
            files: List of local file paths to add.

        Returns:
            The notebook ID.
        """
        notebook_id = await self.create_notebook(title)

        tasks: list[Any] = []
        if urls:
            tasks.extend(self.add_source_url(notebook_id, url) for url in urls)
        if texts:
            tasks.extend(
                self.add_source_text(notebook_id, t["content"], t.get("title", ""))
                for t in texts
            )
        if files:
            tasks.extend(self.add_source_file(notebook_id, f) for f in files)

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        return notebook_id

    async def research_query(
        self,
        notebook_id: str,
        questions: list[str],
    ) -> list[QueryResult]:
        """Run multiple research queries against a notebook."""
        tasks = [self.query_notebook(notebook_id, q) for q in questions]
        return await asyncio.gather(*tasks)

    async def start_web_research(self, topic: str) -> str:
        """Trigger NotebookLM's built-in web research on a topic."""
        output = await self._run_nlm_async("research", "start", "--query", topic)
        return output.strip()
