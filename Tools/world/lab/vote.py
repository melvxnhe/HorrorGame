"""vote.py - the blind vote: is the new state better than the old one? Two versions, the same cameras, numbered pairs, nobody knows which is which.

  vote.py make --a=git:bq-base --b=git:HEAD --out=/home/user/bq/out/vote_r1                        every camera of judge_views.json, day evening night, through the filter, 1920x1080
  vote.py make --a=/home/user/bq/out/baseline --b=/home/user/bq/wt/p3 --fresh=60 --views=near_F3,walk1 --time=day,evening --out=...
  vote.py count --out=/home/user/bq/out/vote_r1                                                    reads votes/*.txt and prints the table

A version is git:<commit>, a worktree or a folder with pictures (one of an earlier run, the baseline, or pictures of the engine under the same names). It is drawn with the bldg_lab.py beside this file and
kept in <BQ_HOME>/out/vote/<version>/, so a stopped run goes on where it was. The town comes from the FBX files of the version; --fresh=<metres> takes the houses that near from its generator instead
(for a branch whose FBX files are not made yet).

The judges get <out>/pairs/ (001.png ...: A above, B below, cut from the middle at full size, no name, no camera) and <out>/ballot.txt. Never show them <out>_key/ or this command line.
Pairs that show no difference are not asked; the key lists them."""
import argparse
import glob
import hashlib
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); BQ = os.environ.get("BQ_HOME", "/home/user/bq"); VIEWS = os.path.join(HERE, "judge_views.json"); W, H = 1760, 960        # two of them above each other: under 2000 in both directions, so nobody sees them scaled down


def pictures(v, A, names, times):
    """Folder with <view>_<time>[_f].png of a version; draws what is missing."""
    have = lambda d: all(os.path.exists(os.path.join(d, "%s_%s%s.png" % (n, t, A.end))) for n in names for t in times)
    if os.path.isdir(v) and glob.glob(os.path.join(v, "*_*%s.png" % A.end)):
        return v
    if v.startswith("git:"):
        name = subprocess.run(["git", "-C", HERE, "rev-parse", "--short=12", v[4:] + "^{commit}"], capture_output=True, text=True, check=True).stdout.strip(); v = "git:" + name
    else:           # a worktree changes: its state is part of the name
        s = subprocess.run("git rev-parse --short=12 HEAD; git status --porcelain -uall; git diff HEAD -- Tools Assets/Iwatsuki/Shaders Assets/Iwatsuki/Art | sha1sum; git ls-files -o --exclude-standard -z -- Tools Assets/Iwatsuki | xargs -0 -r stat -c '%n %s %Y'", shell=True, cwd=v, capture_output=True, text=True).stdout; name = os.path.basename(os.path.abspath(v)) + "_" + s.split("\n")[0] + "_" + hashlib.sha1(s.encode()).hexdigest()[:6]
    d = os.path.join(BQ, "out", "vote", name + ("_fresh%g" % A.fresh if A.fresh else "") + ("_%s" % A.res if A.res != "1920x1080" else "")); os.makedirs(d, exist_ok=True)
    if have(d):
        return d
    f = os.path.join(d, "views_%d.json" % os.getpid()); P = os.path.join(HERE, "..", "blender", "bldg_lab.py")
    with open(A.file) as h, open(f, "w") as o:
        json.dump({"shots": [s for s in json.load(h)["shots"] if s["name"] in names]}, o)
    c = ["/home/user/bpyvenv/bin/python" if os.path.exists("/home/user/bpyvenv/bin/python") else sys.executable, P, "--same-as=" + f, "--module-dir=" + v, "--time=" + ",".join(times), "--res=" + A.res, "--resume", "--out=" + d, "--both"] + (["--fresh=%g" % A.fresh] if A.fresh else ["--fbx"])
    ps = [subprocess.Popen(c + ["--part=%d/%d" % (k + 1, A.jobs), "--name="]) for k in range(A.jobs)]; bad = [p.wait() for p in ps]; os.remove(f)
    if any(bad) or not have(d):
        raise SystemExit("drawing %s stopped early; the same command goes on from here" % v)
    return d


