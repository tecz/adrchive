# adrchive — Project Plan

AI-powered ADR generator for Claude Code. Captures architectural decisions made during coding sessions and drafts Architecture Decision Records before they're lost.

---

## Problem

Developers make decisions during AI coding sessions — schema choices, infra choices, library selections — that disappear when the session ends. This tool hooks into Claude Code's lifecycle to capture those decisions as structured ADR markdown files automatically. The end goal is to build a repository of architectural decisions within a project that an AI coding tool can consult later to understand not just the codebase, but the reasoning behind the existing code.

---

## Distribution

Installable via `pipx install adrchive` — global CLI, no venv activation required at usage time. `pipx` installs into an isolated environment but exposes the command globally, avoiding conflicts with other Python projects.

---

## Directory Structure

```
adrchive/
  adrchive/
    __init__.py
    cli.py           # entry point: init, auto, draft, promote, status, link, index, audit
    classifier.py    # calls Anthropic API to detect decisions (Architectural Significance Test)
    drafter.py       # calls Anthropic API to write the ADR(s)
    auditor.py       # scans codebase + existing ADRs, asks gap-filling questions
    transcript.py    # reads hook stdin JSON, loads .jsonl transcript
    indexer.py       # generates/updates INDEX.md and CLAUDE.md integration
    linker.py        # manages ADR relationships (supersedes, amends, relates-to)
    config.py        # loads .adr-config.yml from project root
    templates.py     # MADR 4.0 template rendering
    naming.py        # datestamp + slug filename generation
    templates/
      adr-template.md          # full MADR 4.0 template
      adr-template-minimal.md  # minimal variant
    skill/
      SKILL.md                 # Claude Code /adr slash command definition
      drafter-instructions.md  # shared MADR 4.0 format instructions (used by both SKILL.md and drafter.py)
    hooks/
      stop-hook.sh     # wrapper script for Claude Code Stop hook
  tests/
  pyproject.toml
  README.md
```

---

## ADR Format (MADR 4.0 Aligned)

Frontmatter provides machine-readable metadata for AI tools. Body follows MADR 4.0 structure.

### Full Template

```markdown
---
status: proposed
date: 2026-04-16
decision-makers: []
tags: []
supersedes: []
links: []
---

# Use Hatchbox for Deployment

## Context and Problem Statement

2-3 sentences describing the forces at play — technological, organizational,
or project-specific — that motivated this decision.

## Decision Drivers

- Driver 1
- Driver 2

## Considered Options

- Option A
- Option B
- Option C

## Decision Outcome

Chosen option: "Option A", because [justification].

### Consequences

- Good, because [positive consequence]
- Bad, because [negative consequence]

## Pros and Cons of the Options

### Option A

- Good, because ...
- Neutral, because ...
- Bad, because ...

### Option B

- Good, because ...
- Bad, because ...

## More Information

Additional context, links to related discussions, or follow-up decisions.
```

### Minimal Template

For quick captures where full detail isn't available yet:

```markdown
---
status: proposed
date: 2026-04-16
decision-makers: []
tags: []
supersedes: []
links: []
---

# Use Hatchbox for Deployment

## Context and Problem Statement

Why this decision was needed.

## Considered Options

- Option A
- Option B

## Decision Outcome

Chosen option: "Option A", because [justification].
```

### Frontmatter Fields

