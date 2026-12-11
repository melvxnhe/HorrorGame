#!/usr/bin/env python3
"""ui_contact_sheet.py - contact sheets of a UI stress round (Game.EditorTools.UiStressTest).

For every resolution folder Captures/ui_stress/<round>/<res>/ it tiles the page pictures (pages.tsv order) into
contact_<res>.png, a label under each tile (page id, "stress" for made-up long strings, the issue count) and a red box
around every issue rectangle of issues.json. Needs Pillow.
Usage: python3 Tools/game/ui_contact_sheet.py Captures/ui_stress/<round> [--cols 6] [--tile 480]
"""
import argparse
import json
import os
from collections import defaultdict

from PIL import Image, ImageDraw, ImageFont


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("round_dir")
    ap.add_argument("--cols", type=int, default=6)
    ap.add_argument("--tile", type=int, default=480)
    a = ap.parse_args()
    rd = a.round_dir
    pages = defaultdict(list)
    kinds = {}
    with open(os.path.join(rd, "pages.tsv"), encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3:
                pages[parts[0]].append(parts[1])
                kinds[parts[1]] = parts[2]
    issues = []
    p = os.path.join(rd, "issues.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            issues = json.load(f)
    by = defaultdict(list)
    for i in issues:
        by[(i["res"], i["page"])].append(i)
    fnt = font(15)
    for res, plist in pages.items():
        w, h = (int(x) for x in res.split("x"))
        tw = a.tile
        th = int(round(tw * h / w))
        lab = 22
        cols = a.cols
        rows = (len(plist) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + lab + 8) + 8), (12, 12, 14))
        d = ImageDraw.Draw(sheet)
        for k, page in enumerate(plist):
            x = 8 + (k % cols) * (tw + 8)
            y = 8 + (k // cols) * (th + lab + 8)
            fp = os.path.join(rd, res, page + ".png")
            if os.path.exists(fp):
                im = Image.open(fp).convert("RGB")
                sx = tw / im.width
                sy = th / im.height
                im = im.resize((tw, th), Image.LANCZOS)
                di = ImageDraw.Draw(im)
                for i in by.get((res, page), []):
                    x0, y0, x1, y1 = i["rect"]
                    if x1 - x0 <= 0 and y1 - y0 <= 0:
                        continue
                    # issue rects are in screen pixels with y up
                    di.rectangle([x0 * sx - 2, (h - y1) * sy - 2, x1 * sx + 2, (h - y0) * sy + 2], outline=(255, 40, 40), width=2)
                sheet.paste(im, (x, y))
            n = len(by.get((res, page), []))
            txt = page + ("  [stress]" if kinds.get(page) == "stress" else "") + ("   %d issue%s" % (n, "" if n == 1 else "s") if n else "   ok")
            d.text((x + 2, y + th + 3), txt, fill=(255, 90, 90) if n else (170, 210, 170), font=fnt)
        out = os.path.join(rd, "contact_%s.png" % res)
        sheet.save(out, optimize=True)
        print("wrote", out, len(plist), "pages")


if __name__ == "__main__":
    main()
