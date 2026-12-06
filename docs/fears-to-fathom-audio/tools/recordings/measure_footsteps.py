#!/usr/bin/env python3
"""T17: footstep cadence and variation -> evidence/recordings/footsteps.csv (+ footstep_steps detail, local).
No game data in this file.

    python -I measure_footsteps.py steps REC_ID      onsets + pitch-grid matching against the Ep 1 step clips
                                                    -> WORK/seg/t17_steps_<rec>.csv (one row per onset)
    python -I measure_footsteps.py calibrate         MFCC-cluster threshold for estimate_unique_samples on the
                                                    clip-matched Ep 1 steps (true clip known)
    python -I measure_footsteps.py runs              -> footsteps.csv (runs + pooled rows)

Method (plan section 4 'Footstep variation'):
* Onsets: audiometrics.detect_onsets (spectral flux, 250 ms merge; run per 8 s chunk) on every segment of segments.csv whose
  state is walk/run/crouch or whose usable_for is footsteps, plus Ep 1 idle/cutscene spans (the Ep 1 player
  walks in them too), plus the T16 auto footstep runs (events.csv) with 1 s margin.
* Matching: each onset window [t-30 ms, t + 1.25 x clip length + 50 ms] (100-8000 Hz) against the 19 decoded
  Ep 1 step clips (wood 5, carpet 5, grass 4, concrete 5) by normalised cross-correlation, clip lag 0-60 ms
  after the window start, pitch grid 0.80-1.20 (coarse 0.05, then +-0.04 in 0.01 around the best), clip
  resampled as Unity pitch (speed). Accept at NCC >= 0.6 (plan); gain = least-squares gain (dB vs clip).
* Runs: accepted steps (or, where none, onsets of the T16 auto runs) closer than 1.6 s form a run (>= 3
  steps). Interval statistics use intervals <= 1.6 s. Level SD = SD of the per-step RMS (event_features,
  150 ms); centroid SD the same; matched runs also give gain SD (clip-referenced, i.e. the true level
  variation after removing the clip's own level) and the pitch range.
* Unique-sample estimate: MFCC (event_mfcc, 100 ms, c1-c12) + average-linkage clustering cut at the
  threshold calibrated on Ep 1 (calibrate); [L] at best for Ep 2-6.
"""
import csv
import math
import os
import sys

import numpy as np
from scipy import signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure_common as mc  # noqa: E402

am = mc.am
FS = mc.FS
STEP_CLIPS = ([f"WOOD FLOOR FOOT {i}" for i in (1, 3, 4, 6, 7)] + [f"Carpet-0{i}" for i in range(1, 6)] +
              [f"Grass_0{i}" for i in range(1, 5)] + [f"Concrete-0{i}" for i in range(1, 6)])
SOS = signal.butter(4, [100, 8000], "bandpass", fs=FS, output="sos")
PART = os.path.join(mc.WORK, "seg")
UNIQUE_THR = 1.4  # from `calibrate`: R-E1-a wood (26 steps, 5 true clips): thr 1.25 -> 7 clusters ARI 0.87, 1.5 -> 6 (0.70)


def surface(name):
    return "wood" if name.startswith("WOOD") else name.split("-")[0].split("_")[0].lower()


_CACHE = {}


def clip_bank():
    if not _CACHE:
        for c in STEP_CLIPS:
            y = signal.sosfilt(SOS, mc._clip48(c).mean(axis=1))
            _CACHE[c] = {"y": y}
    return _CACHE


def resampled(c, r):
    d = _CACHE[c]
    key = round(r, 2)
    if key not in d:
        y = d["y"]
        y2 = signal.resample(y, max(8, int(round(len(y) / key))))
        d[key] = (y2, float(y2 @ y2))
    return d[key]


