#!/usr/bin/env python3
"""Turn one saved ClickUp bio-form response (a task) into `<slug>-intake.json`.

Usage:
  python3 parse_response.py TASK_JSON [--out-root bio-onboarding] [--spec ../references/form-spec.json]

TASK_JSON is the task as the ClickUp connector returns it (clickup_get_task with
include custom_fields, attachments, description), saved to a file. A wrapper object
with a "task" key is accepted too. Questions are matched to the form spec by their
question text (case and punctuation ignored), never by field id, so the script works in
any workspace that built the form from the spec.

Writes <out-root>/<slug>/<slug>-intake.json and prints one STATUS line:
  STATUS: ready
  STATUS: blocked - <reason>        (no publish consent, or name/title missing)
Exit code 0 for ready, 3 for blocked, 2 for unreadable input.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_SPEC = HERE.parent / "references" / "form-spec.json"
BLOCKING = ("full_name", "job_title")


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def slugify(name: str) -> str:
    s = name.lower().replace("&", " and ")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-") or "employee"


def as_text(v) -> str:
    if v is None:
        return ""
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(int(v)) if float(v).is_integer() else str(v)
    if isinstance(v, dict):
        for k in ("name", "label", "value", "title", "url"):
            if v.get(k):
                return as_text(v[k])
        return ""
    if isinstance(v, list):
        return ", ".join(t for t in (as_text(x) for x in v) if t)
    return str(v).strip()


def as_date(v) -> str:
    t = as_text(v)
    if re.fullmatch(r"\d{11,14}", t):
        return dt.datetime.fromtimestamp(int(t) / 1000, dt.timezone.utc).date().isoformat()
    m = re.match(r"\d{4}-\d{2}-\d{2}", t)
    return m.group(0) if m else t


def as_bool(v) -> bool:
    if isinstance(v, bool):
        return v
    return as_text(v).lower() in ("true", "yes", "1", "checked", "x")


def as_files(v) -> list[dict]:
    items = v if isinstance(v, list) else ([v] if v else [])
    out = []
    for it in items:
        if isinstance(it, dict):
            out.append({k: it.get(k) for k in ("id", "title", "extension", "url") if it.get(k) is not None})
        elif isinstance(it, str) and it.strip():
            out.append({"title": it.strip().rsplit("/", 1)[-1], "url": it.strip()})
    return out


def description_answers(desc: str, questions: dict[str, str]) -> dict[str, str]:
    """Fallback for forms that append answers to the description as 'Question: answer'."""
    found = {}
    for line in (desc or "").splitlines():
        m = re.match(r"\s*[*_#>\-\s]*(.+?)[*_]*\s*:\s*[*_]*\s*(.*)$", line)
        if not m:
            continue
        q, a = norm(m.group(1)), m.group(2).strip()
        if q in questions and a:
            found[questions[q]] = a
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("task_json")
    ap.add_argument("--out-root", default="bio-onboarding")
    ap.add_argument("--spec", default=str(DEFAULT_SPEC))
    a = ap.parse_args()

    try:
        task = json.loads(Path(a.task_json).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
        print(f"STATUS: blocked - cannot read {a.task_json}: {e}")
        return 2
    if isinstance(task, dict) and isinstance(task.get("task"), dict):
        task = task["task"]
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8"))
    fields = spec["fields"]
    by_question = {norm(f["question"]): f for f in fields}

    raw: dict[str, object] = {}
    unknown = []
    for cf in task.get("custom_fields") or []:
        f = by_question.get(norm(cf.get("name", "")))
        if f is None:
            if cf.get("value") not in (None, "", []):
                unknown.append(cf.get("name"))
            continue
        raw[f["key"]] = cf.get("value")
    for key, ans in description_answers(task.get("description") or "", {q: f["key"] for q, f in by_question.items()}).items():
        if raw.get(key) in (None, "", []):
            raw[key] = ans
    if not raw.get("headshot") and task.get("attachments"):
        imgs = [x for x in task["attachments"] if str(x.get("extension", x.get("title", ""))).lower().rsplit(".", 1)[-1]
                in ("jpg", "jpeg", "png", "webp", "heic", "heif", "tif", "tiff")]
        raw["headshot"] = imgs

    intake: dict[str, object] = {}
    for f in fields:
        k, t = f["key"], f["type"]
        if t == "task_name":
            intake[k] = as_text(task.get("name"))
        elif t == "checkbox":
            intake[k] = as_bool(raw.get(k))
        elif t == "attachment":
            intake[k] = as_files(raw.get(k))
        elif t == "drop_down" and re.fullmatch(r"\d+", as_text(raw.get(k))) and f.get("options"):
            i = int(as_text(raw.get(k)))
            intake[k] = f["options"][i] if i < len(f["options"]) else as_text(raw.get(k))
        elif t == "date":
            intake[k] = as_date(raw.get(k))
        else:
            intake[k] = as_text(raw.get(k))

    name = intake["full_name"] or ""
    intake["display_first_name"] = intake.get("preferred_name") or (name.split()[0] if name else "")
    slug = slugify(name)
    missing = [f["key"] for f in fields if f["required"] and f["type"] != "checkbox" and not intake.get(f["key"])]
    intake["missing_required"] = missing
    intake["unknown_fields"] = unknown
    intake["slug"] = slug
    intake["source"] = {
        "task_id": task.get("id", ""),
        "task_url": task.get("url", ""),
        "list": as_text((task.get("list") or {}).get("name")),
    }

    out_dir = Path(a.out_root) / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{slug}-intake.json"
    out.write_text(json.dumps(intake, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"intake: {out}")
    if missing:
        print("missing required answers: " + ", ".join(missing))
    if unknown:
        print("answers to questions not in the form spec (ignored): " + ", ".join(map(str, unknown)))

    reasons = []
    if not intake["publish_consent"]:
        reasons.append("no publish consent (the approval checkbox is not ticked)")
    reasons += [f"{k} is empty" for k in BLOCKING if not intake.get(k)]
    if reasons:
        print("STATUS: blocked - " + "; ".join(reasons))
        return 3
    print("STATUS: ready")
    return 0


if __name__ == "__main__":
    sys.exit(main())
