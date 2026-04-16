"""Tests for adrchive.linker."""

import pytest
import yaml

from adrchive.linker import (
    add_link,
    supersede,
    set_status,
    validate_transition,
    REVERSE_RELATIONS,
)
from adrchive.templates import parse_frontmatter


def _write_adr(path, title="Test ADR", status="accepted", links=None, supersedes=None):
    """Write a minimal ADR file."""
    fm = {
        "status": status,
        "date": "2026-04-16",
        "links": links or [],
        "supersedes": supersedes or [],
    }
    content = f"---\n{yaml.dump(fm, default_flow_style=None, sort_keys=False).rstrip()}\n---\n\n# {title}\n\nBody.\n"
    path.write_text(content)


class TestAddLink:
    def test_adds_bidirectional_links(self, tmp_path):
        source = tmp_path / "source.md"
        target = tmp_path / "target.md"
        _write_adr(source, "Source ADR")
        _write_adr(target, "Target ADR")

        add_link(source_path=source, target_path=target, relation="relates-to")

        source_fm, _ = parse_frontmatter(source.read_text())
        target_fm, _ = parse_frontmatter(target.read_text())

        assert "relates-to: target.md" in source_fm["links"]
        assert "relates-to: source.md" in target_fm["links"]

    def test_amends_creates_reverse(self, tmp_path):
        source = tmp_path / "new.md"
        target = tmp_path / "old.md"
        _write_adr(source, "New")
        _write_adr(target, "Old")

        add_link(source_path=source, target_path=target, relation="amends")

        source_fm, _ = parse_frontmatter(source.read_text())
        target_fm, _ = parse_frontmatter(target.read_text())

        assert "amends: old.md" in source_fm["links"]
        assert "amended-by: new.md" in target_fm["links"]

    def test_enables_creates_reverse(self, tmp_path):
        source = tmp_path / "a.md"
        target = tmp_path / "b.md"
        _write_adr(source, "A")
        _write_adr(target, "B")

        add_link(source_path=source, target_path=target, relation="enables")

        source_fm, _ = parse_frontmatter(source.read_text())
        target_fm, _ = parse_frontmatter(target.read_text())

        assert "enables: b.md" in source_fm["links"]
        assert "enabled-by: a.md" in target_fm["links"]

    def test_no_duplicate_links(self, tmp_path):
        source = tmp_path / "source.md"
        target = tmp_path / "target.md"
        _write_adr(source)
        _write_adr(target)

        add_link(source_path=source, target_path=target, relation="relates-to")
        add_link(source_path=source, target_path=target, relation="relates-to")

        source_fm, _ = parse_frontmatter(source.read_text())
        assert source_fm["links"].count("relates-to: target.md") == 1

    def test_unknown_relation_raises(self, tmp_path):
        source = tmp_path / "a.md"
        target = tmp_path / "b.md"
        _write_adr(source)
        _write_adr(target)

        with pytest.raises(ValueError, match="Unknown relation type"):
            add_link(source_path=source, target_path=target, relation="invented")

    def test_missing_source_raises(self, tmp_path):
        target = tmp_path / "target.md"
        _write_adr(target)

        with pytest.raises(FileNotFoundError):
            add_link(
                source_path=tmp_path / "missing.md",
                target_path=target,
                relation="relates-to",
            )

    def test_missing_target_raises(self, tmp_path):
        source = tmp_path / "source.md"
        _write_adr(source)

        with pytest.raises(FileNotFoundError):
            add_link(
                source_path=source,
                target_path=tmp_path / "missing.md",
                relation="relates-to",
            )


class TestSupersede:
    def test_creates_supersede_relationship(self, tmp_path):
        old = tmp_path / "old.md"
        new = tmp_path / "new.md"
        _write_adr(old, "Old Decision")
        _write_adr(new, "New Decision", status="draft")

        supersede(old_path=old, new_path=new)

        old_fm, _ = parse_frontmatter(old.read_text())
        new_fm, _ = parse_frontmatter(new.read_text())

        assert old_fm["status"] == "superseded"
        assert "superseded-by: new.md" in old_fm["links"]
        assert "supersedes: old.md" in new_fm["links"]
        assert "old.md" in new_fm["supersedes"]

    def test_preserves_body(self, tmp_path):
        old = tmp_path / "old.md"
        new = tmp_path / "new.md"
        _write_adr(old, "Old Decision")
        _write_adr(new, "New Decision")

        supersede(old_path=old, new_path=new)

        _, old_body = parse_frontmatter(old.read_text())
        assert "# Old Decision" in old_body


class TestValidateTransition:
    def test_draft_to_proposed(self):
        assert validate_transition("draft", "proposed") is True

    def test_draft_to_accepted(self):
        assert validate_transition("draft", "accepted") is True

    def test_proposed_to_accepted(self):
        assert validate_transition("proposed", "accepted") is True

    def test_proposed_to_rejected(self):
        assert validate_transition("proposed", "rejected") is True

    def test_accepted_to_deprecated(self):
        assert validate_transition("accepted", "deprecated") is True

    def test_accepted_to_superseded(self):
        assert validate_transition("accepted", "superseded") is True

    def test_rejected_is_terminal(self):
        assert validate_transition("rejected", "accepted") is False
        assert validate_transition("rejected", "proposed") is False

    def test_deprecated_is_terminal(self):
        assert validate_transition("deprecated", "accepted") is False

    def test_superseded_is_terminal(self):
        assert validate_transition("superseded", "accepted") is False

    def test_cannot_go_backwards(self):
        assert validate_transition("accepted", "proposed") is False
        assert validate_transition("accepted", "draft") is False


class TestSetStatus:
    def test_valid_transition(self, tmp_path):
        adr = tmp_path / "test.md"
        _write_adr(adr, status="proposed")

        set_status(adr, "accepted")

        fm, _ = parse_frontmatter(adr.read_text())
        assert fm["status"] == "accepted"

    def test_invalid_transition_raises(self, tmp_path):
        adr = tmp_path / "test.md"
        _write_adr(adr, status="rejected")

        with pytest.raises(ValueError, match="Cannot transition"):
            set_status(adr, "accepted")

    def test_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            set_status(tmp_path / "missing.md", "accepted")
