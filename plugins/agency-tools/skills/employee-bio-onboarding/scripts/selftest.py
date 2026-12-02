#!/usr/bin/env python3
"""Self-test for the employee-bio-onboarding scripts (invented data, temp folder)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PASS = FAIL = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global PASS, FAIL
    PASS, FAIL = (PASS + 1, FAIL) if ok else (PASS, FAIL + 1)
    print(f"{'ok  ' if ok else 'FAIL'} {label}{'' if ok else ' - ' + detail}")


def run(*args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], cwd=cwd, capture_output=True, text=True)


def task(name: str, consent: bool, extra: dict | None = None) -> dict:
    vals = {"Job title": "Content Lead", "Department": {"id": "o1", "name": "Content"},
            "Work email": "a@example.com", "What you do at WISE": "Leads content.",
            "Your background": "Editor for 8 years.", "Skills and specialties": "Editing",
            "Pronouns": "", "Anything we should NOT include": "",
            "Headshot photo": [{"id": "a1", "title": "p.jpg", "extension": "jpg", "url": "https://x.invalid/p.jpg"}],
            "I approve WISE publishing my bio and photo on the website": consent}
    vals.update(extra or {})
    return {"id": "t1", "name": name, "url": "https://app.clickup.com/t/t1",
            "custom_fields": [{"id": f"c{i}", "name": k, "value": v} for i, (k, v) in enumerate(vals.items())]}


def main() -> int:
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        # parse: ready, slug with ampersand, dropdown and attachment shapes
        (d / "a.json").write_text(json.dumps(task("Ana Ruiz & Co", True)))
        r = run(str(HERE / "parse_response.py"), "a.json", cwd=d)
        check("parse ready exits 0", r.returncode == 0 and "STATUS: ready" in r.stdout, r.stdout)
        intake = json.loads((d / "bio-onboarding/ana-ruiz-and-co/ana-ruiz-and-co-intake.json").read_text())
        check("dropdown resolved to name", intake["department"] == "Content", str(intake["department"]))
        check("attachment kept with url", intake["headshot"][0]["url"].endswith("p.jpg"), str(intake["headshot"]))
        check("display_first_name from name", intake["display_first_name"] == "Ana")
        # parse: no consent blocks
        (d / "b.json").write_text(json.dumps(task("Bo Li", False)))
        r = run(str(HERE / "parse_response.py"), "b.json", cwd=d)
        check("no consent is blocked (exit 3)", r.returncode == 3 and "consent" in r.stdout, r.stdout)
        # parse: description fallback
        t = task("Cy Day", True)
        t["custom_fields"] = [c for c in t["custom_fields"] if c["name"] != "Job title"]
        t["description"] = "**Job title**: Designer\n"
        (d / "c.json").write_text(json.dumps(t))
        r = run(str(HERE / "parse_response.py"), "c.json", cwd=d)
        ci = json.loads((d / "bio-onboarding/cy-day/cy-day-intake.json").read_text())
        check("description fallback fills job title", ci["job_title"] == "Designer", r.stdout)

        # headshot: framing, sizes, metadata stripped, small-photo warning
        try:
            from PIL import Image
        except ImportError:
            check("Pillow available", False, "pip install Pillow")
            return 1
        im = Image.new("RGB", (1200, 1600), (120, 130, 140))
        im.save(d / "big.jpg", exif=b"Exif\x00\x00II*\x00\x08\x00\x00\x00\x00\x00")
        r = run(str(HERE / "optimize_headshot.py"), "big.jpg", "--slug", "big", "--face", "0.35,0.2,0.65,0.45", cwd=d)
        rep = json.loads((d / "bio-onboarding/big/big-headshot-report.json").read_text())
        sizes = [(o["width"], o["height"]) for o in rep["outputs"]]
        check("three outputs at 800/800/400", sizes == [(800, 800), (800, 800), (400, 400)], str(sizes))
        check("crop side = head height / 0.5", rep["crop"]["side"] == 800, str(rep["crop"]))
        check("head top 12% below crop top", rep["crop"]["top"] == 320 - 96, str(rep["crop"]))
        check("no warnings on a roomy photo", rep["warnings"] == [], str(rep["warnings"]))
        check("webp under 100 KB", (d / "bio-onboarding/big/big-headshot.webp").stat().st_size <= 100 * 1024)
        check("exif stripped", "exif" not in Image.open(d / "bio-onboarding/big/big-headshot.jpg").info)
        Image.new("RGBA", (500, 400), (0, 0, 0, 0)).save(d / "small.png")
        r = run(str(HERE / "optimize_headshot.py"), "small.png", "--slug", "small", "--face", "0.4,0.1,0.6,0.6", cwd=d)
        rep = json.loads((d / "bio-onboarding/small/small-headshot-report.json").read_text())
        check("small photo warns about upscaling", any("upscaled" in w for w in rep["warnings"]), str(rep["warnings"]))
        r = run(str(HERE / "optimize_headshot.py"), "small.png", "--slug", "nofrm", cwd=d)
        check("no face box warns about fallback", "centre-top crop" in r.stdout, r.stdout)

        # bio check
        folder = d / "bio-onboarding/ana-ruiz-and-co"
        full = ("Ana Ruiz & Co is the Content Lead at WISE. " + "She edits client pages so they read clearly and rank well. " * 10
                + "Ana spent 8 years as an editor before joining WISE.")
        good = (f"# Ana Ruiz & Co\n**Content Lead** · Content\n\n## Short bio\nAna Ruiz & Co leads content at WISE.\n\n"
                f"## Full bio\n{full}\n\n## Headshot alt text\nAna Ruiz & Co, Content Lead at WISE\n\n## Source\nClickUp form response: https://app.clickup.com/t/t1\n")
        (folder / "bio.md").write_text(good.replace("She edits", "Ana edits"))
        r = run(str(HERE / "check_bio.py"), str(folder / "bio.md"), str(folder / "ana-ruiz-and-co-intake.json"), cwd=d)
        check("good bio passes", r.returncode == 0 and "RESULT: PASS" in r.stdout, r.stdout)
        (folder / "bad.md").write_text(good.replace("8 years", "12 years").replace("She edits client pages", "I edit client pages", 1))
        r = run(str(HERE / "check_bio.py"), str(folder / "bad.md"), str(folder / "ana-ruiz-and-co-intake.json"), cwd=d)
        out = r.stdout
        check("invented number fails", "| every number in the bio comes from the form answers | FAIL | 12 |" in out, out)
        check("guessed pronoun fails when none given", "| FAIL | her, she |" in out or "| FAIL | she |" in out, out)
        check("first person fails", "| third person only (no I/me/my) | FAIL |" in out, out)
        (folder / "ex.md").write_text(good.replace("She edits", "Ana edits").replace("leads content", "leads content and hockey"))
        r = run(str(HERE / "check_bio.py"), str(folder / "ex.md"), str(folder / "ana-ruiz-and-co-intake.json"), "--exclude", "hockey", cwd=d)
        check("excluded term fails", r.returncode == 1 and "| FAIL | hockey |" in r.stdout, r.stdout)
        # she/her must not allow he/his (substring trap)
        ii = json.loads((folder / "ana-ruiz-and-co-intake.json").read_text())
        ii["pronouns"] = "she/her"
        (folder / "she.json").write_text(json.dumps(ii))
        (folder / "he.md").write_text(good.replace("She edits client pages", "His edits fix client pages", 1))
        r = run(str(HERE / "check_bio.py"), str(folder / "he.md"), str(folder / "she.json"), cwd=d)
        check("she/her bio using 'his' fails", "| FAIL | his |" in r.stdout, r.stdout)
        r = run(str(HERE / "check_bio.py"), str(folder / "bio.md").replace("bio.md", "bio.md"), str(folder / "she.json"), cwd=d)
        check("she/her bio using 'she' passes", r.returncode == 0, r.stdout)
        # dropdown given as an option index
        t = task("Di Ng", True, {"Department": 2})
        (d / "e.json").write_text(json.dumps(t))
        run(str(HERE / "parse_response.py"), "e.json", cwd=d)
        di = json.loads((d / "bio-onboarding/di-ng/di-ng-intake.json").read_text())
        check("dropdown index mapped to option name", di["department"] == "Content", str(di["department"]))
    print(f"selftest: {PASS}/{PASS + FAIL} passed")
    return 0 if FAIL == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
