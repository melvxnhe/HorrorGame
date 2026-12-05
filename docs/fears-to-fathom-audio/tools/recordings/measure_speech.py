#!/usr/bin/env python3
"""T17: per-second speech re-check of the recordings (the T16 voice flag also fires on tonal music and bells).

    python -I measure_speech.py run REC_ID [REC_ID ...]     -> WORK/seg/t17_speech_<rec>.csv (local, derived)
    python -I measure_speech.py calibrate                   -> threshold table (R-E1-a = no commentary,
                                                               R-E5-a facecam spans = commentary)
    python -I measure_speech.py share REC_ID A B            -> speech share of a span

Features per second (measure_common.speech_seconds): voiced_frac, f0_move, smi. No game data in this file.
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402

OUT = os.path.join(mc.WORK, "seg")


def path(rec):
    return os.path.join(OUT, f"t17_speech_{rec}.csv")


def run(rec):
    rows = mc.speech_seconds(mc.wav(rec))
    with open(path(rec), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
    print(rec, len(rows), "s", flush=True)


def load(rec):
    rows = []
    for r in csv.DictReader(open(path(rec))):
        rows.append({k: float(v) for k, v in r.items()})
    return rows


def share(rec, a, b, thr=None):
    thr = mc.SMI_THR if thr is None else thr
    rows = [r for r in load(rec) if a <= r["t_s"] < b and r["rms_db"] > -75]
    if not rows:
        return float("nan"), 0
    return float(np.mean([mc.speech_flag(r, thr) for r in rows])), len(rows)


def t16_flag(r):
    return r["voiced_frac"] >= 0.25 and r["f0_move"] >= 0.05


def calibrate():
    neg = [r for r in load("R-E1-a") if r["rms_db"] > -75]
    pos_rows = load("R-E5-a")
    pos = [r for r in pos_rows if r["rms_db"] > -75 and r["t_s"] < 4081]  # facecam commentary spans
    print("thr   R-E1-a flagged (false pos)   R-E5-a flagged (commentary spans)   [voicing+pitch-move only: "
          f"{np.mean([t16_flag(r) for r in neg]):.3f} / {np.mean([t16_flag(r) for r in pos]):.3f}]")
    for thr in (0.0, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55):
        fn = np.mean([mc.speech_flag(r, thr) for r in neg])
        tp = np.mean([mc.speech_flag(r, thr) for r in pos])
        print(f"{thr:.2f}  {fn:.3f}  {tp:.3f}")
    smi_n = np.array([r["smi"] for r in neg if t16_flag(r) and np.isfinite(r["smi"])])
    smi_p = np.array([r["smi"] for r in pos if t16_flag(r) and np.isfinite(r["smi"])])
    print("SMI among voiced+moving seconds: R-E1-a p10/p50/p90", np.percentile(smi_n, [10, 50, 90]).round(3),
          " R-E5-a", np.percentile(smi_p, [10, 50, 90]).round(3))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        for rec in sys.argv[2:]:
            run(rec)
    elif cmd == "calibrate":
        calibrate()
    elif cmd == "share":
        print(share(sys.argv[2], float(sys.argv[3]), float(sys.argv[4])))
