#!/usr/bin/env python3
"""T16: locate known game clips (decoded Ep 1 clips, WORK/clips) in a recording by normalised cross-correlation.

Two stages: (1) search on 16 kHz mono (band 100-6500 Hz) with the whole clip (<= LONG_S) or K excerpts of a long
clip (beds); (2) refine lag and least-squares gain at 48 kHz in the 100-8000 Hz band.
Gain g solves rec ~ g * clip (mono mean of the channels), reported as gain_vs_file_db = 20 log10 g.
offset_db = gain_vs_file_db - as_built_gain_db, where as_built_gain_db = 20 log10(AudioSource volume x scale)
from clip_as_built.csv (2D sources only give a clean calibration; 3D sources are attenuated by distance).
A clean calibration of the recording chain (player volume, capture, uploader normalisation) is offset_db ~ constant.

Usage: python -I match_clips.py REC_ID [--out CSV] [--clips DIR] [--thr 0.3] [--jobs 3]
       python -I match_clips.py REC_ID --track "CLIP NAME" START_S END_S [--loop] [--win 10]
         bed tracking: with the playback start known (from an earlier match), least-squares gain and NCC per window.
No game data inside: clip names come from the folder, metadata from evidence/files/clip_as_built.csv.
"""
import argparse, csv, glob, math, os, sys
import numpy as np
from scipy import signal
import soundfile as sf
from multiprocessing import Pool

WORK = os.environ.get("FTF_WORK", "/home/user/ftf_audio_work")
HERE = os.path.dirname(os.path.abspath(__file__))
AS_BUILT = os.path.join(HERE, "..", "..", "evidence", "files", "clip_as_built.csv")
LONG_S = 15.0
FS = 48000
FS_LO = 16000
_G = {}


