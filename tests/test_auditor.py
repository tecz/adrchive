"""Tests for adrchive.auditor."""

import json

import yaml

from adrchive.auditor import (
    _parse_gaps_response,
    get_existing_decisions,
    scan_codebase,
)
from adrchive.config import Config


class TestScanCodebase:
    def test_finds_package_json(self, tmp_path):
        (tmp_path / "package.json").write_text('{"dependencies": {"express": "^4.0"}}')
        results = scan_codebase(tmp_path)
        assert len(results) == 1
        assert results[0].description == "Node.js dependency and framework choices"
        assert "express" in results[0].excerpt

    def test_finds_pyproject_toml(self, tmp_path):
        (tmp_path / "pyproject.toml").write_text('[project]\nname = "myapp"')
        results = scan_codebase(tmp_path)
        assert len(results) == 1
        assert "Python" in results[0].description

    def test_finds_dockerfile(self, tmp_path):
        (tmp_path / "Dockerfile").write_text("FROM python:3.12\nRUN pip install flask")
        results = scan_codebase(tmp_path)
        assert len(results) == 1
        assert "Container" in results[0].description

    def test_finds_github_workflows(self, tmp_path):
        workflows = tmp_path / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "ci.yml").write_text("name: CI\non: push")
        results = scan_codebase(tmp_path)
        assert any("CI/CD" in r.description for r in results)

    def test_no_files_found(self, tmp_path):
        results = scan_codebase(tmp_path)
        assert results == []

    def test_truncates_large_files(self, tmp_path):
        (tmp_path / "package.json").write_text("x" * 10000)
        results = scan_codebase(tmp_path)
        assert "[... truncated ...]" in results[0].excerpt

    def test_deduplicates_paths(self, tmp_path):
        # A file shouldn't appear twice even if it matches multiple patterns
        (tmp_path / "pyproject.toml").write_text('[project]\nname = "test"')
        results = scan_codebase(tmp_path)
        assert len(results) == 1

    def test_finds_multiple_file_types(self, tmp_path):
        (tmp_path / "package.json").write_text("{}")
        (tmp_path / "Dockerfile").write_text("FROM node")
        (tmp_path / "docker-compose.yml").write_text("version: '3'")
        results = scan_codebase(tmp_path)
        assert len(results) == 3


class TestGetExistingDecisions:
    def _write_adr(self, path, title, status="accepted"):
        fm = {"status": status, "date": "2026-04-16"}
        content = f"---\n{yaml.dump(fm).rstrip()}\n---\n\n# {title}\n\nBody.\n"
        path.write_text(content)

    def test_reads_promoted_adrs(self, tmp_path):
        config = Config(project_dir=tmp_path)
        config.adr_path.mkdir(parents=True)
        self._write_adr(config.adr_path / "20260416-use-redis.md", "Use Redis")

        decisions = get_existing_decisions(config)
        assert len(decisions) == 1
        assert "Use Redis" in decisions[0]

    def test_reads_drafts(self, tmp_path):
        config = Config(project_dir=tmp_path)
        config.adr_path.mkdir(parents=True)
        config.draft_path.mkdir(parents=True)
        self._write_adr(config.draft_path / "DRAFT-use-postgres.md", "Use Postgres", status="draft")

        decisions = get_existing_decisions(config)
        assert len(decisions) == 1
        assert "Use Postgres" in decisions[0]
        assert "draft" in decisions[0]

    def test_skips_index(self, tmp_path):
        config = Config(project_dir=tmp_path)
        config.adr_path.mkdir(parents=True)
        (config.adr_path / "INDEX.md").write_text("# Index")

        decisions = get_existing_decisions(config)
        assert len(decisions) == 0

    def test_empty_directory(self, tmp_path):
        config = Config(project_dir=tmp_path)
        decisions = get_existing_decisions(config)
        assert decisions == []


class TestParseGapsResponse:
    def test_parses_valid_json(self):
        response = json.dumps(
            {
                "gaps": [
                    {
                        "title": "Use PostgreSQL",
                        "description": "The codebase uses PostgreSQL.",
                        "suggested_questions": ["Why PostgreSQL?", "What alternatives?"],
                    }
                ]
            }
        )
        gaps = _parse_gaps_response(response)
        assert len(gaps) == 1
        assert gaps[0].title == "Use PostgreSQL"
        assert len(gaps[0].suggested_questions) == 2

    def test_parses_empty_gaps(self):
        assert _parse_gaps_response('{"gaps": []}') == []

    def test_handles_code_fenced_json(self):
        response = '```json\n{"gaps": [{"title": "X", "description": "Y"}]}\n```'
        gaps = _parse_gaps_response(response)
        assert len(gaps) == 1

    def test_handles_invalid_json(self):
        assert _parse_gaps_response("not json") == []

    def test_handles_missing_fields(self):
        response = json.dumps(
            {
                "gaps": [
                    {"title": "X"},  # missing description
                    {"title": "Y", "description": "Z"},
                ]
            }
        )
        gaps = _parse_gaps_response(response)
        assert len(gaps) == 1
        assert gaps[0].title == "Y"

    def test_multiple_gaps(self):
        response = json.dumps(
            {
                "gaps": [
                    {"title": "A", "description": "First", "suggested_questions": ["Q1"]},
                    {"title": "B", "description": "Second", "suggested_questions": ["Q2"]},
                ]
            }
        )
        gaps = _parse_gaps_response(response)
        assert len(gaps) == 2
