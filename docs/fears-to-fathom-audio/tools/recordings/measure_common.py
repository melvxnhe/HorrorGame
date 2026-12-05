#!/usr/bin/env python3
"""T17 shared helpers for the recording measurements (no game data in this file).

* paths of the local recordings (WORK, never in the repo) and of the evidence CSVs;
* `seg_id(rec, a, b)`: the segment key used in measurements.csv ("R-E1-a@68.0-83.0"; segments.csv has no id);
* `stream_measure(path, a, b)`: plan-section-4 metrics of a time span of a long WAV, read in blocks so an
  80-minute segment does not have to sit in memory. Loudness follows `audiometrics.loudness_stream` exactly
  (K-weighting with carried filter state, 100 ms block powers, momentary = 4 blocks, short-term = 30 blocks,
  BS.1770-4 gating, EBU Tech 3342 LRA); spectra are the Welch PSD of `audiometrics.psd` averaged over blocks;
  stereo correlation / side-mid ratio as `audiometrics.stereo_metrics` (sums carried over blocks).
  `self_test()` checks it against `audiometrics.measure` on a cut segment.
* `speech_seconds(path)`: per-second speech-likeness (see the docstring) used to re-check the T16 voice flag.
"""
from __future__ import annotations

import csv
import math
import os
import sys

import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import audiometrics as am  # noqa: E402

WORK = os.environ.get("FTF_WORK", "/home/user/ftf_audio_work")
REC = os.path.join(WORK, "recordings")
CLIPS = os.path.join(WORK, "clips")
EVID = os.path.join(HERE, "..", "..", "evidence")
RECEV = os.path.join(EVID, "recordings")
FS = 48000
T17_VERSION = "measure_t17 1.0 (2026-12-05)"


def wav(rec_id: str) -> str:
    return os.path.join(REC, rec_id, "audio_48k_f32.wav")


def seg_id(rec: str, a: float, b: float) -> str:
    return f"{rec}@{float(a):.1f}-{float(b):.1f}"


def read(rec_id: str, a: float, b: float) -> np.ndarray:
    """float64 (n, 2) slice [a, b) s of a recording."""
    f = sf.SoundFile(wav(rec_id))
    a = max(0, int(round(a * FS)))
    b = min(f.frames, int(round(b * FS)))
    f.seek(a)
    return f.read(b - a, dtype="float64", always_2d=True)


def read_clip(name: str) -> np.ndarray:
    """Decoded Ep 1 clip at 48 kHz, (n, ch) float64."""
    x, fs = am.load(os.path.join(CLIPS, name + ".wav"))
    return x


def segments():
    rows = list(csv.DictReader(open(os.path.join(RECEV, "segments.csv"))))
    for r in rows:
        r["start_s"], r["end_s"] = float(r["start_s"]), float(r["end_s"])
        r["seg_id"] = seg_id(r["rec_id"], r["start_s"], r["end_s"])
    return rows


def events():
    rows = list(csv.DictReader(open(os.path.join(RECEV, "events.csv"))))
    for r in rows:
        r["t_s"] = float(r["t_s"])
    return rows


def recordings_log():
    return {r["rec_id"]: r for r in csv.DictReader(open(os.path.join(RECEV, "recordings_log.csv")))}


# ----------------------------------------------------------------------------------------------------------
# streamed segment measurement
# ----------------------------------------------------------------------------------------------------------

def _psd_stats(f, p):
    """bands (dB re total >= 20 Hz), centroid, 85 % rolloff, hf cutoff (40 dB under 1 kHz, 1/6 oct) from a PSD:
    the formulas of audiometrics.band_energies / spectral_centroid / spectral_rolloff / hf_cutoff_hz."""
    out = {}
    s = f >= 20.0
    tot = p[s].sum()
    for name, lo, hi in am.BANDS:
        e = p[(f >= lo) & (f < hi)].sum()
        out["band_" + name] = am.db_pow(e / tot) if tot > 0 else float("nan")
    out["centroid_hz"] = float(np.sum(f[s] * p[s]) / tot) if tot > 0 else float("nan")
    c = np.cumsum(p[s])
    out["rolloff85_hz"] = float(f[s][np.searchsorted(c, 0.85 * c[-1])]) if c[-1] > 0 else float("nan")
    g = f > 0
    sm = am._smooth_log(f[g], p[g], 1 / 6)
    ref = sm[np.argmin(np.abs(f[g] - 1000.0))]
    ok = np.flatnonzero(10 * np.log10(np.maximum(sm, am.EPS) / ref) >= -40.0) if ref > 0 else []
    out["hf_cutoff_hz"] = float(f[g][ok[-1]]) if len(ok) else float("nan")
    return out


