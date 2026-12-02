---
name: employee-bio-onboarding
description: Turns a new WISE team member's ClickUp bio form response into their website bio (short bio, full bio, headshot alt text) and a web-ready headshot (square, consistently framed, compressed WebP plus JPG, metadata stripped). Also builds the ClickUp form, list and fields the new hire fills in, with a headshot upload. Use when someone asks to onboard a new employee's bio, write a team page or meet-the-team bio from a form submission or questionnaire, clean up or resize a new hire's headshot for the website, or set up the employee bio form in ClickUp. Do NOT use for a client's About or team page copy from a content brief (use seo-content-writer), for compressing a whole site's images (use technical-seo-checker), for a new website build's ClickUp list (use clickup-build-setup), or for a client's onboarding docs or voice kit (use client-reference-kit). Only for WISE's own team members.
---

# Employee bio onboarding

Two modes. **Setup** builds the ClickUp form once per workspace. **Response** (the usual one) turns one submitted form into the bio and the headshot files. Each person runs it on their own: everything is read from ClickUp or the files given, and written under the working folder.

## Files

Input (Response mode): one ClickUp task (the ClickUp connector is needed to fetch it, build the form or post back; without it, work from files the person gives) created by the form, read through the ClickUp connector or given as a saved task JSON file, plus the uploaded headshot (`.jpg`, `.jpeg`, `.png` or `.webp`).

Output, all in `bio-onboarding/<slug>/` (`<slug>` = the full name lowercased, `&` to `and`, other runs to `-`):

| File | What it is |
|---|---|
| `<slug>-intake.json` | the answers keyed by the spec `key`s, plus `display_first_name`, `missing_required`, `publish_consent`, `slug`, `source` |
| `<slug>-bio.md` | `# <Full name>`, then `## Short bio`, `## Full bio`, `## Headshot alt text`, `## Source` |
| `<slug>-check.md` | one row per bio check, last line `RESULT: PASS` or `RESULT: FAIL` |
| `<slug>-headshot.webp` | 800 x 800, at most 100 KB |
| `<slug>-headshot.jpg` | 800 x 800, at most 150 KB, for places that cannot take WebP |
| `<slug>-headshot-400.webp` | 400 x 400 for team cards |
| `<slug>-headshot-report.json` | `source`, `crop`, `levels_adjusted`, `outputs`, `warnings` |

Scripts are in `scripts/` next to this file. Run each one as a single plain `python3 <skill folder>/scripts/<script>.py ...` command from the working folder, with full relative paths written out: no shell variables, `cd`, `&&` or pipes, which restricted shells refuse. The headshot script needs Pillow (`pip install Pillow` if it is missing).

## Setup mode

When asked to create or rebuild the form, load `references/clickup-setup.md` and follow "Setup mode". The questions, types, options and wording live in `references/form-spec.json`; use them exactly. Put the list in the space the person names, or in the spec's `default_space` when they name none.

## Response mode

1. **Get the response.** With a task URL or id, or "the latest submission", follow "Reading a response" in `references/clickup-setup.md`. With a saved task JSON file, use it directly.
2. **Parse.** `python3 <skill folder>/scripts/parse_response.py <task.json>` (add `--out-root` only if the person wants another folder). Read the last line:
   - `STATUS: blocked - no publish consent ...`: stop. Write no bio and process no photo. Tell the person the approval box was not ticked and that the employee needs to resubmit or confirm in writing.
   - `STATUS: blocked - full_name/job_title is empty`: stop and say which answer is missing.
   - `STATUS: ready`: continue. List any `missing required answers` in your reply; write the bio from what is there.
3. **Headshot.** Find the photo (downloaded attachment or the file given). Open it with the Read tool and read off the head box as fractions of the upright image: left and right edges of the head, top of the hair, bottom of the chin. Then:
   `python3 <skill folder>/scripts/optimize_headshot.py <photo> --slug <slug> --face L,T,R,B`
   Look at `<slug>-headshot.jpg`. If the head is not centred with space above the hair and the shoulders visible, correct the box and run it again (at most twice). Pass every `WARNING:` line on to the person in plain words; a photo that is too small, too tight or upscaled needs a better original, and the files made are a stopgap.
   No photo: skip this step, write the bio anyway, and say the headshot is still needed.
4. **Write the bio.** Load `references/bio-style.md` and write `bio-onboarding/<slug>/<slug>-bio.md` from `<slug>-intake.json` only. Save it with the file Write tool, not a shell heredoc, then run the check with `python3`.
5. **Check.** `python3 <skill folder>/scripts/check_bio.py bio-onboarding/<slug>/<slug>-bio.md bio-onboarding/<slug>/<slug>-intake.json` plus one `--exclude <term>` per item from the do-not-include answer (see `references/bio-style.md`). Fix the bio until it prints `RESULT: PASS`. Never weaken a check by dropping an exclude term.
6. **Hand back.** Offer to post the bio and attach the three images to the ClickUp task ("Hand-back" in `references/clickup-setup.md`). Reply with the short bio, where the files are, and any headshot warnings or missing answers. The employee should approve the bio before it goes live.

## Rules

- Every fact in the bio comes from the form. Nothing invented, no guessed pronouns.
- Anything in the do-not-include answer stays out of every output, including the ClickUp comment.
- Never publish to the website; this skill stops at files and the ClickUp task.
