# ADR Drafting Instructions (MADR 4.0)

Generate an Architecture Decision Record in MADR 4.0 format. The output must be
a complete markdown file with YAML frontmatter.

## Frontmatter

```yaml
---
status: draft
date: YYYY-MM-DD (the date the decision was made)
decision-makers: [list of people/tools involved]
tags: [categorization tags, e.g., infrastructure, database, api]
supersedes: []
links: []
---
```

- `supersedes`: filenames of ADRs this replaces — use `[]` when none
- `links`: related ADRs with relationship type — use `[]` when none
- **Always use `[]` for empty arrays**, never bare keys or dashes

## Required Sections

### Title (H1)
Short noun phrase describing the decision. Example: "Use Redis for Session Caching"

### Context and Problem Statement
2-3 sentences describing the forces at play — technological, organizational, or
project-specific — that motivated this decision. Use neutral, fact-based language.

### Considered Options
Bulleted list of all options that were evaluated, including the chosen one.

### Decision Outcome
Start with: `Chosen option: "[option name]", because [justification].`

Follow with a Consequences subsection (H3) using this format:
- Good, because [positive consequence]
- Bad, because [negative consequence]

## Optional Sections (include when information is available)

### Decision Drivers
Bulleted list of forces, concerns, or constraints that influenced the decision.

### Pros and Cons of the Options
For each option, list trade-offs using:
- Good, because ...
- Neutral, because ...
- Bad, because ...

### More Information
Additional context, links, or follow-up decisions.

## Writing Style

- Be concise and factual
- Use active voice: "We chose X" not "X was chosen"
- Focus on the "why" — the rationale matters more than the "what"
- Include specific technical details when relevant (versions, configurations, benchmarks)
- Do not pad with generic statements; every sentence should add information
