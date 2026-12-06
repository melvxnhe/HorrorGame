#!/usr/bin/env python3
"""T17: scare-to-bed ratios, rise, pre-dip, tails per scare event -> evidence/recordings/scares.csv.
No game data in this file.

    python -I measure_scares.py candidates REC_ID [--min-lu 15]   list scare-like level jumps (for video check)
    python -I measure_scares.py run                                -> scares.csv

Definitions: plan section 4 via audiometrics.scare_to_bed (bed = median short-term in [t0-30, t0-2] s without
windows that contain another logged event; peak = max momentary in [t0, t0+3]; ratio; rise 10-90 % of the
5 ms envelope against the 50 ms max; pre-dip = min momentary in [t0-5, t0] - bed; tail = back within 3 LU of
the bed). Added here:
* quiet_before_s: length of the run of momentary values ending at t0 that are >= 10 LU under the bed (or
  digital silence); shows a coded cut before a scare (Ep 1 exit door: beds stopped >= 3 s before, K§4).
* limited: the event's sample peak reaches the recording's limiter pile-up bin minus 0.5 dB (measure_ceiling.py:
  20 ms block-peak histogram, bin where blocks pile up; only recordings with pile-up ratio >= 3, R§0: R-E1-a and
  R-E2-a at -10 dBFS, the Ep 6 DVR clips at 0 dBFS). Ratios of limited events are lower bounds.
* decay (audiometrics.decay_on_bed, 20 ms RMS, to -30 dB or bed + 3 dB) and, for Ep 1 and for events matched
  to an Ep 1 clip, the same decay measured on the dry clip to the same depth (clip_decay_s) and the ratio
  rec/clip: equal within 20 % -> the tail is baked into the clip (plan 4).
* Ep 1 file arithmetic (file_peak_lufs_m): clip momentary max + 20 log10(volume) + chain offset of the
  recording (measure_ep1_check.py), i.e. what the peak would be without the limiter; file_ratio_lu = that
  minus the measured bed.
Onset: clip-matched events use the matched time refined by event_gain; others the steepest envelope rise near
the logged time (envelope_onset).
"""
import csv
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402

am = mc.am
FS = mc.FS
CEILING = {"R-E1-a": -10.0, "R-E2-a": -10.0, **{f"R-E6-a{i}": 0.0 for i in range(1, 6)}}  # pile-up bin, measure_ceiling.py
CHAIN = {"R-E1-a": 8.3, "R-E1-b": -9.2}

# Curated scare list: (rec, t_logged, kind, clip or "", as-built volume x scale (2D) or None, source of the label)
SCARES = [
    ("R-E1-a", 333.81, "sting: crouch-look eerie (2D)", "eerie", 0.7, "clip match; KS§5.1"),
    ("R-E1-a", 337.80, "sting: mic-stare small jumpscare (2D)", "small jumpscare", 0.353, "clip match; KS§5.1"),
    ("R-E1-a", 374.92, "glass shatter (3D)", "glass shatter", None, "clip match; KS§5.3"),
    ("R-E1-a", 398.94, "doorbell (3D)", "doorbell", None, "clip match; KS§5.3"),
    ("R-E1-a", 416.94, "doorbell (3D)", "doorbell", None, "clip match"),
    ("R-E1-a", 438.96, "doorbell (3D)", "doorbell", None, "clip match"),
    ("R-E1-a", 509.48, "sting: crouch-look eerie (2D), second run", "eerie", 0.7, "clip match"),
    ("R-E1-a", 520.02, "exit-door jumpScare1 + glitch (2D)", "jumpScare1", 1.0, "clip match; KS§5.2"),
    ("R-E1-b", 1221.52, "sting: crouch-look eerie (2D)", "eerie", 0.7, "clip match"),
]
EXTRA_CSV = os.path.join(mc.WORK, "seg", "t17_scare_candidates_checked.csv")  # video-checked Ep 2-6 events


