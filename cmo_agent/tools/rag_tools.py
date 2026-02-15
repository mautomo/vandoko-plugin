"""NotebookLM RAG tools exposed as MCP tools for the Claude agent."""

from __future__ import annotations

import json
from typing import Any

from claude_code_sdk import tool, create_sdk_mcp_server

from cmo_agent.config import load_config
from cmo_agent.integrations.notebooklm import NotebookLMRAG


def _get_rag() -> NotebookLMRAG:
    return NotebookLMRAG(config=load_config())


@tool(
    name="list_knowledge_bases",
    description="List all NotebookLM notebooks available as knowledge bases.",
)
async def list_knowledge_bases() -> str:
    """List all available notebooks."""
    rag = _get_rag()
    notebooks = await rag.list_notebooks()
    return json.dumps(
        [{"id": nb.notebook_id, "title": nb.title, "sources": nb.source_count} for nb in notebooks],
        indent=2,
    )


@tool(
    name="create_knowledge_base",
    description=(
        "Create a new NotebookLM knowledge base with URLs, text content, or files "
        "as sources. Returns the notebook ID for subsequent queries."
    ),
)
async def create_knowledge_base(
    title: str,
    urls: list[str] | None = None,
    texts: list[dict[str, str]] | None = None,
) -> str:
    """Create a knowledge base with sources."""
    rag = _get_rag()
    notebook_id = await rag.create_knowledge_base(
        title=title,
        urls=urls,
        texts=texts,
    )
    return json.dumps({"notebook_id": notebook_id, "title": title})


@tool(
    name="add_source_to_knowledge_base",
    description=(
        "Add a new source (URL or text) to an existing knowledge base. "
        "Use this to expand a notebook with additional research material."
    ),
)
async def add_source_to_knowledge_base(
    notebook_id: str,
    url: str | None = None,
    text: str | None = None,
    title: str = "",
) -> str:
    """Add a source to an existing notebook."""
    rag = _get_rag()
    if url:
        result = await rag.add_source_url(notebook_id, url)
    elif text:
        result = await rag.add_source_text(notebook_id, text, title)
    else:
        return json.dumps({"error": "Provide either url or text"})
    return json.dumps({"status": "added", "result": result})


@tool(
    name="query_knowledge_base",
    description=(
        "Query a knowledge base with a question to get a grounded, citation-backed answer. "
        "Useful for research-backed marketing decisions and content creation."
    ),
)
async def query_knowledge_base(notebook_id: str, question: str) -> str:
    """Query a notebook for grounded answers."""
    rag = _get_rag()
    result = await rag.query_notebook(notebook_id, question)
    return json.dumps(
        {"answer": result.answer, "sources": result.sources, "notebook_id": result.notebook_id},
        indent=2,
    )


@tool(
    name="research_questions",
    description=(
        "Run multiple research questions against a knowledge base simultaneously. "
        "Returns grounded answers for each question."
    ),
)
async def research_questions(notebook_id: str, questions: list[str]) -> str:
    """Run multiple queries against a notebook."""
    rag = _get_rag()
    results = await rag.research_query(notebook_id, questions)
    return json.dumps(
        [
            {"question": q, "answer": r.answer, "sources": r.sources}
            for q, r in zip(questions, results)
        ],
        indent=2,
    )


@tool(
    name="web_research",
    description=(
        "Trigger NotebookLM's built-in web research to find and analyze "
        "information about a marketing topic."
    ),
)
async def web_research(topic: str) -> str:
    """Start web research on a topic."""
    rag = _get_rag()
    result = await rag.start_web_research(topic)
    return json.dumps({"topic": topic, "result": result})


def create_rag_mcp_server() -> Any:
    """Create an MCP server with all RAG tools registered."""
    return create_sdk_mcp_server(
        tools=[
            list_knowledge_bases,
            create_knowledge_base,
            add_source_to_knowledge_base,
            query_knowledge_base,
            research_questions,
            web_research,
        ]
    )
