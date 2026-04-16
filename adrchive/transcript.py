"""Read Claude Code hook stdin JSON and parse JSONL transcripts."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class HookInput:
    """Parsed JSON that Claude Code sends to hooks via stdin."""

    session_id: str
    transcript_path: Path
    cwd: Path

    @classmethod
    def from_stdin(cls) -> HookInput:
        """Read and parse hook input from stdin."""
        raw = sys.stdin.read()
        return cls.from_json(raw)

    @classmethod
    def from_json(cls, raw: str) -> HookInput:
        """Parse hook input from a JSON string."""
        data = json.loads(raw)
        return cls(
            session_id=data["session_id"],
            transcript_path=Path(data["transcript_path"]),
            cwd=Path(data.get("cwd", ".")),
        )


@dataclass
class Message:
    """A single message from a Claude Code transcript."""

    role: str  # "user", "assistant", "system", "tool_use", "tool_result"
    content: str

    @property
    def is_conversation(self) -> bool:
        """True if this is a user or assistant message (not tool traffic)."""
        return self.role in ("user", "assistant")


def parse_transcript(path: Path, offset: int = 0) -> tuple[list[Message], int]:
    """Parse a JSONL transcript file, returning messages and the new byte offset.

    Args:
        path: Path to the .jsonl transcript file.
        offset: Byte offset to start reading from (for incremental parsing).

    Returns:
        Tuple of (messages, new_offset) where new_offset is the end-of-file
        position for use in the next incremental read.
    """
    messages: list[Message] = []

    with open(path, "rb") as f:
        f.seek(offset)
        raw = f.read()
        new_offset = offset + len(raw)

    for line in raw.decode("utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        message = _extract_message(entry)
        if message is not None:
            messages.append(message)

    return messages, new_offset


def _extract_message(entry: dict) -> Message | None:
    """Extract a Message from a transcript JSONL entry.

    Claude Code transcript entries vary in structure. This handles the
    common shapes: {"role": ..., "content": ...} at the top level, or
    nested under a "message" key.
    """
    # Direct message format
    if "role" in entry:
        return _parse_message_dict(entry)

    # Nested format
    if "message" in entry and isinstance(entry["message"], dict):
        return _parse_message_dict(entry["message"])

    return None


def _parse_message_dict(msg: dict) -> Message | None:
    """Parse a message dict with role and content fields."""
    role = msg.get("role")
    if not role:
        return None

    content = msg.get("content", "")

    # Content can be a string or a list of content blocks
    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, str):
                text_parts.append(block)
            elif isinstance(block, dict) and block.get("type") == "text":
                text_parts.append(block.get("text", ""))
        content = "\n".join(text_parts)
    elif not isinstance(content, str):
        content = str(content)

    return Message(role=role, content=content)


def transcript_byte_size(path: Path) -> int:
    """Return the file size in bytes without reading the file."""
    return path.stat().st_size