def match_window(xw, ratios_coarse=np.round(np.arange(0.80, 1.2001, 0.05), 2)):
    """Best (clip, ratio, ncc, lag_s, gain_db) of a filtered event window."""
    bank = clip_bank()
    ce = np.concatenate([[0.0], np.cumsum(xw * xw)])
    maxlag = int(0.06 * FS)

    def score(c, r):
        y, yy = resampled(c, r)
        M = len(y)
        if M + maxlag > len(xw):
            y = y[:len(xw) - maxlag]
            M = len(y)
            yy = float(y @ y)
        seg = xw[:M + maxlag]
        cc = signal.fftconvolve(seg, y[::-1], mode="valid")
        ee = ce[M:M + len(cc)] - ce[:len(cc)]
        ncc = cc / np.sqrt(np.maximum(ee, 1e-30) * yy)
        k = int(np.argmax(ncc))
        return float(ncc[k]), k / FS, 20 * math.log10(max(abs(cc[k]) / yy, 1e-12))

    best = (None, 1.0, -1.0, 0.0, float("nan"))
    for c in bank:
        for r in ratios_coarse:
            s, lag, g = score(c, r)
            if s > best[2]:
                best = (c, float(r), s, lag, g)
    c, r0 = best[0], best[1]
    for r in np.round(np.arange(r0 - 0.04, r0 + 0.0401, 0.01), 2):
        if r < 0.795 or r > 1.205:
            continue
        s, lag, g = score(c, r)
        if s > best[2]:
            best = (c, float(r), s, lag, g)
    # also the best score of the runner-up clip at the chosen ratio (ambiguity)
    return best


def spans(rec):
    out = []
    for s in mc.segments():
        if s["rec_id"] != rec:
            continue
        if rec.startswith("R-E5") or rec in ("R-E2-b", "R-E3-b", "R-E4-b"):
            continue  # commentary files / unlabelled takes: only the T16 auto runs below
        ok = s["state"] in ("walk", "run", "crouch") or s["usable_for"] == "footsteps" or \
            (rec.startswith("R-E1") and s["state"] in ("idle", "scare", "cutscene") and s["scene"] != "menu")
        if ok:
            out.append((s["start_s"], s["end_s"], s["seg_id"], s["location"], s["state"]))
    for e in mc.events():
        if e["rec_id"] == rec and e["kind"] == "footstep_run":
            import re
            m = re.search(r"to t=([0-9.]+)s", e["notes"])
            t1 = float(m.group(1)) if m else e["t_s"] + 3
            out.append((e["t_s"] - 1.0, t1 + 1.0, "auto-run", "", "auto"))
    out.sort()
    merged = []
    for a, b, sid, loc, st in out:
        if merged and a <= merged[-1][1]:
            pa, pb, psid, ploc, pst = merged[-1]
            merged[-1] = (pa, max(pb, b), psid if psid != "auto-run" else sid, ploc or loc, pst if pst != "auto" else st)
        else:
            merged.append((a, b, sid, loc, st))
    return merged


STEP_KEYS = ["rec_id", "seg_id", "location", "state", "t_onset_s", "t_clip_s", "clip", "best_clip", "pitch_ratio",
             "ncc", "gain_db", "rms_dbfs", "peak_dbfs", "centroid_hz"]