def cut(p):
    a = Image.open(p).convert("RGB"); w, h = a.size
    if (w, h) != (1920, 1080):
        k = max(W / w, H / h); a = a.resize((round(w * k), round(h * k)), Image.LANCZOS) if k > 1 else a; w, h = a.size
    x, y = (w - W) // 2, (h - H) // 2; return a.crop((x, y, x + W, y + H))


def make(A):
    A.file = A.views if A.views.endswith(".json") else VIEWS; A.end = "" if A.clean else "_f"
    with open(A.file) as f:
        names = [s["name"] for s in json.load(f)["shots"]]
    if not A.views.endswith(".json") and A.views != "all":
        names = [n for n in names if any(n.startswith(q) for q in A.views.split(","))]
    times = ["day", "evening", "night"] if A.time == "all" else A.time.split(",")
    if not names:
        raise SystemExit("no such cameras; the names are in " + A.file)
    a, b = pictures(A.a, A, names, times), pictures(A.b, A, names, times); rng = np.random.default_rng(A.seed); jobs = [(n, t) for n in names for t in times]; rng.shuffle(jobs); out = A.out.rstrip("/"); os.makedirs(out + "/pairs", exist_ok=True); os.makedirs(out + "/votes", exist_ok=True); os.makedirs(out + "_key", exist_ok=True)
    for f in glob.glob(out + "/pairs/*.png"):
        os.remove(f)
    key = {"a": A.a, "b": A.b, "seed": A.seed, "folders": [a, b], "pairs": {}, "same": []}; font = ImageFont.load_default(18)
    for n, t in jobs:
        x, y = (cut(os.path.join(d, "%s_%s%s.png" % (n, t, A.end))) for d in (a, b)); d = np.abs(np.asarray(x, np.int16) - np.asarray(y, np.int16)).max(2)
        if (d > 12).mean() < A.least / 100:            # the filter's grain is the same in both: it does not count
            key["same"].append([n, t]); continue
        k = "%03d" % (len(key["pairs"]) + 1); swap = bool(rng.integers(2)); key["pairs"][k] = {"view": n, "time": t, "A": "b" if swap else "a", "B": "a" if swap else "b", "changed": round(float((d > 12).mean()) * 100, 1)}; im = Image.new("RGB", (W, 2 * (H + 26)), (30, 30, 32)); D = ImageDraw.Draw(im)
        for j, (l, q) in enumerate((("A", y if swap else x), ("B", x if swap else y))):
            D.text((8, j * (H + 26) + 2), "%s  %s" % (k, l), fill=(255, 255, 255), font=font); im.paste(q, (0, j * (H + 26) + 26))
        im.save(os.path.join(out, "pairs", k + ".png"))
    with open(out + "_key/key.json", "w") as f:
        json.dump(key, f, indent=1)
    with open(out + "/ballot.txt", "w") as f:
        f.write("""Blind vote. Each picture in pairs/ shows the same place twice, A above and B below. Which one looks more like a photograph of a real Japanese street, judged by its buildings?
Look at every pair at full size. One line per pair in votes/<your name>.txt: number, A or B or = (no winner), and in a few words why. Do not look for the key, do not ask which one is new.

001 A  the wall has joints and the window real depth
002 =  no difference I would swear to

Pairs: 001 to %03d
""" % len(key["pairs"]))
    print("%d pairs in %s/pairs, %d without a visible difference left out, key in %s_key/" % (len(key["pairs"]), out, len(key["same"]), out))


def p_value(n, k):
    """Two-sided sign test: how often chance alone gives k of n or something as uneven."""
    if n == 0:
        return 1.0
    q = [math.comb(n, i) for i in range(n + 1)]; return min(1.0, sum(x for x in q if x <= q[k]) / 2 ** n)


def group(n):
    m = re.match(r"near_(F\d+)|(walk\d)|(in)_|", n); return m.group(1) or m.group(2) or ("cafe" if m.group(3) else "street")


