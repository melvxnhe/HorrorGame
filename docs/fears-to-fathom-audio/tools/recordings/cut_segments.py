#!/usr/bin/env python3
"""T16 helper: contact sheets for scene identification, per-second audio features, voice flags,
and building segments.csv from a hand-made annotation file.  No game data inside.

Subcommands (run with `python -I`; WORK = /home/user/ftf_audio_work):
  sheets   REC [--step S] [--start A --end B] [--cols 5 --rows 5] [--out DIR]
           contact sheets (thumbnails with burned-in timestamps) from video_lowres.mp4
  features REC [--out CSV]
           per-second table: rms_dbfs, band shares, voiced-frame fraction, f0, f0 variation (voice-like flag = voiced
           >= 25 % of frames, f0 85-300 Hz, moving pitch; tonal music/bells can trigger it: heuristic only)
  beds REC | steps REC | jumps REC | frames REC OUT.jpg T...
           stable-level windows; periodic broadband onsets (footstep-like runs); sudden level rises; frame sheet at times
  build    REC ANNOT.csv OUT.csv [--runs RUNS.csv --run-src clip,auto --min-bed S --span DB]
           annotation rows: start_s,end_s,scene,location,state,music_overlay,usable,notes[,speech]; usable 'bed?' lets the
           builder cut footstep runs and stable-level bed windows out of the span; speech label from the voice-like flags
  cut      REC START END OUT.wav
           cut a segment from audio_48k_f32.wav
"""
import argparse, csv, os, subprocess, sys, math
import numpy as np
from scipy import signal

WORK = os.environ.get("FTF_WORK", "/home/user/ftf_audio_work")
REC = os.path.join(WORK, "recordings")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def sheets(rec, step=5.0, start=0.0, end=None, cols=5, rows=5, out=None, tw=256):
    vid = os.path.join(REC, rec, "video_lowres.mp4")
    out = out or os.path.join(WORK, "seg", "sheets", rec)
    os.makedirs(out, exist_ok=True)
    if end is None:
        d = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vid])
        end = float(d)
    per = cols * rows
    t = start
    k = 0
    while t < end:
        n = min(per, int(math.ceil((end - t) / step)))
        # timestamp text = start + frame index * step
        vf = (f"fps=1/{step},select='gte(t,0)',scale={tw}:-2,"
              f"drawtext=fontfile={FONT}:text='%{{eif\\:{t}+n*{step}\\:d}}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6,"
              f"tile={cols}x{rows}")
        fn = os.path.join(out, f"sheet_{int(t):06d}.jpg")
        cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-t", str(n * step), "-i", vid, "-vf", vf,
               "-frames:v", "1", "-q:v", "4", fn]
        subprocess.run(cmd, check=True)
        print(fn, f"{t:.0f}-{t + n * step:.0f}s")
        t += n * step
        k += 1


def _pitch_frames(m16, fs=16000, frame=400, hop=160):
    """Per 10 ms frame: energy (dB), voicing (normalised autocorrelation peak at 80-350 Hz) and f0 (Hz)."""
    n = (len(m16) - frame) // hop
    if n <= 0:
        return np.zeros(0), np.zeros(0), np.zeros(0)
    idx = np.arange(frame)[None, :] + hop * np.arange(n)[:, None]
    fr = m16[idx] * np.hanning(frame)[None, :]
    en = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-20)
    nf = 1024
    sp = np.fft.rfft(fr, nf, axis=1)
    ac = np.fft.irfft(np.abs(sp) ** 2, nf, axis=1)[:, :frame]
    ac = ac / (ac[:, :1] + 1e-20)
    lo, hi = int(fs / 350), int(fs / 80)
    seg = ac[:, lo:hi]
    k = np.argmax(seg, axis=1)
    return en, seg[np.arange(n), k], fs / (lo + k)