def steps(rec):
    rows = []
    clip_bank()
    for a, b, sid, loc, st in spans(rec):
        if b - a < 1.0:
            continue
        x = mc.read(rec, a, b)
        # onsets per 8 s chunk: detect_onsets drops events > 30 dB under the loudest event of its input, so one
        # long span with a scare in it would lose the steps (first run: 20 of 260 onsets matched in R-E1-a)
        on = []
        for c0 in np.arange(0.0, b - a, 7.5):
            seg = x[int(c0 * FS):int((c0 + 8.0) * FS)]
            if len(seg) < FS:
                continue
            for t_ in am.detect_onsets(seg, FS) + c0:
                if not on or t_ - on[-1] >= 0.25:
                    on.append(float(t_))
        on = np.array(on)
        xm = signal.sosfilt(SOS, x.mean(axis=1))
        feats = am.event_features(x, FS, on)
        for t, fe in zip(on, feats):
            i0 = int((t - 0.03) * FS)
            if i0 < 0:
                continue
            w = xm[i0:i0 + int(0.95 * FS)]
            if len(w) < int(0.3 * FS):
                continue
            c, r, s, lag, g = match_window(w)
            rows.append({"rec_id": rec, "seg_id": sid, "location": loc, "state": st, "t_onset_s": a + t,
                         "t_clip_s": a + t - 0.03 + lag if s >= 0.6 else "", "clip": c if s >= 0.6 else "",
                         "best_clip": c, "pitch_ratio": r, "ncc": s, "gain_db": g, "rms_dbfs": fe["rms_dbfs"],
                         "peak_dbfs": fe["peak_dbfs"], "centroid_hz": fe["centroid_hz"]})
        print(rec, f"{a:.1f}-{b:.1f}", len(on), "onsets", sum(1 for r_ in rows if r_["clip"] and a <= r_["t_onset_s"] < b),
              "matched", flush=True)
    dst = os.path.join(PART, f"t17_steps_{rec}.csv")
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=STEP_KEYS)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v) for k, v in r.items()})
    print(dst, len(rows))


def load_steps(rec):
    p = os.path.join(PART, f"t17_steps_{rec}.csv")
    if not os.path.exists(p):
        return []
    rows = list(csv.DictReader(open(p)))
    for r in rows:
        for k in ("t_onset_s", "pitch_ratio", "ncc", "gain_db", "rms_dbfs", "peak_dbfs", "centroid_hz"):
            r[k] = float(r[k]) if r[k] not in ("", "nan") else float("nan")
        r["t_clip_s"] = float(r["t_clip_s"]) if r["t_clip_s"] else float("nan")
    # an onset can be matched twice when the onset detector splits one step; keep the first per 0.25 s
    out, last = [], -1e9
    for r in sorted(rows, key=lambda r: r["t_onset_s"]):
        if r["t_onset_s"] - last >= 0.25:
            out.append(r)
            last = r["t_onset_s"]
    return out


def mfcc_of(rec, t):
    x = mc.read(rec, t, t + 0.12)
    return am.event_mfcc(x, FS, 0.0, 0.1)


def cluster(F, thr):
    from scipy.cluster.hierarchy import fcluster, linkage
    if len(F) < 2:
        return np.ones(len(F), int)
    return fcluster(linkage(np.array(F), method="average", metric="euclidean"), t=thr, criterion="distance")


def ari(a, b):
    from itertools import combinations
    a, b = list(a), list(b)
    n = len(a)
    from collections import Counter
    def c2(k):
        return k * (k - 1) / 2
    cont = Counter(zip(a, b))
    sa, sb = Counter(a), Counter(b)
    idx = sum(c2(v) for v in cont.values())
    ea = sum(c2(v) for v in sa.values()); eb = sum(c2(v) for v in sb.values())
    exp = ea * eb / c2(n) if n > 1 else 0
    mx = (ea + eb) / 2
    return (idx - exp) / (mx - exp) if mx != exp else 1.0


def calibrate():
    """Pools: clip-matched steps (NCC >= 0.9) per recording and surface; truth = matched clip."""
    pools = {}
    for rec in ("R-E1-a", "R-E1-b", "R-E3-a", "R-E4-a", "R-E2-a"):
        for r in load_steps(rec):
            if r["clip"] and r["ncc"] >= 0.9:
                pools.setdefault((rec, surface(r["clip"])), []).append(r)
    print("pool                      n  true_clips | n_clusters at thr ... (ARI)")
    thrs = [0.5, 0.75, 1.0, 1.25, 1.5, 2, 2.5, 3, 4]
    res = {t: [] for t in thrs}
    for key, rs in sorted(pools.items()):
        if len(rs) < 4:
            continue
        F = [mfcc_of(key[0], r["t_clip_s"]) for r in rs]
        truth = [r["clip"] for r in rs]
        line = f"{key[0]:8s} {key[1]:8s} {len(rs):4d} {len(set(truth)):3d}   |"
        for t in thrs:
            lab = cluster(F, t)
            res[t].append((len(set(truth)), int(lab.max()), ari(truth, lab)))
            line += f" {t}:{lab.max()}({ari(truth, lab):.2f})"
        print(line)
    print("summary: thr  mean |n_clusters - true|  mean ARI")
    for t in thrs:
        v = res[t]
        if v:
            print(f"  {t:4.1f}  {np.mean([abs(a - b) for a, b, _ in v]):.2f}  {np.mean([c for _, _, c in v]):.3f}")


