#!/usr/bin/env python3
"""audio_check_extra.py <capture dir> - render checks outside audio_check.py targets (AM1 set, S§11.3; AUDIO_LOG):
  cars: ST max of the e-cars Positional stem from 3 s = R_E +- 3 (S§4.4); rig switch durations from the e-rig event log = 2.5 s +- 2 frames
  (DECISIONS A5); A-LIST: every render report that has an "FTF-CHECK A-LIST" line must say PASS (S§11.3, DECISIONS A19).
Exit 1 on a FAIL."""
import csv
import glob
import os
import re
import sys

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "fears-to-fathom-audio", "tools"))
import audiometrics as am  # noqa: E402

R_E = -31.1
fails = 0


def show(label, val, ok, target):
    global fails
    fails += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'} {label}: {val} (target {target})")


def rows(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main(a):
    p = os.path.join(a, "e-cars_Positional")
    if os.path.exists(p + ".wav"):
        x, fs = sf.read(p + ".wav", always_2d=True)
        t, v = am.short_term(x, fs)
        m = (t >= 3) & np.isfinite(v)
        mx = float(v[m].max())
        show("cars ST max (e-cars Positional stem)", round(mx, 2), abs(mx - R_E) <= 3, f"{R_E} +-3")
        print("INFO cars logged:", sum(1 for e in rows(p + ".csv") if re.search("car", e["cue"], re.I)))
    for c in sorted(glob.glob(os.path.join(a, "e-rig*.csv"))):
        if os.path.basename(c).startswith("e-rigs"):
            continue
        for e in rows(c):
            mt = re.search(r"done after ([0-9.]+)", e["note"])
            if mt:
                d = float(mt.group(1))
                show(f"rig switch duration @{float(e['t']):.2f}s ({os.path.basename(c)})", d, abs(d - 2.5) <= 0.04, "2.5 +- 2 frames")
    for r in sorted(glob.glob(os.path.join(a, "*.txt"))):
        with open(r, encoding="utf-8") as fh:
            for line in fh:
                if "FTF-CHECK A-LIST" in line:
                    show(f"A-LIST {os.path.basename(r)}", line.split("over")[1].split(",")[0].strip(), line.rstrip().endswith("PASS"), "PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "Captures/audio/am1"))