def features(rec, outcsv=None, wav=None):
    """Per-second table (streamed in 60 s blocks): rms_dbfs, band shares, voicing fraction, f0 median/variation."""
    import soundfile as sf
    wav = wav or os.path.join(REC, rec, "audio_48k_f32.wav")
    outcsv = outcsv or os.path.join(WORK, "seg", f"feat_{rec}.csv")
    os.makedirs(os.path.dirname(outcsv), exist_ok=True)
    f = sf.SoundFile(wav)
    fs = f.samplerate
    sos_v = signal.butter(4, [300, 3400], "bandpass", fs=fs, output="sos")
    sos_l = signal.butter(4, 200, "lowpass", fs=fs, output="sos")
    sos_h = signal.butter(4, 6000, "highpass", fs=fs, output="sos")
    sos_s = signal.butter(4, [80, 4000], "bandpass", fs=16000, output="sos")
    out = []
    sec = 0
    f0hist = []  # (voiced_frac, f0 median) per second, for window variation
    rows = []
    while True:
        x = f.read(60 * fs, dtype="float32", always_2d=True)
        if len(x) == 0:
            break
        m = x.mean(axis=1)
        v = signal.sosfilt(sos_v, m); l = signal.sosfilt(sos_l, m); h = signal.sosfilt(sos_h, m)
        m16 = signal.sosfilt(sos_s, signal.resample_poly(m, 1, 3)).astype(np.float32)
        en, vo, f0 = _pitch_frames(m16)
        nsec = len(m) // fs
        for i in range(nsec):
            s_ = slice(i * fs, (i + 1) * fs)
            p = np.mean(m[s_] ** 2) + 1e-20
            pv, pl, ph = np.mean(v[s_] ** 2) + 1e-20, np.mean(l[s_] ** 2) + 1e-20, np.mean(h[s_] ** 2) + 1e-20
            a, b = i * 100, min(len(en), (i + 1) * 100)
            e_, v_, f_ = en[a:b], vo[a:b], f0[a:b]
            # a frame counts as voiced if its pitch correlation > 0.55 and it is not near-silent
            vm = (v_ > 0.55) & (e_ > en.max() - 45 if len(en) else False)
            vf = float(vm.mean()) if len(vm) else 0.0
            f0m = float(np.median(f_[vm])) if vm.sum() >= 5 else 0.0
            f0sd = float(np.std(np.log(f_[vm]))) if vm.sum() >= 5 else 0.0
            rows.append([sec, 10 * math.log10(p), 10 * math.log10(pl / p), 10 * math.log10(pv / p), 10 * math.log10(ph / p), vf, f0m, f0sd])
            sec += 1
    with open(outcsv, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["t_s", "rms_dbfs", "lf_share_db", "voice_share_db", "hf_share_db", "voiced_frac", "f0_hz", "f0_logsd"])
        for r in rows:
            w.writerow([r[0]] + [round(x, 3) for x in r[1:]])
    print(outcsv, len(rows), "s")
    return rows


def voice_flags(rows, rms_min=-65.0):
    """Per-second voice flag from the 3 s neighbourhood: voiced frames >= 25 %, f0 in 85-300 Hz, and pitch
    that moves (log f0 SD >= 0.05 within the second or a change of > 6 % between neighbours), which separates
    speech from steady tonal drones. Heuristic only (nobody can listen)."""
    n = len(rows)
    flags = []
    for i in range(n):
        lo, hi = max(0, i - 1), min(n, i + 2)
        nb = rows[lo:hi]
        ok = [r for r in nb if r[5] >= 0.25 and 85 <= r[6] <= 300 and r[1] > rms_min]
        if len(ok) >= 2:
            f0s = [r[6] for r in ok]
            moves = max(f0s) / min(f0s) > 1.06 or max(r[7] for r in ok) >= 0.05
            flags.append(bool(moves))
        else:
            flags.append(False)
    return flags


def label_speech(rows, a, b, flags=None):
    flags = flags if flags is not None else voice_flags(rows)
    a, b = int(a), int(min(b, len(flags)))
    if b <= a:
        return "none", 0.0
    share = sum(flags[a:b]) / (b - a)
    return ("none" if share < 0.05 else "some" if share < 0.35 else "heavy"), share


