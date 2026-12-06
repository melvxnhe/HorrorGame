#!/usr/bin/env python3
"""audio_check_extra.py <capture dir> - render checks outside audio_check.py targets (AM1 + AM2 sets, S§11.3; AUDIO_LOG):
  AM2 feet renders (<e|n>-feet_Footsteps.csv): A-SURF (every step over a SetBuilder.Rugs rectangle used carpet clips and every other step wood, read
  from the x/z of the event log and the Rugs array in SetBuilderLayout.cs), A-UNIQ (clips played per surface = all clips of the set, 8 for Wood), A-2PC
  (feet alternate 0/1 and the step index runs on without a gap: exactly 2 steps per lateral bob cycle), step cue count; e-alarm_Props: M max and true peak.
  stem step bursts (AM2 Lead condition 2): in every <e|n>-walk_<Stem> render whose stem is not Footsteps, the step rows of its event log must not mark
  energy bursts: of the 2000 highest samples at most max(15 %, 3 x the share of time inside the windows) lie within +-30 ms of a step row (clean AM1
  stems 2 %, chance 5 %, the leaking AM2 stems 47-88 %), and the peak inside the windows is not more than 1 dB above the peak outside them.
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


def rugs():
    """The SetBuilder.Rugs rectangles (name, x0, z0, x1, z1), parsed from the source so there is one definition."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "LookLab", "Editor", "SetBuilderLayout.cs")
    out = []
    with open(src, encoding="utf-8") as fh:
        for m in re.finditer(r'new RugRect\("(\w+)",\s*new Vector3\(([-\d.]+)f,\s*([-\d.]+)f,\s*([-\d.]+)f\),\s*new Vector3\(([-\d.]+)f,\s*([-\d.]+)f,\s*([-\d.]+)f\)\)', fh.read()):
            out.append((m.group(1), float(m.group(2)), float(m.group(4)), float(m.group(5)), float(m.group(7))))
    return out


def feet(a):
    """AM2 footsteps checks on the event logs of the e-feet / n-feet renders (S§11.3 A-SURF, A-UNIQ, A-2PC)."""
    rz = rugs()
    show("SetBuilder.Rugs parsed", len(rz), len(rz) == 3, "3 rectangles")
    sets = {"Wood": 8, "Carpet": 8}
    for tod in ("e", "n"):
        p = os.path.join(a, f"{tod}-feet_Footsteps.csv")
        if not os.path.exists(p):
            continue
        st = [e for e in rows(p) if e["cue"] == "step"]
        bad = 0
        for e in st:
            x, z = float(e["x"]), float(e["z"])
            on_rug = any(x0 <= x <= x1 and z0 <= z <= z1 for _, x0, z0, x1, z1 in rz)
            want = "Carpet" if on_rug else "Wood"
            bad += e["surface"] != want
        show(f"A-SURF {tod}-feet: steps with the wrong surface (of {len(st)})", bad, bad == 0, "0 (100 %)")
        by = {}
        for e in st:
            by.setdefault(e["surface"], set()).add(e["clip"])
        n_by = {s_: sum(1 for e in st if e["surface"] == s_) for s_ in by}
        w = len(by.get("Wood", ()))
        show(f"A-UNIQ {tod}-feet: Wood clips played ({n_by.get('Wood', 0)} steps)", w, w == sets["Wood"], "all 8")
        print(f"INFO A-UNIQ {tod}-feet: " + ", ".join(f"{k} {len(v)} clips in {n_by[k]} steps" for k, v in sorted(by.items())))
        feet_ = [int(re.search(r"foot (\d)", e["note"]).group(1)) for e in st]
        idx = [int(re.search(r"idx (\d+)", e["note"]).group(1)) for e in st]
        alt = all(feet_[i] != feet_[i + 1] for i in range(len(feet_) - 1))
        gap = all(idx[i + 1] == idx[i] + 1 for i in range(len(idx) - 1))
        show(f"A-2PC {tod}-feet: feet alternate, no step index missing (2 steps per lateral cycle)", f"alternate={alt} contiguous={gap}", alt and gap, "exactly 2")
    p = os.path.join(a, "e-alarm_Props.wav")
    if os.path.exists(p):
        x, fs = sf.read(p, always_2d=True)
        t, m = am.momentary(x, fs)
        mm = float(np.nanmax(m))
        show("alarm M max (e-alarm Props stem)", round(mm, 2), abs(mm - (R_E + 22.0)) <= 3.0, f"{R_E + 22.0:.1f} +-3 (R_E + 22)")
        tp = float(am.true_peak_dbtp(x, fs))
        show("alarm true peak (A-TP)", round(tp, 2), tp <= -1.0, "<= -1.0 dBTP")


def bursts(a):
    """AM2 Lead condition 2: footsteps must not sound on the other stems (+-30 ms around each step row; the log stamp is -18..+3 ms from the first sample)."""
    for p in sorted(glob.glob(os.path.join(a, "[en]-walk_*.wav"))):
        stem = os.path.basename(p)[len("e-walk_"):-4]
        if stem == "Footsteps":
            continue
        c = p[:-4] + ".csv"
        ts = [float(e["t"]) for e in rows(c) if e["cue"] == "step"] if os.path.exists(c) else []
        name = os.path.basename(p)
        if not ts:
            print(f"INFO step bursts {name}: no step rows in its log (render without footsteps)")
            continue
        x, fs = sf.read(p, always_2d=True)
        pk = np.abs(x).max(1)
        m = np.zeros(len(pk), bool)
        for t in ts:
            m[max(0, int((t - 0.03) * fs)):int((t + 0.03) * fs) + 1] = True
        share = float(m.mean())
        top = np.argsort(pk)[-2000:]
        frac = float(m[top].mean())
        lim = max(0.15, 3 * share)
        d_pk = 20 * np.log10(max(float(pk[m].max()), 1e-9)) - 20 * np.log10(max(float(pk[~m].max()), 1e-9))
        show(f"A-BURST {name}: share of the 2000 highest samples within +-30 ms of a step ({len(ts)} steps, windows = {share * 100:.1f} % of the time)",
             f"{frac * 100:.1f} %", frac <= lim, f"<= {lim * 100:.0f} %")
        show(f"A-BURST {name}: peak in the step windows minus peak elsewhere", f"{d_pk:+.2f} dB", d_pk <= 1.0, "<= +1.0 dB")


def main(a):
    feet(a)
    bursts(a)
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
