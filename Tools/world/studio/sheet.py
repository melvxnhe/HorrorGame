#!/usr/bin/env python3
"""sheet.py - contact sheet: many pictures on one page, each with its file name. Look at this first, open single pictures only when needed. Needs Pillow only.

    python3 Tools/world/studio/sheet.py <folders or pictures> --out sheet.png [--match "*.raw.png"] [--cols 4] [--width 480] [--crop x0,y0,x1,y1]
    ... sheet.py shots/road/r1/old shots/road/r1/new --by-name --out both.png        same names of several folders beside each other, one row per picture"""
import argparse
import fnmatch
import glob
import os
import sys

from PIL import Image, ImageDraw

from pairs import BACK, INK, font


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", nargs="+")
    p.add_argument("--out", required=True)
    p.add_argument("--match", default="*.png", help="file names, wildcards, commas")
    p.add_argument("--cols", type=int, default=0)
    p.add_argument("--width", type=int, default=480, help="pixels per picture")
    p.add_argument("--crop", help="part of every picture, in shares of it: 0.3,0.2,0.7,0.8")
    p.add_argument("--by-name", action="store_true")
    a = p.parse_args()
    fits = lambda f: any(fnmatch.fnmatch(os.path.basename(f), m) for m in a.match.split(","))  # noqa: E731
    groups = [sorted(f for f in glob.glob(os.path.join(w, "*.png")) if fits(f)) if os.path.isdir(w) else [w] for w in a.what]
    if a.by_name:
        have = [{os.path.basename(f): f for f in g} for g in groups]
        cells = [(h.get(n), "%s / %s" % (os.path.basename(os.path.normpath(w)), n)) for n in sorted(set().union(*have)) for h, w in zip(have, a.what)]
        cols = len(groups)
    else:
        files = [f for g in groups for f in g if os.path.abspath(f) != os.path.abspath(a.out)]
        many = len(set(os.path.dirname(f) for f in files)) > 1
        cells = [(f, "/".join(f.split(os.sep)[-2 if many else -1:])) for f in files]
        cols = a.cols or min(4, max(1, len(cells)))
    if not any(f for f, _ in cells):
        sys.exit("no pictures")
    ims = []
    for f, t in cells:
        im = Image.open(f).convert("RGB") if f else None
        if im and a.crop:
            x0, y0, x1, y1 = (float(q) for q in a.crop.split(","))
            im = im.crop((int(x0 * im.width), int(y0 * im.height), int(x1 * im.width), int(y1 * im.height)))
        ims.append((im.resize((a.width, max(1, round(im.height * a.width / im.width))), Image.LANCZOS) if im else None, t[:-4] if t.endswith(".png") else t))
    rows = [ims[i:i + cols] for i in range(0, len(ims), cols)]
    hs = [max([im.height for im, _ in r if im] or [20]) + 22 for r in rows]
    page = Image.new("RGB", (cols * (a.width + 6) - 6, sum(hs)), BACK)
    d, y, ft = ImageDraw.Draw(page), 0, font(13)
    for r, h in zip(rows, hs):
        for i, (im, t) in enumerate(r):
            x = i * (a.width + 6)
            while d.textlength(t, font=ft) > a.width - 6 and len(t) > 8:
                t = "..." + t[4:]
            d.text((x + 3, y + 10), t, font=ft, fill=INK if im else (230, 90, 70), anchor="lm")
            if im:
                page.paste(im, (x, y + 20))
        y += h
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    page.save(a.out)
    print("%d pictures, %d x %d: %s" % (sum(1 for im, _ in ims if im), page.width, page.height, a.out))


if __name__ == "__main__":
    main()
