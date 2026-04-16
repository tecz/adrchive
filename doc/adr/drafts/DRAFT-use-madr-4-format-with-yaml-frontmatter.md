---
status: draft
date: 2026-04-16
decision-makers: [Timothy, Claude]
tags: [format, ai-readability]
supersedes: []
links: []
---

# Use MADR 4.0 Format with YAML Frontmatter

## Context and Problem Statement

adrchive needs a standard format for the ADRs it generates. The primary goal is AI-readability — future AI coding tools should be able to parse ADR metadata programmatically to understand not just the codebase, but the reasoning behind it. Several ADR formats exist in the ecosystem, each with different trade-offs.

## Decision Drivers

- AI tools need machine-parseable metadata (status, date, tags, relationships)
- The format should be a recognized community standard, not a custom invention
- Human readability matters too — developers review and edit drafts before promotion
- The format should support optional sections so lightweight captures aren't forced into a heavyweight template

## Considered Options

- Nygard format (the original ADR template — simple, no frontmatter)
- MADR 4.0 (Markdown Architectural Decision Records — YAML frontmatter, structured sections)
- Alexandrian pattern (narrative style with prologue/discussion/solution/consequences)
- Y-Statement format (single structured sentence — too minimal for our needs)

## Decision Outcome

Chosen option: "MADR 4.0", because it provides YAML frontmatter for machine-readable metadata while maintaining human-readable markdown body sections. The frontmatter enables AI tools to parse status, dates, tags, and relationships without regex, which directly serves adrchive's core goal.

### Consequences

- Good, because AI tools can parse frontmatter fields (status, supersedes, links) programmatically
- Good, because MADR 4.0 is the current community standard with active maintenance
- Good, because it supports both full and minimal template variants for different detail levels
- Bad, because it's slightly more complex than Nygard for manual authoring
- Neutral, because most users will interact with AI-generated drafts rather than writing from scratch

## Pros and Cons of the Options

### Nygard Format

- Good, because it's the simplest and most widely recognized
- Bad, because no YAML frontmatter — metadata would require regex parsing
- Bad, because no standard for relationship tracking between ADRs

### MADR 4.0

- Good, because YAML frontmatter enables structured metadata
- Good, because it's the actively maintained community standard
- Good, because it has full and minimal template variants
- Neutral, because slightly more verbose than Nygard

### Alexandrian Pattern

- Good, because narrative style captures nuanced reasoning
- Bad, because less structured — harder for AI tools to parse consistently
- Bad, because no YAML frontmatter standard
