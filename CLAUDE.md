# adrchive

AI-powered ADR (Architecture Decision Record) generator for Claude Code. Captures architectural decisions from coding sessions and drafts MADR 4.0 formatted records.

## Project Overview

- **Language**: Python
- **Distribution**: `pipx install adrchive`
- **Full plan**: `adrchive-plan.md` — the authoritative reference for all design decisions, ADR format, CLI commands, hook integration, and build order

## Architecture

- `adrchive/cli.py` — CLI entry point (click): init, auto, draft, promote, status, supersede, link, index, audit
- `adrchive/classifier.py` — Anthropic API: detects architectural decisions in transcripts (Haiku, fast/cheap)
- `adrchive/drafter.py` — Anthropic API: generates MADR 4.0 formatted ADRs (Sonnet, thorough)
- `adrchive/auditor.py` — scans codebase for undocumented decisions, interactive Q&A
- `adrchive/transcript.py` — reads Claude Code hook stdin JSON, parses JSONL transcripts
- `adrchive/indexer.py` — generates/regenerates INDEX.md
- `adrchive/linker.py` — bidirectional ADR relationship management
- `adrchive/config.py` — loads .adr-config.yml with fallback defaults
- `adrchive/templates.py` — MADR 4.0 template rendering
- `adrchive/naming.py` — datestamp + slug filename generation

## Key Design Decisions

- **MADR 4.0 format** with YAML frontmatter for machine-readability
- **Datestamp naming** (`YYYYMMDD-slug.md`) instead of sequential numbers to avoid branch conflicts
- **Two-stage flow**: drafts land in `drafts/` for human review, then get promoted to canonical ADR directory
- **Tiered gating** on Stop hook: file size delta → message count → Haiku API call (most firings exit free)
- **Three drafting paths**: Stop hook and CLI use `drafter.py`; `/adr` slash command has Claude draft directly for full conversation context. Shared format via `skill/drafter-instructions.md`
- **Immutable ADRs**: once accepted, content is never edited — only superseded
- **Configurable models**: Haiku for classification, Sonnet for drafting, both overridable in `.adr-config.yml`

## Conventions

- Config file: `.adr-config.yml` in project root
- Default ADR directory: `doc/adr/`
- Default drafts directory: `doc/adr/drafts/`
- Hook stdin JSON provides `transcript_path` and `session_id` — not environment variables
- `$CLAUDE_PROJECT_DIR` is available as an env var in hooks
- API key from `ANTHROPIC_API_KEY` environment variable

## Testing

```bash
source .venv/bin/activate
python -m pytest tests/ -v
```

144 tests across 8 test files. API calls are mocked in all tests.

## Architecture Decision Records

This project uses Architecture Decision Records (ADRs) to document significant
architectural decisions. ADRs are managed by adrchive.

- **ADR directory**: `doc/adr/`
- **ADR index**: `doc/adr/INDEX.md` — start here to see all decisions
- **Pending drafts**: `doc/adr/drafts/` — AI-generated, awaiting human review

When working on this codebase:
- Consult existing ADRs before making changes that could conflict with prior decisions
- If a proposed change would reverse or significantly modify a previous decision,
  create a new ADR that supersedes the old one rather than editing it
- ADRs with status "accepted" are immutable — do not modify their content
