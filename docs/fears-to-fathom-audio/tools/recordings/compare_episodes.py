#!/usr/bin/env python3
"""T18: per-episode comparison tables from the T16/T17 evidence (no game data in this file).

    python -I compare_episodes.py            -> evidence/recordings/episode_comparison.csv (+ printout)

Reads (repo): evidence/recordings/{measurements,segments,scares,footsteps}.csv
Reads (local, derived, not committed): WORK/seg/t17_speech_<rec>.csv (per-second speech features of T17,
measure_common.speech_seconds; columns t_s, voiced_frac, f0_move, smi, rms_db).

Rows written (one per episode x metric x group):
  bed      : clean bed segments (usable_for=bed, speech_share<0.1, not menu) grouped by environment class
             (vehicle / indoor / outdoor / card = black text cards) -> n, median of lufs_i_rel_rec, centroid_hz,
             stereo_corr, side_mid_db, lra_lu, band_db_bass - band_db_mid.
  voice    : speech-likeness in spans labelled as dialogue/radio/video (T16 labels) vs the clean bed spans of the
             same recording: share of seconds (rms > -75 dBFS) with the T17 speech flag (voiced + pitch moving +
             syllabic modulation >= 0.35) and with the looser T16 flag (voiced + pitch moving).
  scares   : count, per 10 min, median ratio, median rise, quiet-before >= 0.5 s count (from scares.csv, stings only).
  steps    : onset-auto run medians (unverified) and clip-matched surfaces (footsteps.csv).
Labels are assigned in episode_comparison.md, not here. Nobody listened.
"""
import csv
import math
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RECEV = os.path.join(HERE, "..", "..", "evidence", "recordings")
WORK = os.environ.get("FTF_WORK", "/home/user/ftf_audio_work")
VERSION = "compare_episodes 1.0 (2026-12-06)"

A_RECS = {"1": ["R-E1-a"], "2": ["R-E2-a"], "3": ["R-E3-a"], "4": ["R-E4-a"], "5": ["R-E5-a"],
          "6": ["R-E6-a1", "R-E6-a2", "R-E6-a3", "R-E6-a4", "R-E6-a5"]}
DIALOGUE_KEYS = ("dialog", "npc", "clerk", "hitchhiker", "stranger", "radio", "training video", "video player",
                 "subtitled")


