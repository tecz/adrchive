"""Generate MADR 4.0 ADRs via Anthropic API."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

import anthropic

from adrchive.config import Config
from adrchive.naming import draft_filename, resolve_collision


def _load_drafter_instructions() -> str:
    """Load the shared drafter instructions used by both drafter.py and the /adr skill."""
    # Try the package-relative location (skill/ is inside the adrchive package)
    instructions_path = Path(__file__).parent / "skill" / "drafter-instructions.md"
    if instructions_path.is_file():
        return instructions_path.read_text()

    # Fallback: try importlib.resources
    try:
        ref = resources.files("adrchive").joinpath("skill/drafter-instructions.md")
        return ref.read_text()
    except (FileNotFoundError, TypeError):
        pass

    # Last resort: inline minimal instructions
    return (
        "Generate an Architecture Decision Record in MADR 4.0 format with YAML frontmatter "
        "(status, date, decision-makers, tags, supersedes, links) and sections: "
        "Context and Problem Statement, Considered Options, Decision Outcome with Consequences."
    )


DRAFTER_INSTRUCTIONS = _load_drafter_instructions()

SYSTEM_PROMPT = f"""\
You are an Architecture Decision Record writer. You produce high-quality ADRs \
in MADR 4.0 format.

{DRAFTER_INSTRUCTIONS}

IMPORTANT: Output ONLY the complete ADR markdown file — no preamble, no explanation, \
no code fences. Start with the --- frontmatter delimiter.\
"""


def draft_adr(
    *,
    title: str,
    summary: str,
    transcript_context: str | None = None,
    config: Config,
) -> str:
    """Generate a draft ADR via the Anthropic API.

    Args:
        title: The decision title (e.g., "Use Redis for Session Caching").
        summary: 1-2 sentence summary of the decision.
        transcript_context: Optional transcript excerpt for richer context.
        config: Project configuration.

    Returns:
        The complete ADR markdown content.
    """
    user_content = _build_user_prompt(title, summary, transcript_context)

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=config.drafter_model,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_content}],
    )

    return response.content[0].text  # type: ignore[union-attr]


def draft_and_save(
    *,
    title: str,
    summary: str,
    transcript_context: str | None = None,
    config: Config,
) -> Path:
    """Generate a draft ADR and save it to the drafts directory.

    Returns the path to the created draft file.
    """
    content = draft_adr(
        title=title,
        summary=summary,
        transcript_context=transcript_context,
        config=config,
    )

    config.draft_path.mkdir(parents=True, exist_ok=True)

    filename = draft_filename(title)
    filename = resolve_collision(filename, config.draft_path)
    filepath = config.draft_path / filename

    filepath.write_text(content)
    return filepath


def _build_user_prompt(
    title: str,
    summary: str,
    transcript_context: str | None,
) -> str:
    """Build the user message for the drafter API call."""
    parts = [
        "Write an ADR for the following decision:\n",
        f"**Title**: {title}\n",
        f"**Summary**: {summary}\n",
    ]

    if transcript_context:
        # Truncate to avoid blowing up the context window
        context = transcript_context
        if len(context) > 8000:
            context = context[:8000] + "\n[... truncated ...]"
        parts.append(
            f"**Transcript context** (use this to write a richer, more nuanced ADR):\n\n{context}\n"
        )

    parts.append(
        "Generate the complete ADR now. Use the full template if the summary and context "
        "provide enough detail; use the minimal template if information is sparse."
    )

    return "\n".join(parts)
