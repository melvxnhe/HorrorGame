#!/usr/bin/env python3
"""T18: do the Ep 1 beds and music (menu drone, evening bed, night bed, ending music) recur in Ep 2-4?
No game data in this file; clips are read from WORK/clips, recordings from WORK/recordings (local only).

    python -I compare_bed_reuse.py   -> evidence/recordings/episode_bed_reuse.csv

Method: recording and clip are summed to mono, band-passed 40-1800 Hz, decimated to 4 kHz. Several 4 s excerpts of
the clip (taken where the clip is within 10 dB of its loudest 4 s) are slid over the whole recording; the score is
the normalised cross-correlation with a sliding-energy denominator (cumulative sums), max over all lags. Null: the
same excerpt time-reversed (identical spectrum and level statistics, no true match) slid the same way. A clip is
called reused when the best forward score >= 0.8 and exceeds the best reversed score by >= 0.3 (tonal drones give
reversed scores up to 0.6, so a ratio rule fails even on the R-E1-a control), with the hit time stated.
Second pass (menu spans only): 12 excerpts spaced evenly through the menu drone; reused when >= 2 excerpts score
>= 0.8 at lags that advance like the clip (spacing within 0.5 s), or one excerpt scores >= 0.95.
R-E1-a is the positive control (the ending-music control fails: that test is inconclusive). Nobody listened.
"""
import csv
import os
import sys

import numpy as np
import soundfile as sf
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402

FS = mc.FS
DEC = 12  # 48 kHz -> 4 kHz
FS2 = FS // DEC
EXC_S = 4.0
N_EXC = 4
VERSION = "compare_bed_reuse 1.0 (2026-12-06)"
CLIPS = {
    "menu drone": "Drone Fluttering Madness.wav",
    "ending music": "ending music placeholder.wav",
    "evening bed (INSOMNIA)": [f for f in os.listdir(mc.CLIPS) if f.startswith("y2mate.com - INSOMNIA")][0]
    if os.path.isdir(mc.CLIPS) else "",
    "night bed (darkScene)": "darkScene horror ambience.wav",
}
RECS = ["R-E1-a", "R-E2-a", "R-E3-a", "R-E4-a", "R-E6-a1", "R-E6-a2", "R-E6-a3", "R-E6-a4", "R-E6-a5"]
SOS = signal.butter(4, [40, 1800], "bandpass", fs=FS, output="sos")


def prep(x, fs=FS):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        x = x.mean(axis=1)
    if fs != FS:
        x = signal.resample_poly(x, FS, fs)
    x = signal.sosfiltfilt(SOS, x)
    return signal.resample_poly(x, 1, DEC)


def load_rec(rec):
    out = []
    with sf.SoundFile(mc.wav(rec)) as f:
        while True:
            blk = f.read(FS * 120, dtype="float64", always_2d=True)
            if len(blk) == 0:
                break
            out.append(prep(blk))
    return np.concatenate(out)


def excerpts(c):
    n = int(EXC_S * FS2)
    if len(c) < n:
        return [c]
    e = np.array([np.sum(c[i:i + n] ** 2) for i in range(0, len(c) - n, n // 2)])
    starts = [i * (n // 2) for i in np.argsort(e)[::-1] if e[i] > e.max() * 0.1]
    pick = sorted(starts[:: max(1, len(starts) // N_EXC)][:N_EXC])
    return [c[s:s + n] for s in pick]


def ncc_max(x, ref):
    ref = ref - ref.mean()
    ref = ref / (np.linalg.norm(ref) + 1e-20)
    num = signal.fftconvolve(x, ref[::-1], mode="valid")
    cs = np.concatenate([[0.0], np.cumsum(x * x)])
    n = len(ref)
    en = np.sqrt(np.maximum(cs[n:] - cs[:-n], 1e-20))
    s = num / en
    s[en < np.sqrt(n) * 1e-5] = 0.0
    i = int(np.argmax(s))
    return float(s[i]), i / FS2


MENU_SPANS = {"R-E1-a": [(0, 19)], "R-E2-a": [(0, 40)], "R-E3-a": [(0, 20), (2255, 2280)], "R-E4-a": [(0, 30)]}


def menu_pass():
    x, fs = sf.read(os.path.join(mc.CLIPS, CLIPS["menu drone"]), always_2d=True)
    cl = prep(x, fs)
    n = int(EXC_S * FS2)
    step = int(len(cl) / 12)
    exc = [(s / FS2, cl[s:s + n]) for s in range(0, len(cl) - n, step)]
    rows = []
    for rec, spans in MENU_SPANS.items():
        for a, b in spans:
            y = prep(mc.read(rec, a, b))
            fw = [(t_clip, *ncc_max(y, e)) for t_clip, e in exc]
            null = max(ncc_max(y, e[::-1])[0] for _, e in exc)
            hits = [(tc, v, a + t) for tc, v, t in fw if v >= 0.8]
            consistent = any(abs((h2[2] - h1[2]) - (h2[0] - h1[0])) <= 0.5 for h1, h2 in zip(hits, hits[1:]))
            best = max(fw, key=lambda r: r[1])
            reused = (len(hits) >= 2 and consistent) or best[1] >= 0.95
            rows.append({"rec_id": rec, "pass": f"menu span {a}-{b} s", "clip": "menu drone",
                         "n_excerpts": len(exc), "best_ncc": round(best[1], 3), "best_t_s": round(a + best[2], 1),
                         "n_exc_ge_0p8": len(hits), "null_reversed_max": round(null, 3),
                         "verdict": "reused" if reused else "not found", "version": VERSION})
            print(rows[-1], flush=True)
    return rows


def main():
    clips = {}
    for k, fn in CLIPS.items():
        x, fs = sf.read(os.path.join(mc.CLIPS, fn), always_2d=True)
        clips[k] = excerpts(prep(x, fs))
    rows = []
    for rec in RECS:
        x = load_rec(rec)
        for k, exc in clips.items():
            fw, rv = [], []
            for e in exc:
                fw.append(ncc_max(x, e))
                rv.append(ncc_max(x, e[::-1])[0])
            best = max(fw, key=lambda t: t[0])
            null = max(rv)
            reused = best[0] >= 0.8 and best[0] - null >= 0.3
            rows.append({"rec_id": rec, "pass": "whole recording", "clip": k, "n_excerpts": len(exc), "best_ncc": round(best[0], 3),
                         "best_t_s": round(best[1], 1), "n_exc_ge_0p8": sum(1 for v, _ in fw if v >= 0.8),
                         "null_reversed_max": round(null, 3), "verdict": "reused" if reused else "not found",
                         "version": VERSION})
            print(rows[-1], flush=True)
    rows += menu_pass()
    out = os.path.join(mc.RECEV, "episode_bed_reuse.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", out, file=sys.stderr)


if __name__ == "__main__":
    main()
