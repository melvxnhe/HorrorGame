#!/usr/bin/env python3
"""Compares two results of the render census (Game.RenderCensus) or prints one.

  python3 Tools/game/render_census.py <new.json>                         table: mean, median and worst view of every counter
  python3 Tools/game/render_census.py <new.json> <base.json> [--tol 10]  the same next to the baseline; FAIL when a mean or the worst view
                                                                         grew by more than --tol per cent (default 10; 0 = must not grow)
Exit code 0 = fine, 1 = grew too much, 2 = not comparable (other scene, quality or views; no counters).
"""
import argparse, json, statistics, sys

COUNTERS = ["drawCalls", "batches", "setPass", "triangles", "shadowCasters", "rtBytes", "visibleRenderers"]
TIMES = ["frameMs", "gpuMs"]                # depend on the machine: shown, never judged


def load(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    d["by"] = {v["view"]: v for v in d["views"]}
    return d


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("new"); ap.add_argument("base", nargs="?")
    ap.add_argument("--tol", type=float, default=10.0)
    o = ap.parse_args()
    n = load(o.new); b = load(o.base) if o.base else None
    print("RENDER-CENSUS %s %s, %s, %s, quality %s, %d views" % (n["scene"], n["build"], n["device"], n["screen"], n["quality"], len(n["views"])))
    if any(v["drawCalls"] < 0 for v in n["views"]):
        print("RENDER-CENSUS FAIL no counters: the player must be a development build with a graphics device")
        return 2
    if b:
        print("  baseline %s, %s, %s" % (b["build"], b["device"], b["screen"]))
        diff = [k for k in ("scene", "quality", "screen") if n[k] != b[k]] + (["views"] if set(n["by"]) != set(b["by"]) else [])
        if diff:
            print("RENDER-CENSUS FAIL not comparable, different: " + ", ".join(diff))
            return 2
    bad = 0
    print("  %-14s %14s %14s %14s  %s" % ("", "mean", "median", "worst", "worst view"))
    for k in COUNTERS + TIMES:
        rows = [(v[k], v["view"]) for v in n["views"] if v.get(k) is not None]
        if not rows:
            continue
        vals = [r[0] for r in rows]
        mean, worst = statistics.fmean(vals), max(rows)
        print("  %-14s %14.1f %14.1f %14.1f  %s" % (k, mean, statistics.median(vals), worst[0], worst[1]))
        if not b:
            continue
        old = [v[k] for v in b["views"] if v.get(k) is not None]
        if not old:
            continue
        for what, new_v, old_v in (("mean", mean, statistics.fmean(old)), ("worst", worst[0], max(old))):
            pct = 100.0 * (new_v - old_v) / old_v if old_v else (100.0 if new_v else 0.0)
            fail = k in COUNTERS and pct > o.tol + 1e-9
            bad += fail
            print("    %s %-6s %14.1f -> %.1f (%+.1f %%)" % ("FAIL" if fail else "    ", what, old_v, new_v, pct))
    if n.get("exceptions"):
        print("  %d exceptions were logged during the run" % n["exceptions"])
    print("RENDER-CENSUS %s" % ("FAIL %d counters grew by more than %g %%" % (bad, o.tol) if bad else "PASS" if b else "(no baseline to compare with)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
