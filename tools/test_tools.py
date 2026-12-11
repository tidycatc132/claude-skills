"""Tests for the repo tools, run against tools/fixtures/sample-repo.

Each test copies the fixture to a temp folder, breaks one thing, and checks
that the validator reports the expected error code. Run with `make test-tools`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
FIXTURE = TOOLS / "fixtures" / "sample-repo"
sys.path.insert(0, str(TOOLS))

from validate import validate  # noqa: E402


def run(script: str, *args: str, root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOLS / script), *args, "--root", str(root)],
                          capture_output=True, text=True)


class FixtureCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "repo"
        shutil.copytree(FIXTURE, self.root)
        shutil.copytree(REPO / "templates", self.root / "templates")
        self.alpha = self.root / "plugins/sample-plugin/skills/alpha-checker"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def codes(self) -> set[str]:
        rep = validate(self.root)
        return {e.split("[", 1)[1].split("]", 1)[0] for e in rep.errors}

    def set_frontmatter(self, path: Path, old: str, new: str):
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new))


class ValidateTests(FixtureCase):
    def test_fixture_is_clean(self):
        self.assertEqual(self.codes(), set())

    def test_description_brackets(self):
        self.set_frontmatter(self.alpha / "SKILL.md", "page title list", "<title> list")
        self.assertIn("description-brackets", self.codes())

    def test_description_too_long(self):
        self.set_frontmatter(self.alpha / "SKILL.md", "Checks a page", "Checks " + "very " * 220 + "a page")
        self.assertIn("description-length", self.codes())

    def test_name_must_match_folder(self):
        self.set_frontmatter(self.alpha / "SKILL.md", "name: alpha-checker", "name: alpha-check")
        self.assertIn("name-folder", self.codes())

    def test_name_reserved_word(self):
        self.set_frontmatter(self.alpha / "SKILL.md", "name: alpha-checker", "name: claude-alpha")
        self.assertIn("name-reserved", self.codes())

    def test_extra_frontmatter_key(self):
        self.set_frontmatter(self.alpha / "SKILL.md", "metadata:", "phase: research\nmetadata:")
        self.assertIn("frontmatter-keys", self.codes())

    def test_skill_too_long(self):
        with open(self.alpha / "SKILL.md", "a") as f:
            f.write("line\n" * 410)
        self.assertIn("skill-lines", self.codes())

    def test_long_reference_needs_toc(self):
        (self.alpha / "references" / "rubric.md").write_text("# Rubric\n" + "row\n" * 320)
        self.assertIn("reference-toc", self.codes())
        (self.alpha / "references" / "rubric.md").write_text("# Rubric\n\n## Contents\n" + "row\n" * 320)
        self.assertNotIn("reference-toc", self.codes())

    def test_todo_left(self):
        with open(self.alpha / "SKILL.md", "a") as f:
            f.write("\nTODO finish this\n")
        self.assertIn("todo-left", self.codes())

    def test_redirect_to_unknown_skill(self):
        self.set_frontmatter(self.alpha / "SKILL.md", "(use beta-reporter)", "(use gamma-writer)")
        self.assertIn("redirect-unknown", self.codes())

    def test_handoff_to_unknown_skill(self):
        cat = self.root / "catalog.yaml"
        cat.write_text(cat.read_text().replace("downstream: [beta-reporter]", "downstream: [gamma-writer]"))
        self.assertIn("handoff-unknown", self.codes())

    def test_plugin_needs_two_skills(self):
        shutil.rmtree(self.root / "plugins/sample-plugin/skills/beta-reporter")
        self.assertIn("plugin-too-few-skills", self.codes())

    def test_skill_in_two_plugins(self):
        other = self.root / "plugins/other-plugin"
        shutil.copytree(self.root / "plugins/sample-plugin", other)
        manifest = other / ".claude-plugin/plugin.json"
        manifest.write_text(manifest.read_text().replace('"sample-plugin"', '"other-plugin"'))
        self.assertIn("skill-duplicate", self.codes())

    def test_catalog_missing_and_orphan(self):
        cat = self.root / "catalog.yaml"
        cat.write_text(cat.read_text().replace("  alpha-checker:", "  alpha-renamed:"))
        codes = self.codes()
        self.assertIn("catalog-missing", codes)
        self.assertIn("catalog-orphan", codes)

    def test_shared_copy_stale_then_sync_fixes_it(self):
        (self.root / "shared/handoff-format.md").write_text("# Changed\n")
        self.assertIn("shared-stale", self.codes())
        result = run("sync_shared.py", root=self.root)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("shared-stale", self.codes())

    def test_trigger_set_too_small(self):
        ts = self.alpha / "evals/trigger-set.json"
        ts.write_text(json.dumps(json.loads(ts.read_text())[:5]))
        self.assertIn("trigger-set-size", self.codes())

    def test_evals_required(self):
        shutil.rmtree(self.alpha / "evals")
        self.assertIn("evals-missing", self.codes())

    def test_skill_outside_plugin(self):
        (self.root / "skills/loose").mkdir(parents=True)
        self.assertIn("skill-outside-plugin", self.codes())


class VersionTests(FixtureCase):
    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)

    def test_changed_plugin_needs_higher_version(self):
        self.git("init", "-q")
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
        self.git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "base")
        with open(self.alpha / "SKILL.md", "a") as f:
            f.write("\nA new line.\n")
        rep = validate(self.root, base="HEAD")
        self.assertTrue(any("[version-not-raised]" in e for e in rep.errors), rep.errors)
        manifest = self.root / "plugins/sample-plugin/.claude-plugin/plugin.json"
        manifest.write_text(manifest.read_text().replace('"1.0.0"', '"1.0.1"'))
        rep = validate(self.root, base="HEAD")
        self.assertFalse(any("[version-not-raised]" in e for e in rep.errors), rep.errors)


class ScaffoldTests(FixtureCase):
    def test_new_plugin_and_skill(self):
        r = run("new_plugin.py", "demo-plugin", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for name in ("demo-one", "demo-two"):
            r = run("new_skill.py", name, "--plugin", "demo-plugin", root=self.root)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        skill = self.root / "plugins/demo-plugin/skills/demo-one"
        self.assertIn("name: demo-one", (skill / "SKILL.md").read_text())
        self.assertIn("demo-one:", (self.root / "catalog.yaml").read_text())
        self.assertTrue((skill / "references/handoff-format.md").is_file())
        # A fresh scaffold is incomplete on purpose: TODOs and a short trigger set must fail.
        codes = self.codes()
        self.assertIn("todo-left", codes)
        self.assertIn("trigger-set-size", codes)
        # Everything else about the scaffold is structurally valid.
        self.assertFalse(codes - {"todo-left", "trigger-set-size", "plugin-description", "redirect-unknown"},
                         codes)

    def test_new_skill_rejects_bad_name_and_duplicates(self):
        self.assertNotEqual(run("new_skill.py", "Bad_Name", "--plugin", "sample-plugin", root=self.root).returncode, 0)
        self.assertNotEqual(run("new_skill.py", "alpha-checker", "--plugin", "sample-plugin", root=self.root).returncode, 0)
        self.assertNotEqual(run("new_skill.py", "new-one", "--plugin", "missing-plugin", root=self.root).returncode, 0)


class PackageTests(FixtureCase):
    def test_zips(self):
        r = run("package.py", root=self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = self.root / "dist/plugins"
        with zipfile.ZipFile(out / "sample-plugin.zip") as zf:
            names = zf.namelist()
        self.assertIn(".claude-plugin/plugin.json", names)
        self.assertIn("README.md", names)
        self.assertIn("skills/alpha-checker/SKILL.md", names)
        self.assertIn("skills/alpha-checker/references/handoff-format.md", names)
        self.assertFalse([n for n in names if "/evals/" in n or n.startswith("evals/")], names)
        with zipfile.ZipFile(out / "sample-all.zip") as zf:
            names = zf.namelist()
            manifest = json.loads(zf.read(".claude-plugin/plugin.json"))
        self.assertEqual(manifest["name"], "sample-all")
        self.assertIn("skills/beta-reporter/SKILL.md", names)
        self.assertFalse([n for n in names if "/evals/" in n], names)


class MatrixTests(FixtureCase):
    def test_matrix_and_marketplace(self):
        self.assertEqual(run("build_matrix.py", "--check", root=self.root).returncode, 1)
        self.assertEqual(run("build_matrix.py", root=self.root).returncode, 0)
        self.assertEqual(run("build_matrix.py", "--check", root=self.root).returncode, 0)
        matrix = (self.root / "TRIGGER_MATRIX.md").read_text()
        self.assertIn("`alpha-checker`", matrix)
        self.assertIn("`beta-reporter`", matrix)
        market = json.loads((self.root / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual([p["name"] for p in market["plugins"]], ["sample-plugin"])


if __name__ == "__main__":
    unittest.main()