def fnum(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else float("nan")
    except (TypeError, ValueError):
        return float("nan")


def med(vals):
    v = [x for x in vals if math.isfinite(x)]
    return round(st.median(v), 2) if v else ""


def env_class(loc: str, state: str) -> str:
    l = loc.lower()
    if "car interior" in l or state == "drive" or "bridge and forest road" in l:
        return "vehicle"
    if "text card" in l or "title card" in l or "subtitle card" in l:
        return "card"
    if "room" in l or "motel" in l or "house" in l or "hallway" in l:
        return "indoor"
    if any(k in l for k in ("forest", "street", "yard", "outside", "walking back", "walking to", "balcony",
                            "generator")):
        return "outdoor"
    return "indoor"


def read_csv(name):
    return list(csv.DictReader(open(os.path.join(RECEV, name))))


def bed_rows(meas):
    out = []
    groups = {}
    for r in meas:
        if r["usable_for"] != "bed" or r["state"] == "menu" or not fnum(r["speech_share"]) < 0.1:
            continue
        if r["rec_id"] not in sum(A_RECS.values(), []):
            continue  # -b takes: scene order unresolved
        c = env_class(r["location"], r["state"])
        groups.setdefault((r["episode"], c), []).append(r)
    for (ep, c), rs in sorted(groups.items()):
        out.append({"episode": ep, "metric": "bed", "group": c, "n": len(rs),
                    "dur_s": round(sum(fnum(r["duration_s"]) for r in rs), 0),
                    "rel_lufs_med": med([fnum(r["lufs_i_rel_rec"]) for r in rs]),
                    "rel_lufs_min": round(min(fnum(r["lufs_i_rel_rec"]) for r in rs), 1),
                    "rel_lufs_max": round(max(fnum(r["lufs_i_rel_rec"]) for r in rs), 1),
                    "centroid_hz_med": med([fnum(r["centroid_hz"]) for r in rs]),
                    "corr_med": med([fnum(r["stereo_corr"]) for r in rs]),
                    "side_mid_db_med": med([fnum(r["side_mid_db"]) for r in rs]),
                    "lra_lu_med": med([fnum(r["lra_lu"]) for r in rs]),
                    "bass_minus_mid_db_med": med([fnum(r["band_db_bass"]) - fnum(r["band_db_mid"]) for r in rs]),
                    "note": ""})
    return out


def speech_file(rec):
    p = os.path.join(WORK, "seg", f"t17_speech_{rec}.csv")
    if not os.path.exists(p):
        return None
    return [{k: fnum(v) for k, v in r.items()} for r in csv.DictReader(open(p))]


def span_share(sp, spans):
    sec = [r for r in sp if r["rms_db"] > -75 and any(a <= r["t_s"] < b for a, b in spans)]
    if not sec:
        return "", "", 0
    smi_ok = [r for r in sec if r["voiced_frac"] >= 0.25 and r["f0_move"] >= 0.05 and r["smi"] >= 0.35]
    t16 = [r for r in sec if r["voiced_frac"] >= 0.25 and r["f0_move"] >= 0.05]
    return round(len(smi_ok) / len(sec), 3), round(len(t16) / len(sec), 3), len(sec)


def voice_rows(meas):
    out = []
    for ep, recs in A_RECS.items():
        dial, ctrl, cen_d, cen_c = [], [], [], []
        per_rec = {}
        for rec in recs:
            sp = speech_file(rec)
            if sp is None:
                continue
            d_sp, c_sp = [], []
            for r in meas:
                if r["rec_id"] != rec or r["state"] == "menu":
                    continue
                a, b = fnum(r["start_s"]), fnum(r["end_s"])
                loc = r["location"].lower()
                if any(k in loc for k in DIALOGUE_KEYS):
                    d_sp.append((a, b))
                    cen_d.append(fnum(r["centroid_hz"]))
                elif r["usable_for"] == "bed":
                    c_sp.append((a, b))
                    cen_c.append(fnum(r["centroid_hz"]))
            per_rec[rec] = (sp, d_sp, c_sp)
        for label, idx, cen in (("dialogue spans", 1, cen_d), ("clean bed spans", 2, cen_c)):
            tot, s1, s2 = 0, 0.0, 0.0
            for rec, (sp, d_sp, c_sp) in per_rec.items():
                spans = d_sp if idx == 1 else c_sp
                a, b, n = span_share(sp, spans)
                if n:
                    tot += n
                    s1 += a * n
                    s2 += b * n
            out.append({"episode": ep, "metric": "voice", "group": label, "n": tot, "dur_s": tot,
                        "speech_share": round(s1 / tot, 3) if tot else "",
                        "voiced_moving_share": round(s2 / tot, 3) if tot else "",
                        "centroid_hz_med": med(cen),
                        "note": "R-E5-a has facecam commentary throughout" if ep == "5" else ""})
    return out


def scare_rows(scares, meas):
    out = []
    durs = {}
    for r in meas:
        durs[r["rec_id"]] = max(durs.get(r["rec_id"], 0.0), fnum(r["end_s"]))
    by_ep = {}
    for r in scares:
        k = r["kind"]
        if not (k.startswith("sting") or k.startswith("scare") or k.startswith("exit-door")):
            continue  # ambient one-shots, thunder, transients and the Ep 3 screen event are not counted (R§3)
        if "second run" in k:
            continue  # Ep 1: the eerie sting repeated in the player's second run
        if r["rec_id"] not in sum(A_RECS.values(), []):
            continue
        by_ep.setdefault(r["episode"], []).append(r)
    for ep, rs in sorted(by_ep.items()):
        rec = rs[0]["rec_id"]
        dur = durs[rec]
        quiet = [r for r in rs if fnum(r["quiet_before_s"]) >= 0.5]
        out.append({"episode": ep, "metric": "scares", "group": rec, "n": len(rs), "dur_s": round(dur, 0),
                    "per_10min": round(len(rs) / dur * 600, 2),
                    "ratio_lu_med": med([fnum(r["ratio_lu"]) for r in rs]),
                    "ratio_lu_min": round(min(fnum(r["ratio_lu"]) for r in rs), 1),
                    "ratio_lu_max": round(max(fnum(r["ratio_lu"]) for r in rs), 1),
                    "rise_ms_med": med([fnum(r["rise_ms"]) for r in rs]),
                    "n_quiet_before": len(quiet),
                    "limited": "yes" if any(r["limited"] == "yes" for r in rs) else "no",
                    "first_scare_frac": round(min(fnum(r["t0_s"]) for r in rs) / dur, 2),
                    "note": "one playthrough; Ep 1 second-run repeat and Ep 3 screen event excluded (R§3)"})
    return out


def step_rows(steps):
    out = []
    auto, matched = {}, {}
    for r in steps:
        if r["seg_id"] == "pooled":
            matched.setdefault(r["episode"], []).append(f"{r['surface']} ({r['clips'].count('|') + 1} clips)")
            continue
        if r["detection"].startswith("onset"):
            auto.setdefault(r["episode"], []).append(fnum(r["interval_median_s"]))
    for ep in sorted(set(auto) | set(matched)):
        a = auto.get(ep, [])
        out.append({"episode": ep, "metric": "steps", "group": "onset-auto runs (unverified)", "n": len(a),
                    "interval_med_s": med(a),
                    "interval_p25_s": round(sorted(a)[len(a) // 4], 2) if a else "",
                    "interval_p75_s": round(sorted(a)[(3 * len(a)) // 4], 2) if a else "",
                    "matched_surfaces": "; ".join(matched.get(ep, [])), "note": ""})
    return out


def main():
    meas = read_csv("measurements.csv")
    rows = bed_rows(meas) + voice_rows(meas) + scare_rows(read_csv("scares.csv"), meas) + \
        step_rows(read_csv("footsteps.csv"))
    keys = []
    for r in rows:
        for k in r:
            if k not in keys:
                keys.append(k)
    keys.append("version")
    out = os.path.join(RECEV, "episode_comparison.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        for r in rows:
            r["version"] = VERSION
            w.writerow(r)
    for r in rows:
        print({k: v for k, v in r.items() if v != "" and k != "version"})
    print("wrote", out, len(rows), "rows", file=sys.stderr)


if __name__ == "__main__":
    main()