def seg_at(rec, t0, fallback):
    """Segment of segments.csv that contains the run start (crosscheck X-44: spans() merges touching spans, so a step
    row carries the id of the first span of its merged block; the run row must look its own segment up)."""
    for s in mc.segments():
        if s["rec_id"] == rec and s["start_s"] <= t0 < s["end_s"]:
            return s
    return fallback


def runs_of(times, max_gap=1.6, min_n=3):
    runs, cur = [], []
    for i, t in enumerate(times):
        if cur and t - times[cur[-1]] > max_gap:
            if len(cur) >= min_n:
                runs.append(cur)
            cur = []
        cur.append(i)
    if len(cur) >= min_n:
        runs.append(cur)
    return runs


def summarise(rec, rs, kind, thr):
    t = np.array([r["t_clip_s"] if np.isfinite(r["t_clip_s"]) else r["t_onset_s"] for r in rs])
    iv = np.diff(t)
    iv = iv[iv <= 1.6]
    lv = np.array([r["rms_dbfs"] for r in rs]); ce = np.array([r["centroid_hz"] for r in rs])
    lv, ce = lv[np.isfinite(lv)], ce[np.isfinite(ce) & (ce > 0)]
    matched = [r for r in rs if r["clip"]]
    surf = {}
    for r in matched:
        surf[surface(r["clip"])] = surf.get(surface(r["clip"]), 0) + 1
    g = np.array([r["gain_db"] for r in matched])
    pr = np.array([r["pitch_ratio"] for r in matched])
    # gain SD within the same clip (removes nothing but distance; Ep 1 steps are 2D)
    by = {}
    for r in matched:
        by.setdefault(r["clip"], []).append(r["gain_db"])
    within = [np.std(v, ddof=1) for v in by.values() if len(v) >= 2]
    F = [mfcc_of(rec, tt) for tt in t]
    lab = cluster(F, thr) if len(F) >= 2 else np.ones(len(F), int)
    seg = seg_at(rec, float(t[0]), rs[0])
    return {"rec_id": rec, "episode": rec.split("-")[1][1:], "seg_id": seg["seg_id"], "location": seg["location"],
            "state": seg["state"], "t_start_s": float(t[0]), "t_end_s": float(t[-1]),
            "surface": "|".join(f"{k}:{v}" for k, v in sorted(surf.items(), key=lambda kv: -kv[1])) or "unknown",
            "detection": kind, "n_steps": len(rs), "n_matched": len(matched),
            "interval_mean_s": float(iv.mean()) if len(iv) else float("nan"),
            "interval_sd_s": float(iv.std(ddof=1)) if len(iv) > 1 else float("nan"),
            "interval_median_s": float(np.median(iv)) if len(iv) else float("nan"),
            "step_rate_hz": float(1 / np.median(iv)) if len(iv) else float("nan"),
            "level_sd_db": float(lv.std(ddof=1)) if len(lv) > 1 else float("nan"),
            "centroid_sd_hz": float(ce.std(ddof=1)) if len(ce) > 1 else float("nan"),
            "centroid_median_hz": float(np.median(ce)) if len(ce) else float("nan"),
            "unique_clips_matched": len(by), "clips": "|".join(sorted(by)),
            "pitch_min": float(pr.min()) if len(pr) else float("nan"),
            "pitch_max": float(pr.max()) if len(pr) else float("nan"),
            "gain_sd_db": float(g.std(ddof=1)) if len(g) > 1 else float("nan"),
            "gain_sd_within_clip_db": float(np.median(within)) if within else float("nan"),
            "gain_median_db": float(np.median(g)) if len(g) else float("nan"),
            "unique_est_mfcc": int(lab.max()), "unique_est_thr": thr}


