#!/usr/bin/env python3
"""T17: Episode 1 file-vs-recording check (F§11 arithmetic against R-E1-a / R-E1-b). No game data in this file.

    python -I measure_ep1_check.py  -> evidence/recordings/ep1_file_check.csv (+ printed summary)

What it measures (all with the decoded Ep 1 clips in WORK/clips as references):
1. Bed tracking (measure_common.track_clip, 3 s windows, lag search, NCC >= 0.9 windows only): the gain of
   each bed clip in the recording, split into its two script levels (audioControl quiet/loud). The step
   between the two levels is compared with the code (evening 0.05 -> 0.2 = +12.04 dB, night 0.02 -> 0.1 =
   +13.98 dB). The level minus 20 log10(source volume) is the recording-chain offset for 2D stereo sources.
2. One-shot gains (measure_common.event_gain) of the clip-matched events of events.csv: offset = gain vs file
   - 20 log10(volume x PlayOneShot scale) (clip_as_built.csv context named below); the 100 ms gain profile
   shows whether the gain is constant inside the event (fixed chain) or level-dependent (compressor/AGC).
3. Night vs evening footsteps (median gain of the clip-matched steps).
Volumes are typed in from evidence/files (sources.csv / clip_as_built.csv / scripts_analysis.md §2.2, §4.2);
the context per event follows segments.csv and the code (KS§4, KS§5 = scripts_analysis.md).
"""
import csv
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402

INS = "y2mate.com - INSOMNIA - Dark Hallway (Horror AmbienceScary SoundscapeDroneWhite Noise)_bGQinoTqBkI"
DB = lambda v: 20 * math.log10(v)

# (rec, clip, playback start s, span a, b, loop, {level name: source volume}, split threshold dB or None)
BEDS = [
    ("R-E1-a", INS, 18.95, 20.0, 268.0, False, {"evening quiet 0.05": 0.05, "evening loud 0.2": 0.2}, -12.0),
    ("R-E1-a", "darkScene horror ambience", 275.35, 276.0, 452.0, True, {"night quiet 0.02": 0.02, "night loud 0.1": 0.1}, -19.0),
    ("R-E1-a", "Drone Fluttering Madness", -1.75, 0.0, 18.0, True, {"menu drone 0.35": 0.35}, None),
    ("R-E1-a", "Drone Fluttering Madness", 481.99, 482.5, 491.0, True, {"menu drone 0.35 (2nd)": 0.35}, None),
    ("R-E1-a", "horror builder", 269.76, 270.0, 350.0, False, {"night builder 0.058 (blend 0.29, inside min distance)": 0.058}, None),
    ("R-E1-a", "ending music placeholder", 451.99, 452.0, 481.0, True, {"ending music 0.7": 0.7}, None),
    ("R-E1-b", "darkScene horror ambience", 1197.324, 1100.0, 1290.0, True, {"night loud 0.1": 0.1}, None),
]

