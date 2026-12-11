# claude-skills

WISE Digital Partners' Claude skills, shipped as plugins for the team account.

This repo is the single source of truth. Every skill lives inside a plugin, every plugin is uploaded to claude.ai as a zip, and every change goes through a pull request that `make check` has passed.

> History: the repo was reset on 2026-12-10. Everything from before is in git history at commit `d4f60fab0306fae242f26d5540631c5a51cbb6c5` (`git checkout d4f60fa -- <path>` to look at an old file).

## Layout

```
catalog.yaml              one entry per skill: plugin, phase, owner, data sources, handoffs, shared files
TRIGGER_MATRIX.md         generated: what each skill is for and not for, to spot overlap
.claude-plugin/marketplace.json   generated: plugin list (for GitHub sync, if it ever works for the org)
templates/skill/          starting point for every new skill
templates/plugin/         starting point for every new plugin
shared/                   cross-skill references, copied into each skill that uses them
plugins/<plugin>/
  .claude-plugin/plugin.json      name, version, description
  README.md                       its skills and how they chain
  skills/<skill>/
    SKILL.md                      under 400 lines
    references/                   loaded only when SKILL.md says to
    assets/                       templates and files used in the output
    scripts/                      code the skill runs
    evals/                        test cases + trigger-set.json (never packaged)
tools/                    validate, sync, scaffold, matrix and package scripts, with tests
```

## Setup

Python 3.10+ and PyYAML:

```
pip install -r requirements.txt
```

## Common commands

| Command | What it does |
|---|---|
| `make new-plugin NAME=seo-research` | Create a plugin from the template |
| `make new-skill NAME=traffic-drop-forensics PLUGIN=seo-research` | Create a skill in that plugin and add its catalog entry |
| `make sync` | Copy `shared/` files into the skills that list them |
| `make validate` | Check every plugin and skill against the rules in CONTRIBUTING.md |
| `make validate BASE=origin/main` | Also check that changed plugins had their version raised |
| `make matrix` | Regenerate `TRIGGER_MATRIX.md` and `marketplace.json` |
| `make package` | Sync, validate, then build the upload zips in `dist/plugins/` |
| `make check` | Everything CI runs |

## Uploading to the team account

The org admin GitHub sync doesn't work for this repo, so plugins are uploaded by hand.

1. Run `make package`. It builds one zip per plugin and one all-in-one zip (`wise-skills-all.zip`) in `dist/plugins/`.
2. Choose **either** the per-plugin zips **or** the all-in-one zip. Never upload both, or every skill shows up twice.
3. Go to Organization settings > Plugins & skills, select **Add** > **Upload a plugin**, and pick the zip.
4. In the plugin's row menu, set **Default access** (Available to install, Installed by default, or Required).
5. For an update: raise the plugin's `version` in `.claude-plugin/plugin.json` (the validator insists), rebuild, then use the row's **Upload new version**. The all-in-one zip gets a new version automatically on every build.

## Adding a skill

See [CONTRIBUTING.md](CONTRIBUTING.md).
