# Failure log (the steering loop)

A failure seen once is a note. A failure seen twice is a missing control: add a validator rule, a contract assertion, an eval case, a hook, or (last resort) a line in CLAUDE.md. Keep entries short.

Template:

```
## YYYY-MM-DD <skill-id> - <one-line symptom>
- What happened:
- Root cause: missing guide | missing sensor | sensor too weak | stale model assumption | spec was vague
- Evidence: <command output, diff, prompt>
- Control added or proposed: <exact rule and file> (status: proposed | approved | done)
```

## Entries

(none yet)

## 2026-10-12 clickup-progress-sync - SKILL.md frontmatter rejected by a strict YAML parser
- What happened: the `description` contained `reflect it: "update ClickUp with this"`. The harness's own `parse_frontmatter` accepted it and every gate passed, but a real YAML parser (where the skill is loaded) fails with "mapping values are not allowed in this context at line 2 column 571". User reported it after merge.
- Root cause: sensor too weak. `validate_skill.py` checks the description for length and angle brackets but not for YAML-breaking sequences (`: ` or ` #` inside an unquoted scalar, or a leading quote/bracket).
- Evidence: `python3 -c "import re;l=open('skills/clickup-progress-sync/SKILL.md').read().splitlines()[2];print([m.start()+1 for m in re.finditer(': ',l)])"` printed `[12, 571]` before the fix.
- Control added or proposed: add to `validate_skill.py` an error when any frontmatter value contains `: ` or ` #` or starts with a YAML indicator character, and a selftest case for it (status: proposed; scripts/ is frozen, so this needs the user to approve the edit). Until then: never write `: ` inside a description; use a comma or "for example".
- Closed 2026-10-19 (user-approved harness edit): `validate_skill.py` now has `check_frontmatter_yaml`, an error for an unquoted value containing `: ` or ` #`, a value opening with a YAML indicator, an unclosed quote, or a key given twice (the merge artifact seen in new-build-kickoff). Six selftest cases; the five negative ones fail against the previous validator. Before the sensor landed, the same colon broke homepage-design-brief and kickoff-call-brief on origin/main (fixed 2026-10-18).

## 2026-10-12 technical-seo-checker - output eval wrote no files after a denied chained Bash call (second occurrence of the seo-drift-monitor failure)
- What happened: the model explored with `ls -la && ls pages | head` and a `for` loop, both denied by the sandbox allow-list, then wrote "Bash was denied in this session" and never ran the plain `python3 scripts/audit_pages.py ...` command or wrote the report. Same class of failure as the 2026-10-12 seo-drift-monitor entry in progress.md.
- Root cause: missing guide (the rule lived in SKILL.md but after the workflow steps) and missing sensor (nothing checks that a skill with scripts/ carries the rule).
- Evidence: kept sandbox trace, TOOL Bash `{"command": "ls -la && ls pages | head -50"}` followed by no python3 call; final text "The deterministic scripts did not run. Bash was denied".
- Control added or proposed: all five new skills now say to retry the plain python3 command after a denial. Proposed sensor for `validate_skill.py`: warn when a skill has `scripts/*.py` and SKILL.md does not mention running them as a plain `python3` command (status: proposed; scripts/ is frozen).

## 2026-10-14 client-reference-kit - output eval could not run any script on Windows (third occurrence of the script-denial class)
- What happened: in the eval sandbox the model wrote all five files but every `python3` and `python` call was refused, so it hand-checked the kit and wrote its own summary table; the stdout table assertion failed.
- Root cause: stale model assumption in the harness. On this win32 machine the `claude` CLI exposes a PowerShell tool and no Bash tool, so `evalkit.DEFAULT_ALLOWED` (`Bash(python3 *)` only) never matches. Reproduced with a bare `claude -p "run python3 --version"` using the same flags: "Permission to use PowerShell has been denied because Claude Code is running in don't ask mode."
- Evidence: recorded stdout of kineticpath-full-kit (inspected, then deleted), and the bare reproduction above.
- Control added or proposed: client-reference-kit's outputs.json sets per-case `allowed_tools` with `PowerShell(python3 *)` added (done). Proposed for `scripts/evalkit.py`: add `PowerShell(python3 *)` to `DEFAULT_ALLOWED` so every skill's evals can run scripts on Windows (status: done 2026-10-14, user-approved harness edit; see progress.md). Also: run evals with the real interpreter first on PATH (`/c/Users/hello/AppData/Local/Python/bin`), since `python3` otherwise resolves to the Windows Store stub.
- Closed 2026-10-14: `DEFAULT_ALLOWED` now carries `PowerShell(...)` twins of every `Bash(...)` rule; a bare `claude -p` reproduction ran `python3 --version` with it and was denied without it. Per-case `allowed_tools` overrides are no longer needed for new skills.

## 2026-10-15 seo-content-writer - rubric judge flips verdicts on long multi-item criteria
- What happened: across ~20 judged runs the "every heading opener is a direct answer" criterion failed every time, on a different heading each run, including openers earlier runs called fine; several verdicts said "criterion 1 is met... criterion 2 is met" or "minor and arguably acceptable" and still FAILed; two returned invalid JSON. A criterion asking the judge to compare numbers with the brief failed with "the evidence pack is not provided", because the judge sees only the rubric's target file. A later run rejected a source the criterion explicitly allowed.
- Root cause: sensor too weak / too noisy. One tool-less judge pass over a long document with an "every X" criterion has a high false-fail rate, and rubric criteria that reference files other than `target` cannot be judged.
- Evidence: run outputs in this session (harborpine-full-brief, cedarline-thin-ymyl-brief), e.g. "the brief's evidence pack is not provided, so it cannot be confirmed"; "Criterion 1 is met ... Criterion 2 is met" followed by FAIL.
- Control added or proposed: (done) express per-item rules as script checks and assert the `qa_report.md` rows with regex; keep rubrics for whole-document judgments and write criteria verifiable from the target file alone. (proposed, scripts/ frozen) `run_output_evals.py --judge-runs N` majority vote, and let a rubric list extra context files for the judge.

