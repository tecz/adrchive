"""Tests for adrchive.templates."""

from datetime import date

from adrchive.templates import ADRData, parse_frontmatter, render_full, render_minimal


class TestRenderFull:
    def test_includes_all_sections(self):
        data = ADRData(
            title="Use Redis for Caching",
            context="We need a caching layer for session data.",
            options=["Redis", "Memcached", "In-process cache"],
            outcome='Chosen option: "Redis", because it supports pub/sub.',
            decision_date=date(2026, 4, 16),
            drivers=["Need pub/sub for invalidation", "Team familiarity"],
            consequences=[
                "Good, because cache invalidation is straightforward",
                "Bad, because adds operational complexity",
            ],
            pros_cons={
                "Redis": ["Good, because pub/sub support", "Bad, because memory overhead"],
                "Memcached": ["Good, because simple", "Bad, because no pub/sub"],
            },
            more_info="See RFC-42 for caching strategy details.",
            tags=["infrastructure", "caching"],
        )
        result = render_full(data)

        assert "# Use Redis for Caching" in result
        assert "## Context and Problem Statement" in result
        assert "## Decision Drivers" in result
        assert "## Considered Options" in result
        assert "## Decision Outcome" in result
        assert "### Consequences" in result
        assert "## Pros and Cons of the Options" in result
        assert "## More Information" in result
        assert "status: draft" in result
        assert "date: '2026-04-16'" in result or "date: 2026-04-16" in result

    def test_omits_optional_sections_when_empty(self):
        data = ADRData(
            title="Use Redis",
            context="Need caching.",
            options=["Redis", "Memcached"],
            outcome='Chosen option: "Redis".',
        )
        result = render_full(data)

        assert "## Decision Drivers" not in result
        assert "### Consequences" not in result
        assert "## Pros and Cons" not in result
        assert "## More Information" not in result


class TestRenderMinimal:
    def test_has_required_sections_only(self):
        data = ADRData(
            title="Use Redis",
            context="Need caching.",
            options=["Redis", "Memcached"],
            outcome='Chosen option: "Redis".',
            decision_date=date(2026, 4, 16),
        )
        result = render_minimal(data)

        assert "# Use Redis" in result
        assert "## Context and Problem Statement" in result
        assert "## Considered Options" in result
        assert "## Decision Outcome" in result
        # Should NOT have optional sections
        assert "## Decision Drivers" not in result
        assert "## Pros and Cons" not in result


class TestParseFrontmatter:
    def test_parses_valid_frontmatter(self):
        content = """---
status: accepted
date: 2026-04-16
tags:
  - infrastructure
---

# My ADR

Body text here."""

        fm, body = parse_frontmatter(content)
        assert fm["status"] == "accepted"
        assert fm["tags"] == ["infrastructure"]
        assert body.startswith("# My ADR")

    def test_no_frontmatter(self):
        content = "# My ADR\n\nNo frontmatter here."
        fm, body = parse_frontmatter(content)
        assert fm == {}
        assert body == content

    def test_malformed_frontmatter(self):
        content = "---\n: bad: yaml: {{\n---\nBody"
        fm, body = parse_frontmatter(content)
        assert fm == {}

    def test_frontmatter_not_dict(self):
        content = "---\n- just a list\n---\nBody"
        fm, body = parse_frontmatter(content)
        assert fm == {}

    def test_unclosed_frontmatter(self):
        content = "---\nstatus: draft\nNo closing delimiter"
        fm, body = parse_frontmatter(content)
        assert fm == {}
