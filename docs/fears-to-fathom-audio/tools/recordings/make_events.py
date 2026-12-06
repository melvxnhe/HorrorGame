#!/usr/bin/env python3
"""T16: turn raw matcher/detector output into events.csv rows and footstep-run lists. No game data inside
(clip names come from the match CSV and evidence/files/clips.csv; kinds are derived from the clip categories and
generic keywords).

  python -I make_events.py REC [--match CSV] [--steps CSV] [--manual CSV] [--out events.csv] [--runs runs.csv]
                              [--ep N] [--ui-thr 0.9] [--scare-thr 0.8] [--step-thr 0.9] [--jumps]
Outputs rows: rec_id,episode,t_s,kind,matched_clip,score,offset_db,notes (kind in scare/sting/door/footstep_run/ui/phone/vehicle/other).
offset_db = gain_vs_file_db - as_built_gain_db (see match_clips.py); NaN where the clip has no as-built entry.
"""
import argparse, csv, math, os, subprocess, sys, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.path.join(HERE, "..", "..", "evidence", "files", "clips.csv")
WORK = os.environ.get("FTF_WORK", "/home/user/ftf_audio_work")
HDR = ["rec_id", "episode", "t_s", "kind", "matched_clip", "score", "offset_db", "notes"]


def cats():
    d = {}
    for r in csv.DictReader(open(CLIPS)):
        d[r["name"]] = (r["category"].rstrip("?"), float(r["length_s"] or 0))
    return d


def kind_of(name, cat, dur):
    n = name.lower()
    if cat == "footsteps":
        return "footstep"
    if "notif" in n:
        return "phone"
    if "door" in n:
        return "door"
    if cat == "scare":
        return "scare"
    if cat == "ui":
        return "ui"
    if "siren" in n or "car" in n:
        return "vehicle"
    if cat == "music" and dur < 20:
        return "sting"
    if cat == "voice" and dur < 20:
        return "other"
    return "other"


def footstep_runs_from_matches(rows, thr, max_gap=1.6, min_n=3):
    """rows: dicts with clip,t_s,score,gain_vs_file_db for footstep clips. One step per 0.15 s (best score)."""
    rows = sorted([r for r in rows if float(r["score"]) >= thr], key=lambda r: float(r["t_s"]))
    steps = []
    for r in rows:
        t = float(r["t_s"])
        if steps and t - steps[-1][0] < 0.15:
            if float(r["score"]) > steps[-1][1]:
                steps[-1] = (t, float(r["score"]), r["clip"], float(r["gain_vs_file_db"]))
            continue
        steps.append((t, float(r["score"]), r["clip"], float(r["gain_vs_file_db"])))
    runs, cur = [], []
    for s in steps:
        if cur and s[0] - cur[-1][0] > max_gap:
            if len(cur) >= min_n:
                runs.append(cur)
            cur = []
        cur.append(s)
    if len(cur) >= min_n:
        runs.append(cur)
    return runs


