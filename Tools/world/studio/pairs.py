#!/usr/bin/env python3
"""pairs.py - blind A/B pairs for the judges (Design/AssetQuality/other/VOTE_BRIEF.md), and the count afterwards. Needs Pillow only.

    python3 Tools/world/studio/pairs.py --old shots/road/r1/old --new shots/road/r1/new --out shots/road/r1/vote --match "*.game.png" [--only "gr_*,*near*"] [--max 24]
        -> vote/pair_01.png, pair_02.png ... (A left, B right, sides and order at random, no names) and the key OUTSIDE of the folder: shots/road/r1/vote.key.json (--key)
    python3 Tools/world/studio/pairs.py --count votes1.json votes2.json votes3.json --key shots/road/r1/vote.key.json

Votes: {"votes": [{"pair": 1, "vote": "A" | "B" | "equal", "why": "..."}]}. The judges get the folder and never the path of the key."""
import argparse
import fnmatch
import glob
import json
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "Assets", "Game", "Fonts", "BIZUDPGothic-Bold.ttf")
BACK, INK, GAP, HEAD = (24, 24, 24), (225, 225, 225), 12, 34


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


def make(a):
    old = {os.path.basename(f) for f in glob.glob(os.path.join(a.old, "*.png"))}
    new = {os.path.basename(f) for f in glob.glob(os.path.join(a.new, "*.png"))}
    take = lambda n: fnmatch.fnmatch(n, a.match) and (not a.only or any(fnmatch.fnmatch(n, q) or fnmatch.fnmatch(n, q + ".png") for q in a.only.split(",")))  # noqa: E731
    names = sorted(n for n in old & new if take(n))
    alone = sorted(n for n in old ^ new if take(n))
    if alone:
        print("only in one of the folders, left out: " + ", ".join(alone[:8]) + (" ... %d" % len(alone) if len(alone) > 8 else ""))
    if not names:
        sys.exit("no picture has the same name in both folders and fits --match %s" % a.match)
    out = os.path.abspath(a.out)
    key = os.path.abspath(a.key) if a.key else out + ".key.json"
    if os.path.commonpath([out, key]) == out:
        sys.exit("the key must not lie in the folder of the judges")
    r = random.Random(a.seed)                                               # no seed: different every time
    r.shuffle(names)
    names = names[:a.max] if a.max else names
    side = [i % 2 for i in range(len(names))]                               # as often left as right
    r.shuffle(side)
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, "pair_*.png")):
        os.remove(f)
    pairs, same = [], []
    for i, (n, s) in enumerate(zip(names, side), 1):
        po, pn = Image.open(os.path.join(a.old, n)).convert("RGB"), Image.open(os.path.join(a.new, n)).convert("RGB")
        if po.size != pn.size:
            sys.exit("%s: sizes differ, %s and %s" % (n, po.size, pn.size))
        if po.tobytes() == pn.tobytes():
            same.append(n)
        w, h = po.size
        sheet = Image.new("RGB", (2 * w + GAP, h + HEAD), BACK)
        for x, im, t in ((0, pn if s else po, "A"), (w + GAP, po if s else pn, "B")):
            sheet.paste(im, (x, HEAD))
            ImageDraw.Draw(sheet).text((x + w / 2, HEAD / 2), t, font=font(24), fill=INK, anchor="mm")
        ImageDraw.Draw(sheet).text((8, HEAD / 2), "%d" % i, font=font(20), fill=INK, anchor="lm")
        sheet.save(os.path.join(out, "pair_%02d.png" % i), "PNG", compress_level=4)
        pairs.append({"pair": i, "name": n, "new": "A" if s else "B"})
    with open(key, "w", encoding="utf-8") as f:
        json.dump({"old": os.path.abspath(a.old), "new": os.path.abspath(a.new), "pairs": pairs}, f, indent=1, ensure_ascii=False)
    print("%d pairs in %s, key: %s" % (len(pairs), out, key))
    if same:
        print("WARN old and new are the same picture: " + ", ".join(same))


def count(a):
    if not a.key:
        sys.exit("--count needs --key")
    key = {int(p["pair"]): p for p in json.load(open(a.key, encoding="utf-8"))["pairs"]}
    total, by, bad = {"new": 0, "old": 0, "equal": 0}, {n: [] for n in key}, []
    for f in a.count:
        d = json.load(open(f, encoding="utf-8"))
        seen, one = set(), {"new": 0, "old": 0, "equal": 0}
        for v in d["votes"] if isinstance(d, dict) else d:
            n, w = int(v["pair"]), str(v["vote"]).strip().upper()
            if n not in key or n in seen or w not in ("A", "B", "EQUAL"):
                bad.append("%s: pair %s, vote %s" % (os.path.basename(f), v["pair"], v["vote"]))
                continue
            seen.add(n)
            r = "equal" if w == "EQUAL" else "new" if w == key[n]["new"] else "old"
            one[r] += 1
            total[r] += 1
            by[n].append((r, v.get("why", "")))
        if set(key) - seen:
            bad.append("%s: no vote on pair %s" % (os.path.basename(f), ", ".join(str(n) for n in sorted(set(key) - seen))))
        print("%-28s new %d, old %d, equal %d" % (os.path.basename(f), one["new"], one["old"], one["equal"]))
    print()
    for n in sorted(key, key=lambda n: (sum((r == "new") - (r == "old") for r, _ in by[n]), key[n]["name"])):
        print("%2d  %-52s %s" % (n, key[n]["name"], " ".join(r for r, _ in by[n]) or "-"))
        for r, why in by[n]:
            if r != "new" and why:
                print("      %s: %s" % (r, why))
    s = total["new"] + total["old"]
    print("\nTOTAL new %d, old %d, equal %d%s" % (total["new"], total["old"], total["equal"], ": new wins %.0f %% of the decided votes" % (100 * total["new"] / s) if s else ""))
    for b in bad:
        print("WARN " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--old")
    p.add_argument("--new")
    p.add_argument("--out", help="folder of the judges")
    p.add_argument("--match", default="*.game.png", help="file names (as the player sees it: *.game.png; without the filter: *.raw.png)")
    p.add_argument("--only", default="", help="only these names, wildcards, commas")
    p.add_argument("--max", type=int, default=0, help="at most so many pairs, taken at random")
    p.add_argument("--key", help="where the key is written / read; never inside --out")
    p.add_argument("--seed", type=int)
    p.add_argument("--count", nargs="+", metavar="VOTES")
    a = p.parse_args()
    if a.count:
        sys.exit(count(a))
    if not (a.old and a.new and a.out):
        p.error("--old, --new and --out are needed (or --count and --key)")
    make(a)