# one-shots: (rec, clip, t from events.csv, as-built volume x scale, channels note, context)
SHOTS = [
    ("R-E1-a", "button hover", 8.86, 1.0, "stereo 2D", "menu hover source 1.0"),
    ("R-E1-a", "mm button click", 14.31, 1.0, "stereo 2D", "menu click source 1.0"),
    ("R-E1-a", "hmm", 110.68, 0.2, "stereo 2D", "book source, PlayOneShot 0.2"),
    ("R-E1-a", "notif", 117.55, 1.0, "stereo 2D", "notification 1.0"),
    ("R-E1-a", "notif", 302.53, 1.0, "stereo 2D", "notification 1.0 (night)"),
    ("R-E1-a", "notif", 404.93, 1.0, "stereo 2D", "notification 1.0 (night)"),
    ("R-E1-a", "eerie", 333.81, 0.7, "stereo 2D", "EERIE 0.7, crouch-look sting"),
    ("R-E1-a", "small jumpscare", 337.80, 0.353, "stereo 2D", "HORROR BUILT 0.353, mic-stare sting"),
    ("R-E1-a", "eerie", 509.48, 0.7, "stereo 2D", "EERIE 0.7 (second run)"),
    ("R-E1-a", "jumpScare1", 520.02, 1.0, "stereo 2D", "exit-door cube 1.0 (first 2 s: glitch clip overlaps later)"),
    ("R-E1-a", "glass shatter", 374.92, 0.296, "mono 3D", "Glass Shatter 0.296, min 2.37 m (distance unknown)"),
    ("R-E1-a", "doorbell", 398.94, 1.0, "mono 3D", "Door Bell 1.0, min 2.5 m (distance unknown)"),
    ("R-E1-a", "doorbell", 416.94, 1.0, "mono 3D", "Door Bell 1.0, min 2.5 m"),
    ("R-E1-a", "drinking water 1", 285.72, 1.0, "stereo 3D 0.91-1.0", "bottle 1.0 (held, ~0.5 m)"),
    ("R-E1-b", "button hover", 31.24, 1.0, "stereo 2D", "menu hover source 1.0"),
    ("R-E1-b", "mm button click", 49.05, 1.0, "stereo 2D", "menu click source 1.0"),
    ("R-E1-b", "notif", 988.95, 1.0, "stereo 2D", "notification 1.0"),
    ("R-E1-b", "notif", 1215.79, 1.0, "stereo 2D", "notification 1.0"),
    ("R-E1-b", "eerie", 1221.52, 0.7, "stereo 2D", "EERIE 0.7, crouch-look sting"),
]


def step_gains(rec, lo, hi):
    """Median gain of clip-matched steps (T16 match table, NCC >= 0.9) in [lo, hi) s."""
    p = os.path.join(mc.WORK, "seg", f"match_{rec}.csv")
    g = [float(r["gain_vs_file_db"]) for r in csv.DictReader(open(p))
         if (r["clip"].startswith("WOOD") or r["clip"].startswith("Carpet")) and float(r["score"]) >= 0.9
         and lo <= float(r["t_s"]) < hi]
    return (float(np.median(g)), float(np.std(g)), len(g)) if g else (float("nan"), float("nan"), 0)