def count(A):
    out = A.out.rstrip("/")
    with open(out + "_key/key.json") as f:
        K = json.load(f)
    V = []; odd = []        # (judge, number, "a" | "b" | "=", reason)
    for f in sorted(glob.glob(out + "/votes/*")):
        who = os.path.splitext(os.path.basename(f))[0]; seen = {}
        for l in open(f, encoding="utf-8"):
            m = re.match(r"\W*(\d{1,3})\W+(A|B|=)(?![A-Za-z])[\s|,;:.-]*(.*)", l.strip())
            if not m:
                continue
            k = "%03d" % int(m.group(1))
            if k not in K["pairs"]:
                odd.append("%s: no pair %s" % (who, k)); continue
            seen[k] = ("=" if m.group(2) == "=" else K["pairs"][k][m.group(2)], m.group(3).rstrip(" |"))
        V += [(who, k, v, r) for k, (v, r) in seen.items()]; miss = len(K["pairs"]) - len(seen)
        if miss:
            odd.append("%s: %d pairs without a vote" % (who, miss))
    if not V:
        raise SystemExit("no votes in %s/votes" % out)

    def row(name, v):
        a, b, e = (sum(x[2] == q for x in v) for q in "ab="); n = a + b; return "| %-14s | %5d | %5d | %5d | %5s | %-6s |" % (name, a, b, e, "%d %%" % round(100 * b / n) if n else "-", "%.3f" % p_value(n, b))
    print("a = %s\nb = %s\n" % (K["a"], K["b"])); print("| %-14s | %5s | %5s | %5s | %5s | %-6s |\n|%s|" % ("", "for a", "for b", "equal", "b wins", "chance", "|".join(["-" * 16] + ["-" * 7] * 3 + ["-" * 8] * 2))); print(row("all votes", V))
    P = {}       # one voice per pair: what most judges said
    for w, k, v, r in V:
        P.setdefault(k, []).append(v)
    maj = [("", k, "b" if v.count("b") > v.count("a") else "a" if v.count("a") > v.count("b") else "=", "") for k, v in P.items()]; print(row("pairs", maj)); print(row("pairs, all one", [(w, k, v, r) for w, k, v, r in maj if len(set(P[k])) == 1]))
    for w in sorted({x[0] for x in V}):
        print(row("judge " + w, [x for x in V if x[0] == w]))
    for t in ("day", "evening", "night"):
        print(row(t, [x for x in maj if K["pairs"][x[1]]["time"] == t])) if any(K["pairs"][x[1]]["time"] == t for x in maj) else None
    for g in sorted({group(K["pairs"][x[1]]["view"]) for x in maj}):
        print(row(g, [x for x in maj if group(K["pairs"][x[1]]["view"]) == g]))
    left = sum(q["A"] == "a" for q in K["pairs"].values()); print("\nchance = how often coin throws come out at least as uneven; under 0.05 the vote says something. a stood above in %d of %d pairs." % (left, len(K["pairs"])))
    lost = [(k, r, w) for w, k, v, r in V if v == "a"]
    if lost:
        print("\nWhere a (the old one) won:"); [print("  %s  %-24s %-8s %s: %s" % (k, K["pairs"][k]["view"], K["pairs"][k]["time"], w, r)) for k, r, w in sorted(lost)]
    if odd:
        print("\nNot counted: " + "; ".join(odd))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="what", required=True); m = s.add_parser("make"); a = m.add_argument
    a("--a", required=True, help="the old version"); a("--b", required=True, help="the new one"); a("--out", required=True); a("--views", default="all", help="all, beginnings of names (near_F3,walk1,st_), or another file like judge_views.json"); a("--time", default="all"); a("--clean", action="store_true", help="without the game's filter")
    a("--fresh", type=float, default=0, help="houses nearer than so many metres from the generator, not from the FBX files"); a("--seed", type=int, default=1); a("--least", type=float, default=0.5, help="a pair is asked when at least so many %% of the picture changed"); a("--jobs", type=int, default=1, help="processes per version"); a("--res", default="1920x1080")
    c = s.add_parser("count"); c.add_argument("--out", required=True); A = p.parse_args(); {"make": make, "count": count}[A.what](A)


if __name__ == "__main__":
    main()
