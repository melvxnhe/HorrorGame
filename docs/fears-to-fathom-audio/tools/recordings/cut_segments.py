#!/usr/bin/env python3
"""T16 helper: contact sheets for scene identification, per-second audio features, voice flags,
and building segments.csv from a hand-made annotation file.  No game data inside.

Subcommands (run with `python -I`; WORK = /home/user/ftf_audio_work):
  sheets   REC [--step S] [--start A --end B] [--cols 5 --rows 5] [--out DIR]
           contact sheets (thumbnails with burned-in timestamps) from video_lowres.mp4
  features REC [--out CSV]
           per-second table: rms_dbfs, lf/mid/hf shares, voice_mod (3-8 Hz modulation of the 300-3400 Hz band)
           and a boolean voice flag
  build    REC ANNOT.csv OUT.csv [--append]
           annotation rows: start_s,end_s,scene,location,state,music_overlay,usable_for,notes[,speech]
           adds the speech label from the features (none/some/heavy) unless given, writes segments.csv rows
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


def build(rec, annot, outcsv, append=False):
    rows = list(csv.reader(open(os.path.join(WORK, "seg", f"feat_{rec}.csv"))))[1:]
    rows = [[float(x) for x in r] for r in rows]
    flags = voice_flags(rows)
    ep = rec.split("-")[1][1:2]
    hdr = ["rec_id", "episode", "start_s", "end_s", "scene", "location", "state", "speech", "music_overlay", "usable_for", "notes"]
    mode = "a" if append else "w"
    with open(outcsv, mode, newline="") as fh:
        w = csv.writer(fh)
        if not append:
            w.writerow(hdr)
        for r in csv.DictReader(open(annot)):
            a, b = float(r["start_s"]), float(r["end_s"])
            sp, share = label_speech(rows, a, b, flags)
            if r.get("speech"):
                sp = r["speech"]
            note = r.get("notes", "")
            if share > 0:
                note += f" [voice-band flag share {share:.2f}]"
            w.writerow([rec, ep, a, b, r["scene"], r["location"], r["state"], sp, r.get("music_overlay", "no"),
                        r["usable_for"], note.strip()])


def cut(rec, a, b, out):
    import soundfile as sf
    wav = os.path.join(REC, rec, "audio_48k_f32.wav")
    f = sf.SoundFile(wav)
    f.seek(int(a * f.samplerate))
    x = f.read(int((b - a) * f.samplerate), dtype="float32")
    sf.write(out, x, f.samplerate, subtype="FLOAT")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("sheets"); s.add_argument("rec"); s.add_argument("--step", type=float, default=5.0)
    s.add_argument("--start", type=float, default=0.0); s.add_argument("--end", type=float)
    s.add_argument("--cols", type=int, default=5); s.add_argument("--rows", type=int, default=5)
    s.add_argument("--out"); s.add_argument("--tw", type=int, default=256)
    s = sp.add_parser("features"); s.add_argument("rec"); s.add_argument("--out")
    s = sp.add_parser("build"); s.add_argument("rec"); s.add_argument("annot"); s.add_argument("out"); s.add_argument("--append", action="store_true")
    s = sp.add_parser("cut"); s.add_argument("rec"); s.add_argument("start", type=float); s.add_argument("end", type=float); s.add_argument("out")
    a = ap.parse_args()
    if a.cmd == "sheets":
        sheets(a.rec, a.step, a.start, a.end, a.cols, a.rows, a.out, a.tw)
    elif a.cmd == "features":
        features(a.rec, a.out)
    elif a.cmd == "build":
        build(a.rec, a.annot, a.out, a.append)
    else:
        cut(a.rec, a.start, a.end, a.out)
