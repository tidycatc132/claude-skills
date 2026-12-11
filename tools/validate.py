#!/usr/bin/env python3
"""Check every plugin and skill against the repo rules (see CONTRIBUTING.md).

Exit code 0 when there are no errors. Warnings never fail the run.
Each problem prints as:  ERROR [code] path: message

  python3 tools/validate.py                  # whole repo
  python3 tools/validate.py --base origin/main   # also check plugin versions were raised
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

from common import (ALLOWED_FRONTMATTER, FIRST_SENTENCE_BUDGET, MAX_DESCRIPTION, MAX_NAME,
                    MAX_SKILL_LINES, MIN_EACH_SIDE, MIN_TRIGGER_QUERIES, NAME_RE, REF_TOC_THRESHOLD,
                    RESERVED_WORDS, first_sentence, load_catalog, load_plugins, redirect_names,
                    root_arg, semver_tuple)


class Report:
    def __init__(self, root: Path):
        self.root = root
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def _rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.root))
        except ValueError:
            return str(path)

    def error(self, code: str, path: Path, msg: str) -> None:
        self.errors.append(f"ERROR [{code}] {self._rel(path)}: {msg}")

    def warn(self, code: str, path: Path, msg: str) -> None:
        self.warnings.append(f"WARN  [{code}] {self._rel(path)}: {msg}")


def check_name(rep: Report, path: Path, name: str, kind: str) -> None:
    if not NAME_RE.match(name or ""):
        rep.error("name-format", path, f"{kind} name '{name}' must be kebab-case (a-z, 0-9, single hyphens)")
    if len(name or "") > MAX_NAME:
        rep.error("name-length", path, f"{kind} name is {len(name)} characters; max {MAX_NAME}")
    for word in RESERVED_WORDS:
        if word in (name or ""):
            rep.error("name-reserved", path, f"{kind} name may not contain '{word}'")


def check_skill(rep: Report, skill, all_skill_names: set[str], catalog: dict, root: Path) -> None:
    p = skill.path / "SKILL.md"
    if skill.error:
        rep.error("frontmatter", p, skill.error)
        return
    fm = skill.frontmatter
    extra = set(fm) - ALLOWED_FRONTMATTER
    if extra:
        rep.error("frontmatter-keys", p, f"keys not allowed by the uploader: {sorted(extra)}; "
                  f"allowed: {sorted(ALLOWED_FRONTMATTER)}. Put other data in catalog.yaml")
    name = fm.get("name")
    if not name:
        rep.error("name-missing", p, "frontmatter has no 'name'")
    else:
        check_name(rep, p, str(name), "skill")
        if name != skill.name:
            rep.error("name-folder", p, f"name '{name}' must match its folder '{skill.name}'")

    desc = fm.get("description")
    if not desc or not str(desc).strip():
        rep.error("description-missing", p, "frontmatter has no 'description'")
    else:
        desc = " ".join(str(desc).split())
        if len(desc) > MAX_DESCRIPTION:
            rep.error("description-length", p, f"description is {len(desc)} characters; max {MAX_DESCRIPTION}")
        if "<" in desc or ">" in desc:
            rep.error("description-brackets", p, "description may not contain '<' or '>'")
        if len(first_sentence(desc)) > FIRST_SENTENCE_BUDGET:
            rep.warn("description-front-load", p, f"first sentence is over {FIRST_SENTENCE_BUDGET} "
                     "characters; listings may cut it off before the trigger phrases")
        for target in redirect_names(desc):
            if target not in all_skill_names:
                rep.error("redirect-unknown", p, f"description redirects to '{target}', which is not a skill in this repo")

    text = p.read_text(encoding="utf-8")
    lines = text.count("\n") + 1
    if lines > MAX_SKILL_LINES:
        rep.error("skill-lines", p, f"SKILL.md is {lines} lines; max {MAX_SKILL_LINES}. Move detail to references/")
    if "TODO" in text:
        rep.error("todo-left", p, "SKILL.md still has TODO placeholders from the template")

    refs = skill.path / "references"
    if refs.is_dir():
        for f in sorted(refs.rglob("*.md")):
            content = f.read_text(encoding="utf-8")
            if content.count("\n") + 1 > REF_TOC_THRESHOLD:
                head = "\n".join(content.splitlines()[:40]).lower()
                if "contents" not in head:
                    rep.error("reference-toc", f, f"over {REF_TOC_THRESHOLD} lines with no table of contents "
                              "('Contents' heading) in the first 40 lines")

    check_evals(rep, skill.path)

    entry = (catalog.get("skills") or {}).get(skill.name)
    if entry is None:
        rep.error("catalog-missing", p, "skill has no entry in catalog.yaml")
        return
    if entry.get("plugin") != skill.plugin:
        rep.error("catalog-plugin", p, f"catalog.yaml says plugin '{entry.get('plugin')}', folder says '{skill.plugin}'")
    for key in ("upstream", "downstream"):
        for target in entry.get(key) or []:
            if target not in all_skill_names:
                rep.error("handoff-unknown", p, f"catalog {key} names '{target}', which is not a skill in this repo")
    for shared in entry.get("shared") or []:
        src = root / "shared" / shared
        dst = skill.path / "references" / shared
        if not src.is_file():
            rep.error("shared-missing", p, f"catalog lists shared file '{shared}', which is not in shared/")
        elif not dst.is_file() or dst.read_bytes() != src.read_bytes():
            rep.error("shared-stale", dst, "copy is missing or out of date; run `make sync`")


def check_evals(rep: Report, skill_path: Path) -> None:
    evals = skill_path / "evals"
    if not evals.is_dir():
        rep.error("evals-missing", skill_path, "no evals/ folder (need task cases and trigger-set.json)")
        return
    cases = [d for d in sorted(evals.iterdir()) if d.is_dir() and d.name not in {"results", "files"}]
    if not cases:
        rep.error("evals-no-case", evals, "no task case folders")
    for case in cases:
        for needed in ("prompt.md", "case.yaml"):
            if not (case / needed).is_file():
                rep.error("evals-case", case, f"missing {needed}")
        graders = case / "graders"
        if not graders.is_dir() or not list(graders.glob("*.md")):
            rep.error("evals-case", case, "needs at least one graders/*.md file")
        for f in case.rglob("*"):
            if f.is_file() and f.suffix in {".md", ".yaml"} and "TODO" in f.read_text(encoding="utf-8"):
                rep.error("todo-left", f, "still has TODO placeholders from the template")
                break
    ts = evals / "trigger-set.json"
    if not ts.is_file():
        rep.error("trigger-set-missing", evals, "no trigger-set.json")
        return
    try:
        items = json.loads(ts.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        rep.error("trigger-set", ts, f"not valid JSON: {exc}")
        return
    if not isinstance(items, list) or not all(isinstance(i, dict) and "query" in i and "should_trigger" in i for i in items):
        rep.error("trigger-set", ts, "must be a list of {query, should_trigger} objects")
        return
    if any("TODO" in str(i["query"]) for i in items):
        rep.error("todo-left", ts, "still has TODO placeholder queries")
    pos = sum(1 for i in items if i["should_trigger"] is True)
    neg = sum(1 for i in items if i["should_trigger"] is False)
    if len(items) < MIN_TRIGGER_QUERIES or pos < MIN_EACH_SIDE or neg < MIN_EACH_SIDE:
        rep.error("trigger-set-size", ts, f"has {pos} should-trigger and {neg} should-not; need {MIN_TRIGGER_QUERIES}+ "
                  f"in total with at least {MIN_EACH_SIDE} of each")


def check_versions(rep: Report, root: Path, plugins, base: str) -> None:
    """A plugin changed since `base` must have a higher version than it had at `base`."""
    for plugin in plugins:
        rel = plugin.path.relative_to(root)
        changed = subprocess.run(["git", "-C", str(root), "diff", "--name-only", base, "--", str(rel)],
                                 capture_output=True, text=True)
        untracked = subprocess.run(["git", "-C", str(root), "ls-files", "--others", "--exclude-standard", "--", str(rel)],
                                   capture_output=True, text=True)
        if changed.returncode != 0:
            rep.error("version-base", plugin.path, f"could not diff against '{base}': {changed.stderr.strip()}")
            return
        if not (changed.stdout.strip() or untracked.stdout.strip()):
            continue
        old = subprocess.run(["git", "-C", str(root), "show", f"{base}:{rel}/.claude-plugin/plugin.json"],
                             capture_output=True, text=True)
        if old.returncode != 0:
            continue  # new plugin
        try:
            old_v = semver_tuple(json.loads(old.stdout).get("version", ""))
        except json.JSONDecodeError:
            continue
        new_v = semver_tuple(plugin.manifest.get("version", ""))
        if old_v and new_v and new_v <= old_v:
            rep.error("version-not-raised", plugin.path / ".claude-plugin" / "plugin.json",
                      f"plugin changed since {base} but version is still {plugin.manifest.get('version')}; raise it")


def validate(root: Path, base: str | None = None) -> Report:
    rep = Report(root)
    plugins = load_plugins(root)
    catalog = load_catalog(root)

    all_skills = [s for p in plugins for s in p.skills]
    all_names = {s.name for s in all_skills}

    seen: dict[str, str] = {}
    for s in all_skills:
        if s.name in seen:
            rep.error("skill-duplicate", s.path, f"skill '{s.name}' is also in plugin '{seen[s.name]}'; "
                      "a skill belongs to exactly one plugin")
        seen[s.name] = s.plugin

    stray = [p for p in (root / "skills",) if p.is_dir()]
    for p in stray:
        rep.error("skill-outside-plugin", p, "skills must live in plugins/<plugin>/skills/<skill>/")

    for plugin in plugins:
        mpath = plugin.path / ".claude-plugin" / "plugin.json"
        check_name(rep, plugin.path, plugin.name, "plugin")
        if plugin.error:
            rep.error("plugin-manifest", mpath, plugin.error)
        else:
            if plugin.manifest.get("name") != plugin.name:
                rep.error("plugin-name", mpath, f"name '{plugin.manifest.get('name')}' must match folder '{plugin.name}'")
            if not semver_tuple(plugin.manifest.get("version", "")):
                rep.error("plugin-version", mpath, "version must be MAJOR.MINOR.PATCH, e.g. 1.0.0")
            if not str(plugin.manifest.get("description", "")).strip() or "TODO" in plugin.manifest.get("description", ""):
                rep.error("plugin-description", mpath, "needs a real description")
        if not (plugin.path / "README.md").is_file():
            rep.error("plugin-readme", plugin.path, "missing README.md (list the skills and how they chain)")
        elif "TODO" in (plugin.path / "README.md").read_text(encoding="utf-8"):
            rep.error("todo-left", plugin.path / "README.md", "still has TODO placeholders from the template")
        if len(plugin.skills) < 2:
            rep.error("plugin-too-few-skills", plugin.path, f"has {len(plugin.skills)} skill(s); a plugin needs at least 2")
        for s in plugin.skills:
            check_skill(rep, s, all_names, catalog, root)

    for name, entry in (catalog.get("skills") or {}).items():
        if name not in all_names:
            rep.error("catalog-orphan", root / "catalog.yaml", f"entry '{name}' has no skill folder")
        elif not isinstance(entry, dict):
            rep.error("catalog-entry", root / "catalog.yaml", f"entry '{name}' must be a mapping")

    if base:
        check_versions(rep, root, plugins, base)
    return rep


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    root_arg(parser)
    parser.add_argument("--base", help="git ref to compare plugin versions against, e.g. origin/main")
    args = parser.parse_args()
    try:
        rep = validate(args.root.resolve(), args.base)
    except yaml.YAMLError as exc:
        print(f"ERROR [catalog] catalog.yaml is not valid YAML: {exc}")
        return 1
    for line in rep.warnings + rep.errors:
        print(line)
    plugins = load_plugins(args.root.resolve())
    n_skills = sum(len(p.skills) for p in plugins)
    print(f"\n{len(plugins)} plugin(s), {n_skills} skill(s): {len(rep.errors)} error(s), {len(rep.warnings)} warning(s)")
    return 1 if rep.errors else 0


if __name__ == "__main__":
    sys.exit(main())
