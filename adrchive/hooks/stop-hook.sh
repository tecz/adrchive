#!/usr/bin/env bash
# adrchive Stop hook for Claude Code
#
# This script is called by Claude Code's Stop hook with async: true.
# It reads the hook JSON from stdin and pipes it to adrchive auto.
#
# The JSON on stdin contains:
#   { "session_id": "...", "transcript_path": "...", "cwd": "..." }
#
# Install by copying to .claude/hooks/adrchive-stop.sh in your project
# and adding the hook configuration to .claude/settings.json.

exec adrchive auto --project "$CLAUDE_PROJECT_DIR" < /dev/stdin
