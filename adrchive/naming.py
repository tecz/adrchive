"""Datestamp + slug filename generation for ADRs."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path


def slugify(title: str) -> str:
    """Convert a title to a lowercase hyphenated slug.

    >>> slugify("Use Hatchbox for Deployment")
    'use-hatchbox-for-deployment'
    >>> slugify("  Redis vs. Memcached?! ")
    'redis-vs-memcached'
    """
    slug = title.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")
    return slug


def adr_filename(title: str, decision_date: date | None = None) -> str:
    """Generate a canonical ADR filename: YYYYMMDD-slug.md."""
    if decision_date is None:
        decision_date = date.today()
    slug = slugify(title)
    return f"{decision_date.strftime('%Y%m%d')}-{slug}.md"


def draft_filename(title: str) -> str:
    """Generate a draft filename: DRAFT-slug.md."""
    slug = slugify(title)
    return f"DRAFT-{slug}.md"


def resolve_collision(filename: str, directory: Path) -> str:
    """If *filename* already exists in *directory*, append -2, -3, etc.

    >>> # When no collision exists, returns the original
    >>> resolve_collision("20260416-use-redis.md", Path("/nonexistent"))
    '20260416-use-redis.md'
    """
    if not (directory / filename).exists():
        return filename

    stem = filename.removesuffix(".md")
    n = 2
    while (directory / f"{stem}-{n}.md").exists():
        n += 1
    return f"{stem}-{n}.md"


def promoted_filename(draft_name: str, decision_date: date | None = None) -> str:
    """Convert a draft filename to a promoted filename.

    >>> promoted_filename("DRAFT-use-redis-for-caching.md")
    '...-use-redis-for-caching.md'
    """
    if decision_date is None:
        decision_date = date.today()

    # Strip the DRAFT- prefix to get the slug
    slug = draft_name.removeprefix("DRAFT-").removesuffix(".md")
    return f"{decision_date.strftime('%Y%m%d')}-{slug}.md"