def build(rec, annot, outcsv, append=False, runs_csv=None, min_bed=20.0, span_db=5.0, max_bed=60.0, run_src=None):
    """Partition the annotated spans (start_s,end_s,scene,location,state,music_overlay,usable,notes[,speech]).
    A span with usable == 'bed?' is split: footstep runs from RUNS_CSV (first_s,last_s,...) become rows with
    usable_for=footsteps and state=walk (run = first step - 0.4 s .. last step + 0.6 s); stable-level windows (find_beds)
    in the remainder become usable_for=bed; the rest stays usable_for=none. Other spans are written as they are.
    Speech label per row from the voice-like flags unless the annotation gives one."""
    rows = _load_rows(rec)
    flags = voice_flags(rows)
    ep = rec.split("-")[1][1:2]
    runs = []
    if runs_csv and os.path.exists(runs_csv):
        for r in csv.DictReader(open(runs_csv)):
            if run_src and r["src"] not in run_src:
                continue
            runs.append((float(r["first_s"]) - 0.4, float(r["last_s"]) + 0.6, r))
    beds = find_beds(rows, min_bed, max_bed, span_db)
    hdr = ["rec_id", "episode", "start_s", "end_s", "scene", "location", "state", "speech", "music_overlay", "usable_for", "notes"]
    mode = "a" if append else "w"
    out = []

    def emit(w, a_, b_, r, state, usable, note):
        sp, share = label_speech(rows, a_, b_, flags)
        if r.get("speech"):
            sp = r["speech"]
        n = (r.get("notes", "") + " " + note).strip()
        if share > 0 and not r.get("speech"):
            n += f" [voice-like flag share {share:.2f}]"
        w.writerow([rec, ep, f"{a_:g}", f"{b_:g}", r["scene"], r["location"], state, sp, r.get("music_overlay", "no"), usable, n.strip()])

    with open(outcsv, mode, newline="") as fh:
        w = csv.writer(fh)
        if not append:
            w.writerow(hdr)
        for r in csv.DictReader(open(annot)):
            a0, b0 = float(r["start_s"]), float(r["end_s"])
            if r["usable"] != "bed?":
                emit(w, a0, b0, r, r["state"], r["usable"], "")
                continue
            cut_pts = []  # (start, end, kind, extra)
            for f, l, rr in runs:
                if f >= a0 - 0.5 and l <= b0 + 0.5:
                    cut_pts.append((max(a0, f), min(b0, l), "steps", rr))
            cut_pts.sort(key=lambda x: x[0])
            # remainder intervals
            rem, cur = [], a0
            for f, l, k, rr in cut_pts:
                if f > cur:
                    rem.append((cur, f))
                cur = max(cur, l)
            if cur < b0:
                rem.append((cur, b0))
            items = [(f, l, "steps", rr) for f, l, k, rr in cut_pts]
            for ra, rb in rem:
                got = False
                pos = ra
                for bs, be, med in beds:
                    s_, e_ = max(bs, ra), min(be, rb)
                    if e_ - s_ >= min_bed:
                        if s_ > pos:
                            items.append((pos, s_, "none", None))
                        items.append((s_, e_, "bed", med))
                        pos = e_
                        got = True
                if pos < rb:
                    items.append((pos, rb, "none", None))
            items.sort(key=lambda x: x[0])
            for f, l, k, extra in items:
                if l - f < 0.5:
                    continue
                if k == "steps":
                    note = (f"footstep run {extra['n_steps']} steps, median interval {float(extra['median_interval_s']):.2f} s, "
                            f"{extra['src']}-detected, surface {extra['surface']}")
                    emit(w, f, l, r, "walk", "footsteps", note)
                elif k == "bed":
                    emit(w, f, l, r, r["state"], "bed", f"stable window, median {extra:.1f} dBFS (1 s RMS within {span_db:g} dB)")
                else:
                    emit(w, f, l, r, r["state"], "none", "remainder (events or level changes)")