| Field | Type | Description |
|---|---|---|
| `status` | string | Current lifecycle status (see [Status Lifecycle](#status-lifecycle)) |
| `date` | string | Date the decision was made (YYYY-MM-DD) |
| `decision-makers` | list | People/tools involved in the decision |
| `tags` | list | Categories for filtering (e.g., `infrastructure`, `database`, `api`) |
| `supersedes` | list | Filenames of ADRs this decision replaces |
| `links` | list | Related ADRs with relationship type (e.g., `"amends: 20260410-use-postgresql.md"`) |

---

## Status Lifecycle

```
Draft ──> Proposed ──> Accepted
                   └──> Rejected

Accepted ──> Deprecated
         └──> Superseded by [new ADR]
```

| Status | Meaning | Mutable? |
|---|---|---|
| `draft` | AI-generated, in `drafts/` directory, not yet reviewed | Yes |
| `proposed` | Reviewed and submitted for team consideration | Yes |
| `accepted` | Approved; the decision is in effect | No — supersede instead |
| `rejected` | Team rejected this approach | No |
| `deprecated` | Decision no longer applies (e.g., feature removed) | No |
| `superseded` | Replaced by a newer ADR (frontmatter links to replacement) | No |

### Immutability Rule

Once an ADR reaches `accepted`, `rejected`, `deprecated`, or `superseded` status, its content is never edited. To change a decision, create a new ADR that supersedes the old one. This preserves the full history of architectural thinking.

The only permitted modification to an immutable ADR is updating its `status` field and `links` field when it is being superseded or linked — the body content remains frozen.

---

## Naming Convention

Filenames use datestamp + slug format to avoid numbering conflicts in branching workflows.

### Format

```
YYYYMMDD-slug-from-title.md
```

- **Date**: The date the decision was made (matches frontmatter `date` field)
- **Slug**: Title lowercased, non-alphanumeric characters replaced with hyphens, leading/trailing hyphens stripped

### Examples

```
20260416-use-hatchbox-for-deployment.md
20260416-use-redis-for-caching.md
20260410-vendor-contract-schema.md
```

### Draft Naming

Drafts live in the `drafts/` subdirectory and use a `DRAFT-` prefix:

```
doc/adr/drafts/DRAFT-use-hatchbox-for-deployment.md
```

On promotion, the file is moved to the parent ADR directory and renamed with the date prefix:

```
doc/adr/20260416-use-hatchbox-for-deployment.md
```

### Multiple Decisions on the Same Date

When multiple decisions share the same date, the slug differentiates them. Since slugs are derived from distinct decision titles, collisions are effectively impossible. In the unlikely event of an identical date + slug combination, a sequence suffix is appended: `-2`, `-3`, etc.

---

## ADR Relationships

### Superseding

When a new decision replaces a previous one:

1. The new ADR's frontmatter includes `supersedes: ["20260410-use-postgresql.md"]`
2. The old ADR's `status` is updated to `superseded`
3. The old ADR's `links` field gains `"superseded-by: 20260416-use-cockroachdb.md"`

Both files are updated atomically by `adrchive`.

### Linking

ADRs can reference related decisions without superseding them:

```yaml
links:
  - "amends: 20260410-api-versioning-strategy.md"
  - "relates-to: 20260412-use-redis-for-caching.md"
  - "enabled-by: 20260408-adopt-kubernetes.md"
```

Relationship types:
- `superseded-by` / `supersedes` — replacement (auto-managed)
- `amends` / `amended-by` — partial modification
- `relates-to` — informational cross-reference
- `enabled-by` / `enables` — dependency relationship

When a link is added, the reverse link is automatically added to the target ADR's `links` field.

---

## Index File

`adrchive` maintains an auto-generated `INDEX.md` in the ADR directory. This serves as the entry point for both humans and AI tools navigating the decision log.

### Format

```markdown
# Architecture Decision Records

> Auto-generated by adrchive. Do not edit manually.

Last updated: 2026-04-16

## Active Decisions

| Date | Decision | Status | Tags |
|------|----------|--------|------|
| 2026-04-16 | [Use Hatchbox for Deployment](20260416-use-hatchbox-for-deployment.md) | accepted | infrastructure, deployment |
| 2026-04-16 | [Use Redis for Caching](20260416-use-redis-for-caching.md) | accepted | infrastructure, caching |
| 2026-04-12 | [API Versioning Strategy](20260412-api-versioning-strategy.md) | accepted | api |

## Superseded / Deprecated

| Date | Decision | Status | Replaced By |
|------|----------|--------|-------------|
| 2026-04-10 | [Use PostgreSQL for Persistence](20260410-use-postgresql.md) | superseded | [Use CockroachDB](20260415-use-cockroachdb.md) |

## Pending Drafts

| Decision | Created |
|----------|---------|
| [DRAFT: Use Sidekiq for Background Jobs](drafts/DRAFT-use-sidekiq-for-background-jobs.md) | 2026-04-16 |
```

### Regeneration

The index is regenerated automatically whenever an ADR is created, promoted, linked, or has its status changed. It can also be regenerated manually:

```bash
adrchive index --project /path/to/repo
```

---

## CLI Commands

### `adrchive init`

Initializes adrchive for a project. Creates the ADR directory structure, default config, and CLAUDE.md integration.

```bash
adrchive init --project /path/to/repo
```

Creates:
- `doc/adr/` directory
- `doc/adr/drafts/` directory
- `doc/adr/INDEX.md` (empty index)
- `.adr-config.yml` with defaults
- Appends ADR section to `CLAUDE.md` (creates it if absent)
- Optionally creates initial meta-ADR documenting the decision to use adrchive

### `adrchive auto`

Called by the Claude Code Stop hook. Reads the session transcript from stdin JSON, classifies it using the Architectural Significance Test, and drafts ADRs only if decisions meet the confidence threshold.

```bash
# Called by the hook wrapper script — not typically invoked directly
adrchive auto --project /path/to/repo
```

Stdin receives JSON from Claude Code:
```json
{
  "session_id": "abc123",
  "transcript_path": "/path/to/transcript.jsonl",
  "cwd": "/current/working/directory"
}
```

Behavior:
1. Reads `transcript_path` and `session_id` from stdin JSON
2. Loads session state file (creates if first run for this session)
3. **Tier 1 gate**: compares transcript file size against `last_classified_offset` — if delta < 2KB, exits silently
4. **Tier 2 gate**: counts new messages since offset — if fewer than `min_new_messages`, exits silently
5. **Tier 3**: sends new transcript content to classifier (Architectural Significance Test)
6. If zero decisions detected or all below confidence threshold → updates offset, exits silently
7. For each detected decision above threshold → generates a draft ADR
8. Writes drafts to `doc/adr/drafts/`
9. Updates session state with new offset and draft filenames
10. Regenerates `INDEX.md`
11. Prints notification to terminal

### `adrchive draft`

Manual mode. Developer knows a decision was made — skips classification, goes straight to drafting.

```bash
adrchive draft --project /path/to/repo

# Optionally provide a transcript to give the drafter more context
adrchive draft --transcript /path/to/session.jsonl --project /path/to/repo

# Provide a summary directly if no transcript is available
adrchive draft --summary "Chose Redis over Memcached for session caching" --project /path/to/repo
```

If `--transcript` is omitted and `--summary` is omitted, attempts to find the most recent `.jsonl` in `~/.claude/projects/` matching the current working directory.

### `adrchive promote`

Moves a reviewed draft to the canonical ADR directory. Sets status to `accepted` (or `rejected` if specified), assigns the datestamp filename, and regenerates the index.

```bash
adrchive promote --project /path/to/repo

# Promote a specific draft
adrchive promote --draft DRAFT-use-hatchbox-for-deployment.md --project /path/to/repo

# Promote with a specific status
adrchive promote --status rejected --project /path/to/repo
```

Interactive flow when no `--draft` is specified:
1. Lists available drafts
2. User selects one
3. Opens in `$EDITOR` for final review (if `editor_on_promote: true` in config)
4. User confirms status (accepted/rejected)
5. File is renamed and moved
6. Index is regenerated

### `adrchive status`

Changes the status of an existing ADR.

```bash
# Deprecate an ADR
adrchive status --adr 20260410-use-postgresql.md --set deprecated --project /path/to/repo
```

Validates the transition is legal (e.g., cannot move from `rejected` to `accepted`).

### `adrchive supersede`

Creates a new ADR that supersedes an existing one. Handles the bidirectional linking automatically.

```bash
adrchive supersede --old 20260410-use-postgresql.md --project /path/to/repo
```

Flow:
1. Reads the old ADR for context
2. Drafts a new ADR (via API or manual input) that references the old decision
3. Updates the old ADR's status to `superseded` and adds `superseded-by` link
4. Adds `supersedes` reference in the new ADR's frontmatter
5. Regenerates index

### `adrchive link`

Creates a bidirectional relationship between two ADRs.

```bash
adrchive link --from 20260416-use-redis.md --to 20260412-api-versioning.md --type relates-to --project /path/to/repo
```

Updates both ADRs' frontmatter `links` fields with the appropriate forward and reverse relationship.

### `adrchive index`

Regenerates the INDEX.md file from the current state of all ADRs.

```bash
adrchive index --project /path/to/repo
```

### `adrchive audit`

Scans the codebase and existing ADRs, identifies gaps in decision coverage, and asks targeted questions interactively to produce new ADRs for undocumented decisions.

```bash
adrchive audit --project /path/to/repo
```

See [Audit Feature](#audit-feature) for full details.

---

## Claude Code Integration

### Stop Hook

The Stop hook fires every time Claude finishes a response — not just at session end. Most firings won't contain architectural decisions. A tiered gating strategy ensures we don't waste API calls while still catching every real decision.

**Important**: The transcript path is delivered via **JSON on stdin**, not as an environment variable. The hook requires a wrapper script.

#### Tiered Gating Strategy

The `auto` command applies these filters in order, exiting early at each tier:

**Tier 1 — Transcript delta size (free, instant):** Compare the transcript file size against the `last_classified_offset` stored in the session state file. If the delta is below a byte threshold (e.g., < 2KB), skip entirely. This catches the majority of Stop firings — most responses are short answers, code snippets, or tool calls, not lengthy architectural discussions. This is a simple file size comparison, no content parsing needed.

**Tier 2 — Message count threshold (free, fast):** Count new messages since the last classification. If fewer than `min_new_messages` (default 4), skip. A meaningful architectural discussion involves back-and-forth exchange, not a single question-answer pair.

**Tier 3 — Classifier API call (cheap, fast):** If tiers 1 and 2 pass, make the Haiku API call. Haiku is extremely cheap (~$0.0001 per call for a short prompt) and fast (~0.1-0.3s). The Architectural Significance Test prompt is designed to return an empty array quickly when nothing is found. This is where the real intelligence lives.

**Why no keyword grep tier?** A grep for decision-indicator words ("chose", "decided", "switched to") is brittle and would miss decisions phrased in unexpected ways ("we went with Postgres", "the trade-off favors X"). The cost of a few extra Haiku calls per session is far lower than the cost of missing a decision — which defeats the entire purpose of the tool.

#### Hook Configuration

Add to `.claude/settings.json` (project-level) or `~/.claude/settings.json` (global):

```json
{
  "hooks": {
    "Stop": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/adrchive-stop.sh",
            "async": true
          }
        ]
      }
    ]
  }
}
```

#### Wrapper Script (`.claude/hooks/adrchive-stop.sh`)

```bash
#!/usr/bin/env bash
# Reads Claude Code's stdin JSON and passes it to adrchive.
# async: true means this runs in the background without blocking Claude.

exec adrchive auto --project "$CLAUDE_PROJECT_DIR" < /dev/stdin
```

`adrchive auto` reads the JSON from stdin, extracts `transcript_path`, applies the tiered gating strategy, and proceeds with classification only if tiers 1 and 2 pass.

#### Why `async: true`

The hook must not block Claude from responding. Even though tiers 1 and 2 are instant, tier 3 involves an API call that takes 0.1-0.3s. `async: true` runs the entire hook in the background.

#### Open Question: Terminal Output from Async Hooks

Since `async: true` runs the hook in a background process, it may not have access to the user's terminal stdout. The plan calls for printing a notification when drafts are created, but this may not be visible. Possible fallback approaches:

1. Write to a log file (`~/.adrchive/notifications.log`) and surface it on the next `adrchive` CLI invocation
2. Use the `asyncRewake` hook mechanism (exit code 2 wakes Claude with stderr content shown as a system reminder) — but this would interrupt the user's current conversation
3. Use desktop notifications (macOS `osascript`, already in v2 deferred list)

This needs to be tested during implementation. The current plan assumes terminal `print` works; if it doesn't, option 1 is the simplest fallback for v1.

#### Why not PreCompact?

`PreCompact` fires mid-session when the context window fills — not at a decision boundary. Decisions from that session will still be captured when `Stop` fires. The edge case (compact then `/clear` without `Stop` ever firing) is deferred to v2.

### Slash Command (`/adr`)

A Claude Code skill that lets users manually trigger ADR creation mid-session. Claude drafts the ADR directly, leveraging its full conversation context for the highest-quality output.

#### Skill File (`.claude/skills/adr/SKILL.md`)

The skill references a shared drafter instructions file (`skill/drafter-instructions.md`) that is also used by `drafter.py`. This keeps the ADR format defined in one place while allowing both paths to consume it.

```yaml
---
name: adr
description: Record an Architecture Decision Record for this project
disable-model-invocation: true
allowed-tools: Read Write Bash Glob Grep
---

The user wants to record an Architecture Decision Record.

**If arguments were provided:** Use them as the decision summary.
**If no arguments:** Ask the user what decision they'd like to record.

## Instructions

1. Identify the decision from the conversation context and/or $ARGUMENTS
2. Read the ADR format instructions from the drafter-instructions.md file
   in the adrchive skill directory for the required MADR 4.0 template
3. Read the project's .adr-config.yml to find the ADR and drafts directories
4. Read doc/adr/INDEX.md to check for related or superseded decisions
5. Draft the ADR using the full conversation context:
   - Draw on the entire discussion to write a nuanced Context and Problem Statement
   - Capture alternatives that were discussed and the real reasons they were rejected
   - Include consequences that emerged from the conversation
   - Set status: draft, date: today, and appropriate tags
6. Save to the drafts directory as DRAFT-slug.md
7. Regenerate the index by running: adrchive index --project .
8. If this decision supersedes an existing ADR, run:
   adrchive supersede --old <existing-adr-filename> --project .
9. Report what was created and where
```

#### Usage

```
/adr Chose Redis over Memcached for session caching because of pub/sub support
/adr
```

The second form (no arguments) prompts Claude to ask what decision to record, using the current conversation as context.

#### Why Claude Drafts Directly (Not via `adrchive draft`)

The slash command exists specifically because Claude has the full conversation in its context window — it was part of the discussion where the decision was made. Routing through `adrchive draft` would require compressing that conversation into a summary string, then having a fresh Sonnet instance (with zero conversation context) re-expand it into an ADR. This is a lossy round-trip that degrades quality, especially for complex decisions where the reasoning emerged through extended dialogue.

Format consistency between the skill and `drafter.py` is maintained by a shared instructions file (`skill/drafter-instructions.md`) rather than by forcing both paths through the same code. The draft→promote flow provides a human review step regardless.

#### Three Drafting Paths

| Trigger | Who Drafts | Context Quality | Cost |
|---------|-----------|----------------|------|
| Stop hook | `drafter.py` (Sonnet API call) | Transcript text only | Separate API call |
| CLI `adrchive draft` | `drafter.py` (Sonnet API call) | User-provided summary or transcript | Separate API call |
| `/adr` slash command | Claude in-session | Full conversation context | Included in session (no extra API call) |

The slash command produces the highest-quality drafts because it has the richest context. The CLI and Stop hook paths are necessarily lower-fidelity since they work from transcripts or summaries rather than live conversation.

---

## Architectural Significance Test

The classifier uses a prompt-based implementation of the Architectural Significance Test to determine whether a conversation contains decisions worth recording. This runs on every Stop hook invocation, so it must be fast and cheap.

### Classification Criteria

A decision is architecturally significant if it meets one or more of these criteria:

1. **Structural impact** — affects the system's high-level organization (e.g., choosing a framework, defining service boundaries)
2. **Non-functional requirements** — affects performance, security, scalability, reliability, or maintainability
3. **Dependencies** — introduces, removes, or replaces an external dependency (library, service, API)
4. **Data model** — changes how data is stored, structured, or accessed (schema design, database choice)
5. **Infrastructure** — affects deployment, hosting, CI/CD, or operational concerns
6. **Interfaces** — defines or changes API contracts, protocols, or integration points
7. **Irreversibility** — the decision is costly to reverse once implemented

### Classification Output

The classifier returns a JSON array of detected decisions:

```json
{
  "decisions": [
    {
      "title": "Use Redis for Session Caching",
      "summary": "Chose Redis over Memcached for session caching due to pub/sub support for cache invalidation",
      "confidence": 0.92,
      "criteria_matched": ["dependencies", "infrastructure"]
    }
  ]
}
```

Decisions below the configured `min_confidence` threshold are discarded. If the array is empty or all decisions are below threshold, the hook exits silently.

### Efficiency Considerations

- **Tiered gating** eliminates most Stop hook firings before any API call is made (see [Tiered Gating Strategy](#tiered-gating-strategy))
- The classifier prompt is designed to be short and focused — detection only, not drafting
- Use the cheapest viable model for classification (configurable, defaults to `claude-haiku-4-5-20251001`)
- Only the most recent portion of the transcript needs to be classified (since the last Stop hook), not the entire session history — **this requires tracking the last-classified position** (see [Session State Tracking](#session-state-tracking))
- Typical cost per session: most Stop firings exit at tier 1 or 2 (free); a productive 30-minute session might make 2-5 Haiku calls total

---

## Session State Tracking

Since the Stop hook fires on every Claude response, not just at session end, we need to avoid re-classifying the same transcript content repeatedly.

### Mechanism

`adrchive` maintains a lightweight state file per session:

```
~/.adrchive/sessions/{session_id}.json
```

```json
{
  "session_id": "abc123",
  "last_classified_offset": 4280,
  "decisions_found": ["DRAFT-use-redis-for-caching.md"],
  "last_run": "2026-04-16T14:30:22Z"
}
```

On each Stop hook invocation:
1. Read the session state file (create if first run for this session)
2. **Tier 1**: Compare transcript file size against `last_classified_offset` — if delta < 2KB, exit
3. **Tier 2**: Count new messages since offset — if fewer than `min_new_messages`, exit
4. **Tier 3**: Send new transcript content to classifier API
5. Update `last_classified_offset` after classification (whether or not decisions were found)

### Cleanup

Session state files are cleaned up after 7 days of inactivity (configurable).

---

## Multi-Decision Handling

A single coding session may contain multiple architectural decisions. The classifier returns all detected decisions, and each receives its own draft ADR.

### Flow

1. Classifier analyzes (new portion of) transcript
2. Returns N decisions, each with title, summary, and confidence score
3. Decisions below `min_confidence` are filtered out
4. Each remaining decision is passed to the drafter individually
5. Each draft is written to its own file: `DRAFT-slug-a.md`, `DRAFT-slug-b.md`, etc.
6. Terminal notification reports how many drafts were created

### Same-Session Filename Collisions

Since all drafts from the same session share the same date, the slug (derived from distinct decision titles) differentiates them. The drafter ensures each title is unique before generating the slug.

---

## CLAUDE.md Integration

`adrchive init` appends an ADR section to the project's `CLAUDE.md` file, making the decision log discoverable by AI coding tools.

### Content Added to CLAUDE.md

```markdown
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
```

### Behavior

- `adrchive init` creates the section if `CLAUDE.md` exists or creates the file if it doesn't
- The section is idempotent — running `init` again won't duplicate it
- The section content is static (not auto-updated) — it points AI tools to `INDEX.md`, which is the dynamic file

---

## Per-Project Config

`.adr-config.yml` lives in the repo root and is committed to version control.

```yaml
# Directory where promoted ADRs live
adr_dir: doc/adr

# Directory where drafts are written
draft_dir: doc/adr/drafts

# Minimum confidence score for auto-classification (0.0 - 1.0)
min_confidence: 0.75

# Notification method (terminal-only for v1)
notify: terminal

# Model for classification (should be fast and cheap)
classifier_model: claude-haiku-4-5-20251001

# Model for ADR drafting (should be thorough)
drafter_model: claude-sonnet-4-6-20250514

# Open editor on promote
editor_on_promote: false

# Minimum new transcript messages before running classifier
min_new_messages: 4

# Session state cleanup after N days of inactivity
session_ttl_days: 7

# Tags to suggest during drafting (project-specific vocabulary)
suggested_tags:
  - infrastructure
  - database
  - api
  - frontend
  - security
  - performance
```

**Defaults if no config file is found:**

| Key | Default |
|---|---|
| `adr_dir` | `doc/adr` |
| `draft_dir` | `doc/adr/drafts` |
| `min_confidence` | `0.75` |
| `notify` | `terminal` |
| `classifier_model` | `claude-haiku-4-5-20251001` |
| `drafter_model` | `claude-sonnet-4-6-20250514` |
| `editor_on_promote` | `false` |
| `min_new_messages` | `4` |
| `session_ttl_days` | `7` |
| `suggested_tags` | `[]` |

---

## Audit Feature

The `audit` command addresses decisions made *before* adrchive was set up, or that were made in conversations that weren't captured.

### How It Works

1. **Scan** — reads the codebase (dependency manifests, schema files, config files, deploy configs, existing ADRs) to build a picture of documented vs. implied decisions
2. **Identify gaps** — calls the Anthropic API to reason about what architectural decisions the codebase implies that have no corresponding ADR
3. **Ask questions** — interactively presents each gap and asks targeted questions to fill in context: why was this chosen, what alternatives were considered, when was the decision made
4. **Draft** — generates ADRs from answers and writes them to `drafts/`
5. **Index** — regenerates `INDEX.md`

### Example Interaction

```
$ adrchive audit --project .

Scanning codebase...
Found 3 existing ADRs.
Identified 4 undocumented decisions.

--- Gap 1 of 4 ---
Your project uses Hatchbox for deployment but there's no ADR documenting this choice.

  Why did you choose Hatchbox over alternatives like Fly.io or Render?
  > Wanted managed Puma/Sidekiq without container complexity for beta

  What alternatives did you evaluate?
  > Fly.io (too much Docker overhead), Render (pricing at scale)

  Roughly when was this decided?
  > January 2026

  Any consequences or follow-up decisions this created?
  > Locked us into Hetzner-based infrastructure for now

Drafting ADR... saved to doc/adr/drafts/DRAFT-use-hatchbox-for-deployment.md

--- Gap 2 of 4 ---
...
```

### Scan Targets

| File/Pattern | What It Signals |
|---|---|
| `Gemfile` / `package.json` / `pyproject.toml` / `go.mod` / `Cargo.toml` | Library and framework choices |
| `db/schema.rb` / `*.sql` / `migrations/` / `prisma/schema.prisma` | Schema and data model decisions |
| `Dockerfile` / `docker-compose.yml` / `*.yml` CI files | Infrastructure and deployment choices |
| `config/` / `settings/` / `.env.example` | Service integrations and configuration approach |
| `doc/adr/*.md` | Already-documented decisions (used to avoid duplicates) |
| `.github/workflows/` / `.gitlab-ci.yml` / `Jenkinsfile` | CI/CD pipeline decisions |
| `terraform/` / `pulumi/` / `cdk/` | Infrastructure-as-code choices |

---

## Build Order

### Phase 1: Core Pipeline

1. **`config.py`** — load `.adr-config.yml` with fallback defaults
2. **`naming.py`** — datestamp + slug filename generation, collision handling
3. **`templates.py`** — MADR 4.0 template rendering (full and minimal variants)
4. **`transcript.py`** — read hook stdin JSON, parse JSONL transcript format
5. **`classifier.py`** — Architectural Significance Test via Anthropic API, returns decision list with confidence scores
6. **`drafter.py`** — Anthropic API call, generates formatted ADR markdown for each decision
7. **`indexer.py`** — generate/regenerate `INDEX.md` from current ADR state

### Phase 2: CLI and Lifecycle

8. **`cli.py`** — wire up `init`, `auto`, `draft`, `promote`, `index` commands
9. **`linker.py`** — bidirectional relationship management (supersedes, amends, relates-to)
10. **`cli.py`** — add `status`, `supersede`, `link` commands

### Phase 3: Advanced Features

11. **`auditor.py`** — codebase scanner + gap detector + interactive Q&A loop
12. **`cli.py`** — add `audit` command
13. **Session state tracking** — offset tracking for incremental classification
14. **CLAUDE.md integration** — `init` command writes ADR section to CLAUDE.md

### Phase 4: Claude Code Integration

15. **`hooks/stop-hook.sh`** — wrapper script for Stop hook
16. **`skill/SKILL.md`** — `/adr` slash command definition
17. **Documentation** — README with setup instructions, hook configuration guide

### Phase 5: Packaging

18. **`pyproject.toml`** — package config for pipx installation
19. **Tests** — unit tests for each module, integration tests for the full pipeline
20. **README.md** — user-facing documentation

---

## Key Constraints

- `async: true` on the Stop hook — the process runs in the background and must not block Claude
- The Stop hook fires on **every Claude response**, not just at session end — tiered gating (file size delta → message count → API call) ensures most firings exit instantly at zero cost
- **Shared format instructions** — `drafter.py` and the `/adr` skill both reference `skill/drafter-instructions.md` for MADR 4.0 template structure, keeping the format defined in one place while allowing Claude to draft directly in-session for the best context quality
- Classifier should use a cheap, fast model (Haiku) — detection only, not drafting
- Drafter should use a more capable model (Sonnet) for quality output
- Models are configurable via `.adr-config.yml`
- API key sourced from `ANTHROPIC_API_KEY` environment variable
- Notifications are terminal-only (`print`) for v1
- No venv required at runtime — `pipx` handles isolation at install time
- Transcript path comes via **JSON on stdin**, not environment variables
- `$CLAUDE_PROJECT_DIR` is available as an environment variable in hooks

---

## Deferred / Future Work

### v2

- **PreCompact hook support** — capture decisions from sessions where compact fires but Stop doesn't (compact → `/clear` edge case)
- **macOS native notifications** via `osascript` (after terminal output is stable)
- **`~/.adrchive/activity.log`** for passive audit trail
- **Editor integration** (`$EDITOR` auto-open on draft creation)
- **`adrchive review`** — browse past sessions and retroactively pick ones to process
- **`asyncRewake` hook variant** — wake Claude to notify about newly created drafts
- **ADR format migration** — detect existing ADRs in other formats (Nygard-style from adr-tools, older MADR versions) and offer to migrate them to MADR 4.0 with frontmatter

### v3

- **Graph visualization** — generate Graphviz DOT format diagrams showing ADR relationships, superseding chains, and decision evolution over time (primarily useful for human consumption; AI tools work better with the text-based INDEX.md and frontmatter links)
- **Design decision tracking** — extend beyond architectural decisions to capture:
  - API shape decisions (endpoint design, request/response formats)
  - Data model details (field naming conventions, normalization choices)
  - Algorithm choices (sorting strategy, caching policy, retry logic)
  - UX/UI decisions (component library choice, layout patterns)
  - This would require a separate classification tier and possibly a different template
- **Team collaboration features** — comment/discussion threads on draft ADRs
- **Export formats** — HTML, PDF, static site generation (similar to Log4brains)
- **Search** — full-text search across all ADRs
- **ADR linting** — validate that ADRs conform to the template and have required fields
- **Cross-repository ADR aggregation** — unified index across multiple repos
- **MCP server** — expose ADR reading/writing as an MCP tool for broader AI tool integration
