---
status: draft
date: 2026-04-16
decision-makers: [Timothy, Claude]
tags: [format, maintainability]
supersedes: []
links:
  - "relates-to: DRAFT-claude-drafts-directly-in-adr-skill.md"
---

# Use Shared Drafter Instructions File as Single Format Authority

## Context and Problem Statement

With three distinct drafting paths (Stop hook via `drafter.py`, CLI via `drafter.py`, and `/adr` skill via Claude in-session), the MADR 4.0 format instructions need to be defined in one place. Without a single source of truth, the format could drift between paths over time.

## Considered Options

- Duplicate format instructions in drafter.py prompt and SKILL.md independently
- Single shared file (`drafter-instructions.md`) referenced by both paths
- Force all paths through drafter.py (rejected — see "Claude Drafts Directly in /adr Skill" ADR)

## Decision Outcome

Chosen option: "Single shared file", because `skill/drafter-instructions.md` is readable by both `drafter.py` (loaded at import time) and the `/adr` skill (Claude reads it as step 2 of the skill instructions). Format changes only need to happen in one file.

### Consequences

- Good, because format is defined once — changes propagate to all drafting paths
- Good, because the file is human-readable markdown, easy to review and update
- Neutral, because drafter.py has a fallback inline prompt if the file isn't found (defensive coding)
