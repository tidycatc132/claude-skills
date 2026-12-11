"""Shared helpers for the repo tools.

Every tool takes --root so it can run against the real repo or a test fixture.
Only dependency outside the standard library: PyYAML (see requirements.txt).
"""
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

ALLOWED_FRONTMATTER = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
RESERVED_WORDS = ("claude", "anthropic")
MAX_NAME = 64
MAX_DESCRIPTION = 1024
MAX_SKILL_LINES = 400
REF_TOC_THRESHOLD = 300
FIRST_SENTENCE_BUDGET = 250
MIN_TRIGGER_QUERIES = 20
MIN_EACH_SIDE = 8

# Files and folders that never go into an uploaded zip.
PACKAGE_EXCLUDE_DIRS = {"evals", "__pycache__", ".pytest_cache", "node_modules"}
PACKAGE_EXCLUDE_FILES = {".DS_Store", ".gitkeep", "Thumbs.db"}


def root_arg(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", type=Path, default=REPO_ROOT,
                        help="repo root to work on (default: this repo)")


@dataclass
class Skill:
    name: str
    plugin: str
    path: Path
    frontmatter: dict
    body: str
    error: str | None = None  # set when the frontmatter can't be read


@dataclass
class Plugin:
    name: str
    path: Path
    manifest: dict
    skills: list[Skill] = field(default_factory=list)
    error: str | None = None


def split_frontmatter(text: str) -> tuple[dict, str]:
    """Return (frontmatter, body). Raises ValueError when the block is missing or bad."""
    if not text.startswith("---"):
        raise ValueError("SKILL.md must start with a '---' frontmatter block")
    parts = text.split("\n---", 1)
    if len(parts) != 2:
        raise ValueError("frontmatter block is not closed with '---'")
    raw = parts[0][3:]
    body = parts[1].split("\n", 1)[1] if "\n" in parts[1] else ""
    try:
        data = yaml.safe_load(raw) or {}
    except yaml.YAMLError as exc:
        raise ValueError(f"frontmatter is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("frontmatter must be a YAML mapping")
    return data, body


def load_skill(path: Path, plugin: str) -> Skill:
    text = (path / "SKILL.md").read_text(encoding="utf-8")
    try:
        fm, body = split_frontmatter(text)
        return Skill(name=path.name, plugin=plugin, path=path, frontmatter=fm, body=body)
    except ValueError as exc:
        return Skill(name=path.name, plugin=plugin, path=path, frontmatter={}, body=text, error=str(exc))


def load_plugins(root: Path) -> list[Plugin]:
    plugins: list[Plugin] = []
    base = root / "plugins"
    if not base.is_dir():
        return plugins
    for pdir in sorted(p for p in base.iterdir() if p.is_dir()):
        manifest_path = pdir / ".claude-plugin" / "plugin.json"
        manifest, error = {}, None
        if manifest_path.is_file():
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as exc:
                error = f"plugin.json is not valid JSON: {exc}"
        else:
            error = "missing .claude-plugin/plugin.json"
        plugin = Plugin(name=pdir.name, path=pdir, manifest=manifest, error=error)
        sdir = pdir / "skills"
        if sdir.is_dir():
            for s in sorted(p for p in sdir.iterdir() if p.is_dir()):
                if (s / "SKILL.md").is_file():
                    plugin.skills.append(load_skill(s, pdir.name))
        plugins.append(plugin)
    return plugins


def load_catalog(root: Path) -> dict:
    path = root / "catalog.yaml"
    if not path.is_file():
        return {"skills": {}}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data.setdefault("skills", {})
    if data["skills"] is None:
        data["skills"] = {}
    return data


def first_sentence(text: str) -> str:
    m = re.search(r"(.+?[.!?])(\s|$)", text.strip(), re.S)
    return (m.group(1) if m else text).strip()


def redirect_names(description: str) -> list[str]:
    """Skill names named in '(use some-skill)' or '(use a or b)' redirects."""
    names: list[str] = []
    for m in re.finditer(r"\(use ([^)]+)\)", description):
        names += re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)+", m.group(1))
    return names


def semver_tuple(v: str) -> tuple[int, ...] | None:
    m = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", str(v).strip())
    return tuple(int(x) for x in m.groups()) if m else None
