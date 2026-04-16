"""Tests for adrchive.config."""

from pathlib import Path

import yaml

from adrchive.config import Config, load_config, DEFAULTS


def test_defaults_when_no_config_file(tmp_path):
    config = load_config(tmp_path)
    assert config.adr_dir == "doc/adr"
    assert config.draft_dir == "doc/adr/drafts"
    assert config.min_confidence == 0.75
    assert config.classifier_model == "claude-haiku-4-5-20251001"
    assert config.drafter_model == "claude-sonnet-4-6-20250514"
    assert config.min_new_messages == 4
    assert config.suggested_tags == []


def test_loads_config_file(tmp_path):
    config_data = {
        "adr_dir": "decisions",
        "min_confidence": 0.5,
        "suggested_tags": ["backend", "api"],
    }
    (tmp_path / ".adr-config.yml").write_text(yaml.dump(config_data))

    config = load_config(tmp_path)
    assert config.adr_dir == "decisions"
    assert config.min_confidence == 0.5
    assert config.suggested_tags == ["backend", "api"]
    # Non-overridden values keep defaults
    assert config.draft_dir == "doc/adr/drafts"


def test_ignores_unknown_keys(tmp_path):
    config_data = {"adr_dir": "adrs", "unknown_key": "should_be_ignored"}
    (tmp_path / ".adr-config.yml").write_text(yaml.dump(config_data))

    config = load_config(tmp_path)
    assert config.adr_dir == "adrs"
    assert not hasattr(config, "unknown_key")


def test_handles_empty_config_file(tmp_path):
    (tmp_path / ".adr-config.yml").write_text("")
    config = load_config(tmp_path)
    assert config.adr_dir == DEFAULTS["adr_dir"]


def test_handles_invalid_yaml(tmp_path):
    (tmp_path / ".adr-config.yml").write_text(": invalid: yaml: {{")
    config = load_config(tmp_path)
    # Should fall back to defaults rather than crash
    assert config.adr_dir == DEFAULTS["adr_dir"]


def test_resolved_paths(tmp_path):
    config = load_config(tmp_path)
    assert config.adr_path == tmp_path / "doc" / "adr"
    assert config.draft_path == tmp_path / "doc" / "adr" / "drafts"
    assert config.index_path == tmp_path / "doc" / "adr" / "INDEX.md"


def test_custom_dir_resolved_paths(tmp_path):
    config_data = {"adr_dir": "my/decisions", "draft_dir": "my/decisions/pending"}
    (tmp_path / ".adr-config.yml").write_text(yaml.dump(config_data))

    config = load_config(tmp_path)
    assert config.adr_path == tmp_path / "my" / "decisions"
    assert config.draft_path == tmp_path / "my" / "decisions" / "pending"
