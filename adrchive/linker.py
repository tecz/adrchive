"""Manage bidirectional ADR relationships."""

from __future__ import annotations

from pathlib import Path

import yaml

from adrchive.templates import parse_frontmatter

# Forward → reverse relationship mapping
REVERSE_RELATIONS = {
    "supersedes": "superseded-by",
    "superseded-by": "supersedes",
    "amends": "amended-by",
    "amended-by": "amends",
    "relates-to": "relates-to",
    "enables": "enabled-by",
    "enabled-by": "enables",
}


def add_link(
    *,
    source_path: Path,
    target_path: Path,
    relation: str,
) -> None:
    """Add a bidirectional link between two ADRs.

    Updates both files' frontmatter ``links`` fields. The source gets
    ``relation: target_filename`` and the target gets the reverse.

    Raises:
        ValueError: If the relation type is unknown.
        FileNotFoundError: If either file doesn't exist.
    """
    if relation not in REVERSE_RELATIONS:
        raise ValueError(
            f"Unknown relation type: {relation!r}. "
            f"Valid types: {', '.join(sorted(REVERSE_RELATIONS))}"
        )

    if not source_path.is_file():
        raise FileNotFoundError(f"Source ADR not found: {source_path}")
    if not target_path.is_file():
        raise FileNotFoundError(f"Target ADR not found: {target_path}")

    reverse = REVERSE_RELATIONS[relation]

    forward_entry = f"{relation}: {target_path.name}"
    reverse_entry = f"{reverse}: {source_path.name}"

    _add_link_to_file(source_path, forward_entry)
    _add_link_to_file(target_path, reverse_entry)


def supersede(
    *,
    old_path: Path,
    new_path: Path,
) -> None:
    """Mark *new_path* as superseding *old_path*.

    - Adds ``supersedes`` link in the new ADR
    - Adds ``superseded-by`` link in the old ADR
    - Sets old ADR status to ``superseded``
    - Adds old filename to new ADR's ``supersedes`` frontmatter field
    """
    add_link(source_path=new_path, target_path=old_path, relation="supersedes")
    _set_status(old_path, "superseded")
    _add_to_supersedes_field(new_path, old_path.name)


def _add_link_to_file(path: Path, link_entry: str) -> None:
    """Add a link entry to a file's frontmatter if not already present."""
    content = path.read_text()
    fm, body = parse_frontmatter(content)

    links = fm.get("links") or []
    if link_entry in links:
        return

    links.append(link_entry)
    fm["links"] = links

    _write_with_frontmatter(path, fm, body)


def _set_status(path: Path, status: str) -> None:
    """Update the status field in a file's frontmatter."""
    content = path.read_text()
    fm, body = parse_frontmatter(content)
    fm["status"] = status
    _write_with_frontmatter(path, fm, body)


def _add_to_supersedes_field(path: Path, filename: str) -> None:
    """Add a filename to the supersedes list in frontmatter."""
    content = path.read_text()
    fm, body = parse_frontmatter(content)

    supersedes = fm.get("supersedes") or []
    if filename not in supersedes:
        supersedes.append(filename)
    fm["supersedes"] = supersedes

    _write_with_frontmatter(path, fm, body)


def _write_with_frontmatter(path: Path, fm: dict, body: str) -> None:
    """Write a file with updated YAML frontmatter and preserved body."""
    fm_text = yaml.dump(fm, default_flow_style=None, sort_keys=False).rstrip()
    path.write_text(f"---\n{fm_text}\n---\n\n{body}\n")


# --- Status transition validation ---

VALID_TRANSITIONS = {
    "draft": {"proposed", "accepted", "rejected"},
    "proposed": {"accepted", "rejected"},
    "accepted": {"deprecated", "superseded"},
    "rejected": set(),  # terminal
    "deprecated": set(),  # terminal
    "superseded": set(),  # terminal
}


def validate_transition(current: str, target: str) -> bool:
    """Check whether a status transition is valid."""
    allowed = VALID_TRANSITIONS.get(current, set())
    return target in allowed


def set_status(path: Path, target_status: str) -> None:
    """Change an ADR's status with transition validation.

    Raises:
        ValueError: If the transition is not allowed.
        FileNotFoundError: If the file doesn't exist.
    """
    if not path.is_file():
        raise FileNotFoundError(f"ADR not found: {path}")

    content = path.read_text()
    fm, body = parse_frontmatter(content)
    current = fm.get("status", "draft")

    if not validate_transition(current, target_status):
        allowed = VALID_TRANSITIONS.get(current, set()) or "none (terminal state)"
        raise ValueError(
            f"Cannot transition from {current!r} to {target_status!r}. "
            f"Allowed transitions from {current!r}: {allowed}"
        )

    fm["status"] = target_status
    _write_with_frontmatter(path, fm, body)