def stream_measure(path: str, a: float, b: float, block_s: float = 30.0, keep_series: bool = False) -> dict:
    info = sf.info(path)
    fs, nch = info.samplerate, info.channels
    assert fs == FS, "recordings are 48 kHz WAV"
    start, stop = max(0, int(round(a * fs))), min(info.frames, int(round(b * fs)))
    sos = am.k_weighting_sos(fs)
    zi = np.zeros((sos.shape[0], 2, nch))
    h100 = int(round(0.1 * fs))
    bs = h100 * int(round(block_s / 0.1))
    tps = [am._TruePeakState() for _ in range(nch)]
    p100, carry = [], np.zeros(0)
    sq, npk, n = 0.0, 0.0, 0
    psd_acc, psd_w, fq = None, 0, None
    sll = srr = slr = sdd = 0.0
    bcorr = []
    w04 = int(0.4 * fs)
    for blk in sf.blocks(path, blocksize=bs, start=start, stop=stop, dtype="float64", always_2d=True):
        y, zi = signal.sosfilt(sos, blk, axis=0, zi=zi)
        z = np.concatenate([carry, (y * y).sum(axis=1)])
        k = len(z) // h100
        p100.append(z[:k * h100].reshape(k, h100).mean(axis=1))
        carry = z[k * h100:]
        sq += float(np.sum(blk * blk))
        npk = max(npk, float(np.max(np.abs(blk))) if blk.size else 0.0)
        n += len(blk)
        for c in range(nch):
            tps[c].feed(blk[:, c])
        if len(blk) >= 8192:
            fq, pp = am.psd(blk, fs)
            wgt = 1 + (len(blk) - 8192) // 4096
            psd_acc = pp * wgt if psd_acc is None else psd_acc + pp * wgt
            psd_w += wgt
        if nch >= 2:
            L, R = blk[:, 0], blk[:, 1]
            sll += float(L @ L); srr += float(R @ R); slr += float(L @ R); sdd += float((L - R) @ (L - R))
            kb = len(L) // w04
            if kb:
                Lb, Rb = L[:kb * w04].reshape(kb, w04), R[:kb * w04].reshape(kb, w04)
                lr = np.einsum("ij,ij->i", Lb, Rb)
                d = np.sqrt(np.einsum("ij,ij->i", Lb, Lb) * np.einsum("ij,ij->i", Rb, Rb))
                okb = d > 1e-12 * w04
                bcorr.append(lr[okb] / d[okb])
    for st in tps:
        st.feed(np.zeros(11))
    p = np.concatenate(p100) if p100 else np.zeros(0)
    cs = np.concatenate([[0.0], np.cumsum(p)])

    def series(nb):
        return am._lufs((cs[nb:] - cs[:-nb]) / nb) if len(p) >= nb else np.zeros(0)

    mo, st_ = series(4), series(30)
    I = float("-inf")
    if len(mo):
        mp = (cs[4:] - cs[:-4]) / 4
        ok = mo > -70
        if ok.any():
            rel = -0.691 + 10 * math.log10(mp[ok].mean()) - 10
            ok &= mo > rel
            I = float(-0.691 + 10 * math.log10(mp[ok].mean()))
    v = st_[np.isfinite(st_) & (st_ > -70)]
    lra = float("nan")
    if len(v) >= 2:
        v = v[v > 10 * math.log10(np.mean(10 ** (v / 10))) - 20]
        if len(v) >= 2:
            lra = float(np.percentile(v, 95) - np.percentile(v, 10))
    rms = am.db_pow(sq / max(1, n * nch))
    out = {"duration_s": n / fs, "lufs_i": I, "lra_lu": lra,
           "momentary": am.series_stats(mo), "short_term": am.series_stats(st_),
           "peak_dbfs": am.db_amp(npk), "true_peak_dbtp": max(am.db_amp(t.peak) for t in tps), "rms_dbfs": rms,
           "crest_db": am.db_amp(npk) - rms,
           "silence_share": float(np.mean(mo < I - 30)) if len(mo) and np.isfinite(I) else float("nan")}
    if psd_acc is not None:
        out.update(_psd_stats(fq, psd_acc / psd_w))
        out["_psd"] = (fq, psd_acc / psd_w)
    if nch >= 2:
        den = math.sqrt(sll * srr)
        em = (sll + 2 * slr + srr) / 4
        bc = np.concatenate(bcorr) if bcorr else np.zeros(0)
        out.update({"stereo_corr": slr / den if den > 0 else float("nan"),
                    "stereo_corr_block_p50": float(np.percentile(bc, 50)) if len(bc) else float("nan"),
                    "side_mid_db": am.db_pow((sdd / 4) / em) if em > 0 else float("nan")})
    if keep_series:
        out["_mo"], out["_st"] = mo, st_
    return out


