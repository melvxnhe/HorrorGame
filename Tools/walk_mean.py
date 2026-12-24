#!/usr/bin/env python3
"""walk_mean.py - walk-mean brightness of a scripted walk capture set (DECISIONS G28, LIGHTING.md section 13).

The report's brightness numbers are means over the longplay's walking seconds, not single frames (fig 4 caption
"walking mean Y 24.3 ... R/B 2.36, sat 0.59" and "L2 walking Y 12.5, R/B 1.12, sat 0.18"; §7, §10.12 item 4).
This tool reads every PNG of a walk set (Captures/evening-walk, Captures/night-walk) and prints per frame:
  mean   mean luma, Rec.601 (0.299 R + 0.587 G + 0.114 B) on the 8-bit values, 0-255 (as Tools/look_check.py)
  p1     1st percentile of that luma (look_check: blacks not lifted when p1 <= 6)
  R/B    ratio of the frame's R and B channel means
  sat    HSV saturation of the frame's mean colour (the definition of the earlier LIGHTING.md stats)
  blue%  share of blue-dominant pixels (B > 1.3 R and B > 20): moonlight patches (reviewer A5)
then the walk mean (mean of the per-frame means), min / max, mean R/B (mean of the per-frame R/B), mean saturation,
share of frames with p1 > 6, and PASS / FAIL for |walk mean - target| <= tol.  Exit code 0 on PASS, 1 on FAIL.
Several folders: each is one walk route, its mean is printed, and the mean of the routes (each route counts the same, whatever its number of
frames) is what the target is for. The town has two routes, `walk` and `walk2`: route 2 passes the shop fronts, route 1 the dark lanes, so a
single route may lie outside the range (LIGHTING.md section 17).

Usage: python3 Tools/walk_mean.py <dir> [<dir of route 2> ...] --target 23.5 --tol 0.5 [--json out.json]
Plain Python 3 with Pillow + numpy.
"""
from __future__ import annotations

import argparse
import colorsys
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

LUMA_WEIGHTS = np.array([0.299, 0.587, 0.114])
BLACK_P1_MAX = 6.0


def frame_stats(path: str) -> dict:
    a = np.asarray(Image.open(path).convert("RGB")).astype(np.float64)
    Y = a @ LUMA_WEIGHTS
    m = a.reshape(-1, 3).mean(0)
    sat = colorsys.rgb_to_hsv(*(m / 255.0))[1]
    blue = (a[..., 2] > 1.3 * a[..., 0]) & (a[..., 2] > 20)
    return {"file": os.path.basename(path), "mean": float(Y.mean()), "p1": float(np.percentile(Y, 1)),
            "rb": float(m[0] / max(m[2], 1e-6)), "sat": float(sat), "blue": float(blue.mean() * 100.0)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="+", help="folder with the walk PNGs; several = one per route, the target is for the mean of the routes")
    ap.add_argument("--target", type=float, required=True, help="walk-mean luma target (0-255)")
    ap.add_argument("--tol", type=float, default=0.5, help="pass if |walk mean - target| <= tol")
    ap.add_argument("--glob", default="*.png", help="file pattern inside dir (default *.png)")
    ap.add_argument("--quiet", action="store_true", help="summary only, no per-frame lines")
    ap.add_argument("--json", help="write the per-frame values and the summary to this file")
    a = ap.parse_args(argv)

    routes = []
    for d in a.dir:
        files = sorted(glob.glob(os.path.join(d, a.glob)))
        if not files:
            print(f"no PNG files in {d}", file=sys.stderr)
            return 1
        routes.append([frame_stats(f) for f in files])
    rows = [r for route in routes for r in route]
    if not a.quiet:
        print(f"{'frame':60s} {'mean':>6s} {'p1':>5s} {'R/B':>5s} {'sat':>5s} {'blue%':>6s}")
        for r in rows:
            print(f"{r['file'][:60]:60s} {r['mean']:6.2f} {r['p1']:5.1f} {r['rb']:5.2f} {r['sat']:5.2f} {r['blue']:6.2f}")
    means = np.array([r["mean"] for r in rows])
    route_means = [float(np.mean([r["mean"] for r in route])) for route in routes]
    summ = {
        "frames": len(rows), "walk_mean": float(np.mean(route_means)), "min": float(means.min()), "max": float(means.max()),
        "rb": float(np.mean([r["rb"] for r in rows])), "sat": float(np.mean([r["sat"] for r in rows])),
        "p1_over_6_share": float(np.mean([r["p1"] > BLACK_P1_MAX for r in rows])),
        "p1_le_6_share": float(np.mean([r["p1"] <= BLACK_P1_MAX for r in rows])),
        "blue_share_mean": float(np.mean([r["blue"] for r in rows])),
        "target": a.target, "tol": a.tol,
    }
    if len(routes) > 1:
        summ["routes"] = {d: m for d, m in zip(a.dir, route_means)}
        print("routes: " + ", ".join(f"{os.path.basename(os.path.normpath(d))} {m:.2f} ({len(route)} frames)" for d, m, route in zip(a.dir, route_means, routes)))
    summ["pass"] = abs(summ["walk_mean"] - a.target) <= a.tol
    print(f"walk mean {summ['walk_mean']:.2f} over {summ['frames']} frames (min {summ['min']:.2f}, max {summ['max']:.2f}); "
          f"mean R/B {summ['rb']:.2f}; mean sat {summ['sat']:.2f}; p1 > 6 on {summ['p1_over_6_share'] * 100:.0f} % of frames; "
          f"blue-dominant pixels {summ['blue_share_mean']:.2f} %")
    print(f"{'PASS' if summ['pass'] else 'FAIL'}: |{summ['walk_mean']:.2f} - {a.target:g}| = {abs(summ['walk_mean'] - a.target):.2f} "
          f"{'<=' if summ['pass'] else '>'} {a.tol:g}")
    if a.json:
        with open(a.json, "w") as fh:
            json.dump({"summary": summ, "frames": rows}, fh, indent=1)
    return 0 if summ["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
