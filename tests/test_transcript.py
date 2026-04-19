"""Tests for adrchive.transcript."""

import json
from pathlib import Path

from adrchive.transcript import (
    HookInput,
    Message,
    parse_transcript,
    transcript_byte_size,
)


class TestHookInput:
    def test_from_json(self):
        raw = json.dumps(
            {
                "session_id": "abc123",
                "transcript_path": "/tmp/transcript.jsonl",
                "cwd": "/home/user/project",
            }
        )
        hook = HookInput.from_json(raw)
        assert hook.session_id == "abc123"
        assert hook.transcript_path == Path("/tmp/transcript.jsonl")
        assert hook.cwd == Path("/home/user/project")

    def test_from_json_missing_cwd(self):
        raw = json.dumps(
            {
                "session_id": "abc123",
                "transcript_path": "/tmp/transcript.jsonl",
            }
        )
        hook = HookInput.from_json(raw)
        assert hook.cwd == Path(".")


class TestMessage:
    def test_user_is_conversation(self):
        assert Message("user", "hello").is_conversation is True

    def test_assistant_is_conversation(self):
        assert Message("assistant", "hi").is_conversation is True

    def test_tool_use_is_not_conversation(self):
        assert Message("tool_use", "data").is_conversation is False

    def test_tool_result_is_not_conversation(self):
        assert Message("tool_result", "data").is_conversation is False


class TestParseTranscript:
    def _write_jsonl(self, path: Path, entries: list[dict]):
        with open(path, "w") as f:
            for entry in entries:
                f.write(json.dumps(entry) + "\n")

    def test_parses_direct_message_format(self, tmp_path):
        transcript = tmp_path / "session.jsonl"
        self._write_jsonl(
            transcript,
            [
                {"role": "user", "content": "What database should we use?"},
                {"role": "assistant", "content": "I recommend PostgreSQL."},
            ],
        )

        messages, offset = parse_transcript(transcript)
        assert len(messages) == 2
        assert messages[0].role == "user"
        assert messages[0].content == "What database should we use?"
        assert messages[1].role == "assistant"
        assert offset > 0

    def test_parses_nested_message_format(self, tmp_path):
        transcript = tmp_path / "session.jsonl"
        self._write_jsonl(
            transcript,
            [
                {"message": {"role": "user", "content": "Hello"}},
            ],
        )

        messages, _ = parse_transcript(transcript)
        assert len(messages) == 1
        assert messages[0].content == "Hello"

    def test_handles_content_blocks(self, tmp_path):
        transcript = tmp_path / "session.jsonl"
        self._write_jsonl(
            transcript,
            [
                {
                    "role": "assistant",
                    "content": [
                        {"type": "text", "text": "First part."},
                        {"type": "text", "text": "Second part."},
                    ],
                },
            ],
        )

        messages, _ = parse_transcript(transcript)
        assert len(messages) == 1
        assert "First part." in messages[0].content
        assert "Second part." in messages[0].content

    def test_incremental_parsing(self, tmp_path):
        transcript = tmp_path / "session.jsonl"
        self._write_jsonl(
            transcript,
            [
                {"role": "user", "content": "First message"},
            ],
        )

        messages1, offset1 = parse_transcript(transcript)
        assert len(messages1) == 1

        # Append more messages
        with open(transcript, "a") as f:
            f.write(json.dumps({"role": "assistant", "content": "Second message"}) + "\n")

        messages2, offset2 = parse_transcript(transcript, offset=offset1)
        assert len(messages2) == 1
        assert messages2[0].content == "Second message"
        assert offset2 > offset1

    def test_skips_invalid_json_lines(self, tmp_path):
        transcript = tmp_path / "session.jsonl"
        with open(transcript, "w") as f:
            f.write(json.dumps({"role": "user", "content": "Valid"}) + "\n")
            f.write("not valid json\n")
            f.write(json.dumps({"role": "assistant", "content": "Also valid"}) + "\n")

        messages, _ = parse_transcript(transcript)
        assert len(messages) == 2

    def test_skips_entries_without_role(self, tmp_path):
        transcript = tmp_path / "session.jsonl"
        self._write_jsonl(
            transcript,
            [
                {"type": "metadata", "data": "something"},
                {"role": "user", "content": "Hello"},
            ],
        )

        messages, _ = parse_transcript(transcript)
        assert len(messages) == 1


class TestTranscriptByteSize:
    def test_returns_file_size(self, tmp_path):
        f = tmp_path / "test.jsonl"
        f.write_text("hello\nworld\n")
        assert transcript_byte_size(f) == 12