def cut(rec, a, b, out):
    import soundfile as sf
    wav = os.path.join(REC, rec, "audio_48k_f32.wav")
    f = sf.SoundFile(wav)
    f.seek(int(a * f.samplerate))
    x = f.read(int((b - a) * f.samplerate), dtype="float32")
    sf.write(out, x, f.samplerate, subtype="FLOAT")


def _load_rows(rec, featfile=None):
    fn = featfile or os.path.join(WORK, "seg", f"feat_{rec}.csv")
    return [[float(x) for x in r] for r in list(csv.reader(open(fn)))[1:]]


def find_beds(rows, min_s=20, max_s=60, span_db=6.0, floor_db=-70.0):
    """Runs of >= min_s seconds whose 1 s RMS (dBFS) stays within span_db, with no voice-like flag.
    Greedy from the start; windows are cut at max_s. Returns [(start, end, median_rms)]."""
    flags = voice_flags(rows)
    r = [x[1] for x in rows]
    n = len(r)
    out = []
    i = 0
    while i < n - min_s:
        j = i
        lo = hi = r[i]
        while j + 1 < n and (j + 1 - i) < max_s:
            lo2, hi2 = min(lo, r[j + 1]), max(hi, r[j + 1])
            if hi2 - lo2 > span_db or flags[j + 1] or r[j + 1] < floor_db:
                break
            lo, hi = lo2, hi2
            j += 1
        if (j + 1 - i) >= min_s and not flags[i]:
            seg = sorted(r[i:j + 1])
            out.append((i, j + 1, seg[len(seg) // 2]))
            i = j + 1
        else:
            i += 1
    return out


def footstep_runs(rec, wav=None, min_steps=4, chunk_s=30.0):
    """Periodic broadband onsets (audiometrics.detect_onsets) grouped into runs whose successive intervals stay within
    +-18 % of the run median and 0.45-1.4 s (walk 0.74, sprint 0.6, crouch 1.24 in Ep 1 code). Returns
    [(first_onset, last_onset, n, median_interval)]. Heuristic: tonal/percussive sounds with regular spacing also pass."""
    import soundfile as sf
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import audiometrics as am
    wav = wav or os.path.join(REC, rec, "audio_48k_f32.wav")
    f = sf.SoundFile(wav)
    fs = f.samplerate
    on = []
    t0 = 0.0
    while True:
        x = f.read(int(chunk_s * fs), dtype="float32", always_2d=True)
        if len(x) < fs:
            break
        m = x.mean(axis=1)
        for o in am.detect_onsets(m, fs):
            on.append(t0 + float(o))
        t0 += len(x) / fs
    on = np.array(sorted(on))
    runs = []
    i = 0
    while i < len(on) - 1:
        j = i
        ivs = []
        while j + 1 < len(on):
            d = on[j + 1] - on[j]
            if not (0.45 <= d <= 1.4):
                break
            if ivs and abs(d - float(np.median(ivs))) > 0.30 * float(np.median(ivs)) + 0.03:
                break
            ivs.append(d)
            j += 1
        if j - i + 1 >= min_steps:
            runs.append((float(on[i]), float(on[j]), j - i + 1, float(np.median(ivs))))
            i = j + 1
        else:
            i += 1
    return runs, on


def level_jumps(rows, jump_db=12.0, pre=(12, 2), min_abs=-32.0, refractory=20):
    """Sudden level rises: 1 s RMS minus the median of the window [t-pre[0], t-pre[1]] >= jump_db and level >= min_abs dBFS.
    Candidate scare/sting onsets with 1 s resolution (refine with audiometrics.detect_onsets); nothing is labelled by ear."""
    r = np.array([x[1] for x in rows])
    out = []
    last = -1e9
    for t in range(pre[0], len(r)):
        base = float(np.median(r[t - pre[0]:t - pre[1]]))
        d = r[t] - base
        if d >= jump_db and r[t] >= min_abs and t - last >= refractory:
            out.append((t, float(d), float(r[t]), base))
            last = t
    return out


def frames_at(rec, times, out, tw=270, cols=6, offset=0.5):
    """Contact sheet of single frames at the given times (s) with the time burned in (check candidate events by eye)."""
    vid = os.path.join(REC, rec, "video_lowres.mp4")
    tmp = os.path.join(os.path.dirname(out), "tmp_" + os.path.basename(out).replace(".jpg", ""))
    os.makedirs(tmp, exist_ok=True)
    files = []
    for i, t in enumerate(times):
        fn = os.path.join(tmp, f"f{i:03d}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t + offset:.2f}", "-i", vid, "-frames:v", "1",
                        "-vf", f"scale={tw}:-2,drawtext=fontfile={FONT}:text='{t:.0f}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6", fn], check=True)
        files.append(fn)
    rows = int(math.ceil(len(files) / cols))
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{f}'\nduration 1\n" for f in files))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", f"tile={cols}x{rows}", "-frames:v", "1", out], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sheets"); s.add_argument("rec"); s.add_argument("--step", type=float, default=5.0)
    s.add_argument("--start", type=float, default=0.0); s.add_argument("--end", type=float)
    s.add_argument("--cols", type=int, default=5); s.add_argument("--rows", type=int, default=5)
    s.add_argument("--out"); s.add_argument("--tw", type=int, default=256)
    s = sp.add_parser("features"); s.add_argument("rec"); s.add_argument("--out")
    s = sp.add_parser("build"); s.add_argument("rec"); s.add_argument("annot"); s.add_argument("out"); s.add_argument("--append", action="store_true")
    s.add_argument("--runs"); s.add_argument("--run-src", default=None, help="comma list of run sources to keep (clip,auto)"); s.add_argument("--min-bed", type=float, default=20.0); s.add_argument("--span", type=float, default=5.0)
    s = sp.add_parser("beds"); s.add_argument("rec"); s.add_argument("--min", type=float, default=20); s.add_argument("--max", type=float, default=60)
    s.add_argument("--span", type=float, default=6.0)
    s = sp.add_parser("steps"); s.add_argument("rec"); s.add_argument("--out"); s.add_argument("--min-steps", type=int, default=4)
    s = sp.add_parser("jumps"); s.add_argument("rec"); s.add_argument("--db", type=float, default=12.0)
    s = sp.add_parser("frames"); s.add_argument("rec"); s.add_argument("out"); s.add_argument("times", nargs="+", type=float)
    s = sp.add_parser("cut"); s.add_argument("rec"); s.add_argument("start", type=float); s.add_argument("end", type=float); s.add_argument("out")
    a = ap.parse_args()
    if a.cmd == "sheets":
        sheets(a.rec, a.step, a.start, a.end, a.cols, a.rows, a.out, a.tw)
    elif a.cmd == "features":
        features(a.rec, a.out)
    elif a.cmd == "build":
        build(a.rec, a.annot, a.out, a.append, a.runs, a.min_bed, a.span, run_src=(a.run_src.split(',') if a.run_src else None))
    elif a.cmd == "beds":
        for b in find_beds(_load_rows(a.rec), a.min, a.max, a.span):
            print(f"{b[0]},{b[1]},{b[2]:.1f}")
    elif a.cmd == "frames":
        frames_at(a.rec, a.times, a.out)
    elif a.cmd == "jumps":
        for t, d, lv, base in level_jumps(_load_rows(a.rec), a.db):
            print(f"{t},{d:.1f},{lv:.1f},{base:.1f}")
    elif a.cmd == "steps":
        runs, on = footstep_runs(a.rec, min_steps=a.min_steps)
        out = a.out or os.path.join(WORK, "seg", f"steps_{a.rec}.csv")
        with open(out, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["first_s", "last_s", "n_steps", "median_interval_s"])
            for r in runs:
                w.writerow([f"{r[0]:.3f}", f"{r[1]:.3f}", r[2], f"{r[3]:.3f}"])
        np.savetxt(out.replace(".csv", "_onsets.txt"), on, fmt="%.3f")
        print(out, len(runs), "runs", len(on), "onsets")
    else:
        cut(a.rec, a.start, a.end, a.out)
