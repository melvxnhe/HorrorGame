#!/usr/bin/env python3
"""T17: loudness, dynamics, spectrum and stereo per segment of segments.csv -> measurements.csv, plus the
long-term average spectrum per location -> ltas_by_location.csv. No game data in this file.

    python -I measure_segments.py run [REC_ID ...]   -> WORK/seg/t17_meas_<rec>.csv + t17_psd_<rec>.npz (partials)
    python -I measure_segments.py merge              -> evidence/recordings/measurements.csv, ltas_by_location.csv

Method: plan section 4 via measure_common.stream_measure (= audiometrics formulas, streamed; self-test in
measure_common.py). Levels from public uploads are only valid as differences (plan 4): `lufs_i_rel_rec` is the
segment's LUFS-I minus the whole recording's LUFS-I (recordings_log.csv). For R-E1-a and R-E1-b only,
`lufs_i_file_scale` = LUFS-I minus the recording-chain offset measured against the Ep 1 clip files for 2D
stereo sources (bed tracking, see measure_scares.py / findings R§1): the level the same mix would have at the
game's own output scale (AudioListener 1.0, OS volume not included). Spectrum above the codec cutoff
(`hf_cutoff_hz`, and recordings_log.csv) is not interpreted. `speech_share` = share of seconds with the T17
speech flag (measure_speech.py); `speech_t16` = the T16 label.
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402
import measure_speech as ms  # noqa: E402

PART = os.path.join(mc.WORK, "seg")
# recording-chain offset vs the Ep 1 file levels, 2D stereo sources (dB; recording = file level + offset).
# Measured in measure_scares.py `calib` (bed tracking INSOMNIA/darkScene/Drone, notif); see findings R§1.
CHAIN_DB = {"R-E1-a": 8.3, "R-E1-b": -9.2}

COLS = ["seg_id", "rec_id", "episode", "start_s", "end_s", "duration_s", "scene", "location", "state", "usable_for",
        "speech_t16", "speech_share", "lufs_i", "lufs_i_rel_rec", "lufs_i_file_scale", "lufs_m_max", "lufs_s_max",
        "lufs_s_p10", "lufs_s_p50", "lufs_s_p95", "lra_lu", "true_peak_dbtp", "peak_dbfs", "crest_db",
        "band_db_sub", "band_db_bass", "band_db_low_mid", "band_db_mid", "band_db_upper_mid", "band_db_presence",
        "band_db_air", "centroid_hz", "rolloff85_hz", "hf_cutoff_hz", "stereo_corr", "stereo_corr_block_p50",
        "side_mid_db", "silence_share", "note", "version"]


def run(rec):
    segs = [s for s in mc.segments() if s["rec_id"] == rec]
    log = mc.recordings_log()
    rec_i = float(log[rec]["lufs_i"])
    out, psds = [], {}
    sp_ok = os.path.exists(ms.path(rec))
    for s in segs:
        a, b = s["start_s"], s["end_s"]
        if b - a < 0.5:
            continue
        r = mc.stream_measure(mc.wav(rec), a, b)
        f_p = r.pop("_psd", None)
        if f_p is not None:
            psds[s["seg_id"]] = f_p[1]
            fq = f_p[0]
        sh = ms.share(rec, a, b)[0] if sp_ok else float("nan")
        I = r["lufs_i"]
        row = {"seg_id": s["seg_id"], "rec_id": rec, "episode": s["episode"], "start_s": a, "end_s": b,
               "duration_s": r["duration_s"], "scene": s["scene"], "location": s["location"], "state": s["state"],
               "usable_for": s["usable_for"], "speech_t16": s["speech"], "speech_share": sh,
               "lufs_i": I if r["duration_s"] >= 3 else "",
               "lufs_i_rel_rec": (I - rec_i) if r["duration_s"] >= 3 and np.isfinite(I) else "",
               "lufs_i_file_scale": (I - CHAIN_DB[rec]) if rec in CHAIN_DB and r["duration_s"] >= 3 and np.isfinite(I) else "",
               "lufs_m_max": r["momentary"]["max"],
               "lufs_s_max": r["short_term"]["max"] if r["duration_s"] >= 3 else "",
               "lufs_s_p10": r["short_term"]["p10"] if r["duration_s"] >= 3 else "",
               "lufs_s_p50": r["short_term"]["p50"] if r["duration_s"] >= 3 else "",
               "lufs_s_p95": r["short_term"]["p95"] if r["duration_s"] >= 3 else "",
               "lra_lu": r["lra_lu"] if r["duration_s"] >= 3 else "",
               "true_peak_dbtp": r["true_peak_dbtp"], "peak_dbfs": r["peak_dbfs"], "crest_db": r["crest_db"],
               "silence_share": r["silence_share"] if r["duration_s"] >= 3 else "",
               "note": ("lossy upload: absolute levels are not game levels; " if True else "") +
                       ("commentary/voice in span" if (np.isfinite(sh) and sh >= 0.10) else ""),
               "version": f"{mc.am.__version__}; {mc.T17_VERSION}"}
        for k in ("band_sub", "band_bass", "band_low_mid", "band_mid", "band_upper_mid", "band_presence", "band_air"):
            row["band_db_" + k[5:]] = r.get(k, "")
        for k in ("centroid_hz", "rolloff85_hz", "hf_cutoff_hz", "stereo_corr", "stereo_corr_block_p50", "side_mid_db"):
            row[k] = r.get(k, "")
        out.append(row)
        print(rec, s["seg_id"], f"{I:.1f}", flush=True)
    with open(os.path.join(PART, f"t17_meas_{rec}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for row in out:
            w.writerow(row)
    if psds:
        np.savez_compressed(os.path.join(PART, f"t17_psd_{rec}.npz"), f=fq, ids=np.array(list(psds.keys())),
                            p=np.array(list(psds.values())))


def fmt(v):
    if isinstance(v, (float, np.floating)):
        if not np.isfinite(v):
            return "" if np.isnan(v) else ("-inf" if v < 0 else "inf")
        return f"{v:.3f}" if abs(v) < 100 else f"{v:.1f}"
    return v


THIRD = [1000.0 * 10 ** (k / 10) for k in range(-16, 13)]  # 25 Hz .. 16 kHz


def ltas_rows():
    """Per location: duration-weighted mean PSD of the segments that carry the location's ambience (states
    idle/walk/run/crouch/drive/cutscene with speech_share < 0.10, or usable_for = bed), 1/3-octave band
    levels in dB re the total power >= 20 Hz, plus plan bands and centroid."""
    rows = []
    meas = {}
    for p in sorted(os.listdir(PART)):
        if p.startswith("t17_meas_") and p.endswith(".csv"):
            for r in csv.DictReader(open(os.path.join(PART, p))):
                meas[r["seg_id"]] = r
    groups = {}
    for p in sorted(os.listdir(PART)):
        if not (p.startswith("t17_psd_") and p.endswith(".npz")):
            continue
        d = np.load(os.path.join(PART, p))
        f = d["f"]
        for sid, ps in zip(d["ids"], d["p"]):
            m = meas.get(str(sid))
            if m is None:
                continue
            sh = float(m["speech_share"]) if m["speech_share"] not in ("", "nan") else 0.0
            ok = (m["usable_for"] == "bed") or (m["state"] in ("idle", "walk", "run", "crouch", "drive", "cutscene")
                                                 and sh < 0.10 and m["rec_id"].endswith(("-a", "-a1", "-a2", "-a3", "-a4", "-a5")))
            if not ok:
                continue
            key = (m["rec_id"], m["episode"], m["scene"], m["location"])
            dur = float(m["duration_s"])
            g = groups.setdefault(key, [np.zeros_like(ps), 0.0, []])
            g[0] += ps * dur
            g[1] += dur
            g[2].append(m)
    for (rec, ep, scene, loc), (acc, dur, ms_) in groups.items():
        p = acc / dur
        tot = p[f >= 20].sum()
        row = {"rec_id": rec, "episode": ep, "scene": scene, "location": loc, "n_segments": len(ms_),
               "duration_s": dur, "states": "|".join(sorted({m["state"] for m in ms_}))}
        st = mc._psd_stats(f, p)
        for k, v in st.items():
            row[k] = v
        for fc in THIRD:
            lo, hi = fc * 10 ** (-1 / 20), fc * 10 ** (1 / 20)
            row[f"to_{fc:.0f}"] = mc.am.db_pow(p[(f >= lo) & (f < hi)].sum() / tot)
        rows.append(row)
    return rows


def merge():
    allrows = []
    for p in sorted(os.listdir(PART)):
        if p.startswith("t17_meas_") and p.endswith(".csv"):
            allrows += list(csv.DictReader(open(os.path.join(PART, p))))
    order = {r["seg_id"]: i for i, r in enumerate(mc.segments())}
    allrows.sort(key=lambda r: order.get(r["seg_id"], 1e9))
    for r in allrows:  # chain offsets are applied at merge time (values in CHAIN_DB)
        r["lufs_i_file_scale"] = (float(r["lufs_i"]) - CHAIN_DB[r["rec_id"]]) \
            if r["rec_id"] in CHAIN_DB and r["lufs_i"] not in ("", "-inf") else ""
    dst = os.path.join(mc.RECEV, "measurements.csv")
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in allrows:
            w.writerow({k: fmt(float(v)) if k not in ("seg_id", "rec_id", "episode", "scene", "location", "state",
                                                     "usable_for", "speech_t16", "note", "version") and v not in ("", "-inf", "inf")
                        else v for k, v in r.items()})
    print(dst, len(allrows))
    lr = ltas_rows()
    if lr:
        keys = list(lr[0].keys())
        dst2 = os.path.join(mc.RECEV, "ltas_by_location.csv")
        with open(dst2, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=keys)
            w.writeheader()
            for r in lr:
                w.writerow({k: fmt(v) for k, v in r.items()})
        print(dst2, len(lr))


if __name__ == "__main__":
    if sys.argv[1] == "run":
        recs = sys.argv[2:] or sorted({s["rec_id"] for s in mc.segments()})
        for rec in recs:
            run(rec)
    elif sys.argv[1] == "merge":
        merge()
