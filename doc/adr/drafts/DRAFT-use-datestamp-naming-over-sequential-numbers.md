---
status: draft
date: 2026-04-16
decision-makers: [Timothy, Claude]
tags: [naming, git-workflow]
supersedes: []
links: []
---

# Use Datestamp Naming Over Sequential Numbers

## Context and Problem Statement

ADR files need a naming convention that provides chronological ordering and human readability. The traditional approach (adr-tools) uses sequential four-digit numbers (`0001-use-redis.md`), but this creates merge conflicts when two branches independently create ADRs. Since adrchive targets teams using AI coding tools — often working in parallel branches — this is a real concern.

## Decision Drivers

- Must avoid numbering conflicts in branching workflows
- Should provide chronological ordering at a glance
- Must handle multiple decisions on the same date
- File names should be human-scannable in directory listings

## Considered Options

- Sequential numbers (`0001-slug.md`) — traditional adr-tools approach
- Datestamp + slug (`YYYYMMDD-slug.md`)
- No numbering, slug only (`slug.md`) — Log4brains approach

## Decision Outcome

Chosen option: "Datestamp + slug", because it provides chronological ordering without the branch conflict problem. Multiple decisions on the same date are differentiated by their slugs, which are derived from distinct decision titles. In the extremely unlikely case of identical date + slug, a sequence suffix (`-2`, `-3`) is appended.

### Consequences

- Good, because two branches can independently create ADRs without conflicting filenames
- Good, because dates are visible at a glance in directory listings
- Good, because the date in the filename matches the frontmatter `date` field
- Bad, because dates are slightly less scannable than sequential numbers (20260416 vs 0001)
- Neutral, because the INDEX.md provides a clean sorted view regardless of filename format

## More Information

Log4brains solved this same problem by dropping numbering entirely and relying on git history for ordering. We chose datestamps as a middle ground — no conflict risk, but still sortable by filename.