def mono48(path):
    x, fs = sf.read(path, dtype="float32", always_2d=True)
    m = x.mean(axis=1)
    if fs != FS:  # some clips are 44.1 kHz; the recording WAVs are always 48 kHz
        g = math.gcd(fs, FS)
        m = signal.resample_poly(m, FS // g, fs // g).astype(np.float32)
    return m


def band(x, lo, hi, fs):
    sos = signal.butter(4, [lo, hi], "bandpass", fs=fs, output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def ncc_search(rec_lo, ref_lo, cum_lo):
    """Return NCC curve over all lags of ref_lo in rec_lo (valid)."""
    M = len(ref_lo)
    cc = signal.oaconvolve(rec_lo, ref_lo[::-1], mode="valid")
    ee = cum_lo[M:] - cum_lo[:-M]
    yy = float(np.dot(ref_lo.astype(np.float64), ref_lo.astype(np.float64)))
    return cc / np.sqrt(np.maximum(ee, 1e-12) * yy + 1e-30)


def peaks(ncc, M, thr, nmax=60):
    n = ncc.copy()
    out = []
    ex = max(1, int(M * 0.6))
    for _ in range(nmax):
        k = int(np.argmax(n))
        v = float(n[k])
        if v < thr:
            break
        out.append((k, v))
        n[max(0, k - ex):k + ex] = -1
    return out


def refine(rec48, ref48, k_lo):
    """refine lag at 48 kHz around k_lo*3 (+-6 samples); return lag, ncc, gain_db."""
    M = len(ref48)
    c0 = int(k_lo * FS / FS_LO)
    best = None
    ref64 = ref48.astype(np.float64)
    yy = float(np.dot(ref64, ref64))
    for lag in range(max(0, c0 - 8), min(len(rec48) - M, c0 + 8) + 1):
        e = rec48[lag:lag + M].astype(np.float64)
        ee = float(np.dot(e, e))
        ey = float(np.dot(e, ref64))
        if ee <= 0:
            continue
        s = ey / math.sqrt(ee * yy)
        if best is None or s > best[1]:
            best = (lag, s, ey / yy)
    if best is None:
        return None
    lag, s, g = best
    gdb = 20 * math.log10(abs(g)) if g != 0 else float("nan")
    return lag, s, gdb


def work(args):
    name, path, thr = args
    rec48, rec_lo, cum_lo = _G["rec48"], _G["rec_lo"], _G["cum_lo"]
    ref = mono48(path)
    dur = len(ref) / FS
    ref48 = band(ref, 100, 8000, FS)
    ref_lo = band(signal.resample_poly(ref, 1, 3), 100, 6500, FS_LO)
    rows = []
    if dur <= LONG_S:
        if len(ref_lo) < 400 or np.dot(ref_lo, ref_lo) < 1e-9:
            return name, rows
        n = ncc_search(rec_lo, ref_lo, cum_lo)
        t = max(thr, 6 / math.sqrt(len(ref_lo)))
        for k, v in peaks(n, len(ref_lo), t):
            r = refine(rec48, ref48, k)
            if r:
                rows.append(dict(clip=name, kind="whole", clip_offset_s=0.0, t_s=r[0] / FS, score=r[1], gain_db=r[2], dur_s=dur))
    else:
        # long bed: excerpts of 8 s at several positions; implied start = t_rec - t_excerpt
        L = int(8 * FS_LO)
        K = 5
        starts = [int(f * (len(ref_lo) - L)) for f in np.linspace(0.05, 0.95, K)]
        for s0 in starts:
            ex_lo = ref_lo[s0:s0 + L]
            if np.dot(ex_lo, ex_lo) < 1e-9:
                continue
            n = ncc_search(rec_lo, ex_lo, cum_lo)
            for k, v in peaks(n, L, max(thr, 0.08), nmax=6):
                ex48 = ref48[int(s0 * 3):int(s0 * 3) + L * 3]
                r = refine(rec48, ex48, k)
                if r:
                    rows.append(dict(clip=name, kind="excerpt", clip_offset_s=s0 / FS_LO, t_s=r[0] / FS - s0 / FS_LO,
                                     score=r[1], gain_db=r[2], dur_s=dur))
    return name, rows


def init(rec48, rec_lo, cum_lo):
    _G["rec48"], _G["rec_lo"], _G["cum_lo"] = rec48, rec_lo, cum_lo


def load_as_built():
    d = {}
    if os.path.exists(AS_BUILT):
        for r in csv.DictReader(open(AS_BUILT)):
            d.setdefault(r["clip"], []).append(r)
    return d


def track(rec_id, clip, start, end, loop=False, win=10.0, clips=os.path.join(WORK, "clips")):
    """Windowed gain of a bed clip whose playback start (s, in the recording) is known."""
    rec = mono48(os.path.join(WORK, "recordings", rec_id, "audio_48k_f32.wav"))
    ref = mono48(os.path.join(clips, clip + ".wav"))
    r48, c48 = band(rec, 150, 3000, FS), band(ref, 150, 3000, FS)
    out = []
    t = max(0.0, start)
    while t + win <= end + 1e-6 and t + win <= len(rec) / FS:
        a = int(t * FS)
        pos = (t - start)
        if loop:
            pos = pos % (len(ref) / FS)
        elif pos + win > len(ref) / FS:
            break
        b = int(pos * FS)
        n = int(win * FS)
        if b + n > len(c48):  # window straddles the loop point: skip
            t += win
            continue
        e, y = r48[a:a + n].astype(np.float64), c48[b:b + n].astype(np.float64)
        yy, ee, ey = float(y @ y), float(e @ e), float(e @ y)
        if yy <= 1e-12:  # silent part of the clip
            t += win
            continue
        out.append((t, ey / math.sqrt(yy * ee + 1e-30), 20 * math.log10(abs(ey / yy) + 1e-12),
                    10 * math.log10(ee / n + 1e-20)))
        t += win
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rec")
    ap.add_argument("--track", nargs=3, metavar=("CLIP", "START_S", "END_S"))
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--win", type=float, default=10.0)
    ap.add_argument("--out")
    ap.add_argument("--clips", default=os.path.join(WORK, "clips"))
    ap.add_argument("--thr", type=float, default=0.3)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only")
    ap.add_argument("--maxdur", type=float, default=1e9, help="skip clips longer than this (s), e.g. 15 to skip beds")
    a = ap.parse_args()
    if a.track:
        print("t_s,ncc,gain_vs_file_db,rec_rms_db")
        for t, n, g, l in track(a.rec, a.track[0], float(a.track[1]), float(a.track[2]), a.loop, a.win, a.clips):
            print(f"{t:.1f},{n:.3f},{g:.2f},{10*math.log10(10**(l/10)):.1f}")
        return
    rec = mono48(os.path.join(WORK, "recordings", a.rec, "audio_48k_f32.wav"))
    rec48 = band(rec, 100, 8000, FS)
    rec_lo = band(signal.resample_poly(rec, 1, 3), 100, 6500, FS_LO)
    cum_lo = np.concatenate([[0.0], np.cumsum(rec_lo.astype(np.float64) ** 2)])
    paths = sorted(glob.glob(os.path.join(a.clips, "*.wav")))
    if a.only:
        paths = [p for p in paths if a.only.lower() in os.path.basename(p).lower()]
    ab = load_as_built()
    out = a.out or os.path.join(WORK, "seg", f"match_{a.rec}.csv")
    jobs = [(os.path.splitext(os.path.basename(p))[0], p, a.thr) for p in paths
            if sf.info(p).duration <= a.maxdur]
    with Pool(a.jobs, initializer=init, initargs=(rec48, rec_lo, cum_lo)) as pool, open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rec_id", "clip", "kind", "t_s", "clip_offset_s", "score", "gain_vs_file_db", "as_built_gain_db",
                    "spatial_blend", "offset_db", "dur_s", "contexts"])
        for name, rows in pool.imap_unordered(work, jobs):
            ctx = ab.get(name, [])
            for r in rows:
                gains = sorted({float(c["gain_db"]) for c in ctx if c.get("gain_db") not in ("", None)})
                g_as = gains[-1] if gains else float("nan")  # loudest context; ambiguous when several are listed
                sb = ctx[0]["spatial_blend"] if ctx else ""
                off = r["gain_db"] - g_as if gains else float("nan")
                w.writerow([a.rec, name, r["kind"], f"{r['t_s']:.3f}", f"{r['clip_offset_s']:.2f}", f"{r['score']:.3f}",
                            f"{r['gain_db']:.2f}", f"{g_as:.2f}", sb, f"{off:.2f}", f"{r['dur_s']:.2f}",
                            "|".join(sorted({c['scene'] + ':' + c['source_object'] for c in ctx}))])
            fh.flush()
            print(name, len(rows), flush=True)


if __name__ == "__main__":
    main()
