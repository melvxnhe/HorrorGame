#!/usr/bin/env python3
"""Compares two capture folders picture by picture (same relative names): how many pixels differ, and by how much.

  python3 Tools/unity/picture_diff.py <folder A> <folder B> [--max-pixels N] [--min-step S] [--out <dir>]

A pixel differs when one of its channels differs by at least --min-step (default 1 of 255). Exit code 0 = no picture has more than
--max-pixels (default 0) differing pixels, 1 = some do or a picture is missing on one side, 2 = nothing to compare. --out writes a mask
(white = differs) for every picture that fails. Used for changes that must not be visible: occlusion culling (FR-85), flat shadows (FR-84).
"""
import argparse, os, sys
import numpy as np
from PIL import Image


def pictures(root):
    return sorted(os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs if f.endswith(".png"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("a"); ap.add_argument("b")
    ap.add_argument("--max-pixels", type=int, default=0)
    ap.add_argument("--min-step", type=int, default=1)
    ap.add_argument("--out")
    o = ap.parse_args()
    a, b = pictures(o.a), pictures(o.b)
    both = [p for p in a if p in set(b)]
    if not both:
        print("PICTURE-DIFF nothing to compare: %d and %d pictures, no common name" % (len(a), len(b)))
        return 2
    bad = 0
    for p in both:
        x, y = (np.asarray(Image.open(os.path.join(r, p)).convert("RGB"), dtype=np.int16) for r in (o.a, o.b))
        if x.shape != y.shape:
            print("FAIL %s: sizes %s and %s" % (p, x.shape[:2], y.shape[:2])); bad += 1
            continue
        d = np.abs(x - y).max(axis=2)
        n = int((d >= o.min_step).sum())
        ok = n <= o.max_pixels
        bad += not ok
        print("%s %s: %d pixels differ (%.3f %%), largest step %d" % ("PASS" if ok else "FAIL", p, n, 100.0 * n / d.size, d.max()))
        if o.out and not ok:
            os.makedirs(o.out, exist_ok=True)
            Image.fromarray(((d >= o.min_step) * 255).astype(np.uint8)).save(os.path.join(o.out, p.replace(os.sep, "__")))
    only = sorted(set(a) ^ set(b))
    for p in only:
        print("FAIL %s: only in one folder" % p)
    print("PICTURE-DIFF %d compared, %d FAIL, %d without a partner" % (len(both), bad, len(only)))
    return 1 if bad or only else 0


if __name__ == "__main__":
    sys.exit(main())
