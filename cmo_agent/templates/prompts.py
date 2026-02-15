"""Jinja2 prompt templates for structured agent interactions."""

from __future__ import annotations

from jinja2 import Template


MARKET_RESEARCH_BRIEF = Template("""\
## Market Research Brief

**Industry/Topic:** {{ topic }}
**Date:** {{ date }}

### Objective
Conduct comprehensive market research on {{ topic }} to inform marketing strategy.

### Research Scope
{% if competitor_urls %}
#### Competitors to Analyze
{% for url in competitor_urls %}
- {{ url }}
{% endfor %}
{% endif %}

{% if research_questions %}
#### Key Questions
{% for q in research_questions %}
1. {{ q }}
{% endfor %}
{% endif %}

### Required Deliverables
1. Market overview and sizing
2. Competitive landscape analysis
3. Audience segmentation insights
4. Trend analysis and forecasts
5. Strategic recommendations

### Tools Available
- **Bright Data**: Scrape competitor websites, search engines, and social media
- **NotebookLM**: Create knowledge base from research, query for grounded insights
""")


CAMPAIGN_STRATEGY = Template("""\
## Campaign Strategy Brief

**Product/Brand:** {{ product_name }}
**Objective:** {{ objective }}
**Target Audience:** {{ target_audience }}
**Budget:** ${{ "%.2f"|format(budget) }}
**Timeline:** {{ start_date }} to {{ end_date }}

### Channels
{% for channel in channels %}
- **{{ channel.name }}** ({{ "%.0f"|format(channel.budget_pct) }}% budget)
  - Content: {{ channel.content_types|join(", ") }}
  - KPIs: {{ channel.kpis|join(", ") }}
{% endfor %}

### Key Messages
{% for msg in key_messages %}
1. {{ msg }}
{% endfor %}

### Deliverables Required
1. Campaign strategy document
2. Content for each channel
3. Ad creatives (images + video)
4. Performance tracking framework

### Tools Available
- **Claude**: Strategy development, copywriting, analysis
- **Bright Data**: Market research, competitive intelligence
- **NotebookLM**: Knowledge management, research-backed content
- **Gemini Imagen**: Ad images, social graphics, banners
- **Gemini Veo**: Promotional videos, social video content
""")


CONTENT_BRIEF = Template("""\
## Content Brief

**Topic:** {{ topic }}
**Type:** {{ content_type }}
**Audience:** {{ target_audience }}
**Tone:** {{ tone }}

### Key Messages
{% for msg in key_messages %}
- {{ msg }}
{% endfor %}

{% if research_context %}
### Research Context
{{ research_context }}
{% endif %}

{% if brand_guidelines %}
### Brand Guidelines
{{ brand_guidelines }}
{% endif %}

### Requirements
- Write complete, publish-ready {{ content_type }} content
- Maintain {{ tone }} tone throughout
- Include clear call-to-action
- Optimize for the target audience
""")


ANALYTICS_REPORT = Template("""\
## Performance Analysis Request

**Campaign:** {{ campaign_name }}
**Period:** {{ period }}

### Metrics Data
```json
{{ metrics_json }}
```

{% if historical_context %}
### Historical Context
{{ historical_context }}
{% endif %}

### Analysis Required
1. Performance vs. benchmarks
2. Channel-by-channel breakdown
3. Key insights and patterns
4. Optimization recommendations
5. Budget reallocation suggestions
""")


EXECUTIVE_SUMMARY = Template("""\
## Executive Summary Request

Synthesize the following campaign reports into a CMO-level executive briefing.

### Reports
{% for report in reports %}
#### {{ report.title }}
- Period: {{ report.period }}
- Key Metrics: {{ report.metrics|length }} tracked
- Insights: {{ report.insights|length }} identified
{% endfor %}

### Required Format
1. **Performance Snapshot**: Top-line numbers
2. **Wins**: What worked well
3. **Concerns**: Areas needing attention
4. **Actions**: Specific next steps with owners
5. **Budget**: Reallocation recommendations
""")