## 2026-10-16 new-build-kickoff - real client with no SOW would have stopped the kickoff, and interest-only paid media forced a brief
- What happened: end-to-end test on a real client (material kept outside this public repo). No SOW exists for the client; the signed deal terms live only in the Sales discovery notes' `Deal Details` block. As shipped, the skill says "ask for the SOW and stop", so the run only completed with a manual override. With the notes passed as `--sow`, `--paid-media` printed `yes` because the deal block says "Paid media: Interested, $1,500-2,000/month", so a paid media brief was written for unsigned work.
- Root cause: missing guide (no rule for a signed deal without an SOW) and a sensor that was too loose (paid-media regex counted any mention, including interest and past ad history in narrative lines).
- Evidence: first test run's report ("Your request overrode that, so I used the discovery notes as the scope source"; brief written "because the check requires it").
- Control added: the scope source may be the notes' `Deal Details` block (`--deal-terms` check, `[notes]` tags, `SOW pages: unknown` allowed, a fixed `GAP: signed SOW` bullet); `--paid-media` reads only the deal block for notes and skips interest or not-included lines. Verified by rerunning the real client without the override and on invented `fixtures/new-build-kickoff/brightwater/` (deal terms 10 pages vs Sales "fifteen", paid media "Considering"), both `RESULT: PASS`. Done 2026-10-17 (user-approved unlock): `brightwater-no-sow` output case added and passing.
- Control added or proposed: (done) express per-item rules as script checks and assert the `qa_report.md` rows with regex; keep rubrics for whole-document judgments and write criteria verifiable from the target file alone. (done 2026-10-16, user-approved) `run_output_evals.py --judge-runs N` majority vote, and a rubric `context` list for reference files; see progress.md.
- Update 2026-10-16: after the two most frequent judge complaints (figure sourced only in the next sentence; "The difference is..." naming neither side) became `check_draft.py` checks, the plumbing and HELOC rubrics both passed. Pattern worth repeating: when a judge keeps failing the same kind of sentence, turn that kind into a script check and keep the rubric for the rest.

## 2026-10-29 design-qa-dev-prep - output eval run hung for an hour on a backtracking assertion regex
- What happened: two output cases sat at 98% CPU in `run_output_evals.py` with no child process for 60 minutes; the case with plain assertions finished in 30s. Replacing patterns like `## Asset Checklist\n(?:.*\n)*### Images\n(?:.*\n)*- Service header photo` with exact text made every case finish in under 45s.
- Root cause: sensor without a guard. Python `re` has no timeout, and nested `(?:.*\n)*` groups backtrack catastrophically on a non-matching file.
- Evidence: `ps` showed PIDs 6342/6344 at 00:59:28 CPU time, no children; reruns after the regex change finished in 29s and 41s.
- Control added or proposed: (done) this skill's assertions use exact text or bounded `[^\n]*` patterns. (proposed, scripts/ frozen) evalkit runs each regex assertion with a time limit and reports a slow pattern as an error.

## 2026-11-24 clickup-build-setup - no contract possible for a producer that lives in plugins/
- What happened: the skill reads site-structure-optimizer's report, but `check_contracts.py` errors unless both skills are under `skills/`; since the 2026-11-18 move every shipped skill is in `plugins/`, so no new skill can have a contract with a shipped one.
- Root cause: sensor too narrow (stale path assumption after the plugin move).
- Evidence: `check_contracts.py` line "if not (C.SKILLS_DIR / c[role]).is_dir()".
- Control proposed: let `check_contracts.py` (and `skill_text`) find a skill under `plugins/*/*/skills/<name>/` too, with a selftest case (status: proposed; scripts/ is frozen, needs the user's yes).

## 2026-11-26 new-build-kickoff - inventory check passed while saved subfolder pages were skipped
- What happened: in Cowork pilot chain 1, `make_inventory.py --html-dir` read only top-level `*.htm*`, so a saved site laid out as `about/index.html` gave titles for the home page only; `check_kickoff.py` still printed `RESULT: PASS`. Separately, clickup-build-setup slugged `&` differently from the kickoff folder.
- Root cause: sensor too loose (the inventory check never compared against the saved copy) and two copies of the slug rule drifting apart.
- Evidence: pilot report findings 1 and 2; rerun of main's script on the same input: 1 saved row of 4.
- Control added: recursive `--html-dir`, `check_kickoff.py --html-dir` row that fails on a missed page, one slug rule in both scripts, selftest cases in both skills.

## 2026-12-02 employee-bio-onboarding - output eval runs stopped before the bio check
- What happened: in two of three first output-eval runs the agent wrote the bio with a `cat > file <<EOF` heredoc or ran `d=...; python3 ... $d/...`; both were refused by the `python3 *` allow-list, and the agent stopped and reported the check as not run, so `<slug>-check.md` was never written.
- Root cause: missing guide (the skill said "run them with python3" but not how plainly) meeting a restricted shell, the same one Cowork users can have.
- Evidence: eval transcripts in this session ("Bash was denied partway through, so check_bio.py could not run").
- Control added: SKILL.md says to save the bio with the Write tool and to run each script as one plain `python3 <skill folder>/scripts/...` command with no variables, `cd`, `&&` or pipes. Every later run wrote the check file (3 runs, 9 cases); the last two passed 3/3.
