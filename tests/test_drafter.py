"""Tests for adrchive.drafter."""

from pathlib import Path

from adrchive.drafter import draft_adr, draft_and_save, _build_user_prompt
from adrchive.config import Config


class TestBuildUserPrompt:
    def test_basic_prompt(self):
        prompt = _build_user_prompt("Use Redis", "Chose Redis for caching", None)
        assert "Use Redis" in prompt
        assert "Chose Redis for caching" in prompt

    def test_includes_transcript_context(self):
        prompt = _build_user_prompt("Use Redis", "Summary", "USER: Why Redis?\nASSISTANT: Because...")
        assert "Transcript context" in prompt
        assert "Why Redis?" in prompt

    def test_truncates_long_context(self):
        long_context = "x" * 10000
        prompt = _build_user_prompt("Title", "Summary", long_context)
        assert "[... truncated ...]" in prompt


class TestDraftAdr:
    def test_calls_api_with_correct_model(self, mocker):
        mock_response = mocker.MagicMock()
        mock_response.content = [mocker.MagicMock(text="---\nstatus: draft\n---\n# Test ADR")]

        mock_client = mocker.MagicMock()
        mock_client.messages.create.return_value = mock_response
        mocker.patch("adrchive.drafter.anthropic.Anthropic", return_value=mock_client)

        config = Config(drafter_model="claude-sonnet-4-6-20250514")
        result = draft_adr(title="Use Redis", summary="Chose Redis", config=config)

        call_kwargs = mock_client.messages.create.call_args[1]
        assert call_kwargs["model"] == "claude-sonnet-4-6-20250514"
        assert "Test ADR" in result


class TestDraftAndSave:
    def test_creates_draft_file(self, mocker, tmp_path):
        mock_response = mocker.MagicMock()
        mock_response.content = [mocker.MagicMock(text="---\nstatus: draft\n---\n# Use Redis")]

        mock_client = mocker.MagicMock()
        mock_client.messages.create.return_value = mock_response
        mocker.patch("adrchive.drafter.anthropic.Anthropic", return_value=mock_client)

        config = Config(project_dir=tmp_path)
        filepath = draft_and_save(title="Use Redis", summary="Chose Redis", config=config)

        assert filepath.exists()
        assert filepath.name == "DRAFT-use-redis.md"
        assert filepath.parent == config.draft_path
        assert "Use Redis" in filepath.read_text()

    def test_handles_collision(self, mocker, tmp_path):
        mock_response = mocker.MagicMock()
        mock_response.content = [mocker.MagicMock(text="# ADR content")]

        mock_client = mocker.MagicMock()
        mock_client.messages.create.return_value = mock_response
        mocker.patch("adrchive.drafter.anthropic.Anthropic", return_value=mock_client)

        config = Config(project_dir=tmp_path)
        config.draft_path.mkdir(parents=True)
        (config.draft_path / "DRAFT-use-redis.md").write_text("existing")

        filepath = draft_and_save(title="Use Redis", summary="Summary", config=config)
        assert filepath.name == "DRAFT-use-redis-2.md"
