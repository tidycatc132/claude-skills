# Handoff file format

Every skill ends by saving one handoff file, so the next skill (or teammate) can pick up without re-reading the whole thread. A file survives a long conversation and can be attached to the ClickUp task; a pasted list doesn't.

## File name

`handoff-<skill-name>-<client-slug>-<YYYY-MM-DD>.md`, for example `handoff-traffic-drop-forensics-acme-plumbing-2026-12-11.md`.

## Required headings, in this order

```markdown
# Handoff: <skill-name> for <Client name>

## Source skill
<skill-name>, run on <YYYY-MM-DD> by <teammate, if known>

## Client
<Client name>, <primary domain>

## Inputs used
- <source> (<date range or export date>): <what it covered>

## Findings
| # | Finding | Evidence (URL, row or passage) | Severity | Recommended action |
|---|---|---|---|---|

## Open [DATA REQUIRED] items
- <what is missing, and where it would come from>

## Recommended next skill
<skill-name>: <why, in one line>
```

## Reading a handoff

When the person gives you one or more `handoff-*.md` files, use the newest one for the same client. Treat its findings as input, keep its evidence references, and carry its open `[DATA REQUIRED]` items forward until they are filled.
