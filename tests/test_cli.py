"""Tests for adrchive.cli."""

import json

import yaml
from click.testing import CliRunner

from adrchive.cli import cli
from adrchive.templates import parse_frontmatter


def _write_adr(
    path, title="Test ADR", status="accepted", links=None, tags=None, date_str="2026-04-16"
):
    fm = {
        "status": status,
        "date": date_str,
        "tags": tags or [],
        "links": links or [],
        "supersedes": [],
    }
    fm_text = yaml.dump(fm, default_flow_style=None, sort_keys=False).rstrip()
    content = f"---\n{fm_text}\n---\n\n# {title}\n\nBody.\n"
    path.write_text(content)


class TestInit:
    def test_creates_directory_structure(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--project", str(tmp_path)])

        assert result.exit_code == 0
        assert (tmp_path / "doc" / "adr").is_dir()
        assert (tmp_path / "doc" / "adr" / "drafts").is_dir()
        assert (tmp_path / "doc" / "adr" / "INDEX.md").is_file()
        assert (tmp_path / ".adr-config.yml").is_file()

    def test_creates_claude_md(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--project", str(tmp_path)])

        assert result.exit_code == 0
        claude_md = tmp_path / "CLAUDE.md"
        assert claude_md.is_file()
        content = claude_md.read_text()
        assert "Architecture Decision Records" in content
        assert "doc/adr/" in content

    def test_appends_to_existing_claude_md(self, tmp_path):
        claude_md = tmp_path / "CLAUDE.md"
        claude_md.write_text("# Existing Project\n\nSome content.\n")

        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--project", str(tmp_path)])

        assert result.exit_code == 0
        content = claude_md.read_text()
        assert "Existing Project" in content
        assert "Architecture Decision Records" in content

    def test_idempotent_claude_md(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])
        content_first = (tmp_path / "CLAUDE.md").read_text()

        runner.invoke(cli, ["init", "--project", str(tmp_path)])
        content_second = (tmp_path / "CLAUDE.md").read_text()

        assert content_first == content_second

    def test_respects_custom_config(self, tmp_path):
        config_data = {"adr_dir": "decisions", "draft_dir": "decisions/pending"}
        (tmp_path / ".adr-config.yml").write_text(yaml.dump(config_data))

        runner = CliRunner()
        result = runner.invoke(cli, ["init", "--project", str(tmp_path)])

        assert result.exit_code == 0
        assert (tmp_path / "decisions").is_dir()
        assert (tmp_path / "decisions" / "pending").is_dir()


class TestPromote:
    def test_promotes_draft(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        # Create a draft
        draft_dir = tmp_path / "doc" / "adr" / "drafts"
        _write_adr(draft_dir / "DRAFT-use-redis.md", "Use Redis", status="draft")

        result = runner.invoke(
            cli,
            ["promote", "--project", str(tmp_path), "--draft", "DRAFT-use-redis.md"],
        )

        assert result.exit_code == 0
        assert not (draft_dir / "DRAFT-use-redis.md").exists()
        # Should have created a datestamped file in the ADR dir
        adr_files = list((tmp_path / "doc" / "adr").glob("20*-use-redis.md"))
        assert len(adr_files) == 1

        # Check status was updated
        fm, _ = parse_frontmatter(adr_files[0].read_text())
        assert fm["status"] == "accepted"

    def test_promotes_as_rejected(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        draft_dir = tmp_path / "doc" / "adr" / "drafts"
        _write_adr(draft_dir / "DRAFT-use-mongo.md", "Use MongoDB", status="draft")

        result = runner.invoke(
            cli,
            [
                "promote",
                "--project",
                str(tmp_path),
                "--draft",
                "DRAFT-use-mongo.md",
                "--status",
                "rejected",
            ],
        )

        assert result.exit_code == 0
        adr_files = list((tmp_path / "doc" / "adr").glob("20*-use-mongo.md"))
        fm, _ = parse_frontmatter(adr_files[0].read_text())
        assert fm["status"] == "rejected"

    def test_no_drafts_available(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        result = runner.invoke(cli, ["promote", "--project", str(tmp_path)])
        assert result.exit_code == 0
        assert "No drafts available" in result.output

    def test_interactive_selection(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        draft_dir = tmp_path / "doc" / "adr" / "drafts"
        _write_adr(draft_dir / "DRAFT-use-redis.md", "Use Redis", status="draft")
        _write_adr(draft_dir / "DRAFT-use-postgres.md", "Use Postgres", status="draft")

        result = runner.invoke(
            cli,
            ["promote", "--project", str(tmp_path)],
            input="1\n",
        )

        assert result.exit_code == 0
        assert (
            not (draft_dir / "DRAFT-use-postgres.md").exists()
            or not (draft_dir / "DRAFT-use-redis.md").exists()
        )


class TestIndex:
    def test_regenerates_index(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        adr_dir = tmp_path / "doc" / "adr"
        _write_adr(adr_dir / "20260416-use-redis.md", "Use Redis", tags=["cache"])

        result = runner.invoke(cli, ["index", "--project", str(tmp_path)])

        assert result.exit_code == 0
        index_content = (adr_dir / "INDEX.md").read_text()
        assert "Use Redis" in index_content


class TestStatus:
    def test_valid_transition(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        adr_dir = tmp_path / "doc" / "adr"
        _write_adr(adr_dir / "20260416-use-redis.md", "Use Redis", status="accepted")

        result = runner.invoke(
            cli,
            [
                "status",
                "--project",
                str(tmp_path),
                "--adr",
                "20260416-use-redis.md",
                "--set",
                "deprecated",
            ],
        )

        assert result.exit_code == 0
        fm, _ = parse_frontmatter((adr_dir / "20260416-use-redis.md").read_text())
        assert fm["status"] == "deprecated"

    def test_invalid_transition(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        adr_dir = tmp_path / "doc" / "adr"
        _write_adr(adr_dir / "20260416-use-redis.md", "Use Redis", status="rejected")

        result = runner.invoke(
            cli,
            [
                "status",
                "--project",
                str(tmp_path),
                "--adr",
                "20260416-use-redis.md",
                "--set",
                "accepted",
            ],
        )

        assert result.exit_code != 0
        assert "Cannot transition" in result.output


class TestLink:
    def test_creates_bidirectional_link(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        adr_dir = tmp_path / "doc" / "adr"
        _write_adr(adr_dir / "20260416-use-redis.md", "Use Redis")
        _write_adr(adr_dir / "20260416-api-versioning.md", "API Versioning")

        result = runner.invoke(
            cli,
            [
                "link",
                "--project",
                str(tmp_path),
                "--from",
                "20260416-use-redis.md",
                "--to",
                "20260416-api-versioning.md",
                "--type",
                "relates-to",
            ],
        )

        assert result.exit_code == 0

        redis_fm, _ = parse_frontmatter((adr_dir / "20260416-use-redis.md").read_text())
        api_fm, _ = parse_frontmatter((adr_dir / "20260416-api-versioning.md").read_text())

        assert "relates-to: 20260416-api-versioning.md" in redis_fm["links"]
        assert "relates-to: 20260416-use-redis.md" in api_fm["links"]

    def test_invalid_relation_type(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        adr_dir = tmp_path / "doc" / "adr"
        _write_adr(adr_dir / "a.md", "A")
        _write_adr(adr_dir / "b.md", "B")

        result = runner.invoke(
            cli,
            [
                "link",
                "--project",
                str(tmp_path),
                "--from",
                "a.md",
                "--to",
                "b.md",
                "--type",
                "invented",
            ],
        )

        assert result.exit_code != 0
        assert "Unknown relation type" in result.output


class TestAuto:
    def test_exits_silently_on_small_delta(self, tmp_path):
        """Tier 1: small transcript delta should exit without API call."""
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        # Create a tiny transcript
        transcript = tmp_path / "session.jsonl"
        transcript.write_text(json.dumps({"role": "user", "content": "hi"}) + "\n")

        hook_input = json.dumps(
            {
                "session_id": "test-session",
                "transcript_path": str(transcript),
                "cwd": str(tmp_path),
            }
        )

        result = runner.invoke(cli, ["auto", "--project", str(tmp_path)], input=hook_input)
        # Should exit cleanly (tier 1 gate: < 2KB delta)
        assert result.exit_code == 0

    def test_exits_on_few_messages(self, tmp_path):
        """Tier 2: too few messages should exit without API call."""
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        # Create a transcript with 2 conversation messages (below default min of 4)
        # but large enough to pass tier 1
        transcript = tmp_path / "session.jsonl"
        lines = [
            json.dumps({"role": "user", "content": "x" * 1500}),
            json.dumps({"role": "assistant", "content": "y" * 1500}),
        ]
        transcript.write_text("\n".join(lines) + "\n")

        hook_input = json.dumps(
            {
                "session_id": "test-session-2",
                "transcript_path": str(transcript),
                "cwd": str(tmp_path),
            }
        )

        result = runner.invoke(cli, ["auto", "--project", str(tmp_path)], input=hook_input)
        assert result.exit_code == 0


class TestAudit:
    def test_no_project_files(self, tmp_path):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        result = runner.invoke(cli, ["audit", "--project", str(tmp_path)])
        assert result.exit_code == 0
        assert "No recognizable project files" in result.output

    def test_scans_and_reports_files(self, tmp_path, mocker):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        # Create a project file to trigger scanning
        (tmp_path / "package.json").write_text('{"dependencies": {"express": "^4.0"}}')

        # Mock the API call to return no gaps
        mock_response = mocker.MagicMock()
        mock_response.content = [mocker.MagicMock(text='{"gaps": []}')]
        mock_client = mocker.MagicMock()
        mock_client.messages.create.return_value = mock_response
        mocker.patch("adrchive.auditor.anthropic.Anthropic", return_value=mock_client)

        result = runner.invoke(cli, ["audit", "--project", str(tmp_path)])
        assert result.exit_code == 0
        assert "1 project files" in result.output
        assert "No undocumented" in result.output

    def test_interactive_gap_filling(self, tmp_path, mocker):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        (tmp_path / "package.json").write_text('{"dependencies": {"express": "^4.0"}}')

        # Mock gap identification
        gaps_response = json.dumps(
            {
                "gaps": [
                    {
                        "title": "Use Express Framework",
                        "description": "The project uses Express.js but there's no ADR.",
                        "suggested_questions": [
                            "Why Express?",
                            "What alternatives?",
                        ],
                    }
                ]
            }
        )
        mock_gaps = mocker.MagicMock()
        mock_gaps.content = [mocker.MagicMock(text=gaps_response)]

        # Mock draft generation
        mock_draft = mocker.MagicMock()
        mock_draft.content = [
            mocker.MagicMock(text="---\nstatus: draft\n---\n\n# Use Express\n\nBody.")
        ]

        mock_client = mocker.MagicMock()
        mock_client.messages.create.side_effect = [mock_gaps, mock_draft]
        mocker.patch("adrchive.auditor.anthropic.Anthropic", return_value=mock_client)
        mocker.patch("adrchive.drafter.anthropic.Anthropic", return_value=mock_client)

        # Simulate user answering questions
        result = runner.invoke(
            cli,
            ["audit", "--project", str(tmp_path)],
            input="Lightweight and team knows it\nKoa, Fastify\n",
        )

        assert result.exit_code == 0
        assert "1 draft ADR(s) created" in result.output

        # Check a draft was actually written
        drafts = list((tmp_path / "doc" / "adr" / "drafts").glob("*.md"))
        assert len(drafts) == 1

    def test_skip_gap_with_empty_answers(self, tmp_path, mocker):
        runner = CliRunner()
        runner.invoke(cli, ["init", "--project", str(tmp_path)])

        (tmp_path / "Dockerfile").write_text("FROM python:3.12")

        gaps_response = json.dumps(
            {
                "gaps": [
                    {
                        "title": "Use Docker",
                        "description": "Uses Docker.",
                        "suggested_questions": ["Why?", "Alternatives?"],
                    }
                ]
            }
        )
        mock_response = mocker.MagicMock()
        mock_response.content = [mocker.MagicMock(text=gaps_response)]
        mock_client = mocker.MagicMock()
        mock_client.messages.create.return_value = mock_response
        mocker.patch("adrchive.auditor.anthropic.Anthropic", return_value=mock_client)

        # Press enter on all questions (empty answers)
        result = runner.invoke(
            cli,
            ["audit", "--project", str(tmp_path)],
            input="\n\n",
        )

        assert result.exit_code == 0
        assert "No drafts created" in result.output


class TestSessionCleanup:
    def test_removes_stale_files(self, tmp_path, monkeypatch):
        import time

        from adrchive.cli import _cleanup_stale_sessions

        # Use a temporary session dir
        test_session_dir = tmp_path / "sessions"
        test_session_dir.mkdir()
        monkeypatch.setattr("adrchive.cli.SESSION_STATE_DIR", test_session_dir)

        # Create an old file (simulate age by setting mtime)
        old_file = test_session_dir / "old-session.json"
        old_file.write_text('{"session_id": "old"}')
        old_mtime = time.time() - (10 * 86400)  # 10 days ago
        import os

        os.utime(old_file, (old_mtime, old_mtime))

        # Create a fresh file
        fresh_file = test_session_dir / "fresh-session.json"
        fresh_file.write_text('{"session_id": "fresh"}')

        removed = _cleanup_stale_sessions(7)

        assert removed == 1
        assert not old_file.exists()
        assert fresh_file.exists()

    def test_no_session_dir(self, tmp_path, monkeypatch):
        from adrchive.cli import _cleanup_stale_sessions

        monkeypatch.setattr("adrchive.cli.SESSION_STATE_DIR", tmp_path / "nonexistent")
        removed = _cleanup_stale_sessions(7)
        assert removed == 0
