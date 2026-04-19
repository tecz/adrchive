"""Architectural Significance Test — detect decisions in transcripts via Anthropic API."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import anthropic

from adrchive.config import Config
from adrchive.transcript import Message

SYSTEM_PROMPT = """\
You are an architectural decision classifier. Your job is to analyze coding \
session transcripts and identify architecturally significant decisions.

A decision is architecturally significant if it meets ONE OR MORE of these criteria:

1. **Structural impact** — affects the system's high-level organization \
(choosing a framework, defining service boundaries)
2. **Non-functional requirements** — affects performance, security, scalability, \
reliability, or maintainability
3. **Dependencies** — introduces, removes, or replaces an external dependency \
(library, service, API)
4. **Data model** — changes how data is stored, structured, or accessed \
(schema design, database choice)
5. **Infrastructure** — affects deployment, hosting, CI/CD, or operational concerns
6. **Interfaces** — defines or changes API contracts, protocols, or integration points
7. **Irreversibility** — the decision is costly to reverse once implemented

Things that are NOT architecturally significant:
- Variable naming, formatting, or code style choices
- Routine bug fixes that don't change architecture
- Adding individual tests
- Minor refactors that don't change structure
- Choosing between equivalent syntax options

Respond with a JSON object containing a "decisions" array. Each decision has:
- "title": short noun phrase (e.g., "Use Redis for Session Caching")
- "summary": 1-2 sentence description of what was decided and why
- "confidence": float 0.0-1.0 indicating how confident you are this is a real \
architectural decision (not just discussion or speculation)
- "criteria_matched": list of which criteria matched (use the lowercase labels: \
"structural", "nfr", "dependencies", "data_model", "infrastructure", "interfaces", \
"irreversibility")

If no architectural decisions are found, return: {"decisions": []}

Be conservative. Only flag decisions that were actually MADE, not just discussed \
or considered. A high confidence score means the transcript shows a clear decision \
point, not just exploration.\
"""


@dataclass
class Decision:
    """A detected architectural decision."""

    title: str
    summary: str
    confidence: float
    criteria_matched: list[str] = field(default_factory=list)


def classify(messages: list[Message], config: Config) -> list[Decision]:
    """Classify transcript messages for architectural decisions.

    Returns decisions above the configured confidence threshold.
    """
    conversation_messages = [m for m in messages if m.is_conversation]
    if not conversation_messages:
        return []

    transcript_text = _format_for_classification(conversation_messages)

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=config.classifier_model,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": (
                    f"Analyze this transcript for architectural decisions:\n\n{transcript_text}"
                ),
            }
        ],
    )

    raw_text = response.content[0].text  # type: ignore[union-attr]
    decisions = _parse_response(raw_text)

    return [d for d in decisions if d.confidence >= config.min_confidence]


def _format_for_classification(messages: list[Message]) -> str:
    """Format conversation messages into a readable transcript."""
    lines = []
    for msg in messages:
        label = "USER" if msg.role == "user" else "ASSISTANT"
        # Truncate very long messages to keep classifier input focused
        content = msg.content
        if len(content) > 2000:
            content = content[:2000] + "\n[... truncated ...]"
        lines.append(f"{label}: {content}")
    return "\n\n".join(lines)


def _parse_response(text: str) -> list[Decision]:
    """Parse the classifier's JSON response into Decision objects."""
    # Handle markdown code fences that models sometimes add
    text = text.strip()
    if text.startswith("```"):
        # Strip ```json or ``` prefix and trailing ```
        lines = text.split("\n")
        lines = [line for line in lines if not line.strip().startswith("```")]
        text = "\n".join(lines)

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []

    if not isinstance(data, dict) or "decisions" not in data:
        return []

    decisions = []
    for item in data["decisions"]:
        try:
            decisions.append(
                Decision(
                    title=item["title"],
                    summary=item["summary"],
                    confidence=float(item["confidence"]),
                    criteria_matched=item.get("criteria_matched", []),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue

    return decisions
