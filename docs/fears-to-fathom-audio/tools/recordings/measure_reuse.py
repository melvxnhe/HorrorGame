#!/usr/bin/env python3
"""T17: cross-episode reuse check of Ep 1 clips (jumpScare1 and others) -> evidence/recordings/reuse.csv.
No game data in this file; the clips are read from WORK/clips (local only).

    python -I measure_reuse.py

For each (recording, clip, time) the script reports
* ncc: best normalised cross-correlation of the clip (first `dur` s, mono, 100-8000 Hz) within +-0.5 s,
* null_p99 / null_max: the same NCC at 200 random times of the same recording (seeded): what chance gives,
* profile: median and range of the 100 ms gain profile over windows with NCC > 0.9 (a constant gain over the
  event means the same waveform played back through a fixed gain; a codec alone keeps NCC high but not 1),
* spec_corr: Pearson correlation of the 1/3-octave levels (50 Hz - 12.5 kHz, under the 14 kHz codec cutoff)
  of the recording over the event span against the clip, and the same against the null times (spec_null_p99),
* rel_db: gain vs file (least squares), only comparable inside one recording.
A reuse is CONFIRMED when ncc > null_p99 and either ncc >= 0.95, or (clip >= 0.5 s) ncc >= 0.8 with >= 5
profile windows (a mostly silent clip gives too few windows; then only ncc >= 0.95 counts).
"""
import csv
import math
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402

FS = mc.FS
# (rec, clip, t guess, dur s, what)
ITEMS = [
    ("R-E1-a", "jumpScare1", 520.02, 2.0, "Ep 1 exit door (reference, file-known)"),
    ("R-E2-a", "jumpScare1", 2012.35, 2.0, "Ep 2 ending figure"),
    ("R-E3-a", "jumpScare1", 2372.65, 2.0, "Ep 3 scare"),
    ("R-E4-a", "jumpScare1", 3688.83, 2.0, "Ep 4 scare"),
    # UI one-shots found by the T16 match tables (best match per recording)
    ("R-E2-a", "button hover", 15.7, None, "Ep 2 main menu"),
    ("R-E3-a", "button hover", 14.8, None, "Ep 3 main menu"),
    ("R-E4-a", "button hover", 12.8, None, "Ep 4 main menu"),
    ("R-E2-a", "mm button click", 1986.33, None, "Ep 2 menu click"),
    ("R-E3-a", "mm button click", 15.64, None, "Ep 3 menu click"),
    ("R-E4-a", "mm button click", 21.5, None, "Ep 4 menu click"),
    ("R-E2-a", "notif", 284.74, None, "Ep 2 phone notification"),
    ("R-E3-a", "notif", 1933.52, None, "Ep 3 phone notification"),
    ("R-E4-a", "notif", 1801.94, None, "Ep 4 phone notification"),
]
FC = 1000.0 * 2.0 ** (np.arange(-13, 12) / 3.0)  # 50 Hz .. 12.7 kHz


def third_oct(x):
    f, p = signal.welch(x, FS, nperseg=4096)
    out = []
    for fc in FC:
        m = (f >= fc * 2 ** (-1 / 6)) & (f < fc * 2 ** (1 / 6))
        out.append(10 * math.log10(p[m].sum() + 1e-20))
    return np.array(out)


def ncc_at(rec, clip_m, t, search=0.5, band=(100.0, 8000.0)):
    sos = signal.butter(4, band, "bandpass", fs=FS, output="sos")
    x = mc.read(rec, max(0.0, t - search), t + search + len(clip_m) / FS).mean(axis=1)
    if len(x) < len(clip_m) + 10:
        return float("nan")
    xb, cb = signal.sosfilt(sos, x), signal.sosfilt(sos, clip_m)
    n = len(cb)
    cc = signal.fftconvolve(xb, cb[::-1], mode="valid")
    e2 = np.cumsum(np.concatenate([[0.0], xb ** 2]))
    ee = e2[n:] - e2[:-n]
    ok = ee > 1e-8 * float(cb @ cb)  # skip (near-)digital silence, where the NCC is undefined
    return float(np.max(cc[ok] / np.sqrt(ee[ok] * float(cb @ cb)))) if ok.any() else float("nan")


def main():
    rows = []
    rng = np.random.default_rng(17)
    for rec, clip, t, dur, what in ITEMS:
        c = mc._clip48(clip).mean(axis=1)
        if dur is None:
            dur = len(c) / FS
        c = c[:int(dur * FS)]
        g = mc.event_gain(rec, clip, t, dur=dur)
        info = mc.recordings_log().get(rec, {})
        total = float(info.get("duration_s") or 0) or 600.0
        nulls, snull = [], []
        spec_c = third_oct(c)
        for tt in rng.uniform(5.0, total - 10.0, 200):
            if abs(tt - g["t"]) < 10:
                continue
            nulls.append(ncc_at(rec, c, tt))
            y = mc.read(rec, tt, tt + dur).mean(axis=1)
            if np.std(y) > 1e-6:
                snull.append(float(np.corrcoef(third_oct(y), spec_c)[0, 1]))
        nulls = np.array([v for v in nulls if np.isfinite(v)])
        y = mc.read(rec, g["t"], g["t"] + dur).mean(axis=1)
        sc = float(np.corrcoef(third_oct(y), spec_c)[0, 1])
        # long clips: the 100 ms gain profile must exist (>= 5 windows); short UI clips (< 0.5 s) have too few
        # windows, there NCC >= 0.95 is required instead. Null: p99 (a menu with many clicks can hit a real click)
        if dur >= 0.5:
            conf = g["ncc"] > float(np.percentile(nulls, 99)) and (
                (g["ncc"] >= 0.8 and g["profile_n"] >= 5) or g["ncc"] >= 0.95)
        else:
            conf = g["ncc"] >= 0.95 and g["ncc"] > float(np.percentile(nulls, 99))
        row = {"rec_id": rec, "clip": clip, "what": what, "t_s": g["t"], "ncc": g["ncc"],
               "null_p99": float(np.percentile(nulls, 99)), "null_max": float(nulls.max()), "n_null": len(nulls),
               "profile_med_db": g["profile_med_db"], "profile_range_db": g["profile_range_db"],
               "profile_n": g["profile_n"], "rel_db": g["gain_db"], "spec_corr": sc,
               "spec_null_p99": float(np.nanpercentile(snull, 99)), "verdict": "reuse confirmed" if conf else "not confirmed"}
        rows.append(row)
        print(" ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in row.items()), flush=True)
    dst = os.path.join(mc.RECEV, "reuse.csv")
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.3f}" if isinstance(v, float) else v) for k, v in r.items()})
    print(dst, len(rows))


if __name__ == "__main__":
    main()
