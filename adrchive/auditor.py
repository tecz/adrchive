"""Scan codebase for undocumented architectural decisions and draft ADRs interactively."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import anthropic

from adrchive.config import Config
from adrchive.templates import parse_frontmatter

# ---------------------------------------------------------------------------
# Scan targets — files/patterns that signal architectural decisions
# ---------------------------------------------------------------------------

SCAN_TARGETS: list[tuple[str, str]] = [
    # (glob pattern, description of what it signals)
    ("Gemfile", "Ruby dependency choices"),
    ("package.json", "Node.js dependency and framework choices"),
    ("pyproject.toml", "Python dependency and build tool choices"),
    ("go.mod", "Go module and dependency choices"),
    ("Cargo.toml", "Rust dependency choices"),
    ("requirements.txt", "Python dependency choices"),
    ("composer.json", "PHP dependency choices"),
    ("db/schema.rb", "Database schema design decisions"),
    ("prisma/schema.prisma", "Database schema and ORM choices"),
    ("Dockerfile", "Container and deployment choices"),
    ("docker-compose.yml", "Service orchestration choices"),
    ("docker-compose.yaml", "Service orchestration choices"),
    (".github/workflows/*.yml", "CI/CD pipeline decisions"),
    (".github/workflows/*.yaml", "CI/CD pipeline decisions"),
    (".gitlab-ci.yml", "CI/CD pipeline decisions"),
    ("Jenkinsfile", "CI/CD pipeline decisions"),
    (".env.example", "Environment configuration approach"),
    ("terraform/*.tf", "Infrastructure-as-code choices"),
    ("pulumi/*.ts", "Infrastructure-as-code choices"),
    ("pulumi/*.py", "Infrastructure-as-code choices"),
]

# Max bytes to read from any single file for context
MAX_FILE_READ = 4000


@dataclass
class ScanResult:
    """A file found during codebase scanning."""

    path: Path
    description: str
    excerpt: str  # truncated file contents for API context


@dataclass
class Gap:
    """An undocumented architectural decision identified by the auditor."""

    title: str
    description: str
    suggested_questions: list[str] = field(default_factory=list)


@dataclass
class GapResponse:
    """User's answers to audit questions for a single gap."""

    gap: Gap
    answers: dict[str, str]  # question -> answer


def scan_codebase(project_dir: Path) -> list[ScanResult]:
    """Scan the project for files that signal architectural decisions."""
    results: list[ScanResult] = []
    seen_paths: set[Path] = set()

    for pattern, description in SCAN_TARGETS:
        for match in project_dir.glob(pattern):
            if match in seen_paths or not match.is_file():
                continue
            seen_paths.add(match)

            try:
                raw = match.read_text(errors="replace")
                excerpt = raw[:MAX_FILE_READ]
                if len(raw) > MAX_FILE_READ:
                    excerpt += "\n[... truncated ...]"
            except OSError:
                continue

            results.append(
                ScanResult(
                    path=match,
                    description=description,
                    excerpt=excerpt,
                )
            )

    return results


def get_existing_decisions(config: Config) -> list[str]:
    """Read existing ADR titles and summaries to avoid duplicating them."""
    decisions: list[str] = []

    if not config.adr_path.is_dir():
        return decisions

    for f in config.adr_path.glob("*.md"):
        if f.name == "INDEX.md":
            continue
        try:
            content = f.read_text()
        except OSError:
            continue

        fm, body = parse_frontmatter(content)
        title = f.stem
        for line in body.splitlines():
            if line.strip().startswith("# "):
                title = line.strip()[2:]
                break

        status = fm.get("status", "unknown")
        decisions.append(f"{title} (status: {status})")

    # Also include drafts
    if config.draft_path.is_dir():
        for f in config.draft_path.glob("*.md"):
            try:
                content = f.read_text()
            except OSError:
                continue
            _, body = parse_frontmatter(content)
            title = f.stem
            for line in body.splitlines():
                if line.strip().startswith("# "):
                    title = line.strip()[2:]
                    break
            decisions.append(f"{title} (status: draft)")

    return decisions


IDENTIFY_GAPS_PROMPT = """\
You are an architectural decision auditor. Given a codebase scan and a list of \
existing Architecture Decision Records (ADRs), identify architectural decisions \
that are implied by the code but NOT yet documented.

Focus on decisions that matter — framework choices, database selections, \
deployment strategies, key library adoptions, schema design approaches, \
authentication methods, API design patterns, etc.

Do NOT flag:
- Decisions already covered by existing ADRs
- Minor or obvious choices (using .gitignore, having a README)
- Standard language idioms or conventions

For each gap you identify, provide:
1. A short title (noun phrase, like an ADR title)
2. A 1-2 sentence description of what decision the code implies
3. 3-4 targeted questions to ask the developer to fill in the context \
(why this was chosen, what alternatives were considered, when, consequences)

Respond with a JSON object:
```json
{
  "gaps": [
    {
      "title": "Use PostgreSQL for Persistence",
      "description": "PostgreSQL is the primary database but there's no ADR documenting why.",
      "suggested_questions": [
        "Why did you choose PostgreSQL over alternatives like MySQL or MongoDB?",
        "What alternatives did you evaluate?",
        "Roughly when was this decided?",
        "Any consequences or constraints this created?"
      ]
    }
  ]
}
```

If no undocumented decisions are found, return: {"gaps": []}
"""


def identify_gaps(
    scan_results: list[ScanResult],
    existing_decisions: list[str],
    config: Config,
) -> list[Gap]:
    """Call the API to identify undocumented architectural decisions."""
    if not scan_results:
        return []

    # Build context for the API
    files_context = "\n\n".join(
        f"### {r.path.name} ({r.description})\n```\n{r.excerpt}\n```" for r in scan_results
    )

    existing_context = (
        "None" if not existing_decisions else "\n".join(f"- {d}" for d in existing_decisions)
    )

    user_message = (
        f"## Codebase Files\n\n{files_context}\n\n"
        f"## Existing ADRs\n\n{existing_context}\n\n"
        "Identify undocumented architectural decisions."
    )

    client = anthropic.Anthropic()
    response = client.messages.create(
        model=config.drafter_model,  # Use the more capable model for gap analysis
        max_tokens=4096,
        system=IDENTIFY_GAPS_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    return _parse_gaps_response(response.content[0].text)  # type: ignore[union-attr]


def _parse_gaps_response(text: str) -> list[Gap]:
    """Parse the API's JSON response into Gap objects."""
    import json

    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = [line for line in lines if not line.strip().startswith("```")]
        text = "\n".join(lines)

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []

    if not isinstance(data, dict) or "gaps" not in data:
        return []

    gaps = []
    for item in data["gaps"]:
        try:
            gaps.append(
                Gap(
                    title=item["title"],
                    description=item["description"],
                    suggested_questions=item.get("suggested_questions", []),
                )
            )
        except (KeyError, TypeError):
            continue

    return gaps


def draft_from_responses(
    response: GapResponse,
    config: Config,
) -> Path:
    """Generate and save a draft ADR from the user's answers to audit questions."""
    from adrchive.drafter import draft_and_save

    # Build a rich summary from the Q&A
    qa_context = "\n".join(
        f"Q: {question}\nA: {answer}" for question, answer in response.answers.items()
    )

    summary = f"{response.gap.description}\n\nDeveloper context:\n{qa_context}"

    return draft_and_save(
        title=response.gap.title,
        summary=summary,
        config=config,
    )