def envelope_onset(rec, t, search=(-1.5, 2.0)):
    """Steepest rise of the 10 ms RMS envelope (dB) near t: maximises max(next 200 ms) - median(previous 1 s);
    then the first sample where the envelope comes within 20 dB of that local max."""
    a = t + search[0] - 1.2
    x = mc.read(rec, a, t + search[1] + 0.5)
    te, env = am.rms_envelope(x, FS, 0.01, hop_s=0.005)
    ed = 20 * np.log10(np.maximum(env, 1e-9))
    te = te + a
    best, bt = -1e9, t
    for i in range(len(te)):
        if te[i] < t + search[0] or te[i] > t + search[1]:
            continue
        pre = ed[(te >= te[i] - 1.0) & (te < te[i])]
        post = ed[(te >= te[i]) & (te < te[i] + 0.2)]
        if len(pre) < 50 or len(post) < 5:
            continue
        j = post.max() - np.median(pre)
        if j > best:
            best, bt = j, te[i]
    sel = (te >= bt) & (te < bt + 0.2)
    mx = ed[sel].max()
    k = np.flatnonzero(sel & (ed >= mx - 20))
    return float(te[k[0]]) if len(k) else bt, float(best)


def quiet_before(mo_t, mo, t0, bed, below=10.0):
    sel = mo_t <= t0 + 1e-9
    v, tt = mo[sel], mo_t[sel]
    run = 0.0
    for i in range(len(v) - 1, -1, -1):
        if (not np.isfinite(v[i])) or v[i] <= bed - below:
            run = t0 - (tt[i] - 0.4)
        else:
            break
    return run


def clip_decay(clip, depth_db, env_s=0.02):
    c = mc._clip48(clip)
    te, env = am.rms_envelope(c, FS, env_s, hop_s=0.005)
    ed = 20 * np.log10(np.maximum(env, 1e-12))
    # onset = first point within 20 dB of the clip max (clips may start with silence)
    k0 = int(np.flatnonzero(ed >= ed.max() - 20)[0])
    ps = (te >= te[k0]) & (te <= te[k0] + 0.5)
    ip = np.flatnonzero(ps)[np.argmax(ed[ps])]
    after = np.flatnonzero((np.arange(len(ed)) > ip) & (ed <= ed[ip] - depth_db))
    return float(te[after[0]] - te[ip]) if len(after) else float("nan")


def logged_events(rec):
    return [e["t_s"] for e in mc.events() if e["rec_id"] == rec and e["kind"] != "footstep_run"]


def measure_one(rec, t_log, kind, clip, vol, src):
    if clip:
        g = mc.event_gain(rec, clip, t_log, dur=2.0 if clip == "jumpScare1" else None)
        t0, method = g["t"], f"clip match NCC {g['ncc']:.2f}"
    else:
        t0, jump = envelope_onset(rec, t_log)
        method = f"envelope onset (rise {jump:.0f} dB)"
    others = [t for t in logged_events(rec) if abs(t - t0) > 0.5]
    a = max(0.0, t0 - 35.0)
    x = mc.read(rec, a, t0 + 40.0)
    r = am.scare_to_bed(x, FS, t0 - a, other_events=[t - a for t in others])
    tm, mo = am.momentary(x, FS, 0.01)
    qb = quiet_before(tm, mo, t0 - a, r["bed_lufs_s"]) if np.isfinite(r["bed_lufs_s"]) else float("nan")
    d = am.decay_on_bed(x, FS, t0 - a)
    seg = mc.read(rec, t0, t0 + 3.0)
    pk = am.sample_peak_dbfs(seg)
    lim = rec in CEILING and pk >= CEILING[rec] - 0.5
    row = {"event_id": f"{rec}@{t0:.2f}", "episode": rec.split("-")[1][1:], "rec_id": rec, "t0_s": t0,
           "kind": kind, "matched_clip": clip, "onset_method": method, "bed_lufs_s": r["bed_lufs_s"],
           "peak_lufs_m": r["peak_lufs_m"], "ratio_lu": r["ratio_lu"], "rise_ms": r["rise_ms"],
           "pre_dip_lu": r["pre_dip_lu"], "quiet_before_s": qb, "tail_s": r["tail_s"],
           "n_bed_windows": r["n_bed_windows"], "event_peak_dbfs": pk, "limited": "yes" if lim else "no",
           "decay_s": d["decay_s"], "decay_reached_db": d["reached_db"], "decay_stop": d["stop"] or "",
           "clip_decay_s": "", "tail_ratio_rec_clip": "", "file_peak_lufs_m": "", "file_ratio_lu": "", "note": src}
    if clip and np.isfinite(d["reached_db"]):
        cd = clip_decay(clip, d["reached_db"])
        row["clip_decay_s"] = cd
        row["tail_ratio_rec_clip"] = d["decay_s"] / cd if cd and np.isfinite(cd) and cd > 0 else ""
    if clip and vol is not None and rec in CHAIN:
        c = mc._clip48(clip)
        if clip == "jumpScare1":
            c = c[:int(3.0 * FS)]
        _, cm = am.momentary(c, FS, 0.01)
        fp = float(np.nanmax(cm[np.isfinite(cm)])) + 20 * math.log10(vol) + CHAIN[rec]
        row["file_peak_lufs_m"] = fp
        row["file_ratio_lu"] = fp - r["bed_lufs_s"] if np.isfinite(r["bed_lufs_s"]) else ""
    return row