# ----------------------------------------------------------------------------------------------------------
# speech re-check
# ----------------------------------------------------------------------------------------------------------

def speech_seconds(path: str, a: float = 0.0, b: float | None = None):
    """Per-second speech-likeness of a recording span. Returns a list of dicts with
    t_s, voiced_frac (10 ms frames with normalised autocorrelation > 0.55 at an 85-300 Hz lag, as T16),
    f0_move (log-f0 SD of the voiced frames over the 3 s neighbourhood),
    smi (syllabic modulation index: share of the 300-3400 Hz envelope's modulation power (10 ms envelope,
    3 s window, mean removed) that lies at 2.5-8 Hz, versus 0.5-20 Hz; speech ~0.45-0.7, steady beds/drones,
    sustained tones and bells < 0.3, a 1.35 Hz footstep train ~0.2-0.35), and the combined flag
    speech = voiced_frac >= 0.25 and f0_move >= 0.05 and smi >= SMI_THR.
    Heuristic: nobody can listen. Calibrated in measure_segments.py --speech-calibration on R-E1-a (no
    commentary) against R-E5-a (facecam commentary)."""
    info = sf.info(path)
    fs = info.samplerate
    b = info.frames / fs if b is None else min(b, info.frames / fs)
    sos_v = signal.butter(4, [300, 3400], "bandpass", fs=fs, output="sos")
    sos_s = signal.butter(4, [80, 4000], "bandpass", fs=16000, output="sos")
    rows = []
    blk_s = 60
    t = a
    env_all, vf_all, f0_all = [], [], []
    while t < b - 1e-9:
        t2 = min(b, t + blk_s)
        x = sf.read(path, start=int(t * fs), stop=int(t2 * fs), dtype="float32", always_2d=True)[0]
        m = x.mean(axis=1).astype(np.float64)
        v = signal.sosfilt(sos_v, m)
        hop = int(0.01 * fs)
        k = len(v) // hop
        env_all.append(np.sqrt(np.mean(v[:k * hop].reshape(k, hop) ** 2, axis=1)))
        m16 = signal.sosfilt(sos_s, signal.resample_poly(m, 1, 3))
        frame, h16 = 400, 160
        nf = (len(m16) - frame) // h16
        if nf > 0:
            idx = np.arange(frame)[None, :] + h16 * np.arange(nf)[:, None]
            fr = m16[idx] * np.hanning(frame)[None, :]
            en = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-20)
            sp = np.fft.rfft(fr, 1024, axis=1)
            ac = np.fft.irfft(np.abs(sp) ** 2, 1024, axis=1)[:, :frame]
            ac = ac / (ac[:, :1] + 1e-20)
            lo, hi = int(16000 / 300), int(16000 / 85)
            seg = ac[:, lo:hi]
            kk = np.argmax(seg, axis=1)
            vo = seg[np.arange(nf), kk]
            f0 = 16000 / (lo + kk)
            voiced = (vo > 0.55) & (en > en.max() - 45)
            pad = k - nf
            vf_all.append(np.concatenate([voiced, np.zeros(max(0, pad), bool)])[:k])
            f0_all.append(np.concatenate([f0, np.zeros(max(0, pad))])[:k])
        else:
            vf_all.append(np.zeros(k, bool)); f0_all.append(np.zeros(k))
        t = t2
    env = np.concatenate(env_all); vf = np.concatenate(vf_all); f0 = np.concatenate(f0_all)
    nsec = int(len(env) // 100)
    fm = np.fft.rfftfreq(300, 0.01)
    sel_s = (fm >= 2.5) & (fm <= 8.0)
    sel_t = (fm >= 0.5) & (fm <= 20.0)
    for i in range(nsec):
        lo3, hi3 = max(0, (i - 1) * 100), min(len(env), (i + 2) * 100)
        e = env[lo3:hi3]
        if len(e) == 300 and e.mean() > 1e-7:
            ee = e / e.mean() - 1.0
            P = np.abs(np.fft.rfft(ee * np.hanning(300))) ** 2
            smi = float(P[sel_s].sum() / max(P[sel_t].sum(), 1e-20))
        else:
            smi = float("nan")
        vsec = vf[i * 100:(i + 1) * 100]
        vfrac = float(vsec.mean())
        vv = vf[lo3:hi3]
        ff = f0[lo3:hi3][vv]
        f0_move = float(np.std(np.log(ff))) if len(ff) >= 10 else 0.0
        rows.append({"t_s": a + i, "voiced_frac": vfrac, "f0_move": f0_move, "smi": smi,
                     "rms_db": 20 * math.log10(float(np.sqrt(np.mean(env[i * 100:(i + 1) * 100] ** 2))) + 1e-12)})
    return rows


SMI_THR = 0.35  # calibration (measure_speech.py calibrate): R-E1-a false-positive 3.7 % of seconds, R-E5-a commentary spans 44 %


def speech_flag(r, smi_thr: float = SMI_THR) -> bool:
    return r["voiced_frac"] >= 0.25 and r["f0_move"] >= 0.05 and (r["smi"] >= smi_thr)


def self_test():
    """stream_measure must reproduce audiometrics.measure on a cut segment."""
    rec, a, b = "R-E1-a", 120.0, 180.0
    x = read(rec, a, b)
    ref = am.measure(x, FS, loop=False, decay=False, onsets=False)
    got = stream_measure(wav(rec), a, b, block_s=7.0)
    pairs = [("lufs_i", ref["lufs_i"], got["lufs_i"]), ("lra", ref["lra_lu"], got["lra_lu"]),
             ("st_p50", ref["short_term"]["p50"], got["short_term"]["p50"]),
             ("tp", ref["true_peak_dbtp"], got["true_peak_dbtp"]), ("corr", ref["stereo"]["corr"], got["stereo_corr"]),
             ("side_mid", ref["stereo"]["side_mid_db"], got["side_mid_db"]),
             ("centroid", ref["centroid_hz"], got["centroid_hz"]), ("bass", ref["bands_db"]["bass"], got["band_bass"]),
             ("air", ref["bands_db"]["air"], got["band_air"]), ("hf_cut", ref["hf_cutoff_hz"], got["hf_cutoff_hz"]),
             ("silence", ref["silence_share"], got["silence_share"])]
    for k, r_, g_ in pairs:
        print(f"{k:10s} library {r_:10.3f}  streamed {g_:10.3f}  diff {g_ - r_:+.3f}")


if __name__ == "__main__":
    self_test()


# ----------------------------------------------------------------------------------------------------------
# clip tracking (Ep 1 calibration and reuse checks)
# ----------------------------------------------------------------------------------------------------------

def _clip48(name):
    from scipy import signal as sg
    x, fs = sf.read(os.path.join(CLIPS, name + ".wav"), dtype="float64", always_2d=True)
    if fs != FS:
        g = math.gcd(fs, FS)
        x = sg.resample_poly(x, FS // g, fs // g, axis=0)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    return x


def track_clip(rec, clip, t_start, a, b, win=3.0, band=(60.0, 3000.0), loop=False, maxlag_s=0.25):
    """Windowed least-squares gain of a long clip (bed) whose playback starts at `t_start` (s, recording time)
    in [a, b]: both channels band-passed (zero-phase Butterworth), per window the lag (+-`maxlag_s`) with the
    largest |NCC| summed over L and R, gain = 20 log10(<rec, clip>/<clip, clip>) at that lag. Only windows
    with NCC >= 0.9 give a trustworthy gain (other sources mixed in lower the NCC and bias the gain).
    Returns rows (t, ncc, lag_ms, gain_db)."""
    sos = signal.butter(4, band, "bandpass", fs=FS, output="sos")
    off = max(0.0, a - 1.0)
    x = read(rec, off, b + 1.0)
    xb = signal.sosfiltfilt(sos, x, axis=0)
    c = _clip48(clip)
    cb = signal.sosfiltfilt(sos, c, axis=0)
    L = len(cb) / FS
    ml = int(maxlag_s * FS)
    out = []
    t = a
    while t + win <= b + 1e-9:
        pos = (t - t_start) % L if loop else (t - t_start)
        i0, n = int(pos * FS), int(win * FS)
        ia = int((t - off) * FS)
        if pos < 0 or i0 + n > len(cb) or ia - ml < 0 or ia + n + ml > len(xb):
            t += win
            continue
        y = cb[i0:i0 + n]
        yy = float((y * y).sum())
        if yy < 1e-12:
            t += win
            continue
        seg = xb[ia - ml:ia + n + ml]
        cc = sum(signal.fftconvolve(seg[:, k], y[::-1, k], mode="valid") for k in range(2))
        e2 = np.cumsum(np.concatenate([[0.0], (seg ** 2).sum(1)]))
        ee = e2[n:] - e2[:-n]
        ncc = cc / np.sqrt(ee * yy + 1e-30)
        k = int(np.argmax(np.abs(ncc)))
        out.append((t, float(ncc[k]), (k - ml) / FS * 1000, 20 * math.log10(abs(cc[k]) / yy + 1e-12)))
        t += win
    return out


def event_gain(rec, clip, t_guess, search_s=0.5, band=(100.0, 8000.0), dur=None, mono_mix=True):
    """Gain of a one-shot clip at a known time: lag search +-`search_s` around `t_guess` on the mono mix,
    100-8000 Hz; returns dict(t, ncc, gain_db) with gain = least-squares gain of the clip onto the recording
    (mono mean of both, clip mono mean). Also the per-100-ms gain profile over the first 2 s (median, spread),
    which shows whether the gain is constant (fixed chain) or level-dependent (compressor/AGC)."""
    c = _clip48(clip).mean(axis=1)
    if dur is not None:
        c = c[:int(dur * FS)]
    sos = signal.butter(4, band, "bandpass", fs=FS, output="sos")
    x = read(rec, t_guess - search_s, t_guess + search_s + len(c) / FS).mean(axis=1)
    xb, cb = signal.sosfilt(sos, x), signal.sosfilt(sos, c)
    n = len(cb)
    cc = signal.fftconvolve(xb, cb[::-1], mode="valid")
    e2 = np.cumsum(np.concatenate([[0.0], xb ** 2]))
    ee = e2[n:] - e2[:-n]
    yy = float(cb @ cb)
    ncc = cc / np.sqrt(ee * yy + 1e-30)
    k = int(np.argmax(ncc))
    prof = []
    w = int(0.1 * FS)
    for i in range(0, min(n, int(2.0 * FS)) - w, w):
        y = cb[i:i + w]; e = xb[k + i:k + i + w]
        yy_ = float(y @ y)
        if yy_ > 1e-10 * w and float(e @ y) / math.sqrt(yy_ * float(e @ e) + 1e-30) > 0.9:
            prof.append(20 * math.log10(abs(float(e @ y)) / yy_))
    return {"t": t_guess - search_s + k / FS, "ncc": float(ncc[k]), "gain_db": 20 * math.log10(abs(cc[k]) / yy + 1e-12),
            "profile_med_db": float(np.median(prof)) if prof else float("nan"),
            "profile_range_db": float(np.ptp(prof)) if len(prof) > 1 else float("nan"), "profile_n": len(prof)}
