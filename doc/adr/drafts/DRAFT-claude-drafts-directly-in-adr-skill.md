---
status: draft
date: 2026-04-16
decision-makers: [Timothy, Claude]
tags: [skill, drafting, context-quality]
supersedes: []
links:
  - "relates-to: DRAFT-shared-drafter-instructions-file.md"
---

# Claude Drafts Directly in /adr Skill

## Context and Problem Statement

The `/adr` slash command needs a drafting strategy. Two approaches were considered: (A) have Claude draft the ADR directly using its conversation context, or (B) have Claude summarize the decision and route it through `adrchive draft` (the same Python CLI path used by the Stop hook). The question is whether format consistency or context quality matters more.

## Decision Drivers

- Claude has the full conversation in its context window during the /adr skill
- Routing through `adrchive draft` would compress the conversation into a summary, then a fresh Sonnet instance would re-expand it — a lossy round-trip
- Format consistency between drafting paths is desirable but achievable other ways
- The draft→promote flow provides human review regardless

## Considered Options

- Option A: Claude drafts the ADR directly in-session
- Option B: Claude summarizes, then calls `adrchive draft --summary` (single drafting path)

## Decision Outcome

Chosen option: "Option A — Claude drafts directly", because the full conversation context produces significantly better ADRs, especially for complex decisions where reasoning emerged through extended dialogue. A 10-minute discussion about trade-offs loses nuance when compressed into a summary string.

Format consistency is maintained by a shared `drafter-instructions.md` file that both the skill and `drafter.py` reference, rather than by forcing both paths through the same code.

### Consequences

- Good, because the /adr skill produces the highest-quality drafts of any path
- Good, because no extra API call cost — uses tokens already in the session
- Good, because complex decisions with extended discussion are captured with full nuance
- Bad, because two drafting paths exist (skill + drafter.py) that could theoretically drift
- Neutral, because the shared instructions file mitigates format drift, and human review catches any remaining inconsistencies

## Pros and Cons of the Options

### Option A: Claude Drafts Directly

- Good, because full conversation context — best quality output
- Good, because no extra API call cost
- Bad, because format could drift from drafter.py output

### Option B: Route Through adrchive draft

- Good, because single drafting path — guaranteed format consistency
- Bad, because lossy round-trip degrades quality for complex decisions
- Bad, because extra API call cost (Sonnet) on top of session tokens
