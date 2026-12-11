# Contributing

How skills and plugins are built, reviewed and shipped in this repo. `make validate` enforces everything marked **(checked)**.

## Plugins

- Every skill lives in exactly one plugin, at `plugins/<plugin>/skills/<skill>/`. **(checked)** Group skills by the job a teammate is doing, so one install gives them everything for that job.
- A plugin has at least two skills **(checked)** and a `README.md` listing its skills and how they chain **(checked)**.
- Phases are a field in `catalog.yaml`, never a folder level. Nested folders aren't found once a plugin is installed.
- A plugin's version (`MAJOR.MINOR.PATCH` in `.claude-plugin/plugin.json`) goes up whenever any of its files change **(checked against `BASE`)**. Patch for wording fixes, minor for new behaviour or a new skill, major for a renamed or removed skill.

## Skills

### Names
- Kebab-case, at most 64 characters, the same as the folder, and without "claude" or "anthropic". **(checked)**
- Name the job, not the technique: `traffic-drop-forensics`, not `bm25-analyzer`.

### Frontmatter
- Only `name`, `description`, `license`, `allowed-tools`, `metadata` and `compatibility` are allowed. **(checked)** Keep `metadata` to `version`. Everything else about a skill (phase, owner, handoffs) goes in `catalog.yaml`, because Claude only reads `name` and `description` when deciding which skill to use.

### Description (this decides whether the skill runs)
- At most 1,024 characters, with no `<` or `>`. **(checked)**
- **The first sentence says what it does and on what input, in 250 characters or less** (warned if longer). When many skills are installed, the list Claude sees cuts long descriptions short.
- **Next, give the phrases people actually type.** Skills tend to under-trigger, so include plain-English versions, not only jargon.
- **Last, give the boundaries:** "Don't use for X (use other-skill)". Every skill named in `(use ...)` must exist. **(checked)**

### Body
- Under 400 lines **(checked)**; aim for 150 to 300. Put rubrics, long examples and boilerplate in `references/`, and say exactly when to read each one.
- A reference file over 300 lines starts with a `Contents` section. **(checked)**
- Explain the reason for each rule in one line instead of using capitals and MUSTs. Claude follows reasons better than shouting.
- Use Markdown headings. Use XML tags only around blocks that get pasted or parsed.
- Name the data source for every input: connector first, export fallback (`shared/data-sources.md`).
- Read the client profile from ClickUp (`shared/client-profile.md`). Client details never go inside a skill.
- End by saving a handoff file in the shared format (`shared/handoff-format.md`).
- No `TODO` left from the template. **(checked)**

### Shared files
- Edit shared references in `shared/` only. List them under `shared:` in the skill's `catalog.yaml` entry, then run `make sync` to copy them into the skill's `references/`. A stale copy fails validation. **(checked)** The copies exist because an installed skill can't read anything outside its own folder.

### Tests
Every skill has `evals/` **(checked)**:
- At least one task case folder (`prompt.md`, `case.yaml`, `graders/*.md`) in the layout skill-creator and `claude plugin eval` read. Aim for 3 cases, using real client inputs.
- `evals/trigger-set.json`: at least 20 queries, with at least 8 that should trigger the skill and 8 near-misses that shouldn't. **(checked)** Near-misses share words with the skill but need something else; they are what proves the "Don't use for" lines work.

`evals/` is never packaged.

### Catalog
Every skill has a `catalog.yaml` entry with the right plugin **(checked)**. Every skill named in `upstream` or `downstream` must exist. **(checked)**

## Workflow for a new skill

1. Agree a one-page spec: purpose, triggers, inputs and data sources, output, handoffs, eval cases.
2. `make new-skill NAME=... PLUGIN=...`
3. Write SKILL.md, references and evals; fill the catalog entry.
4. Run the eval cases with skill-creator and review the outputs with the requester.
5. `make sync`, `make matrix`, raise the plugin version, then `make check`.
6. Open a pull request. CI runs `make check` with the version check against `main`.
7. After merge, `make package` and upload the changed plugin zips (see README).

## Review checklist (pull requests)

- [ ] `make check` passes locally and in CI
- [ ] Description passes the front-load test: the first sentence alone tells you when to use the skill
- [ ] Trigger matrix reviewed for overlap with existing skills
- [ ] Eval outputs reviewed by the person who asked for the skill
- [ ] Plugin version raised; plugin README updated
