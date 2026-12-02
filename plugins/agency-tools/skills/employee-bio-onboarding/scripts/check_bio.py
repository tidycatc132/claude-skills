#!/usr/bin/env python3
"""Check a drafted `<slug>-bio.md` against its `<slug>-intake.json`.

Usage:
  python3 check_bio.py BIO_MD INTAKE_JSON [--exclude TERM ...] [--min-words 120] [--max-words 180]
         [--short-max-words 30]

--exclude: words or phrases that must not appear (taken from the employee's
"Anything we should NOT include" answer, e.g. "kids", the city they live in).

Writes <same folder>/<slug>-check.md (one row per check) ending with
`RESULT: PASS` or `RESULT: FAIL`, prints it, exit code 0 on PASS, 1 on FAIL.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SECTIONS = ["## Short bio", "## Full bio", "## Headshot alt text", "## Source"]
FIRST_PERSON = re.compile(r"(?<![\w'])(I|I'm|I've|I'd|I'll|me|my|mine|myself)(?![\w'])")
PRONOUN_SETS = {
    "she": re.compile(r"\b(she|her|hers|herself)\b", re.I),
    "he": re.compile(r"\b(he|him|his|himself)\b", re.I),
}
PLACEHOLDER = re.compile(r"\[[^\]]*\]|\bTBD\b|\bTODO\b|lorem ipsum|XX+", re.I)


def section(text: str, head: str) -> str:
    m = re.search(rf"^{re.escape(head)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def words(s: str) -> int:
    return len(re.findall(r"[A-Za-z0-9][\w'’.-]*", s))


def sentences(s: str) -> int:
    return len([x for x in re.split(r"(?<=[.!?])\s+", s.strip()) if x])


def flatten_values(d) -> str:
    if isinstance(d, dict):
        return " ".join(flatten_values(v) for v in d.values())
    if isinstance(d, list):
        return " ".join(flatten_values(v) for v in d)
    return str(d)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("bio_md")
    ap.add_argument("intake_json")
    ap.add_argument("--exclude", action="append", default=[])
    ap.add_argument("--min-words", type=int, default=120)
    ap.add_argument("--max-words", type=int, default=180)
    ap.add_argument("--short-max-words", type=int, default=30)
    a = ap.parse_args()

    bio_path = Path(a.bio_md)
    text = bio_path.read_text(encoding="utf-8")
    intake = json.loads(Path(a.intake_json).read_text(encoding="utf-8"))
    name, title = intake.get("full_name", ""), intake.get("job_title", "")
    short, full, alt = section(text, "## Short bio"), section(text, "## Full bio"), section(text, "## Headshot alt text")
    bios = f"{short}\n{full}"
    rows: list[tuple[str, bool, str]] = []

    def row(label: str, ok: bool, detail: str = "") -> None:
        rows.append((label, ok, detail))

    first_line = text.lstrip().splitlines()[0] if text.strip() else ""
    row("title line is `# <full name>`", first_line.strip() == f"# {name}", first_line[:80])
    pos = [text.find(f"\n{s}\n") for s in SECTIONS]
    row("sections present in order: " + ", ".join(s[3:] for s in SECTIONS),
        all(p >= 0 for p in pos) and pos == sorted(pos), "missing: " + ", ".join(s for s, p in zip(SECTIONS, pos) if p < 0))
    row("job title appears", title.lower() in text.lower(), title)
    n_short = words(short)
    row(f"short bio is 1-2 sentences and at most {a.short_max_words} words",
        0 < n_short <= a.short_max_words and 1 <= sentences(short) <= 2, f"{n_short} words, {sentences(short)} sentences")
    n_full = words(full)
    row(f"full bio is {a.min_words}-{a.max_words} words", a.min_words <= n_full <= a.max_words, f"{n_full} words")
    row("full bio names the person", bool(name) and name in full, name)
    fp = FIRST_PERSON.findall(bios)
    row("third person only (no I/me/my)", not fp, ", ".join(sorted(set(fp))))
    not_bio = ("source", "slug", "work_email", "start_date", "linkedin_url", "headshot", "missing_required", "unknown_fields")
    src_digits = set(re.findall(r"\d+", flatten_values({k: v for k, v in intake.items() if k not in not_bio})))
    bad_nums = sorted({n for n in re.findall(r"\d+", bios) if n not in src_digits})
    row("every number in the bio comes from the form answers", not bad_nums, ", ".join(bad_nums))
    pron = (intake.get("pronouns") or "").lower()
    wrong = []
    for key, rx in PRONOUN_SETS.items():
        allowed = key in re.split(r"[^a-z]+", pron)
        if not allowed:
            wrong += rx.findall(bios)
    row("pronouns match the form (none given = name or they only)", not wrong,
        ", ".join(sorted(set(w.lower() for w in wrong))))
    hits = [t for t in a.exclude if t.strip() and re.search(rf"(?<!\w){re.escape(t.strip())}(?!\w)", text, re.I)]
    row("nothing from the do-not-include list", not hits, ", ".join(hits))
    row("no placeholders", not PLACEHOLDER.search(text), (PLACEHOLDER.search(text) or [""])[0] if PLACEHOLDER.search(text) else "")
    row("alt text names the person, at most 125 characters", bool(alt) and name in alt and len(alt) <= 125, f"{len(alt)} chars")
    if intake.get("do_not_include") and not a.exclude:
        row("do-not-include answer turned into --exclude terms", False,
            "the form has a do-not-include answer but no --exclude terms were passed")

    ok = all(r[1] for r in rows)
    out_lines = [f"# Bio check: {name}", "", "| Check | Result | Detail |", "|---|---|---|"]
    out_lines += [f"| {l} | {'PASS' if o else 'FAIL'} | {d.replace('|', '/')} |" for l, o, d in rows]
    out_lines += ["", f"RESULT: {'PASS' if ok else 'FAIL'}"]
    slug = intake.get("slug") or bio_path.stem.replace("-bio", "")
    out = bio_path.parent / f"{slug}-check.md"
    out.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print("\n".join(out_lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
