"""adrchive — AI-powered ADR generator for Claude Code."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("adrchive")
except PackageNotFoundError:
    __version__ = "0.0.0"