KEYS = ["event_id", "episode", "rec_id", "t0_s", "kind", "matched_clip", "onset_method", "bed_lufs_s",
        "peak_lufs_m", "ratio_lu", "rise_ms", "pre_dip_lu", "quiet_before_s", "tail_s", "n_bed_windows",
        "event_peak_dbfs", "limited", "decay_s", "decay_reached_db", "decay_stop", "clip_decay_s",
        "tail_ratio_rec_clip", "file_peak_lufs_m", "file_ratio_lu", "note"]


def fmt(v):
    if isinstance(v, (float, np.floating)):
        if np.isnan(v):
            return ""
        if np.isinf(v):
            return "-inf" if v < 0 else "inf"
        return f"{v:.2f}"
    return v


def run():
    items = list(SCARES)
    if os.path.exists(EXTRA_CSV):
        for r in csv.DictReader(open(EXTRA_CSV)):
            if r["use"] == "y":
                items.append((r["rec_id"], float(r["t_s"]), r["kind"], r.get("clip", ""), None, r["source"]))
    rows = []
    for it in items:
        row = measure_one(*it)
        rows.append(row)
        print(row["event_id"], row["kind"][:40], f"bed {row['bed_lufs_s']:.1f} pk {row['peak_lufs_m']:.1f} "
              f"ratio {row['ratio_lu']:.1f} rise {row['rise_ms']:.0f} dip {row['pre_dip_lu']:.1f} qb {row['quiet_before_s']:.1f} "
              f"tail {row['tail_s']:.1f} lim {row['limited']} dec {row['decay_s']:.2f}/{row['decay_reached_db']:.0f} "
              f"clipdec {row['clip_decay_s']} file_ratio {row['file_ratio_lu']}", flush=True)
    dst = os.path.join(mc.RECEV, "scares.csv")
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=KEYS)
        w.writeheader()
        for r in rows:
            w.writerow({k: fmt(v) for k, v in r.items()})
    print(dst, len(rows))


def candidates(rec, min_lu=15.0):
    """Scare-like jumps over the whole recording: max momentary in [t, t+3] minus median short-term in
    [t-30, t-2] >= min_lu, with the momentary rising >= 10 LU within 1 s; one candidate per 10 s."""
    info = mc.sf.info(mc.wav(rec))
    r = mc.stream_measure(mc.wav(rec), 0, info.frames / FS, keep_series=True)
    mo, st = r["_mo"], r["_st"]
    tm = (np.arange(len(mo)) + 4) * 0.1
    ts = (np.arange(len(st)) + 30) * 0.1
    out = []
    last = -1e9
    for i in range(len(mo)):
        t = tm[i] - 0.4
        if t - last < 10:
            continue
        bsel = (ts - 3.0 >= t - 30) & (ts <= t - 2)
        if bsel.sum() < 20:
            continue
        bed = np.median(st[bsel])
        if not np.isfinite(bed):
            continue
        psel = (tm - 0.4 >= t) & (tm <= t + 3)
        pk = np.max(mo[psel])
        prev = mo[max(0, i - 10):i]
        prev = prev[np.isfinite(prev)]
        if pk - bed >= min_lu and len(prev) and mo[i] - np.min(prev) >= 10 and mo[i] - bed >= min_lu - 3:
            out.append((t, bed, pk, pk - bed))
            last = t
    for t, b, p, q in out:
        print(f"{rec},{t:.1f},{b:.1f},{p:.1f},{q:.1f}")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run()
    elif sys.argv[1] == "candidates":
        ml = float(sys.argv[sys.argv.index("--min-lu") + 1]) if "--min-lu" in sys.argv else 15.0
        candidates(sys.argv[2], ml)
