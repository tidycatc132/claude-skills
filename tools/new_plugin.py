#!/usr/bin/env python3
"""Create a new plugin from templates/plugin/.

  python3 tools/new_plugin.py seo-research
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys

from common import NAME_RE, RESERVED_WORDS, root_arg


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="kebab-case plugin name")
    root_arg(parser)
    args = parser.parse_args()
    root = args.root.resolve()
    name = args.name
    if not NAME_RE.match(name) or any(w in name for w in RESERVED_WORDS):
        print(f"'{name}' must be kebab-case and may not contain {RESERVED_WORDS}")
        return 1
    dest = root / "plugins" / name
    if dest.exists():
        print(f"plugins/{name} already exists")
        return 1
    shutil.copytree(root / "templates" / "plugin", dest)
    (dest / "skills").mkdir()
    manifest_path = dest / ".claude-plugin" / "plugin.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["name"] = name
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    readme = dest / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace("plugin-name", name), encoding="utf-8")
    print(f"created plugins/{name}. Fill in the TODOs in plugin.json and README.md, then add skills with "
          f"`make new-skill NAME=... PLUGIN={name}`.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
