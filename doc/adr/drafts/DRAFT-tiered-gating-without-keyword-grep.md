---
status: draft
date: 2026-04-16
decision-makers: [Timothy, Claude]
tags: [performance, stop-hook, classification]
supersedes: []
links: []
---

# Use Tiered Gating Without Keyword Grep for Stop Hook

## Context and Problem Statement

The Claude Code Stop hook fires on every Claude response — not just at session end. Most responses are short answers, code snippets, or tool calls that don't contain architectural decisions. We need a way to avoid expensive API calls on the vast majority of firings while still catching every real decision.

## Decision Drivers

- Most Stop hook firings contain no architectural decisions — gating must be cheap
- Cannot miss real decisions — false negatives defeat the tool's purpose
- The classifier API call (Haiku) costs ~$0.0001 and takes 0.1-0.3s
- A keyword grep approach was considered as a pre-filter before the API call

## Considered Options

- No gating (call classifier on every firing)
- Keyword grep tier before API call (search for "chose", "decided", "switched to", etc.)
- Tiered mechanical gating only (file size delta + message count, then API)

## Decision Outcome

Chosen option: "Tiered mechanical gating only", because keyword grep is brittle and would miss decisions phrased in unexpected ways ("we went with Postgres", "the trade-off favors X"). The cost of a few extra Haiku calls per session is far lower than the cost of missing a decision.

### Consequences

- Good, because tier 1 (file size delta < 2KB) catches the majority of firings at zero cost
- Good, because tier 2 (message count < 4) filters out short exchanges at zero cost
- Good, because no risk of grep missing decisions with unusual phrasing
- Bad, because slightly more Haiku API calls than a grep-filtered approach
- Neutral, because typical cost is 2-5 Haiku calls per 30-minute session (~$0.0005 total)

## More Information

The three tiers in order: (1) transcript file size delta < 2KB — exit, (2) fewer than `min_new_messages` new conversation messages — exit, (3) Haiku classifier API call. In command mode, tiers 1 and 2 eliminate ~90% of firings before any API call is made.