def main():
    rows = []
    print("== beds ==")
    for rec, clip, t0, a, b, loop, levels, split in BEDS:
        tr = [r for r in mc.track_clip(rec, clip, t0, a, b, win=3.0, loop=loop) if r[1] >= 0.9]
        g = np.array([r[3] for r in tr])
        names = list(levels.keys())
        groups = {names[0]: g} if split is None else {names[0]: g[g < split], names[1]: g[g >= split]}
        meds = {}
        for nm, gg in groups.items():
            vol = levels[nm]
            med = float(np.median(gg)) if len(gg) else float("nan")
            meds[nm] = med
            sd = float(np.std(gg)) if len(gg) else float("nan")
            print(f"{rec} {clip[:28]:28s} {nm:45s} n={len(gg):3d} gain {med:7.2f} sd {sd:.2f}  offset {med - DB(vol):+.2f}")
            rows.append({"rec_id": rec, "item": f"bed {nm}", "clip": clip[:40], "t_s": f"{a:.0f}-{b:.0f}",
                         "n": len(gg), "ncc_min": 0.9, "gain_vs_file_db": med, "gain_sd_db": sd,
                         "file_volume": vol, "file_gain_db": DB(vol), "chain_offset_db": med - DB(vol),
                         "file_prediction": "", "recording_value": "", "verdict": "", "note": "2D stereo bed"})
        if split is not None and all(np.isfinite(list(meds.values()))):
            step = meds[names[1]] - meds[names[0]]
            code = DB(levels[names[1]] / levels[names[0]])
            print(f"   step {step:+.2f} dB (code {code:+.2f})")
            rows.append({"rec_id": rec, "item": f"bed step {names[0].split()[0]}", "clip": clip[:40],
                         "t_s": f"{a:.0f}-{b:.0f}", "n": len(g), "ncc_min": 0.9, "gain_vs_file_db": "",
                         "gain_sd_db": "", "file_volume": "", "file_gain_db": "", "chain_offset_db": "",
                         "file_prediction": f"{code:+.2f}", "recording_value": f"{step:+.2f}",
                         "verdict": "match" if abs(step - code) <= 0.5 else "differs", "note": "quiet -> loud"})
    print("== one-shots ==")
    for rec, clip, t, vol, ch, ctx in SHOTS:
        r = mc.event_gain(rec, clip, t, dur=2.0 if clip == "jumpScare1" else None)
        off = r["gain_db"] - DB(vol)
        print(f"{rec} {clip:18s} t {r['t']:.2f} ncc {r['ncc']:.3f} gain {r['gain_db']:7.2f} profile med "
              f"{r['profile_med_db']:7.2f} range {r['profile_range_db']:.2f} (n {r['profile_n']})  offset {off:+.2f}  [{ch}; {ctx}]")
        rows.append({"rec_id": rec, "item": f"one-shot {clip}", "clip": clip, "t_s": f"{r['t']:.2f}", "n": 1,
                     "ncc_min": f"{r['ncc']:.3f}", "gain_vs_file_db": r["gain_db"],
                     "gain_sd_db": r["profile_range_db"], "file_volume": vol, "file_gain_db": DB(vol),
                     "chain_offset_db": off, "file_prediction": "", "recording_value": "", "verdict": "",
                     "note": f"{ch}; {ctx}; gain_sd_db column = range of the 100 ms gain profile (n {r['profile_n']})"})
    print("== steps ==")
    for rec, ev, nt in (("R-E1-a", (95, 269.77), (269.77, 549)), ("R-E1-b", (95, 810), (810, 1290))):
        e, n_ = step_gains(rec, *ev), step_gains(rec, *nt)
        d = n_[0] - e[0]
        print(f"{rec} evening {e[0]:.2f} (sd {e[1]:.2f}, n {e[2]})  night {n_[0]:.2f} (sd {n_[1]:.2f}, n {n_[2]})  diff {d:+.2f} (code {DB(0.272/0.9):+.2f})")
        for nm, v in (("evening", e), ("night", n_)):
            vol = 0.9 if nm == "evening" else 0.272
            rows.append({"rec_id": rec, "item": f"steps {nm}", "clip": "WOOD/Carpet (10 clips)",
                         "t_s": f"{(ev if nm == 'evening' else nt)[0]:.0f}-{(ev if nm == 'evening' else nt)[1]:.0f}",
                         "n": v[2], "ncc_min": 0.9, "gain_vs_file_db": v[0], "gain_sd_db": v[1], "file_volume": vol,
                         "file_gain_db": DB(vol), "chain_offset_db": v[0] - DB(vol), "file_prediction": "",
                         "recording_value": "", "verdict": "", "note": "mono 2D (player source 1.0 x Volume/10)"})
        rows.append({"rec_id": rec, "item": "steps night - evening", "clip": "", "t_s": "", "n": e[2] + n_[2],
                     "ncc_min": 0.9, "gain_vs_file_db": "", "gain_sd_db": "", "file_volume": "", "file_gain_db": "",
                     "chain_offset_db": "", "file_prediction": f"{DB(0.272 / 0.9):+.2f}", "recording_value": f"{d:+.2f}",
                     "verdict": "match" if abs(d - DB(0.272 / 0.9)) <= 0.5 else "differs", "note": "PlayOneShot scale 0.272 vs 0.9"})
    keys = ["rec_id", "item", "clip", "t_s", "n", "ncc_min", "gain_vs_file_db", "gain_sd_db", "file_volume",
            "file_gain_db", "chain_offset_db", "file_prediction", "recording_value", "verdict", "note"]
    dst = os.path.join(mc.RECEV, "ep1_file_check.csv")
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.2f}" if isinstance(v, float) else v) for k, v in r.items()})
    print(dst, len(rows))


if __name__ == "__main__":
    main()
