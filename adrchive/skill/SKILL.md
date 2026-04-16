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
2. Read the ADR format instructions from `drafter-instructions.md` in this skill
   directory for the required MADR 4.0 template format
3. Read the project's `.adr-config.yml` to find the ADR and drafts directories
   (defaults: `doc/adr/` and `doc/adr/drafts/`)
4. Read `doc/adr/INDEX.md` to understand existing decisions and check for
   related or superseded ADRs
5. Draft the ADR using the full conversation context:
   - Draw on the entire discussion to write a nuanced Context and Problem Statement
   - Capture alternatives that were discussed and the real reasons they were rejected
   - Include consequences that emerged from the conversation
   - Set `status: draft` and `date:` to today's date
   - Fill in `decision-makers`, `tags`, `supersedes`, and `links` as appropriate
6. Save the file to the drafts directory as `DRAFT-slug-from-title.md`
   - Slug: title lowercased, non-alphanumeric characters replaced with hyphens
7. Regenerate the index:
   ```
   adrchive index --project .
   ```
8. If this decision supersedes an existing ADR, set up the relationship:
   ```
   adrchive supersede --old <existing-adr-filename> --project .
   ```
9. Report what was created and where
