#!/usr/bin/env python3
"""Crop, clean up and compress one employee headshot for the website.

Usage:
  python3 optimize_headshot.py PHOTO --slug SLUG [--out-dir bio-onboarding/SLUG]
         [--face LEFT,TOP,RIGHT,BOTTOM] [--size 800] [--card-size 400]
         [--max-kb 100] [--jpg-max-kb 150] [--background #FFFFFF]

--face is the head box as fractions (0-1) of the photo as it appears upright:
LEFT/RIGHT = outer edges of the head (ears or hair), TOP = top of the hair,
BOTTOM = chin. Read it off the image before running. Without it the script falls
back to a centre-top crop and says so.

Framing (the same on every photo): square crop, head height = 50% of the frame,
top of hair 12% below the top edge, head centred left to right.

Outputs in --out-dir:
  <slug>-headshot.webp       SIZE x SIZE, <= --max-kb
  <slug>-headshot.jpg        SIZE x SIZE, <= --jpg-max-kb (fallback for old browsers / CMS)
  <slug>-headshot-400.webp   CARD-SIZE square for team cards
  <slug>-headshot-report.json  source, crop, outputs, warnings
Metadata (EXIF, GPS) is stripped. Needs Pillow (pip install Pillow).
Exit code 0 on success (warnings may still be present), 2 when the photo cannot be used.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

try:
    from PIL import Image, ImageFilter, ImageOps
except ImportError:  # pragma: no cover
    print("ERROR: Pillow is not installed. Run: pip install Pillow")
    sys.exit(2)

HEAD_SHARE = 0.50   # head height / frame height
TOP_MARGIN = 0.12   # top of hair, as a share of the frame from the top edge
MIN_HEAD_SHARE = 0.35


def parse_box(s: str) -> tuple[float, float, float, float]:
    parts = [float(x) for x in s.split(",")]
    if len(parts) != 4:
        raise ValueError("--face needs four numbers: LEFT,TOP,RIGHT,BOTTOM")
    l, t, r, b = parts
    if not (0 <= l < r <= 1 and 0 <= t < b <= 1):
        raise ValueError("--face values must be fractions with LEFT<RIGHT and TOP<BOTTOM")
    return l, t, r, b


def flatten(im: Image.Image, bg: str) -> Image.Image:
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        base = Image.new("RGBA", im.size, bg)
        base.alpha_composite(im)
        return base.convert("RGB")
    return im.convert("RGB")


def to_srgb(im: Image.Image) -> Image.Image:
    icc = im.info.get("icc_profile")
    if not icc:
        return im
    try:
        from PIL import ImageCms
        src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
        dst = ImageCms.createProfile("sRGB")
        return ImageCms.profileToProfile(im, src, dst, outputMode="RGB")
    except Exception:
        return im


def plan_crop(w: int, h: int, box, warnings: list[str]) -> dict:
    if box is None:
        side = min(w, h)
        left = (w - side) // 2
        top = 0 if h > w else (h - side) // 2
        warnings.append("no --face box given: used a centre-top crop, so framing may not match the other team photos")
        return {"method": "fallback", "left": left, "top": top, "side": side}
    l, t, r, b = box[0] * w, box[1] * h, box[2] * w, box[3] * h
    head_h = b - t
    side = head_h / HEAD_SHARE
    cx = (l + r) / 2
    left = cx - side / 2
    top = t - TOP_MARGIN * side
    if side > min(w, h):
        side = float(min(w, h))
        share = head_h / side
        warnings.append(
            f"the photo is cropped too tightly around the head (head fills {share:.0%} of the widest possible square); "
            "framing is tighter than the standard 50% - ask for a photo with more space around the head and shoulders")
        left = cx - side / 2
        top = t - TOP_MARGIN * side
    ideal_left, ideal_top = left, top
    left = min(max(left, 0), w - side)
    top = min(max(top, 0), h - side)
    shift = max(abs(left - ideal_left), abs(top - ideal_top)) / side
    if shift > 0.05:
        warnings.append(f"the head is near the photo's edge, so it sits {shift:.0%} off the standard position in the crop")
    if head_h / side < MIN_HEAD_SHARE:
        warnings.append("the head is small in the crop; check the --face box")
    return {"method": "face", "left": round(left), "top": round(top), "side": round(side),
            "face_box_px": [round(l), round(t), round(r), round(b)]}


def gentle_levels(im: Image.Image) -> tuple[Image.Image, bool]:
    """Lift a dull or murky photo halfway towards full contrast; leave a well-exposed one alone."""
    hist = im.convert("L").histogram()
    total = sum(hist)
    acc, lo, hi = 0, 0, 255
    for i, n in enumerate(hist):
        acc += n
        if acc >= total * 0.01:
            lo = i
            break
    acc = 0
    for i in range(255, -1, -1):
        acc += hist[i]
        if acc >= total * 0.01:
            hi = i
            break
    if hi - lo >= 200:
        return im, False
    stretched = ImageOps.autocontrast(im, cutoff=0.5, preserve_tone=True)
    return Image.blend(im, stretched, 0.5), True


def save_under(im: Image.Image, path: Path, fmt: str, max_kb: int) -> dict:
    last = None
    for q in range(88, 39, -4):
        buf = io.BytesIO()
        if fmt == "WEBP":
            im.save(buf, "WEBP", quality=q, method=6)
        else:
            im.save(buf, "JPEG", quality=q, optimize=True, progressive=True, subsampling="4:2:0")
        last = (q, buf.getvalue())
        if len(last[1]) <= max_kb * 1024:
            break
    q, data = last
    path.write_bytes(data)
    return {"path": path.as_posix(), "width": im.width, "height": im.height, "bytes": len(data),
            "quality": q, "under_budget": len(data) <= max_kb * 1024}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("photo")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--out-dir")
    ap.add_argument("--face")
    ap.add_argument("--size", type=int, default=800)
    ap.add_argument("--card-size", type=int, default=400)
    ap.add_argument("--max-kb", type=int, default=100)
    ap.add_argument("--jpg-max-kb", type=int, default=150)
    ap.add_argument("--background", default="#FFFFFF", help="fill for transparent areas")
    a = ap.parse_args()

    out_dir = Path(a.out_dir or f"bio-onboarding/{a.slug}")
    out_dir.mkdir(parents=True, exist_ok=True)
    warnings: list[str] = []
    try:
        box = parse_box(a.face) if a.face else None
    except ValueError as e:
        print(f"ERROR: {e}")
        return 2
    try:
        src = Image.open(a.photo)
        src.load()
    except Exception as e:
        hint = " (HEIC photos need converting to JPG first, or ask for a JPG)" if a.photo.lower().endswith((".heic", ".heif")) else ""
        print(f"ERROR: cannot open {a.photo}: {e}{hint}")
        return 2
    fmt = src.format
    im = ImageOps.exif_transpose(src)
    im = to_srgb(im) if im.mode in ("RGB", "RGBA") else im
    im = flatten(im, a.background)
    w, h = im.size

    crop = plan_crop(w, h, box, warnings)
    s = crop["side"]
    if s < a.size:
        warnings.append(f"the usable crop is {s}px, smaller than the {a.size}px output, so it was upscaled and may look soft; "
                        "ask for the original, higher-resolution photo")
    im = im.crop((crop["left"], crop["top"], crop["left"] + s, crop["top"] + s))
    im, levels = gentle_levels(im)

    def render(px: int) -> Image.Image:
        r = im.resize((px, px), Image.LANCZOS)
        return r.filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=3))

    main_im, card_im = render(a.size), render(a.card_size)
    outputs = [
        save_under(main_im, out_dir / f"{a.slug}-headshot.webp", "WEBP", a.max_kb),
        save_under(main_im, out_dir / f"{a.slug}-headshot.jpg", "JPEG", a.jpg_max_kb),
        save_under(card_im, out_dir / f"{a.slug}-headshot-400.webp", "WEBP", max(20, a.max_kb // 2)),
    ]
    for o in outputs:
        if not o["under_budget"]:
            warnings.append(f"{Path(o['path']).name} is {o['bytes'] // 1024} KB, over budget even at quality {o['quality']}")
    report = {"source": {"path": a.photo, "format": fmt, "width": w, "height": h},
              "crop": crop, "levels_adjusted": levels, "outputs": outputs, "warnings": warnings}
    rp = out_dir / f"{a.slug}-headshot-report.json"
    rp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for o in outputs:
        print(f"{o['path']}: {o['width']}x{o['height']}, {o['bytes'] // 1024} KB (q{o['quality']})")
    for wmsg in warnings:
        print(f"WARNING: {wmsg}")
    print(f"report: {rp}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
