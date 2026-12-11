#!/usr/bin/env python3
"""Build upload-ready zips in dist/plugins/.

- One zip per plugin: dist/plugins/<plugin>.zip
- One all-in-one zip with every plugin's skills: dist/plugins/<bundle-name>.zip

Contents sit at the zip root (.claude-plugin/plugin.json, README.md, skills/...),
which is what Organization settings > Plugins & skills > Upload a plugin expects.
evals/, caches and .gitkeep files are left out.

Upload the per-plugin zips OR the all-in-one zip, never both: every skill
would show up twice.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from common import PACKAGE_EXCLUDE_DIRS, PACKAGE_EXCLUDE_FILES, load_catalog, load_plugins, root_arg


def iter_files(base: Path):
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base)
        if any(part in PACKAGE_EXCLUDE_DIRS for part in rel.parts):
            continue
        if path.is_file() and path.name not in PACKAGE_EXCLUDE_FILES:
            yield path, rel


def write_zip(dest: Path, entries: list[tuple[Path | bytes, str]]) -> None:
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for src, arc in entries:
            if isinstance(src, bytes):
                zf.writestr(arc, src)
            else:
                zf.write(src, arc)


def bundle_version(now: datetime) -> str:
    # Always higher than the last build, so "Upload new version" is seen as an update.
    return f"{now.year}.{now.month * 100 + now.day}.{now.hour * 100 + now.minute}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    root_arg(parser)
    parser.add_argument("--out", type=Path, help="output folder (default: <root>/dist/plugins)")
    args = parser.parse_args()
    root = args.root.resolve()
    out = (args.out or root / "dist" / "plugins").resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    plugins = [p for p in load_plugins(root) if p.skills]
    if not plugins:
        print("no plugins with skills yet; nothing to package")
        return 0

    bundle_entries: list[tuple[Path | bytes, str]] = []
    bundle_readme = []
    for plugin in plugins:
        entries = [(src, rel.as_posix()) for src, rel in iter_files(plugin.path)]
        write_zip(out / f"{plugin.name}.zip", entries)
        print(f"built {plugin.name}.zip (v{plugin.manifest.get('version')}, "
              f"{len(plugin.skills)} skills, {len(entries)} files)")
        for src, rel in entries:
            if rel.split("/", 1)[0] == "skills":
                bundle_entries.append((src, str(rel)))
        bundle_readme.append(f"- **{plugin.name}** (v{plugin.manifest.get('version')}): "
                             + ", ".join(f"`{s.name}`" for s in plugin.skills))

    cfg = load_catalog(root).get("bundle") or {}
    name = cfg.get("name", "wise-skills-all")
    manifest = {
        "name": name,
        "version": bundle_version(datetime.now()),
        "description": cfg.get("description", "Every WISE skill in one plugin, for a single upload."),
        "author": {"name": "WISE Digital Partners"},
    }
    readme = (f"# {name}\n\nAll-in-one upload of every plugin's skills. Upload this OR the separate plugin "
              "zips, never both, or every skill shows up twice.\n\n## Included\n\n" + "\n".join(bundle_readme) + "\n")
    bundle_entries = [(json.dumps(manifest, indent=2).encode() + b"\n", ".claude-plugin/plugin.json"),
                      (readme.encode(), "README.md")] + bundle_entries
    write_zip(out / f"{name}.zip", bundle_entries)
    print(f"output folder: {out}")
    print(f"built all-in-one {name}.zip (v{manifest['version']}, {sum(len(p.skills) for p in plugins)} skills)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
