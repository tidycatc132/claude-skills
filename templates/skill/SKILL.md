---
name: skill-name-in-kebab-case
description: TODO What it does and on what input, in one sentence of 250 characters or less. Use when someone asks to TODO, TODO, or TODO (the plain phrases people actually type), or hands over TODO. Don't use for TODO (use other-skill-name).
metadata:
  version: "1.0.0"
---

# TODO Skill title

TODO One line: what this produces and who on the team uses it.

## Inputs

- **Required:** TODO. Get it from TODO (connector first; export fallback). See `references/data-sources.md`.
- **Optional:** TODO.
- **Client profile:** read the client's profile Doc in ClickUp first. See `references/client-profile.md`.
- **Handoff file:** if the person gives you a `handoff-*.md` from an earlier skill, read it and use its findings and open items.

If a required input is missing, ask for it in no more than 3 short questions and wait. A guessed number or URL can end up in front of a client, so never fill the gap yourself.

## Workflow

1. TODO First step. Why: TODO.
2. TODO Second step. Read `references/TODO.md` when TODO (say exactly when, so it only loads when needed).
3. TODO Third step. Why: TODO.

## Output

TODO Describe the exact structure, for example:

1. **Verdict** (up to 3 sentences): the main finding and the highest-leverage action.
2. **Findings table** with columns: TODO.
3. **Specs:** copy-paste-ready fixes, rewrites or tickets.

Then save a handoff file in the format in `references/handoff-format.md`, so the next skill (TODO) can pick up from here.

## Guardrails

- Never invent metrics, URLs, volumes or competitor facts. Write `[DATA REQUIRED]` where data is missing. Why: unverified numbers lose client trust.
- Cite the URL, data row or passage behind every finding.
- TODO Any skill-specific rule, with its reason.
