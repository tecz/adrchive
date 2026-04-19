"""CLI entry point for adrchive."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

import click
import yaml

from adrchive.config import CONFIG_FILENAME, DEFAULTS, Config, load_config


@click.group()
def cli() -> None:
    """adrchive — AI-powered ADR generator for Claude Code."""


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------

CLAUDE_MD_SECTION = """\

## Architecture Decision Records

This project uses Architecture Decision Records (ADRs) to document significant
architectural decisions. ADRs are managed by adrchive.

- **ADR directory**: `{adr_dir}/`
- **ADR index**: `{adr_dir}/INDEX.md` — start here to see all decisions
- **Pending drafts**: `{draft_dir}/` — AI-generated, awaiting human review

When working on this codebase:
- Consult existing ADRs before making changes that could conflict with prior decisions
- If a proposed change would reverse or significantly modify a previous decision,
  create a new ADR that supersedes the old one rather than editing it
- ADRs with status "accepted" are immutable — do not modify their content
"""

CLAUDE_MD_MARKER = "## Architecture Decision Records"

COMMAND_HOOK_CONFIG = {
    "hooks": {
        "Stop": [
            {
                "hooks": [
                    {
                        "type": "command",
                        "command": '"$CLAUDE_PROJECT_DIR"/.claude/hooks/adrchive-stop.sh',
                        "async": True,
                    }
                ]
            }
        ]
    }
}

AGENT_HOOK_PROMPT = """\
You are an architectural decision detector running as a Stop hook. Check if the \
recent conversation contained any architecturally significant decisions — framework \
choices, database selections, deployment strategies, library adoptions, schema \
designs, API design patterns, or other decisions that are costly to reverse.

If no decisions were made, respond with a single line: "No architectural decisions \
detected." and stop immediately. Most conversations do NOT contain architectural \
decisions — be conservative.

If decisions WERE made:
1. Read .adr-config.yml to find the drafts directory (default: doc/adr/drafts/)
2. Read the existing doc/adr/INDEX.md to check for duplicates
3. For each decision, create a draft ADR file in MADR 4.0 format:
   - YAML frontmatter: status: draft, date (today), decision-makers, tags, \
supersedes: [], links: [] (always use [] for empty arrays, never bare keys)
   - Sections: Context and Problem Statement, Considered Options, Decision Outcome \
with Consequences
   - Use active voice, be concise and factual, focus on "why"
4. Save as DRAFT-slug-from-title.md in the drafts directory
5. Run: adrchive index --project .
6. Report what was created

Only capture decisions that were actually MADE, not just discussed or considered.\
"""

AGENT_HOOK_CONFIG = {
    "hooks": {
        "Stop": [
            {
                "hooks": [
                    {
                        "type": "agent",
                        "prompt": AGENT_HOOK_PROMPT,
                        "async": True,
                    }
                ]
            }
        ]
    }
}

HOOK_SCRIPT = """\
#!/usr/bin/env bash
# adrchive Stop hook for Claude Code (command mode)
#
# Reads the hook JSON from stdin and pipes it to adrchive auto.
# async: true means this runs in the background without blocking Claude.
# Requires ANTHROPIC_API_KEY to be set.

