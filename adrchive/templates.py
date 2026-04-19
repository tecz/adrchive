"""MADR 4.0 template rendering."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

import yaml


@dataclass
class ADRData:
    """Structured data for rendering an ADR template."""

    title: str
    context: str
    options: list[str]
    outcome: str

    status: str = "draft"
    decision_date: date | None = None
    decision_makers: list[str] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    supersedes: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)

    # Optional sections (omitted from output if empty)
    drivers: list[str] = field(default_factory=list)
    consequences: list[str] = field(default_factory=list)
    pros_cons: dict[str, list[str]] = field(default_factory=dict)
    more_info: str = ""


def _format_frontmatter(data: ADRData) -> str:
    """Render YAML frontmatter block."""
    decision_date = data.decision_date or date.today()

    fm: dict = {
        "status": data.status,
        "date": decision_date.isoformat(),
        "decision-makers": data.decision_makers,
        "tags": data.tags,
        "supersedes": data.supersedes,
        "links": data.links,
    }

    # Use block style for lists, default flow for empty lists
    return yaml.dump(fm, default_flow_style=None, sort_keys=False).rstrip()


def _format_bullet_list(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def _format_pros_cons(pros_cons: dict[str, list[str]]) -> str:
    sections = []
    for option, items in pros_cons.items():
        sections.append(f"### {option}\n")
        sections.append(_format_bullet_list(items))
    return "\n\n".join(sections)


def render_full(data: ADRData) -> str:
    """Render a full MADR 4.0 ADR."""
    parts = [
        f"---\n{_format_frontmatter(data)}\n---",
        f"# {data.title}",
        "## Context and Problem Statement\n",
        data.context,
    ]

    if data.drivers:
        parts.append("## Decision Drivers\n")
        parts.append(_format_bullet_list(data.drivers))

    parts.append("## Considered Options\n")
    parts.append(_format_bullet_list(data.options))

    parts.append("## Decision Outcome\n")
    parts.append(data.outcome)

    if data.consequences:
        parts.append("### Consequences\n")
        parts.append(_format_bullet_list(data.consequences))

    if data.pros_cons:
        parts.append("## Pros and Cons of the Options\n")
        parts.append(_format_pros_cons(data.pros_cons))

    if data.more_info:
        parts.append("## More Information\n")
        parts.append(data.more_info)

    return "\n\n".join(parts) + "\n"


def render_minimal(data: ADRData) -> str:
    """Render a minimal MADR 4.0 ADR (context, options, outcome only)."""
    parts = [
        f"---\n{_format_frontmatter(data)}\n---",
        f"# {data.title}",
        "## Context and Problem Statement\n",
        data.context,
        "## Considered Options\n",
        _format_bullet_list(data.options),
        "## Decision Outcome\n",
        data.outcome,
    ]

    return "\n\n".join(parts) + "\n"


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Parse YAML frontmatter and body from an ADR markdown file.

    Returns (frontmatter_dict, body_text). If no frontmatter is found,
    returns ({}, full_content).
    """
    if not content.startswith("---"):
        return {}, content

    # Find the closing ---
    end = content.find("---", 3)
    if end == -1:
        return {}, content

    fm_text = content[3:end].strip()
    body = content[end + 3 :].strip()

    try:
        fm = yaml.safe_load(fm_text)
    except yaml.YAMLError:
        return {}, content

    if not isinstance(fm, dict):
        return {}, content

    return fm, body
