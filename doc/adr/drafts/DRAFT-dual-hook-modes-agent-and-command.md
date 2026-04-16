---
status: draft
date: 2026-04-16
decision-makers: [Timothy, Claude]
tags: [hooks, distribution, api-key]
supersedes: []
links: []
---

# Support Dual Hook Modes: Agent and Command

## Context and Problem Statement

adrchive's automatic decision detection relies on a Claude Code Stop hook. The original design used a `command` type hook that shells out to a Python script making Anthropic API calls. However, Claude Max plan users (a large portion of the target audience) don't have a separate `ANTHROPIC_API_KEY` — their AI access is through their subscription, not API billing. This means the command hook wouldn't work for them at all.

## Decision Drivers

- Claude Max plan users have no `ANTHROPIC_API_KEY`
- The `/adr` skill works without an API key because Claude drafts directly in-session
- The Stop hook should work for all users, not just those with API billing
- Command mode has efficiency advantages (tiered gating eliminates most firings for free)
- Agent mode has context advantages (subagent has access to the conversation)

## Considered Options

- Require an API key for all automatic detection (limits audience)
- Agent mode only (works for everyone, but no tiered gating)
- Dual modes: agent (default) and command (opt-in with API key)

## Decision Outcome

Chosen option: "Dual modes with agent as default", because it works for everyone out of the box while preserving the command mode path for users who have API keys and want more efficient gating.

### Consequences

- Good, because Max plan users get automatic decision detection without any API key setup
- Good, because API key users can opt into the more efficient command mode
- Good, because `init --hooks` works immediately for new users with no extra configuration
- Bad, because two code paths to maintain and test
- Neutral, because the agent mode subagent is conservative by design — it quickly exits with "No architectural decisions detected" for most firings

## More Information

Agent mode uses Claude Code's `type: "agent"` hook, which spawns a subagent within the user's existing session. The subagent prompt instructs it to check for decisions conservatively and exit quickly when none are found. Command mode uses `type: "command"` with tiered gating (file size delta → message count → Haiku classifier) for zero-cost early exit on most firings.
