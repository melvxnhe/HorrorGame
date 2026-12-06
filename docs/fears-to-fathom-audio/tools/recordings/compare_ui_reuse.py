#!/usr/bin/env python3
"""T18: search Ep 5 and Ep 6 recordings (and the R-E1-a control) for the Ep 1 UI/phone/scare one-shots
that T17 found reused in Ep 2-4 (reuse.csv). No game data in this file; clips stay in WORK/clips.

    python -I compare_ui_reuse.py   -> evidence/recordings/episode_ui_reuse.csv

Method: mono, band-pass 100-7000 Hz, 16 kHz; the whole clip (max 2 s from its loudest onset) is slid over the
whole recording with a sliding-energy NCC (compare_bed_reuse.ncc_max logic at 16 kHz); null = the time-reversed
clip slid the same way. Reused when best >= 0.8 and best - null >= 0.3. R-E5-a/b carry commentary: a miss there
is weak evidence; a hit is not. Nobody listened.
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
FS2 = 16000
VERSION = "compare_ui_reuse 1.0 (2026-12-06)"
CLIPS = ["notif", "button hover", "mm button click", "jumpScare1"]
RECS = ["R-E1-a", "R-E5-a", "R-E5-b", "R-E6-a1", "R-E6-a2", "R-E6-a3", "R-E6-a4", "R-E6-a5"]
SOS = signal.butter(4, [100, 7000], "bandpass", fs=FS, output="sos")


def prep(x, fs=FS):
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        x = x.mean(axis=1)
    if fs != FS:
        x = signal.resample_poly(x, FS, fs)
    return signal.resample_poly(signal.sosfiltfilt(SOS, x), 1, FS // FS2)


def load_rec(rec):
    out = []
    with sf.SoundFile(mc.wav(rec)) as f:
        while True:
            blk = f.read(FS * 120, dtype="float64", always_2d=True)
            if len(blk) == 0:
                break
            out.append(prep(blk))
    return np.concatenate(out)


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


def clip_ref(name):
    x, fs = sf.read(os.path.join(mc.CLIPS, name + ".wav"), always_2d=True)
    c = prep(x, fs)
    env = np.abs(c)
    i0 = max(0, int(np.argmax(env > env.max() * 0.1)) - int(0.01 * FS2))
    return c[i0:i0 + int(2.0 * FS2)]


def main():
    refs = {k: clip_ref(k) for k in CLIPS}
    rows = []
    for rec in RECS:
        x = load_rec(rec)
        for k, r in refs.items():
            best, t = ncc_max(x, r)
            null, _ = ncc_max(x, r[::-1])
            rows.append({"rec_id": rec, "clip": k, "ref_s": round(len(r) / FS2, 2), "best_ncc": round(best, 3),
                         "best_t_s": round(t, 2), "null_reversed": round(null, 3),
                         "verdict": "reused" if best >= 0.8 and best - null >= 0.3 else "not found",
                         "version": VERSION})
            print(rows[-1], flush=True)
    out = os.path.join(mc.RECEV, "episode_ui_reuse.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", out, file=sys.stderr)


if __name__ == "__main__":
    main()
