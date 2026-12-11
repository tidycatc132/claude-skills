#!/usr/bin/env python3
"""Create a new skill inside an existing plugin and add its catalog.yaml entry.

  python3 tools/new_skill.py traffic-drop-forensics --plugin seo-performance
"""
from __future__ import annotations

import argparse
import shutil
import sys
from datetime import date

from common import MAX_NAME, NAME_RE, RESERVED_WORDS, load_catalog, load_plugins, root_arg

DEFAULT_SHARED = ["handoff-format.md", "data-sources.md", "client-profile.md"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="kebab-case skill name (max 64 characters)")
    parser.add_argument("--plugin", required=True, help="plugin the skill belongs to")
    parser.add_argument("--phase", default="", help="optional phase label for catalog.yaml")
    parser.add_argument("--owner", default="", help="optional owner for catalog.yaml")
    root_arg(parser)
    args = parser.parse_args()
    root = args.root.resolve()
    name = args.name
    if not NAME_RE.match(name) or len(name) > MAX_NAME or any(w in name for w in RESERVED_WORDS):
        print(f"'{name}' must be kebab-case, at most {MAX_NAME} characters, and may not contain {RESERVED_WORDS}")
        return 1
    plugin_dir = root / "plugins" / args.plugin
    if not plugin_dir.is_dir():
        print(f"no plugin '{args.plugin}'. Create it first with `make new-plugin NAME={args.plugin}`")
        return 1
    existing = {s.name: s.plugin for p in load_plugins(root) for s in p.skills}
    if name in existing:
        print(f"skill '{name}' already exists in plugin '{existing[name]}'")
        return 1
    if name in (load_catalog(root).get("skills") or {}):
        print(f"catalog.yaml already has an entry for '{name}'")
        return 1

    dest = plugin_dir / "skills" / name
    shutil.copytree(root / "templates" / "skill", dest, ignore=shutil.ignore_patterns(".gitkeep"))
    for sub in ("references", "assets", "scripts"):
        (dest / sub).mkdir(exist_ok=True)
    skill_md = dest / "SKILL.md"
    skill_md.write_text(skill_md.read_text(encoding="utf-8").replace("skill-name-in-kebab-case", name), encoding="utf-8")

    shared = [s for s in DEFAULT_SHARED if (root / "shared" / s).is_file()]
    entry = (
        f"  {name}:\n"
        f"    plugin: {args.plugin}\n"
        f"    phase: \"{args.phase}\"\n"
        f"    owner: \"{args.owner}\"\n"
        f"    data_sources: []\n"
        f"    upstream: []\n"
        f"    downstream: []\n"
        f"    shared: [{', '.join(shared)}]\n"
        f"    last_review: \"{date.today().isoformat()}\"\n"
    )
    catalog = root / "catalog.yaml"
    text = catalog.read_text(encoding="utf-8") if catalog.is_file() else "skills:\n"
    if not text.endswith("\n"):
        text += "\n"
    catalog.write_text(text + entry, encoding="utf-8")

    for s in shared:
        (dest / "references" / s).write_bytes((root / "shared" / s).read_bytes())

    print(f"created plugins/{args.plugin}/skills/{name} and its catalog.yaml entry.\n"
          "Next: fill in every TODO in SKILL.md and evals/, write a 20-query trigger set, "
          "raise the plugin version, then run `make validate`.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
