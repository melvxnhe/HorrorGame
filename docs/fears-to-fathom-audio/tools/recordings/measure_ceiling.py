#!/usr/bin/env python3
"""T17: peak-ceiling (limiter) check per recording. No game data in this file.

    python -I measure_ceiling.py [REC_ID ...]  -> prints one line per recording (copied into findings R§0)

A brick-wall limiter in the capture/upload chain leaves a pile-up of block peaks just under a fixed ceiling.
Per 20 ms block: sample peak over both channels (dBFS). Reported: max, 99.9th / 99.99th percentile, the share
of non-silent blocks within 1 dB of the max, and the share within 1 dB of the 99.99th percentile (robust to
a single overshoot). An unlimited game mix gives a long thin upper tail (max well above p99.99, few blocks
near the max); a limited one gives p99.9 close to max and a visible pile-up.
"""
import os
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402


def ceiling(rec):
    pk = []
    w = int(0.02 * mc.FS)
    for blk in sf.blocks(mc.wav(rec), blocksize=w * 3000, dtype="float32", always_2d=True):
        a = np.abs(blk).max(axis=1)
        k = len(a) // w
        pk.append(a[:k * w].reshape(k, w).max(axis=1))
    p = np.concatenate(pk)
    p = p[p > 10 ** (-60 / 20)]
    d = 20 * np.log10(p)
    mx, p999, p9999 = d.max(), np.percentile(d, 99.9), np.percentile(d, 99.99)
    # pile-up: 0.5 dB histogram of the top 12 dB; the fullest bin in the top 6 dB against the median of the
    # bins 2-5 dB under it. A limiter/clipper gives a ratio >> 1 (R-E1-a about 6); an open mix about 1 or less.
    edges = np.arange(np.floor(mx * 2) / 2 - 12, mx + 0.5, 0.5)
    h, e = np.histogram(d, bins=edges)
    top = np.flatnonzero(e[:-1] >= mx - 6)
    ib = top[np.argmax(h[top])]
    below = [h[j] for j in range(len(h)) if e[ib] - 5 <= e[j] < e[ib] - 2]
    ratio = h[ib] / max(1.0, float(np.median(below))) if below else float("nan")
    return {"rec": rec, "max": mx, "p99.9": p999, "p99.99": p9999, "near_max_1db": float(np.mean(d >= mx - 1)),
            "near_p9999_1db": float(np.mean(d >= p9999 - 1)), "n": len(d), "pile_bin": float(e[ib]),
            "pile_ratio": float(ratio)}


if __name__ == "__main__":
    recs = sys.argv[1:] or sorted(mc.recordings_log().keys())
    print("rec       max   p99.9  p99.99  share>=max-1dB  share>=p99.99-1dB  blocks  pile-up bin (dBFS)  pile-up ratio")
    for r in recs:
        c = ceiling(r)
        print(f"{c['rec']:9s} {c['max']:6.2f} {c['p99.9']:6.2f} {c['p99.99']:6.2f}   {c['near_max_1db']*1e3:7.3f}e-3"
              f"        {c['near_p9999_1db']*1e3:7.3f}e-3   {c['n']}   {c['pile_bin']:6.1f}   {c['pile_ratio']:6.1f}", flush=True)