exec adrchive auto --project "$CLAUDE_PROJECT_DIR" < /dev/stdin
"""


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
@click.option("--hooks", is_flag=True, default=False, help="Also set up Claude Code Stop hook.")
@click.option(
    "--mode",
    type=click.Choice(["agent", "command"]),
    default="agent",
    help="Hook mode: 'agent' (default, no API key) or 'command' (requires ANTHROPIC_API_KEY).",
)
def init(project: str, hooks: bool, mode: str) -> None:
    """Initialize adrchive for a project."""
    project_dir = Path(project).resolve()
    config = load_config(project_dir)

    # Create directories
    config.adr_path.mkdir(parents=True, exist_ok=True)
    config.draft_path.mkdir(parents=True, exist_ok=True)
    click.echo(f"Created {config.adr_path}/")
    click.echo(f"Created {config.draft_path}/")

    # Create config file if absent
    config_file = project_dir / CONFIG_FILENAME
    if not config_file.exists():
        config_file.write_text(yaml.dump(dict(DEFAULTS), default_flow_style=None, sort_keys=False))
        click.echo(f"Created {config_file}")

    # Create or update CLAUDE.md
    claude_md = project_dir / "CLAUDE.md"
    section = CLAUDE_MD_SECTION.format(adr_dir=config.adr_dir, draft_dir=config.draft_dir)
    if claude_md.exists():
        existing = claude_md.read_text()
        if CLAUDE_MD_MARKER not in existing:
            claude_md.write_text(existing.rstrip() + "\n" + section)
            click.echo("Appended ADR section to CLAUDE.md")
        else:
            click.echo("CLAUDE.md already has ADR section — skipped.")
    else:
        claude_md.write_text(f"# {project_dir.name}\n" + section)
        click.echo("Created CLAUDE.md with ADR section")

    # Generate empty index
    from adrchive.indexer import write_index

    write_index(config)
    click.echo(f"Created {config.index_path}")

    # Set up Claude Code hooks and /adr skill
    if hooks:
        _setup_hooks(project_dir, mode)
        _setup_skill(project_dir)

    click.echo("\nadrchive initialized.")


def _setup_hooks(project_dir: Path, mode: str) -> None:
    """Set up the Claude Code Stop hook for automatic ADR detection."""
    claude_dir = project_dir / ".claude"

    if mode == "command":
        hook_config = COMMAND_HOOK_CONFIG
        # Command mode needs the wrapper script
        hooks_dir = claude_dir / "hooks"
        hooks_dir.mkdir(parents=True, exist_ok=True)
        hook_script = hooks_dir / "adrchive-stop.sh"
        hook_script.write_text(HOOK_SCRIPT)
        hook_script.chmod(0o755)
        click.echo(f"Created {hook_script}")
        click.echo("Note: command mode requires ANTHROPIC_API_KEY to be set.")
    else:
        hook_config = AGENT_HOOK_CONFIG
        claude_dir.mkdir(parents=True, exist_ok=True)
        click.echo("Using agent mode — no API key required.")

    # Write or merge hook config into .claude/settings.json
    settings_file = claude_dir / "settings.json"
    if settings_file.is_file():
        try:
            existing = json.loads(settings_file.read_text())
        except (json.JSONDecodeError, OSError):
            existing = {}
    else:
        existing = {}

    # Merge — don't overwrite existing hooks for other events
    if "hooks" not in existing:
        existing["hooks"] = {}

    existing_hooks = existing["hooks"]
    if "Stop" in existing_hooks:
        # Check if adrchive hook is already configured
        for entry in existing_hooks["Stop"]:
            for h in entry.get("hooks", []):
                if (
                    "adrchive" in h.get("command", "")
                    or "architectural decision" in h.get("prompt", "").lower()
                ):
                    click.echo("Stop hook already configured — skipped.")
                    return

        # Append our hook entry to existing Stop hooks
        existing_hooks["Stop"].extend(hook_config["hooks"]["Stop"])
    else:
        existing_hooks["Stop"] = hook_config["hooks"]["Stop"]

    settings_file.write_text(json.dumps(existing, indent=2) + "\n")
    click.echo(f"Updated {settings_file} with Stop hook configuration ({mode} mode)")


def _setup_skill(project_dir: Path) -> None:
    """Install the /adr slash command skill into the project."""
    skill_dir = project_dir / ".claude" / "skills" / "adr"
    skill_dir.mkdir(parents=True, exist_ok=True)

    # Source files bundled in the package
    package_skill_dir = Path(__file__).parent / "skill"

    for filename in ["SKILL.md", "drafter-instructions.md"]:
        source = package_skill_dir / filename
        target = skill_dir / filename
        if target.is_file():
            continue  # don't overwrite existing customizations
        if source.is_file():
            target.write_text(source.read_text())

    click.echo(f"Installed /adr skill to {skill_dir}")


# ---------------------------------------------------------------------------
# auto
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", required=True, type=click.Path(exists=True), help="Project root directory."
)
def auto(project: str) -> None:
    """Classify session transcript and draft ADRs (called by Stop hook)."""
    from adrchive.classifier import classify
    from adrchive.drafter import draft_and_save
    from adrchive.indexer import write_index
    from adrchive.transcript import HookInput, parse_transcript, transcript_byte_size

    project_dir = Path(project).resolve()
    config = load_config(project_dir)

    # Housekeeping: clean up stale session state files
    _cleanup_stale_sessions(config.session_ttl_days)

    # Read hook input from stdin
    try:
        raw = sys.stdin.read()
        hook_input = HookInput.from_json(raw)
    except (json.JSONDecodeError, KeyError) as exc:
        click.echo(f"Invalid hook input: {exc}", err=True)
        sys.exit(1)

    # Load session state
    session_state = _load_session_state(hook_input.session_id)
    last_offset = session_state.get("last_classified_offset", 0)

    # Tier 1: file size delta check
    try:
        file_size = transcript_byte_size(hook_input.transcript_path)
    except OSError:
        sys.exit(0)

    delta = file_size - last_offset
    if delta < 2048:  # < 2KB of new content
        sys.exit(0)

    # Tier 2: message count check
    messages, new_offset = parse_transcript(hook_input.transcript_path, offset=last_offset)
    conversation_messages = [m for m in messages if m.is_conversation]
    if len(conversation_messages) < config.min_new_messages:
        # Update offset even if we skip classification, so we don't re-count these messages
        session_state["last_classified_offset"] = new_offset
        _save_session_state(hook_input.session_id, session_state)
        sys.exit(0)

    # Tier 3: classify
    decisions = classify(messages, config)

    # Update session state
    session_state["last_classified_offset"] = new_offset
    session_state["last_run"] = date.today().isoformat()

    if not decisions:
        _save_session_state(hook_input.session_id, session_state)
        sys.exit(0)

    # Draft ADRs
    # Build transcript context from recent conversation
    transcript_context = "\n\n".join(
        f"{'USER' if m.role == 'user' else 'ASSISTANT'}: {m.content}" for m in conversation_messages
    )

    created = []
    for decision in decisions:
        filepath = draft_and_save(
            title=decision.title,
            summary=decision.summary,
            transcript_context=transcript_context,
            config=config,
        )
        created.append(filepath.name)
        click.echo(f"[adrchive] Draft created: {filepath}")

    session_state.setdefault("decisions_found", []).extend(created)
    _save_session_state(hook_input.session_id, session_state)

    # Regenerate index
    write_index(config)

    if len(created) == 1:
        click.echo("[adrchive] 1 architectural decision detected and drafted.")
    else:
        click.echo(f"[adrchive] {len(created)} architectural decisions detected and drafted.")


# ---------------------------------------------------------------------------
# draft
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
@click.option(
    "--transcript", type=click.Path(exists=True), help="Path to session transcript .jsonl."
)
@click.option("--summary", type=str, help="Decision summary (skips transcript analysis).")
def draft(project: str, transcript: str | None, summary: str | None) -> None:
    """Manually draft an ADR — skips classification."""
    from adrchive.drafter import draft_and_save
    from adrchive.indexer import write_index
    from adrchive.transcript import parse_transcript

    project_dir = Path(project).resolve()
    config = load_config(project_dir)

    transcript_context = None

    if summary:
        # User provided a summary directly — use it as both title and summary
        title = summary
    elif transcript:
        # Parse transcript and use it as context
        from adrchive.transcript import parse_transcript

        messages, _ = parse_transcript(Path(transcript))
        conversation = [m for m in messages if m.is_conversation]
        if not conversation:
            click.echo("No conversation messages found in transcript.", err=True)
            sys.exit(1)
        transcript_context = "\n\n".join(
            f"{'USER' if m.role == 'user' else 'ASSISTANT'}: {m.content}" for m in conversation
        )
        title = "Untitled Decision"
        summary = "Decision extracted from transcript."
    else:
        # Try to find the most recent transcript
        click.echo(
            "No --transcript or --summary provided. Use --summary to describe the decision.",
            err=True,
        )
        sys.exit(1)

    filepath = draft_and_save(
        title=title,
        summary=summary or title,
        transcript_context=transcript_context,
        config=config,
    )
    write_index(config)
    click.echo(f"Draft created: {filepath}")


# ---------------------------------------------------------------------------
# promote
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
@click.option("--draft", "draft_name", type=str, help="Specific draft filename to promote.")
@click.option(
    "--status",
    "target_status",
    type=click.Choice(["accepted", "rejected"]),
    default="accepted",
    help="Status to assign.",
)
def promote(project: str, draft_name: str | None, target_status: str) -> None:
    """Promote a draft to the canonical ADR directory."""
    from adrchive.indexer import write_index
    from adrchive.naming import promoted_filename, resolve_collision
    from adrchive.templates import parse_frontmatter

    project_dir = Path(project).resolve()
    config = load_config(project_dir)

    if not config.draft_path.is_dir():
        click.echo("No drafts directory found.", err=True)
        sys.exit(1)

    drafts = sorted(config.draft_path.glob("*.md"))
    if not drafts:
        click.echo("No drafts available to promote.")
        sys.exit(0)

    if draft_name:
        draft_path = config.draft_path / draft_name
        if not draft_path.is_file():
            click.echo(f"Draft not found: {draft_name}", err=True)
            sys.exit(1)
    else:
        # Interactive selection
        click.echo("Available drafts:\n")
        for i, d in enumerate(drafts, 1):
            # Extract title from the file
            content = d.read_text()
            _, body = parse_frontmatter(content)
            title = d.stem
            for line in body.splitlines():
                if line.strip().startswith("# "):
                    title = line.strip()[2:]
                    break
            click.echo(f"  {i}. {d.name}  — {title}")

        click.echo()
        choice = click.prompt("Select draft number", type=int)
        if choice < 1 or choice > len(drafts):
            click.echo("Invalid selection.", err=True)
            sys.exit(1)
        draft_path = drafts[choice - 1]

    # Read the draft
    content = draft_path.read_text()
    fm, body = parse_frontmatter(content)

    # Determine the date from frontmatter or use today
    decision_date = fm.get("date")
    if isinstance(decision_date, str):
        try:
            from datetime import date as date_type

            parts = decision_date.split("-")
            decision_date = date_type(int(parts[0]), int(parts[1]), int(parts[2]))
        except (ValueError, IndexError):
            decision_date = date.today()
    elif not isinstance(decision_date, date):
        decision_date = date.today()

    # Generate promoted filename
    new_name = promoted_filename(draft_path.name, decision_date)
    new_name = resolve_collision(new_name, config.adr_path)
    new_path = config.adr_path / new_name

    # Update frontmatter
    fm["status"] = target_status
    import yaml as _yaml

    fm_text = _yaml.dump(fm, default_flow_style=None, sort_keys=False).rstrip()
    new_content = f"---\n{fm_text}\n---\n\n{body}\n"

    # Write to new location and remove draft
    new_path.write_text(new_content)
    draft_path.unlink()

    write_index(config)
    click.echo(f"Promoted: {draft_path.name} -> {new_name} (status: {target_status})")


# ---------------------------------------------------------------------------
# index
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
def index(project: str) -> None:
    """Regenerate INDEX.md."""
    from adrchive.indexer import write_index

    project_dir = Path(project).resolve()
    config = load_config(project_dir)
    path = write_index(config)
    click.echo(f"Index regenerated: {path}")


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
@click.option("--adr", "adr_name", required=True, type=str, help="ADR filename.")
@click.option("--set", "target_status", required=True, type=str, help="New status.")
def status(project: str, adr_name: str, target_status: str) -> None:
    """Change the status of an ADR."""
    from adrchive.indexer import write_index
    from adrchive.linker import set_status as linker_set_status

    project_dir = Path(project).resolve()
    config = load_config(project_dir)
    adr_path = config.adr_path / adr_name

    try:
        linker_set_status(adr_path, target_status)
    except (FileNotFoundError, ValueError) as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)

    write_index(config)
    click.echo(f"Status updated: {adr_name} -> {target_status}")


# ---------------------------------------------------------------------------
# supersede
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
@click.option("--old", "old_name", required=True, type=str, help="ADR filename being superseded.")
@click.option("--summary", type=str, help="Summary of the new decision.")
def supersede(project: str, old_name: str, summary: str | None) -> None:
    """Create a new ADR that supersedes an existing one."""
    from adrchive.drafter import draft_and_save
    from adrchive.indexer import write_index
    from adrchive.linker import supersede as linker_supersede
    from adrchive.templates import parse_frontmatter

    project_dir = Path(project).resolve()
    config = load_config(project_dir)
    old_path = config.adr_path / old_name

    if not old_path.is_file():
        click.echo(f"ADR not found: {old_name}", err=True)
        sys.exit(1)

    # Read old ADR for context
    old_content = old_path.read_text()
    _, old_body = parse_frontmatter(old_content)
    old_title = old_path.stem
    for line in old_body.splitlines():
        if line.strip().startswith("# "):
            old_title = line.strip()[2:]
            break

    if not summary:
        summary = click.prompt(f"Summarize what replaces '{old_title}'")

    # Draft the new ADR
    new_path = draft_and_save(
        title=summary,
        summary=f"Supersedes: {old_title}. {summary}",
        transcript_context=f"Previous decision:\n{old_body}",
        config=config,
    )
    click.echo(f"Draft created: {new_path}")

    # Set up superseding relationship
    linker_supersede(old_path=old_path, new_path=new_path)

    write_index(config)
    click.echo(f"Superseding relationship established: {new_path.name} supersedes {old_name}")


# ---------------------------------------------------------------------------
# link
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
@click.option("--from", "from_name", required=True, type=str, help="Source ADR filename.")
@click.option("--to", "to_name", required=True, type=str, help="Target ADR filename.")
@click.option(
    "--type",
    "relation",
    required=True,
    type=str,
    help="Relationship type (e.g., relates-to, amends, enables).",
)
def link(project: str, from_name: str, to_name: str, relation: str) -> None:
    """Create a bidirectional link between two ADRs."""
    from adrchive.indexer import write_index
    from adrchive.linker import add_link

    project_dir = Path(project).resolve()
    config = load_config(project_dir)

    # Resolve paths — check both ADR dir and drafts dir
    source = _resolve_adr_path(from_name, config)
    target = _resolve_adr_path(to_name, config)

    if source is None:
        click.echo(f"ADR not found: {from_name}", err=True)
        sys.exit(1)
    if target is None:
        click.echo(f"ADR not found: {to_name}", err=True)
        sys.exit(1)

    try:
        add_link(source_path=source, target_path=target, relation=relation)
    except ValueError as exc:
        click.echo(str(exc), err=True)
        sys.exit(1)

    write_index(config)
    click.echo(f"Linked: {from_name} --[{relation}]--> {to_name}")


# ---------------------------------------------------------------------------
# audit
# ---------------------------------------------------------------------------


@cli.command()
@click.option(
    "--project", default=".", type=click.Path(exists=True), help="Project root directory."
)
def audit(project: str) -> None:
    """Scan codebase for undocumented decisions and draft ADRs interactively."""
    from adrchive.auditor import (
        GapResponse,
        draft_from_responses,
        get_existing_decisions,
        identify_gaps,
        scan_codebase,
    )
    from adrchive.indexer import write_index

    project_dir = Path(project).resolve()
    config = load_config(project_dir)

    click.echo("Scanning codebase...")
    scan_results = scan_codebase(project_dir)
    if not scan_results:
        click.echo("No recognizable project files found to audit.")
        return

    click.echo(f"Found {len(scan_results)} project files.")

    existing = get_existing_decisions(config)
    if existing:
        click.echo(f"Found {len(existing)} existing ADRs.")

    click.echo("Identifying undocumented decisions...\n")
    gaps = identify_gaps(scan_results, existing, config)

    if not gaps:
        click.echo("No undocumented architectural decisions found.")
        return

    click.echo(f"Identified {len(gaps)} undocumented decisions.\n")

    created = []
    for i, gap in enumerate(gaps, 1):
        click.echo(f"--- Gap {i} of {len(gaps)} ---")
        click.echo(f"{gap.description}\n")

        # Ask questions interactively
        answers: dict[str, str] = {}
        for question in gap.suggested_questions:
            answer = click.prompt(f"  {question}", default="", show_default=False)
            if answer.strip():
                answers[question] = answer.strip()

        if not answers:
            click.echo("  Skipped (no answers provided).\n")
            continue

        response = GapResponse(gap=gap, answers=answers)

        click.echo("  Drafting ADR...", nl=False)
        filepath = draft_from_responses(response, config)
        created.append(filepath)
        click.echo(f" saved to {filepath}\n")

    if created:
        write_index(config)
        click.echo(f"\n{len(created)} draft ADR(s) created. Review them in {config.draft_path}/")
    else:
        click.echo("\nNo drafts created.")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _resolve_adr_path(name: str, config: Config) -> Path | None:
    """Find an ADR file by name in the ADR dir or drafts dir."""
    for directory in [config.adr_path, config.draft_path]:
        path = directory / name
        if path.is_file():
            return path
    return None


SESSION_STATE_DIR = Path.home() / ".adrchive" / "sessions"


def _load_session_state(session_id: str) -> dict[str, Any]:
    """Load session state from the state file."""
    state_file = SESSION_STATE_DIR / f"{session_id}.json"
    if state_file.is_file():
        try:
            result: dict[str, Any] = json.loads(state_file.read_text())
            return result
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def _save_session_state(session_id: str, state: dict[str, Any]) -> None:
    """Save session state to the state file."""
    SESSION_STATE_DIR.mkdir(parents=True, exist_ok=True)
    state_file = SESSION_STATE_DIR / f"{session_id}.json"
    state_file.write_text(json.dumps(state, indent=2))


def _cleanup_stale_sessions(ttl_days: int) -> int:
    """Remove session state files older than *ttl_days*. Returns count removed."""
    if not SESSION_STATE_DIR.is_dir():
        return 0

    import time

    cutoff = time.time() - (ttl_days * 86400)
    removed = 0

    for state_file in SESSION_STATE_DIR.glob("*.json"):
        try:
            if state_file.stat().st_mtime < cutoff:
                state_file.unlink()
                removed += 1
        except OSError:
            continue

    return removed
