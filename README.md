# CMO Marketing Automation Agent

A refined CMO (Chief Marketing Officer) automation agent powered by **Claude Agent SDK** with experimental team features, **Bright Data** web scraping, **NotebookLM** RAG infrastructure, and **Google Gemini** creative generation.

## Architecture

```
cmo_agent/
├── agent.py                 # Top-level CMO orchestrator
├── config.py                # Pydantic settings from .env
├── main.py                  # Typer CLI entry point
├── integrations/
│   ├── claude_client.py     # Claude Agent SDK + experimental teams
│   ├── bright_data.py       # Bright Data scraper client
│   ├── notebooklm.py        # NotebookLM CLI (nlm) RAG wrapper
│   └── gemini.py            # Gemini Imagen + Veo creative engine
├── tools/
│   ├── scraper_tools.py     # MCP tools for scraping
│   ├── rag_tools.py         # MCP tools for RAG queries
│   └── creative_tools.py    # MCP tools for image/video gen
├── workflows/
│   ├── market_research.py   # Research pipeline (scrape → RAG → insights)
│   ├── content_pipeline.py  # Content creation (research → copy → visuals)
│   ├── campaign_manager.py  # Campaign planning and execution
│   └── analytics.py         # Performance analysis and reporting
└── templates/
    └── prompts.py           # Jinja2 prompt templates
```

## Integrations

| Integration | Purpose | Package |
|---|---|---|
| Claude Agent SDK | Agent orchestration, copywriting, analysis (experimental teams) | `claude-agent-sdk` |
| Bright Data | Web scraping, competitive intelligence, search | `brightdata` |
| NotebookLM CLI | RAG knowledge bases, grounded research queries | `notebooklm-mcp-cli` |
| Google Gemini | Image generation (Imagen 4), video generation (Veo 3) | `google-genai` |

## Setup

```bash
# Install
pip install -e .

# Configure
cp .env.example .env
# Edit .env with your API keys

# NotebookLM authentication
nlm login

# Verify configuration
cmo-agent config-check
```

## Usage

### Interactive Session
```bash
cmo-agent interactive
```

### Market Research
```bash
cmo-agent research "AI-powered SaaS market" \
  --competitor https://competitor1.com \
  --competitor https://competitor2.com \
  --question "What are the growth opportunities?" \
  --output research_report.json
```

### Content Creation
```bash
cmo-agent content "Product Launch Announcement" \
  --type blog \
  --audience "enterprise CTOs" \
  --message "AI-native platform" \
  --tone professional \
  --visuals \
  --video
```

### Campaign Planning
```bash
cmo-agent campaign "ProductX" \
  --objective "Q1 product launch" \
  --audience "mid-market SaaS buyers" \
  --message "10x faster workflows" \
  --budget 50000 \
  --start 2026-03-01 \
  --end 2026-05-31
```

### Creative Generation
```bash
cmo-agent creatives "ProductX" \
  --desc "AI workflow automation platform" \
  --style professional
```

### Analytics
```bash
cmo-agent analyze "Q4 Campaign" \
  --metrics metrics.json \
  --period "2025-Q4" \
  --output report.json
```

### Knowledge Base Management
```bash
# Create a knowledge base
cmo-agent kb-create "Market Intelligence" \
  --url https://example.com/report1 \
  --url https://example.com/report2

# Query a knowledge base
cmo-agent kb-query NOTEBOOK_ID \
  --question "What are the key market trends?"
```

## Environment Variables

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Claude API key |
| `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` | Enable experimental multi-agent teams (`1`) |
| `BRIGHT_DATA_API_TOKEN` | Bright Data API token |
| `GEMINI_API_KEY` | Google Gemini API key |
| `NOTEBOOKLM_PROFILE` | NotebookLM CLI profile name |
| `CMO_AGENT_MODEL` | Claude model to use |
| `CMO_AGENT_OUTPUT_DIR` | Output directory for generated assets |