KEYS = ["run_id", "rec_id", "episode", "seg_id", "location", "state", "t_start_s", "t_end_s", "surface", "detection",
        "n_steps", "n_matched", "interval_mean_s", "interval_sd_s", "interval_median_s", "step_rate_hz", "level_sd_db",
        "centroid_sd_hz", "centroid_median_hz", "unique_clips_matched", "clips", "pitch_min", "pitch_max", "gain_sd_db",
        "gain_sd_within_clip_db", "gain_median_db", "unique_est_mfcc", "unique_est_thr", "note"]


def runs():
    out = []
    recs = sorted({s["rec_id"] for s in mc.segments()})
    for rec in recs:
        st = load_steps(rec)
        if not st:
            continue
        m = [r for r in st if r["clip"]]
        # clip-matched runs
        for idx in runs_of([r["t_clip_s"] for r in m]):
            rs = [m[i] for i in idx]
            row = summarise(rec, rs, "clip-matched (NCC>=0.6, pitch grid 0.80-1.20)", UNIQUE_THR)
            row["note"] = "matched to Ep 1 step clips" + ("" if rec.startswith("R-E1") else ": cross-episode reuse")
            out.append(row)
        # onset-only runs from the T16 auto runs where no matched run overlaps
        mt = [r["t_clip_s"] for r in m]
        for e in mc.events():
            if e["rec_id"] != rec or e["kind"] != "footstep_run" or e["matched_clip"]:
                continue
            import re
            mm = re.search(r"to t=([0-9.]+)s", e["notes"])
            t1 = float(mm.group(1)) if mm else e["t_s"] + 3
            if any(e["t_s"] - 0.5 <= t <= t1 + 0.5 for t in mt):
                continue
            rs = [r for r in st if e["t_s"] - 0.05 <= r["t_onset_s"] <= t1 + 0.05]
            if len(rs) < 3:
                continue
            row = summarise(rec, rs, "onset-auto (T16 run; unverified: any periodic transient passes)", UNIQUE_THR)
            row["note"] = "not matched to Ep 1 clips" if not row["n_matched"] else "partly matched"
            out.append(row)
    # pooled rows per recording and surface (matched steps), and per recording for onset-auto runs
    pooled = []
    for rec in recs:
        st = [r for r in load_steps(rec) if r["clip"]]
        for surf in sorted({surface(r["clip"]) for r in st}):
            rs = [r for r in st if surface(r["clip"]) == surf]
            if len(rs) < 3:
                continue
            row = summarise(rec, rs, "pooled clip-matched steps of the recording", UNIQUE_THR)
            row.update({"seg_id": "pooled", "location": "all", "state": "all", "interval_mean_s": float("nan"),
                        "interval_sd_s": float("nan"), "interval_median_s": float("nan"), "step_rate_hz": float("nan"),
                        "note": f"pooled {surf}; intervals not meaningful across runs"})
            pooled.append(row)
    for i, r in enumerate(out):
        r["run_id"] = f"{r['rec_id']}#run{i + 1:03d}"
    for r in pooled:
        r["run_id"] = f"{r['rec_id']}#pooled-{r['surface'].split(':')[0]}"
    dst = os.path.join(mc.RECEV, "footsteps.csv")
    with open(dst, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=KEYS)
        w.writeheader()
        for r in out + pooled:
            w.writerow({k: (("" if np.isnan(v) else f"{v:.3f}") if isinstance(v, float) else v) for k, v in r.items()})
    print(dst, len(out), "runs", len(pooled), "pooled")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "steps":
        for rec in sys.argv[2:]:
            steps(rec)
    elif cmd == "calibrate":
        calibrate()
    elif cmd == "runs":
        runs()