def surface(name):
    n = name.lower()
    for k in ("wood", "carpet", "concrete", "grass", "gravel", "metal", "tile"):
        if k in n:
            return k
    return "?"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rec")
    ap.add_argument("--match")
    ap.add_argument("--steps")
    ap.add_argument("--manual")
    ap.add_argument("--out")
    ap.add_argument("--runs")
    ap.add_argument("--ui-thr", type=float, default=0.9)
    ap.add_argument("--scare-thr", type=float, default=0.8)
    ap.add_argument("--step-thr", type=float, default=0.9)
    ap.add_argument("--jumps", action="store_true")
    ap.add_argument("--append", action="store_true")
    a = ap.parse_args()
    ep = a.rec.split("-")[1][1]
    cat = cats()
    ev = []  # (t, kind, clip, score, offset, notes)
    runs_out = []
    if a.match and os.path.exists(a.match):
        rows = list(csv.DictReader(open(a.match)))
        stepr = [r for r in rows if cat.get(r["clip"], ("", 0))[0] == "footsteps" and r["kind"] == "whole"]
        for run in footstep_runs_from_matches(stepr, a.step_thr):
            ts = [s[0] for s in run]
            iv = [b - c for b, c in zip(ts[1:], ts[:-1])]
            surf = sorted({surface(s[2]) for s in run})
            g = st.median(s[3] for s in run)
            ev.append((ts[0], "footstep_run", "|".join(sorted({s[2] for s in run})), min(s[1] for s in run), float("nan"),
                       f"{len(run)} steps to t={ts[-1]:.2f}s, median interval {st.median(iv):.2f}s, surface {'/'.join(surf)}, "
                       f"median gain vs clip file {g:.1f} dB (clip-matched)"))
            runs_out.append((ts[0], ts[-1], len(run), st.median(iv), "clip", "/".join(surf), g))
        best = {}
        for r in rows:
            c, dur = cat.get(r["clip"], ("", 0))
            if c == "footsteps" or r["kind"] != "whole":
                continue
            k = kind_of(r["clip"], c, dur)
            sc = float(r["score"])
            thr = a.scare_thr if k in ("scare", "sting", "door", "phone", "vehicle", "other") else a.ui_thr
            if dur < 0.12 and sc < 0.95:
                continue
            if sc < thr:
                continue
            t = float(r["t_s"])
            ev.append((t, k, r["clip"], sc, float(r["offset_db"]) if r["offset_db"] not in ("", "nan") else float("nan"),
                       f"gain vs file {float(r['gain_vs_file_db']):.1f} dB, spatial_blend {r['spatial_blend']}"))
        # bed excerpts (long clips): report playback starts found by >= 2 excerpts agreeing within 0.05 s
        exs = [r for r in rows if r["kind"] == "excerpt" and float(r["score"]) >= 0.3]
        groups = []
        for r in sorted(exs, key=lambda r: (r["clip"], float(r["t_s"]))):
            if groups and groups[-1][0] == r["clip"] and abs(float(r["t_s"]) - groups[-1][1][-1]) < 0.05:
                groups[-1][1].append(float(r["t_s"])); groups[-1][2].append(r)
            else:
                groups.append([r["clip"], [float(r["t_s"])], [r]])
        for clip, ts, rr in groups:
            if len(ts) >= 2 or max(float(x["score"]) for x in rr) >= 0.8:
                bestr = max(rr, key=lambda x: float(x["score"]))
                ev.append((float(st.median(ts)), "other", clip, float(bestr["score"]), float(bestr["offset_db"]) if bestr["offset_db"] not in ("", "nan") else float("nan"),
                           f"long clip (bed/music) playback start (loop start if repeated), {len(ts)} excerpt hit(s); gain vs file {float(bestr['gain_vs_file_db']):.1f} dB"))
    if a.steps and os.path.exists(a.steps):
        known = [(r[0], r[1]) for r in runs_out]
        for r in csv.DictReader(open(a.steps)):
            f, l = float(r["first_s"]), float(r["last_s"])
            if any(not (l < k0 - 1 or f > k1 + 1) for k0, k1 in known):
                continue
            ev.append((f, "footstep_run", "", float("nan"), float("nan"),
                       f"{r['n_steps']} onsets to t={l:.2f}s, median interval {float(r['median_interval_s']):.2f}s (auto onset detector, unverified)"))
            runs_out.append((f, l, int(r["n_steps"]), float(r["median_interval_s"]), "auto", "?", float("nan")))
    if a.jumps:
        sys.path.insert(0, HERE)
        import cut_segments as cs
        have = [e[0] for e in ev]
        for t, d, lv, base in cs.level_jumps(cs._load_rows(a.rec)):
            if any(abs(t - h) < 4 for h in have):
                continue
            if base < -100:
                ev.append((t, "other", "", float("nan"), float("nan"), f"level rise from digital silence to {lv:.0f} dBFS (scene or video start)"))
            else:
                ev.append((t, "other", "", float("nan"), float("nan"), f"candidate: level jump +{d:.0f} dB in 1 s to {lv:.0f} dBFS, not matched (auto)"))
    if a.manual and os.path.exists(a.manual):
        for r in csv.DictReader(open(a.manual)):
            if r["rec_id"] != a.rec:
                continue
            t = float(r["t_s"])
            ev = [e for e in ev if not (abs(e[0] - t) < 3 and e[1] == "other" and not e[2])]  # replace unmatched candidates
            ev.append((t, r["kind"], r.get("matched_clip", ""), float("nan"), float("nan"), r["notes"]))
    ev.sort(key=lambda e: e[0])
    out = a.out or os.path.join(WORK, "seg", f"events_{a.rec}.csv")
    with open(out, "a" if a.append else "w", newline="") as fh:
        w = csv.writer(fh)
        if not a.append:
            w.writerow(HDR)
        for t, k, c, sc, off, n in ev:
            w.writerow([a.rec, ep, f"{t:.2f}", k, c, "" if math.isnan(sc) else f"{sc:.3f}", "" if math.isnan(off) else f"{off:.1f}", n])
    if a.runs:
        with open(a.runs, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["first_s", "last_s", "n_steps", "median_interval_s", "src", "surface", "gain_vs_file_db"])
            for r in sorted(runs_out):
                w.writerow([f"{r[0]:.3f}", f"{r[1]:.3f}", r[2], f"{r[3]:.3f}", r[4], r[5], "" if math.isnan(r[6]) else f"{r[6]:.1f}"])
    print(out, len(ev), "events", len(runs_out), "step runs")


if __name__ == "__main__":
    main()
