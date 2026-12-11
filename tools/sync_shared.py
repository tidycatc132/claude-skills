#!/usr/bin/env python3
"""Copy shared/ files into each skill that lists them in catalog.yaml.

An installed skill can only read files inside its own folder, so shared
references are copied into <skill>/references/ before packaging. Edit the
copy in shared/, never the copy inside a skill: `make sync` overwrites it.
"""
from __future__ import annotations

import argparse
import shutil
import sys

from common import load_catalog, load_plugins, root_arg


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    root_arg(parser)
    args = parser.parse_args()
    root = args.root.resolve()
    catalog = load_catalog(root)
    skills = {s.name: s for p in load_plugins(root) for s in p.skills}
    copied, missing = 0, 0
    for name, entry in (catalog.get("skills") or {}).items():
        skill = skills.get(name)
        if skill is None or not isinstance(entry, dict):
            continue
        for shared in entry.get("shared") or []:
            src = root / "shared" / shared
            if not src.is_file():
                print(f"missing: shared/{shared} (listed by {name})")
                missing += 1
                continue
            dst = skill.path / "references" / shared
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.is_file() or dst.read_bytes() != src.read_bytes():
                shutil.copyfile(src, dst)
                print(f"copied: shared/{shared} -> {dst.relative_to(root)}")
                copied += 1
    print(f"{copied} file(s) updated, {missing} missing")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
