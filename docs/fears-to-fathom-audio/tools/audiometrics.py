"""audiometrics - the one shared audio measurement library of the Phase A audio research.

Implements research_plan.md section 4 ("Measurement methods"). Every CSV row produced with it names
`__version__`. No game data in this file; it only measures signals it is given.

Conventions
-----------
* Signals are float arrays shaped (n_samples, n_channels), full scale = 1.0. A 1-D array is treated as mono.
* The canonical rate is 48 kHz (plan section 4). `load()` converts other rates with ffmpeg's soxr resampler
  (no gain change), falling back to scipy `resample_poly` if ffmpeg is missing.
* Levels: dBFS = 20 log10(amplitude). RMS dBFS uses the plain RMS, so a full-scale sine reads -3.01 dBFS
  (not the AES-17 +3 dB convention). LUFS/LU per ITU-R BS.1770-4 and EBU R128 (Tech 3341/3342).
* Times of sliding-window series (momentary, short-term) are window END times in seconds.
* Non-finite results: -inf for the level of digital silence, nan for "not measurable".

Dependencies: numpy, scipy, soundfile (ffmpeg optional for decoding/resampling). pyloudnorm is not used here;
the tests use it and ffmpeg's ebur128 filter only as cross-checks.

Not done / open
---------------
* `estimate_unique_samples` threshold (max_dist 4.0) is only validated on synthetic sources; calibrate it on
  Ep 1 walking segments (known clip count) before use on Ep 2-6.
* Whole-recording clip search (match_clips.py, T16) is not here; `match_pitch` is its per-event primitive.
* True peak uses the BS.1770-4 Annex 2 filter designed for 48 kHz; at other rates convert to 48 kHz first
  (`load` does).

CLI
---
    python audiometrics.py measure <wav> [--json] [--stream]   (files > 20 min are streamed: loudness/peaks only)
    python audiometrics.py segment <wav> --start S --end S [--json] [--out cut.wav]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from scipy import signal

__version__ = "audiometrics 1.0.0 (2026-12-05)"

FS = 48000
EPS = 1e-30

# Spectral bands of plan section 4 (Hz, [lo, hi)).
BANDS = (
    ("sub", 20.0, 60.0),
    ("bass", 60.0, 250.0),
    ("low_mid", 250.0, 500.0),
    ("mid", 500.0, 2000.0),
    ("upper_mid", 2000.0, 4000.0),
    ("presence", 4000.0, 8000.0),
    ("air", 8000.0, 16000.0),
)

# ITU-R BS.1770-4 Annex 2: 48-tap, 4-phase interpolation FIR for true-peak at 4x oversampling.
_TP_PHASES = np.array([
    [0.0017089843750, 0.0109863281250, -0.0196533203125, 0.0332031250000, -0.0594482421875, 0.1373291015625,
     0.9721679687500, -0.1022949218750, 0.0476074218750, -0.0266113281250, 0.0148925781250, -0.0083007812500],
    [-0.0291748046875, 0.0292968750000, -0.0517578125000, 0.0891113281250, -0.1665039062500, 0.4650878906250,
     0.7797851562500, -0.2003173828125, 0.1015625000000, -0.0582275390625, 0.0330810546875, -0.0189208984375],
    [-0.0189208984375, 0.0330810546875, -0.0582275390625, 0.1015625000000, -0.2003173828125, 0.7797851562500,
     0.4650878906250, -0.1665039062500, 0.0891113281250, -0.0517578125000, 0.0292968750000, -0.0291748046875],
    [-0.0083007812500, 0.0148925781250, -0.0266113281250, 0.0476074218750, -0.1022949218750, 0.9721679687500,
     0.1373291015625, -0.0594482421875, 0.0332031250000, -0.0196533203125, 0.0109863281250, 0.0017089843750],
])


# ----------------------------------------------------------------------------------------------------------
# I/O and helpers
# ----------------------------------------------------------------------------------------------------------

def as_2d(x) -> np.ndarray:
    """Return `x` as float64 array (n_samples, n_channels). 1-D input becomes one channel."""
    x = np.asarray(x, dtype=np.float64)
    return x[:, None] if x.ndim == 1 else x


def mono(x) -> np.ndarray:
    """Mono down-mix by channel mean (M = (L+R)/2 for stereo). Used for envelopes, onsets and spectra."""
    return as_2d(x).mean(axis=1)


def db_amp(a) -> float:
    """20 log10(a), -inf for a <= 0."""
    a = float(a)
    return 20.0 * math.log10(a) if a > 0 else float("-inf")


def db_pow(p) -> float:
    """10 log10(p), -inf for p <= 0."""
    p = float(p)
    return 10.0 * math.log10(p) if p > 0 else float("-inf")


def to_48k(src: str, dst: str, fs: int = FS) -> str:
    """Convert any file ffmpeg can read to float WAV at `fs` with the soxr resampler, no gain change
    (plan section 4: `ffmpeg -ar 48000`, soxr). Returns `dst`."""
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("ffmpeg not found")
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", src, "-vn",
           "-af", "aresample=resampler=soxr", "-ar", str(fs), "-c:a", "pcm_f32le", dst]
    subprocess.run(cmd, check=True)
    return dst


def load(path: str, fs: int = FS, resample: bool = True):
    """Read an audio file as (x, fs): float64 (n, ch). If the rate differs from `fs` (or soundfile cannot read
    the container) the file is converted with `to_48k` (ffmpeg soxr); without ffmpeg, scipy resample_poly
    (Kaiser window) is used. `resample=False` returns the native rate."""
    try:
        x, sr = sf.read(path, dtype="float64", always_2d=True)
    except Exception:
        x, sr = None, None
    if x is not None and (sr == fs or not resample):
        return x, sr
    if shutil.which("ffmpeg") is not None:
        with tempfile.TemporaryDirectory() as td:
            tmp = os.path.join(td, "conv.wav")
            to_48k(path, tmp, fs)
            y, sr2 = sf.read(tmp, dtype="float64", always_2d=True)
        return y, sr2
    if x is None:
        raise RuntimeError(f"cannot read {path} (no ffmpeg)")
    g = math.gcd(int(sr), int(fs))
    return signal.resample_poly(x, fs // g, sr // g, axis=0), fs


def segment(x, fs: int, start_s: float, end_s: float) -> np.ndarray:
    """Slice [start_s, end_s) seconds out of `x` (clamped to the signal)."""
    x = as_2d(x)
    a = max(0, int(round(start_s * fs)))
    b = min(len(x), int(round(end_s * fs)))
    return x[a:b]


def _frame_power(p: np.ndarray, win: int, hop: int):
    """Mean of `p` over windows of `win` samples every `hop` samples (windows fully inside). Returns
    (means, end_index) via a cumulative sum, so any window/hop is cheap."""
    n = len(p)
    if n < win or win <= 0:
        return np.zeros(0), np.zeros(0, dtype=int)
    c = np.concatenate([[0.0], np.cumsum(p, dtype=np.float64)])
    ends = np.arange(win, n + 1, hop)
    return (c[ends] - c[ends - win]) / win, ends


def _channel_weights(nch: int, weights=None) -> np.ndarray:
    """BS.1770-4 channel weights G_i: 1.0 for L, R, C; 1.41 for surrounds; LFE excluded (0).
    5 channels are taken as L R C Ls Rs, 6 as L R C LFE Ls Rs."""
    if weights is not None:
        return np.asarray(weights, dtype=float)
    if nch == 5:
        return np.array([1, 1, 1, 1.41, 1.41])
    if nch == 6:
        return np.array([1, 1, 1, 0, 1.41, 1.41])
    return np.ones(nch)


# ----------------------------------------------------------------------------------------------------------
# Loudness: ITU-R BS.1770-4, EBU R128 / Tech 3341 / Tech 3342
# ----------------------------------------------------------------------------------------------------------

def k_weighting_sos(fs: int, use_table: bool = True) -> np.ndarray:
    """K-weighting filter (BS.1770-4 stage 1 high shelf + stage 2 RLB high pass) as second-order sections.
    At 48 kHz the published BS.1770-4 coefficients are used; other rates use the analogue-prototype
    derivation (as in libebur128) that reproduces those coefficients at 48 kHz (`use_table=False` forces it)."""
    if fs == 48000 and use_table:
        b1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]
        a1 = [1.0, -1.69065929318241, 0.73248077421585]
        b2 = [1.0, -2.0, 1.0]
        a2 = [1.0, -1.99004745483398, 0.99007225036621]
    else:
        f0, G, Q = 1681.974450955533, 3.999843853973347, 0.7071752369554196
        K = math.tan(math.pi * f0 / fs)
        Vh = 10.0 ** (G / 20.0)
        Vb = Vh ** 0.4996667741545416
        a0 = 1.0 + K / Q + K * K
        b1 = [(Vh + Vb * K / Q + K * K) / a0, 2.0 * (K * K - Vh) / a0, (Vh - Vb * K / Q + K * K) / a0]
        a1 = [1.0, 2.0 * (K * K - 1.0) / a0, (1.0 - K / Q + K * K) / a0]
        f0, Q = 38.13547087602444, 0.5003270373238773
        K = math.tan(math.pi * f0 / fs)
        d = 1.0 + K / Q + K * K
        b2 = [1.0, -2.0, 1.0]
        a2 = [1.0, 2.0 * (K * K - 1.0) / d, (1.0 - K / Q + K * K) / d]
    return np.array([b1 + a1, b2 + a2], dtype=np.float64)


def k_weighted_power(x, fs: int, weights=None) -> np.ndarray:
    """Per-sample channel-weighted K-weighted power z[n] = sum_i G_i y_i[n]^2 (BS.1770-4 eq. 1-2 before
    averaging). All loudness values below are -0.691 + 10 log10(mean of z over a window)."""
    x = as_2d(x)
    sos = k_weighting_sos(fs)
    g = _channel_weights(x.shape[1], weights)
    z = np.zeros(len(x))
    for c in range(x.shape[1]):  # per channel keeps memory at a few signal lengths
        if g[c] != 0:
            y = signal.sosfilt(sos, x[:, c])
            z += g[c] * y * y
    return z


def _lufs(mean_power) -> np.ndarray:
    mp = np.asarray(mean_power, dtype=float)
    with np.errstate(divide="ignore"):
        return np.where(mp > 0, -0.691 + 10.0 * np.log10(np.maximum(mp, EPS)), -np.inf)


def loudness_series(x, fs: int, window_s: float, hop_s: float = 0.1, weights=None, z=None):
    """Sliding-window loudness (LUFS), BS.1770-4 ungated, rectangular window of `window_s`, hop `hop_s`.
    Returns (times_end_s, lufs). Momentary = 0.4 s, short-term = 3 s (EBU Tech 3341), 100 ms hop (plan 4)."""
    if z is None:
        z = k_weighted_power(x, fs, weights)
    win = int(round(window_s * fs))
    hop = max(1, int(round(hop_s * fs)))
    mp, ends = _frame_power(z, win, hop)
    return ends / fs, _lufs(mp)


def momentary(x, fs: int, hop_s: float = 0.1, weights=None, z=None):
    """Momentary loudness series (400 ms window, EBU Tech 3341), (times_end_s, LUFS)."""
    return loudness_series(x, fs, 0.4, hop_s, weights, z)


def short_term(x, fs: int, hop_s: float = 0.1, weights=None, z=None):
    """Short-term loudness series (3 s window, EBU Tech 3341), (times_end_s, LUFS)."""
    return loudness_series(x, fs, 3.0, hop_s, weights, z)


def integrated_loudness(x, fs: int, weights=None, z=None) -> float:
    """Integrated loudness LUFS-I per ITU-R BS.1770-4 section 2.8: 400 ms blocks with 75 % overlap,
    absolute gate -70 LUFS, relative gate -10 LU below the power mean of the absolutely gated blocks.
    Returns -inf if no block passes (or the signal is shorter than 400 ms)."""
    if z is None:
        z = k_weighted_power(x, fs, weights)
    mp, _ = _frame_power(z, int(round(0.4 * fs)), int(round(0.1 * fs)))
    if len(mp) == 0:
        return float("-inf")
    lj = _lufs(mp)
    abs_ok = lj > -70.0
    if not abs_ok.any():
        return float("-inf")
    rel_gate = -0.691 + 10.0 * math.log10(mp[abs_ok].mean()) - 10.0
    ok = abs_ok & (lj > rel_gate)
    return float(-0.691 + 10.0 * math.log10(mp[ok].mean()))


def loudness_range(x, fs: int, weights=None, z=None, hop_s: float = 0.1) -> float:
    """Loudness range LRA (LU) per EBU Tech 3342: short-term (3 s) values at `hop_s` (100 ms, as ffmpeg),
    absolute gate -70 LUFS, relative gate -20 LU below the power mean of the absolutely gated values,
    LRA = 95th minus 10th percentile (linear interpolation) of the remaining values. nan if < 2 values."""
    _, st = short_term(x, fs, hop_s, weights, z)
    st = st[np.isfinite(st) & (st > -70.0)]
    if len(st) < 2:
        return float("nan")
    rel = 10.0 * math.log10(np.mean(10.0 ** (st / 10.0))) - 20.0
    st = st[st > rel]
    if len(st) < 2:
        return float("nan")
    return float(np.percentile(st, 95) - np.percentile(st, 10))


def k_weighted_level(x, fs: int, weights=None) -> float:
    """Ungated K-weighted level of the whole signal (LUFS-like, 'LKFS ungated'), for clips shorter than 3 s
    where LUFS-I is not reported (plan section 4)."""
    z = k_weighted_power(x, fs, weights)
    return float(_lufs(z.mean())) if len(z) else float("-inf")


def series_stats(values) -> dict:
    """max, p10, p50, p95 of the finite values of a loudness series (plan 4: momentary/short-term are reported
    this way). -inf entries (digital silence) are excluded; all nan if nothing finite."""
    v = np.asarray(values, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"max": float("nan"), "p10": float("nan"), "p50": float("nan"), "p95": float("nan")}
    return {"max": float(v.max()), "p10": float(np.percentile(v, 10)),
            "p50": float(np.percentile(v, 50)), "p95": float(np.percentile(v, 95))}


# ----------------------------------------------------------------------------------------------------------
# Peaks, RMS, clipping
# ----------------------------------------------------------------------------------------------------------

def sample_peak_dbfs(x) -> float:
    """Sample peak, max |x| over all channels, in dBFS."""
    x = as_2d(x)
    return db_amp(np.max(np.abs(x))) if x.size else float("-inf")


def true_peak_dbtp(x, fs: int = FS, per_channel: bool = False):
    """True peak (dBTP) per ITU-R BS.1770-4 Annex 2: 4x oversampling with the Annex 48-tap polyphase FIR,
    then max |y|. The annex filter is not an exact interpolator (phase 0 can read ~0.1 dB under the samples),
    so the result is floored at the sample peak. Float input: the annex's -12.04 dB headroom step is not
    needed. Intended for 48 kHz input (the annex filter; 44.1 kHz is close)."""
    x = as_2d(x)
    out = [_tp_linear(x[:, c]) for c in range(x.shape[1])]
    vals = [db_amp(v) for v in out]
    return vals if per_channel else max(vals)


class _TruePeakState:
    """Streaming 4x true-peak meter for one channel (BS.1770-4 Annex 2 FIR), fed block by block."""
    H = _TP_PHASES.T.reshape(-1)  # interleave: h[4j + k] = phase_k[j]

    def __init__(self):
        self.hist = np.zeros(11)
        self.peak = 0.0

    def feed(self, v: np.ndarray):
        if len(v) == 0:
            return
        buf = np.concatenate([self.hist, v])
        y = signal.upfirdn(self.H, buf, up=4)[44:4 * len(buf)]  # drop outputs that depend on the zero history
        self.peak = max(self.peak, float(np.max(np.abs(y))) if len(y) else 0.0, float(np.max(np.abs(v))))
        self.hist = buf[-11:]


def _tp_linear(v: np.ndarray, chunk: int = 1 << 20) -> float:
    st = _TruePeakState()
    for a in range(0, len(v), chunk):
        st.feed(v[a:a + chunk])
    if len(v):  # flush the filter tail (last samples' interpolation)
        st.feed(np.zeros(11))
        st.peak = max(st.peak, float(np.max(np.abs(v))))
    return st.peak


def rms_dbfs(x) -> float:
    """Plain RMS over all samples and channels, dBFS (full-scale sine = -3.01 dBFS)."""
    x = as_2d(x)
    return db_pow(np.mean(x * x)) if x.size else float("-inf")


def crest_factor_db(x) -> float:
    """Crest factor = sample peak dBFS - RMS dBFS (plan section 4 'Other')."""
    return sample_peak_dbfs(x) - rms_dbfs(x)


def noise_floor_dbfs(x, fs: int, frame_s: float = 0.05, pct: float = 10.0) -> float:
    """Noise floor estimate: `pct`-th percentile of non-overlapping `frame_s` RMS frames of the mono mix, dBFS.
    Digital-silence frames count as -150 dBFS."""
    m = mono(x)
    w = max(1, int(frame_s * fs))
    k = len(m) // w
    mb = m[:k * w].reshape(k, w)
    mp = np.einsum("ij,ij->i", mb, mb) / w
    if len(mp) == 0:
        return rms_dbfs(x)
    with np.errstate(divide="ignore"):
        d = np.where(mp > 0, 10 * np.log10(np.maximum(mp, EPS)), -150.0)
    return float(np.percentile(d, pct))


def clipping(x, threshold: float = 0.999, min_run: int = 3) -> dict:
    """Clipping count. A clip event is a run of >= `min_run` consecutive samples with |x| >= `threshold`
    (default 0.999 FS ~ -0.009 dBFS) of one sign, per channel. Also counts runs of >= `min_run` samples sitting
    exactly at the file's own max |x| (flat tops left by clipping before a gain reduction) and samples above
    full scale (float files)."""
    x = as_2d(x)
    pk = float(np.max(np.abs(x))) if x.size else 0.0

    def runs(mask):
        n_runs = n_samp = 0
        for c in range(mask.shape[1]):
            m = mask[:, c].astype(np.int8)
            d = np.diff(np.concatenate([[0], m, [0]]))
            st, en = np.flatnonzero(d == 1), np.flatnonzero(d == -1)
            ln = en - st
            sel = ln >= min_run
            n_runs += int(sel.sum())
            n_samp += int(ln[sel].sum())
        return n_runs, n_samp

    pos = runs(x >= threshold)
    neg = runs(x <= -threshold)
    flat = (0, 0)
    if pk > 0:
        fp = runs(x >= pk * (1 - 1e-6))
        fn = runs(x <= -pk * (1 - 1e-6))
        flat = (fp[0] + fn[0], fp[1] + fn[1])
    return {"clip_runs": pos[0] + neg[0], "clipped_samples": pos[1] + neg[1],
            "flat_top_runs": flat[0], "over_fs_samples": int(np.sum(np.abs(x) > 1.0))}


# ----------------------------------------------------------------------------------------------------------
# Spectrum: Welch PSD, bands, centroid, rolloff, HF cutoff, LTAS
# ----------------------------------------------------------------------------------------------------------

def psd(x, fs: int, nfft: int = 8192):
    """Welch PSD (plan 4): Hann, `nfft` = 8192 points, 50 % overlap, no detrend, density scaling; computed per
    channel and power-averaged across channels. Shorter signals use the largest power of two that fits
    (min 256). Returns (freqs_hz, psd)."""
    x = as_2d(x)
    n = len(x)
    seg = nfft
    while seg > n and seg > 256:
        seg //= 2
    if n < seg:
        x = np.vstack([x, np.zeros((seg - n, x.shape[1]))])
        n = seg
    hop = seg // 2
    nseg = 1 + (n - seg) // hop
    K = 512  # segments per chunk; chunks overlap by one hop so the average equals one Welch call
    acc, f = None, None
    for c in range(x.shape[1]):
        for s0 in range(0, nseg, K):
            k = min(K, nseg - s0)
            a = s0 * hop
            f, p = signal.welch(x[a:a + (k - 1) * hop + seg, c], fs=fs, window="hann", nperseg=seg,
                                noverlap=seg - hop, detrend=False, scaling="density")
            acc = p * k if acc is None else acc + p * k
    return f, acc / (nseg * x.shape[1])


def band_energies(x, fs: int, bands=BANDS, nfft: int = 8192) -> dict:
    """Band energies in dB relative to the total power between 20 Hz and Nyquist (plan 4 bands:
    sub 20-60, bass 60-250, low-mid 250-500, mid 500-2k, upper-mid 2k-4k, presence 4k-8k, air 8k-16k).
    Bins are assigned by centre frequency, [lo, hi)."""
    f, p = psd(x, fs, nfft)
    tot = p[(f >= 20.0)].sum()
    out = {}
    for name, lo, hi in bands:
        e = p[(f >= lo) & (f < hi)].sum()
        out[name] = db_pow(e / tot) if tot > 0 else float("nan")
    return out


def spectral_centroid(x, fs: int, nfft: int = 8192, fmin: float = 20.0) -> float:
    """Power-weighted spectral centroid of the Welch PSD above `fmin` (Hz)."""
    f, p = psd(x, fs, nfft)
    s = f >= fmin
    return float(np.sum(f[s] * p[s]) / np.sum(p[s])) if np.sum(p[s]) > 0 else float("nan")


def spectral_rolloff(x, fs: int, pct: float = 0.85, nfft: int = 8192, fmin: float = 20.0) -> float:
    """Frequency below which `pct` (85 %) of the power above `fmin` lies (Welch PSD)."""
    f, p = psd(x, fs, nfft)
    s = f >= fmin
    c = np.cumsum(p[s])
    if c[-1] <= 0:
        return float("nan")
    return float(f[s][np.searchsorted(c, pct * c[-1])])


def _smooth_log(f, p, frac: float):
    """Fractional-octave smoothing of a PSD: mean power over [f 2^(-frac/2), f 2^(frac/2)] per bin."""
    c = np.concatenate([[0.0], np.cumsum(p)])
    lo = np.searchsorted(f, f * 2 ** (-frac / 2), side="left")
    hi = np.searchsorted(f, f * 2 ** (frac / 2), side="right")
    hi = np.maximum(hi, lo + 1)
    return (c[hi] - c[lo]) / (hi - lo)


def hf_cutoff_hz(x, fs: int, below_1k_db: float = 40.0, nfft: int = 8192) -> float:
    """Highest frequency whose 1/6-octave-smoothed PSD is within `below_1k_db` (40 dB) of the smoothed level at
    1 kHz (plan 4 `hf_cutoff_hz`). Shows codec low-pass or band-limiting baked into a clip."""
    f, p = psd(x, fs, nfft)
    s = f > 0
    f, p = f[s], p[s]
    sm = _smooth_log(f, p, 1 / 6)
    ref = sm[np.argmin(np.abs(f - 1000.0))]
    if ref <= 0:
        return float("nan")
    ok = np.flatnonzero(10 * np.log10(np.maximum(sm, EPS) / ref) >= -below_1k_db)
    return float(f[ok[-1]]) if len(ok) else float("nan")


def ltas(x, fs: int, nfft: int = 8192, smoothing: float | None = 1 / 3):
    """Long-term average spectrum: Welch PSD (plan 4 settings) in dB re 1 FS^2/Hz, optionally
    fractional-octave smoothed (default 1/3 octave). Returns (freqs_hz, db)."""
    f, p = psd(x, fs, nfft)
    s = f > 0
    f, p = f[s], p[s]
    if smoothing:
        p = _smooth_log(f, p, smoothing)
    return f, 10 * np.log10(np.maximum(p, EPS))


def third_octave_levels(x, fs: int, nfft: int = 8192) -> dict:
    """LTAS summarised as 1/3-octave band levels (dB re total power), IEC 61260 base-10 nominal centres
    25 Hz - 16 kHz, from the Welch PSD."""
    f, p = psd(x, fs, nfft)
    tot = p[f >= 20].sum()
    out = {}
    for k in range(-16, 13):
        fc = 1000.0 * 10 ** (k / 10)
        lo, hi = fc * 10 ** (-1 / 20), fc * 10 ** (1 / 20)
        if hi > fs / 2:
            break
        e = p[(f >= lo) & (f < hi)].sum()
        out[f"{fc:.0f}"] = db_pow(e / tot) if tot > 0 else float("nan")
    return out


# ----------------------------------------------------------------------------------------------------------
# Stereo, silence, loop seam
# ----------------------------------------------------------------------------------------------------------

def stereo_metrics(x, fs: int, block_s: float = 0.4) -> dict:
    """Stereo image of the first two channels: zero-lag correlation r = sum(LR)/sqrt(sum L^2 sum R^2)
    (+1 mono, 0 uncorrelated, -1 out of phase), the same per `block_s` block (p10/p50 of non-silent blocks),
    and side/mid ratio 10 log10(E[S^2]/E[M^2]) with M=(L+R)/2, S=(L-R)/2. Mono input: corr 1, side_mid -inf."""
    x = as_2d(x)
    if x.shape[1] < 2:
        return {"corr": 1.0, "corr_block_p10": 1.0, "corr_block_p50": 1.0, "side_mid_db": float("-inf"),
                "mono_source": True}
    L, R = x[:, 0], x[:, 1]
    sll, srr, slr = float(np.dot(L, L)), float(np.dot(R, R)), float(np.dot(L, R))
    den = math.sqrt(sll * srr)
    corr = slr / den if den > 0 else float("nan")
    w = max(1, int(block_s * fs))
    k = len(L) // w
    Lb, Rb = L[:k * w].reshape(k, w), R[:k * w].reshape(k, w)
    lr = np.einsum("ij,ij->i", Lb, Rb)
    d = np.sqrt(np.einsum("ij,ij->i", Lb, Lb) * np.einsum("ij,ij->i", Rb, Rb))
    ok = d > 1e-12 * w
    bc = lr[ok] / d[ok]
    D = L - R
    es = float(np.dot(D, D)) / 4  # sum of S^2, S = (L-R)/2 (exact zero for identical channels)
    em = (sll + 2 * slr + srr) / 4  # sum of M^2, M = (L+R)/2
    return {"corr": corr,
            "corr_block_p10": float(np.percentile(bc, 10)) if len(bc) else float("nan"),
            "corr_block_p50": float(np.percentile(bc, 50)) if len(bc) else float("nan"),
            "side_mid_db": db_pow(max(es, 0.0) / em) if em > 0 else float("inf"),
            "mono_source": es == 0.0}


def silence_share(x, fs: int, below_lu: float = 30.0, ref_lufs: float | None = None, z=None) -> float:
    """Share of momentary values (400 ms, 100 ms hop) more than `below_lu` (30) LU below the reference, which
    is the segment's LUFS-I (plan 4 'Other'); for signals without LUFS-I pass `ref_lufs`. -inf counts as
    silent. nan if no momentary value exists."""
    if z is None:
        z = k_weighted_power(x, fs)
    if ref_lufs is None:
        ref_lufs = integrated_loudness(None, fs, z=z)
    _, m = momentary(None, fs, z=z)
    if len(m) == 0 or not np.isfinite(ref_lufs):
        return float("nan")
    return float(np.mean(m < ref_lufs - below_lu))


def loop_seam(x, fs: int, edge_s: float = 0.05) -> dict:
    """Loop-seam check for a clip that is played looped (plan 4 'Other'): compares the last and first
    `edge_s` (50 ms).
    * level_step_db = RMS dB(first) - RMS dB(last): the level jump heard at the wrap.
    * spectral_diff_db = RMS over octave bands 125 Hz-16 kHz of the band-level difference (dB) between the two
      edges (Hann-windowed FFTs), a coarse timbre jump. Two independent noise windows give ~1-2 dB here.
    * jump_z = |x[0] - x[-1]| / RMS(first differences inside the two edge windows), max over channels: the
      waveform step at the wrap in units of a typical local sample-to-sample step (smooth ~0-2; a click >> 3).
      Weak on noise-like (HF-rich) material, where the level step is the useful measure.
    * slope_z = |(x[1]-x[0]) - (x[-1]-x[-2])| / RMS(local second differences): derivative break at the wrap.
    seamless = |level_step_db| <= 1.5 and jump_z <= 3 and slope_z <= 4 (heuristic, flag only)."""
    x = as_2d(x)
    w = int(edge_s * fs)
    if len(x) < 2 * w + 3:
        return {"level_step_db": float("nan"), "spectral_diff_db": float("nan"), "jump_z": float("nan"),
                "slope_z": float("nan"), "seamless": None}
    head, tail = x[:w], x[-w:]
    step = rms_dbfs(head) - rms_dbfs(tail)
    win = np.hanning(w)
    fh = np.abs(np.fft.rfft(mono(head) * win)) ** 2
    ft = np.abs(np.fft.rfft(mono(tail) * win)) ** 2
    f = np.fft.rfftfreq(w, 1 / fs)
    diffs = []
    for fc in (125, 250, 500, 1000, 2000, 4000, 8000, 16000):
        if fc * math.sqrt(2) > fs / 2:
            break
        s = (f >= fc / math.sqrt(2)) & (f < fc * math.sqrt(2))
        eh, et = fh[s].sum(), ft[s].sum()
        if eh > 1e-20 or et > 1e-20:
            diffs.append(10 * math.log10((eh + 1e-20) / (et + 1e-20)))
    sd = float(np.sqrt(np.mean(np.square(diffs)))) if diffs else float("nan")
    jz = sz = 0.0
    for c in range(x.shape[1]):
        v = x[:, c]
        d1 = np.concatenate([np.diff(v[-w:]), np.diff(v[:w])])
        d2 = np.concatenate([np.diff(v[-w:], 2), np.diff(v[:w], 2)])
        r1 = float(np.sqrt(np.mean(d1 * d1)))
        r2 = float(np.sqrt(np.mean(d2 * d2)))
        wrap1 = v[0] - v[-1]
        wrap2 = (v[1] - v[0]) - (v[-1] - v[-2])
        jz = max(jz, abs(wrap1) / r1 if r1 > 0 else (0.0 if wrap1 == 0 else float("inf")))
        sz = max(sz, abs(wrap2) / r2 if r2 > 0 else (0.0 if wrap2 == 0 else float("inf")))
    if not np.isfinite(step):
        step = 0.0 if (rms_dbfs(head) == rms_dbfs(tail)) else step
    seamless = bool(abs(step) <= 1.5 and jz <= 3.0 and sz <= 4.0)
    return {"level_step_db": float(step), "spectral_diff_db": sd, "jump_z": float(jz), "slope_z": float(sz),
            "seamless": seamless}


# ----------------------------------------------------------------------------------------------------------
# Envelopes and onsets (footsteps)
# ----------------------------------------------------------------------------------------------------------

def rms_envelope(x, fs: int, win_s: float = 0.005, hop_s: float | None = None):
    """Running RMS envelope of the mono mix (default 5 ms window, hop = 1 sample unless `hop_s`), amplitude.
    Returns (times_s at window centre, rms)."""
    m = mono(x)
    w = max(1, int(round(win_s * fs)))
    hop = 1 if hop_s is None else max(1, int(round(hop_s * fs)))
    mp, ends = _frame_power(m * m, w, hop)
    return (ends - w / 2) / fs, np.sqrt(np.maximum(mp, 0))


def spectral_flux(x, fs: int, n_fft: int = 1024, hop: int = 128, fmin: float = 30.0, fmax: float = 16000.0,
                  range_db: float = 80.0):
    """Spectral flux onset function: STFT (Hann, `n_fft`, `hop`), magnitudes in dB floored `range_db` below the
    global maximum, half-wave-rectified frame-to-frame increase averaged over bins in [fmin, fmax].
    Returns (frame_times_s at frame centre, flux_db)."""
    m = mono(x)
    if len(m) < n_fft:
        m = np.concatenate([m, np.zeros(n_fft - len(m))])
    nfr = 1 + (len(m) - n_fft) // hop
    win = np.hanning(n_fft)
    f = np.fft.rfftfreq(n_fft, 1 / fs)
    sel = (f >= fmin) & (f <= fmax)
    chunk = 4096  # frames per block, keeps memory flat on long recordings
    blocks = []
    for a in range(0, nfr, chunk):
        b = min(nfr, a + chunk)
        idx = np.arange(n_fft)[None, :] + hop * np.arange(a, b)[:, None]
        sp = np.abs(np.fft.rfft(m[idx] * win, axis=1))[:, sel]
        blocks.append((20 * np.log10(np.maximum(sp, EPS))).astype(np.float32))
    gmax = max(float(bl.max()) for bl in blocks)
    fl = np.zeros(nfr)
    prev = None
    for i, bl in enumerate(blocks):
        bl = np.maximum(bl, gmax - range_db)
        if prev is not None:
            bl_ = np.vstack([prev[-1:], bl])
        else:
            bl_ = bl
        d = np.mean(np.maximum(np.diff(bl_, axis=0), 0.0), axis=1)
        a = i * chunk
        if prev is None:
            fl[a + 1:a + 1 + len(d)] = d
        else:
            fl[a:a + len(d)] = d
        prev = bl
    t = (np.arange(nfr) * hop + n_fft / 2) / fs
    return t, fl


def detect_onsets(x, fs: int, merge_s: float = 0.25, delta_db: float = 2.0, k_mad: float = 4.0,
                  median_s: float = 1.0, min_rel_db: float = -30.0, refine: bool = True) -> np.ndarray:
    """Onset times (s) by spectral flux peak picking (plan 4 'Footstep variation').
    A frame is an onset candidate if its flux is a local max (+-25 ms), exceeds the running median
    (`median_s` window) by max(`delta_db`, `k_mad` x running MAD), and the event's 5 ms RMS peak (next 50 ms) is
    within `min_rel_db` of the loudest event. Candidates closer than `merge_s` (250 ms) are merged into the
    first one. With `refine`, each onset is moved to the first sample where the 1 ms RMS envelope reaches 30 %
    of the event's local maximum (searching from 25 ms before the start of the flux frame). Works on the mono
    mix; tuned for footsteps/impacts (sharp broadband attacks), not for soft swells."""
    m = mono(x)
    hop = 128
    t, fl = spectral_flux(m, fs, hop=hop)
    if len(fl) < 3:
        return np.zeros(0)
    k = max(3, int(round(median_s * fs / hop)) | 1)
    k = min(k, len(fl) if len(fl) % 2 else len(fl) - 1)
    med = signal.medfilt(fl, k)
    mad = signal.medfilt(np.abs(fl - med), k) * 1.4826
    thr = med + np.maximum(delta_db, k_mad * mad)
    lm = max(1, int(round(0.025 * fs / hop)))
    mx = _running_max(fl, 2 * lm + 1)
    cand = np.flatnonzero((fl >= thr) & (fl >= mx) & (fl > 0))
    if len(cand) == 0:
        return np.zeros(0)
    w1, w5 = max(1, int(0.001 * fs)), max(1, int(0.005 * fs))
    times, peaks = [], []
    for i in cand:
        c = int(round(t[i] * fs))  # flux frame centre (sample)
        a = max(0, c - 512 - int(0.025 * fs))
        b = min(len(m), c + int(0.05 * fs))
        if b - a < w5:
            continue
        seg2 = m[a:b] ** 2
        env5 = np.sqrt(np.convolve(seg2, np.ones(w5) / w5, mode="same"))  # centred 5 ms RMS
        pk = float(env5[max(0, c - 512 - a):].max())
        tt = t[i]
        if refine:
            env1 = np.sqrt(np.convolve(seg2, np.ones(w1) / w1, mode="same"))  # centred 1 ms RMS
            hit = np.flatnonzero(env1 >= 0.3 * env1.max())
            if len(hit):
                tt = (a + hit[0]) / fs
        times.append(tt)
        peaks.append(pk)
    if not times:
        return np.zeros(0)
    times, peaks = np.array(times), np.array(peaks)
    order = np.argsort(times)
    times, peaks = times[order], peaks[order]
    keep = peaks >= peaks.max() * 10 ** (min_rel_db / 20)
    times, peaks = times[keep], peaks[keep]
    out = []
    for tt in times:
        if not out or tt - out[-1] >= merge_s:
            out.append(tt)
    return np.array(out)


def _running_max(v, w):
    from scipy.ndimage import maximum_filter1d
    return maximum_filter1d(v, size=w, mode="nearest")


def event_features(x, fs: int, onsets, window_s: float = 0.15, pre_s: float = 0.005) -> list:
    """Per-event level and brightness: for each onset, the window [onset - `pre_s`, onset + `window_s`]
    (cut at the next onset) gives peak dBFS, RMS dBFS and spectral centroid (Hz, power-weighted, FFT with a
    Tukey(0.1) window so the attack at the window start is not attenuated, 20 Hz-Nyquist)."""
    m = mono(x)
    on = np.asarray(onsets, dtype=float)
    out = []
    for i, t0 in enumerate(on):
        a = max(0, int((t0 - pre_s) * fs))
        end = t0 + window_s
        if i + 1 < len(on):
            end = min(end, on[i + 1] - pre_s)
        b = min(len(m), int(end * fs))
        seg = m[a:b]
        if len(seg) < 16:
            out.append({"t_s": float(t0), "peak_dbfs": float("nan"), "rms_dbfs": float("nan"),
                        "centroid_hz": float("nan")})
            continue
        sp = np.abs(np.fft.rfft(seg * signal.windows.tukey(len(seg), 0.1))) ** 2
        f = np.fft.rfftfreq(len(seg), 1 / fs)
        s = f >= 20
        cen = float(np.sum(f[s] * sp[s]) / np.sum(sp[s])) if np.sum(sp[s]) > 0 else float("nan")
        out.append({"t_s": float(t0), "peak_dbfs": db_amp(np.max(np.abs(seg))), "rms_dbfs": rms_dbfs(seg),
                    "centroid_hz": cen})
    return out


def footstep_stats(x, fs: int, onsets=None, window_s: float = 0.15, **onset_kw) -> dict:
    """Footstep summary for a walking segment (plan 4): onsets (spectral flux, 250 ms merge) unless given;
    inter-onset intervals (mean, SD, median, CV), step rate = 1/median interval (Hz, compare with the head-bob
    rate by the caller); per-step level spread (SD and range of RMS dBFS) and brightness spread (spectral
    centroid min/max/SD, and range in cents = 1200 log2(max/min))."""
    if onsets is None:
        onsets = detect_onsets(x, fs, **onset_kw)
    on = np.asarray(onsets, dtype=float)
    feats = event_features(x, fs, on, window_s)
    iv = np.diff(on)
    lv = np.array([e["rms_dbfs"] for e in feats], dtype=float)
    ce = np.array([e["centroid_hz"] for e in feats], dtype=float)
    lv, ce = lv[np.isfinite(lv)], ce[np.isfinite(ce)]
    nan = float("nan")
    return {
        "n_steps": int(len(on)),
        "onsets_s": [float(v) for v in on],
        "interval_mean_s": float(iv.mean()) if len(iv) else nan,
        "interval_sd_s": float(iv.std(ddof=1)) if len(iv) > 1 else nan,
        "interval_median_s": float(np.median(iv)) if len(iv) else nan,
        "interval_cv": float(iv.std(ddof=1) / iv.mean()) if len(iv) > 1 else nan,
        "step_rate_hz": float(1 / np.median(iv)) if len(iv) else nan,
        "level_sd_db": float(lv.std(ddof=1)) if len(lv) > 1 else nan,
        "level_range_db": float(lv.max() - lv.min()) if len(lv) else nan,
        "centroid_min_hz": float(ce.min()) if len(ce) else nan,
        "centroid_max_hz": float(ce.max()) if len(ce) else nan,
        "centroid_sd_hz": float(ce.std(ddof=1)) if len(ce) > 1 else nan,
        "centroid_range_cents": float(1200 * math.log2(ce.max() / ce.min())) if len(ce) and ce.min() > 0 else nan,
        "events": feats,
    }


def match_pitch(event, reference, fs: int, ratios=None) -> dict:
    """Match one event against a reference clip played at Unity-style pitch r (playback speed r: duration / r,
    all frequencies x r), by normalised cross-correlation over a pitch grid (plan 4: 0.80-1.20, step 0.01).
    For each r the reference is resampled (FFT method) to round(len/r) samples and slid over the event;
    NCC = <e_k, y> / (|e_k| |y|) with e_k the event excerpt at lag k. Returns best ratio, score, lag (s) and
    gain_db = 20 log10 of the least-squares gain of y onto e_k. Accept a match at score >= 0.6 (plan 4)."""
    e = mono(event)
    r0 = mono(reference)
    if ratios is None:
        ratios = np.round(np.arange(0.80, 1.2001, 0.01), 2)
    best = {"ratio": float("nan"), "score": -1.0, "lag_s": float("nan"), "gain_db": float("nan")}
    ce = np.concatenate([[0.0], np.cumsum(e * e)])
    for r in ratios:
        n = max(8, int(round(len(r0) / r)))
        y = signal.resample(r0, n)
        if len(y) > len(e):
            y = y[:len(e)]
        M = len(y)
        yy = float(np.dot(y, y))
        if yy <= 0:
            continue
        cc = signal.fftconvolve(e, y[::-1], mode="valid")
        ee = ce[M:] - ce[:-M]
        ncc = cc / np.sqrt(np.maximum(ee, EPS) * yy)
        k = int(np.argmax(ncc))
        if ncc[k] > best["score"]:
            best = {"ratio": float(r), "score": float(ncc[k]), "lag_s": k / fs,
                    "gain_db": db_amp(abs(cc[k]) / yy)}
    return best


def event_mfcc(x, fs: int, onset_s: float, window_s: float = 0.1, n_mels: int = 40, n_coef: int = 13,
               fmin: float = 50.0, fmax: float = 16000.0) -> np.ndarray:
    """MFCC vector of one event: power spectrum of [onset, onset + `window_s`] (Hann, zero-padded FFT),
    `n_mels` triangular mel bands (HTK mel scale) between `fmin` and `fmax`, log10, DCT-II (orthonormal);
    returns coefficients 1..`n_coef`-1 (c0, the level, is dropped so gain does not matter)."""
    from scipy.fft import dct
    m = mono(x)
    a = max(0, int(onset_s * fs))
    seg = m[a:a + int(window_s * fs)]
    nfft = 1 << max(10, int(math.ceil(math.log2(max(len(seg), 2)))))
    sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), nfft)) ** 2
    f = np.fft.rfftfreq(nfft, 1 / fs)
    mel = lambda hz: 2595.0 * np.log10(1 + hz / 700.0)
    imel = lambda mm: 700.0 * (10 ** (mm / 2595.0) - 1)
    edges = imel(np.linspace(mel(fmin), mel(min(fmax, fs / 2)), n_mels + 2))
    fb = np.zeros((n_mels, len(f)))
    for i in range(n_mels):
        lo, c, hi = edges[i], edges[i + 1], edges[i + 2]
        fb[i] = np.clip(np.minimum((f - lo) / (c - lo), (hi - f) / (hi - c)), 0, None)
    lm = np.log10(np.maximum(fb @ sp, 1e-20))
    return dct(lm, type=2, norm="ortho")[1:n_coef]


def estimate_unique_samples(x, fs: int, onsets, max_dist: float = 4.0, window_s: float = 0.1) -> dict:
    """Clustering estimate of how many distinct samples produced a set of events (plan 4, Ep 2-6 footsteps,
    where no clips exist to match): MFCC vector per event (`event_mfcc`), average-linkage hierarchical
    clustering on Euclidean distance, cut at `max_dist`. The threshold is a heuristic: calibrate it on Ep 1
    walking segments, where the true number of clips is known from the files, before quoting a result; results
    are [L] at best. Returns n_clusters and the label per event."""
    from scipy.cluster.hierarchy import fcluster, linkage
    on = np.asarray(onsets, dtype=float)
    if len(on) < 2:
        return {"n_clusters": int(len(on)), "labels": [1] * len(on)}
    F = np.array([event_mfcc(x, fs, t, window_s) for t in on])
    lab = fcluster(linkage(F, method="average", metric="euclidean"), t=max_dist, criterion="distance")
    return {"n_clusters": int(lab.max()), "labels": [int(v) for v in lab]}


# ----------------------------------------------------------------------------------------------------------
# Scare-to-bed ratio
# ----------------------------------------------------------------------------------------------------------

def scare_to_bed(x, fs: int, t0: float, other_events=(), bed_window=(-30.0, -2.0), peak_window_s: float = 3.0,
                 dip_window_s: float = 5.0, tail_max_s: float = 60.0, hop_s: float = 0.01) -> dict:
    """Scare-to-bed metrics for one scare at onset `t0` (s), per plan section 4:
    * bed_lufs_s: median short-term (3 s) loudness of the windows lying fully inside [t0-30, t0-2] s, excluding
      windows that contain any time in `other_events` (other logged events).
    * peak_lufs_m: max momentary (400 ms) loudness of the windows lying fully inside [t0, t0+3] s.
    * ratio_lu = peak - bed.
    * rise_ms: 10 % -> 90 % rise of the 5 ms RMS amplitude envelope (first crossing of 10 % at or after t0,
      then first crossing of 90 %). The 100 % reference is the max of the 50 ms RMS envelope in [t0, t0+3]:
      on noise-like scares the 5 ms envelope's own max is a random spike late in the sound, which would turn
      the rise time into "time to the loudest spike".
    * pre_dip_lu: min momentary loudness of windows fully inside [t0-5, t0] minus bed (negative = drop).
    * tail_s: from t0 to the end time of the first short-term window, after the short-term maximum within
      [t0, t0+3+3], whose loudness is back within 3 LU of the bed; nan if not within `tail_max_s`.
    Series use `hop_s` (10 ms) so windows align with t0. Window times are window end times."""
    z = k_weighted_power(x, fs)
    ts, st = short_term(None, fs, hop_s, z=z)
    tm, mo = momentary(None, fs, hop_s, z=z)
    ev = np.asarray(list(other_events), dtype=float)
    lo, hi = t0 + bed_window[0], t0 + bed_window[1]
    sel = (ts - 3.0 >= lo - 1e-9) & (ts <= hi + 1e-9)
    for e in ev:
        sel &= ~((ts - 3.0 <= e) & (ts >= e))
    bedv = st[sel]
    bed = float(np.median(bedv)) if len(bedv) else float("nan")
    ps = (tm - 0.4 >= t0 - 1e-9) & (tm <= t0 + peak_window_s + 1e-9)
    peak = float(np.max(mo[ps])) if ps.any() else float("nan")
    ds = (tm - 0.4 >= t0 - dip_window_s - 1e-9) & (tm <= t0 + 1e-9)
    dip = float(np.min(mo[ds]) - bed) if ds.any() and np.isfinite(bed) else float("nan")
    # rise time
    te, env = rms_envelope(x, fs, 0.005)
    tl, envl = rms_envelope(x, fs, 0.05)
    es = (te >= t0) & (te <= t0 + peak_window_s)
    ls = (tl >= t0) & (tl <= t0 + peak_window_s)
    rise = float("nan")
    if es.any() and ls.any():
        seg, tseg = env[es], te[es]
        pk = envl[ls].max()
        i10 = np.flatnonzero(seg >= 0.1 * pk)
        if len(i10):
            i90 = np.flatnonzero(seg[i10[0]:] >= 0.9 * pk)
            if len(i90):
                rise = float((tseg[i10[0] + i90[0]] - tseg[i10[0]]) * 1000.0)
    # tail
    tail = float("nan")
    if np.isfinite(bed):
        ws = (ts >= t0) & (ts <= t0 + peak_window_s + 3.0)
        if ws.any():
            tpk = ts[ws][np.argmax(st[ws])]
            after = np.flatnonzero((ts > tpk) & (ts <= t0 + tail_max_s) & (st <= bed + 3.0))
            if len(after):
                tail = float(ts[after[0]] - t0)
    return {"bed_lufs_s": bed, "peak_lufs_m": peak, "ratio_lu": peak - bed if np.isfinite(bed) else float("nan"),
            "rise_ms": rise, "pre_dip_lu": dip, "tail_s": tail, "n_bed_windows": int(len(bedv))}


def events_per_10min(n_events: int, duration_s: float) -> float:
    """Event rate per 10 minutes (plan 4: scares per 10 min)."""
    return float(n_events) * 600.0 / duration_s if duration_s > 0 else float("nan")


# ----------------------------------------------------------------------------------------------------------
# Reverb tail / decay
# ----------------------------------------------------------------------------------------------------------

def octave_band(x, fs: int, fc: float, order: int = 3) -> np.ndarray:
    """Octave-band filter (Butterworth band-pass, `order` per edge, edges fc/sqrt2 and fc*sqrt2), forward
    filtering (IEC 61260-style class approximation), applied to the mono mix."""
    sos = signal.butter(order, [fc / math.sqrt(2), min(fc * math.sqrt(2), 0.999 * fs / 2)], btype="bandpass",
                        fs=fs, output="sos")
    return signal.sosfilt(sos, mono(x))


def _fit_decay(t, edc_db, top, bottom):
    s = (edc_db <= top) & (edc_db >= bottom)
    if s.sum() < 3 or edc_db.min() > bottom:
        return float("nan"), float("nan")
    A = np.vstack([t[s], np.ones(s.sum())]).T
    (k, c), *_ = np.linalg.lstsq(A, edc_db[s], rcond=None)
    if k >= 0:
        return float("nan"), float("nan")
    pred = A @ np.array([k, c])
    ss = np.sum((edc_db[s] - pred) ** 2)
    st_ = np.sum((edc_db[s] - edc_db[s].mean()) ** 2)
    return float(-60.0 / k), float(1 - ss / st_) if st_ > 0 else float("nan")


def schroeder_decay(x, fs: int, start_s: float | None = None, band_hz: float | None = None,
                    noise_tail_frac: float = 0.1, block_s: float = 0.01) -> dict:
    """Reverb decay of a clip by Schroeder backward integration (ISO 3382-1 / Schroeder 1965), plan section 4.
    * start: `start_s`, else the envelope maximum within 50 ms after the last detected onset (global max if none).
    * noise floor: mean power of the last `noise_tail_frac` (10 %, >= 50 ms) of the part after the start;
      if that is more than half of it, nothing is measurable. A clip that ends while still decaying therefore
      gets a high floor and a small dynamic range, i.e. 'not measurable' rather than a wrong T60.
      Digital silence as floor gives dynamic_range_db = 300 (cap).
    * truncation and compensation (Lundeby-style): a line fitted to the 10 ms-block envelope (dB) from the peak
      -5 dB down to noise + 10 dB gives the crossing point with the noise level; integration stops there and the
      energy after it is added as P(tc) T/13.8 (exponential continuation).
    * EDC(t) in dB; EDT = 6 x fit 0..-10 dB; T20 = 3 x fit -5..-25 dB; T30 = 2 x fit -5..-35 dB (all as T60).
    * validity (plan 4): T20 and EDT only if the decay range (peak - noise floor) >= 35 dB, T30 only if >= 45 dB;
      otherwise nan ('not measurable').
    `band_hz` filters to that octave band first (plan: broadband plus 500, 1000, 2000 Hz).
    Returns dict with edt_s, t20_s, t30_s, r2 of the fits, dynamic_range_db, start_s, crosspoint_s, valid flags."""
    m = octave_band(x, fs, band_hz) if band_hz else mono(x)
    p = m * m
    n = len(p)
    out = {"edt_s": float("nan"), "t20_s": float("nan"), "t30_s": float("nan"), "t20_r2": float("nan"),
           "t30_r2": float("nan"), "dynamic_range_db": float("nan"), "start_s": float("nan"),
           "crosspoint_s": float("nan"), "t20_valid": False, "t30_valid": False, "band_hz": band_hz}
    if n < int(0.1 * fs):
        return out
    blk = max(1, int(block_s * fs))
    if start_s is None:
        on = detect_onsets(x, fs)
        _, e1 = rms_envelope(m, fs, 0.001)
        if len(on):
            a = int(on[-1] * fs)
            b = min(len(e1), a + int(0.05 * fs))
            i0 = a + int(np.argmax(e1[a:b])) if b > a else int(np.argmax(e1))
        else:
            i0 = int(np.argmax(e1))
    else:
        i0 = int(start_s * fs)
    out["start_s"] = i0 / fs
    post = n - i0
    nt = max(int(noise_tail_frac * post), int(0.05 * fs))
    if nt > post // 2:
        return out  # too little signal after the start to see both decay and floor
    noise = float(np.mean(p[-nt:]))
    eb, ends = _frame_power(p[i0:], blk, blk)
    if len(eb) < 4:
        return out
    tb = (ends - blk / 2) / fs
    peak = float(eb[:max(1, int(0.05 / block_s))].max())
    ebd = 10 * np.log10(np.maximum(eb, EPS) / peak)
    noise_db = 10 * math.log10(max(noise, EPS) / peak) if noise > 0 else -300.0
    out["dynamic_range_db"] = -noise_db
    # crossing point
    tc_idx = n - i0
    slope = icpt = None
    sel = (ebd <= -5) & (ebd >= noise_db + 10)
    if noise > 0 and sel.sum() >= 3:
        k, c = np.polyfit(tb[sel], ebd[sel], 1)
        if k < 0:
            slope, icpt = k, c
            tc = (noise_db - c) / k
            tc_idx = int(min(max(tc * fs, blk), n - i0))
    seg = p[i0:i0 + tc_idx]
    comp = 0.0
    if slope is not None and tc_idx < n - i0:
        T = -60.0 / slope
        line_db = slope * (tc_idx / fs) + icpt
        comp = peak * 10 ** (line_db / 10) * T / 13.8155 * fs
    elif noise > 0:
        seg = np.maximum(seg - noise, 0.0)
    rev = np.cumsum(seg[::-1])[::-1] + comp
    edc = 10 * np.log10(np.maximum(rev, EPS) / rev[0])
    t = np.arange(len(edc)) / fs
    dec = max(1, int(fs / 1000))  # 1 ms resolution for fitting
    t, edc = t[::dec], edc[::dec]
    out["crosspoint_s"] = (i0 + tc_idx) / fs
    dr = out["dynamic_range_db"]
    if dr >= 35:
        out["edt_s"], _ = _fit_decay(t, edc, 0.0, -10.0)
    if dr >= 35:
        out["t20_s"], out["t20_r2"] = _fit_decay(t, edc, -5.0, -25.0)
        out["t20_valid"] = bool(np.isfinite(out["t20_s"]))
    if dr >= 45:
        out["t30_s"], out["t30_r2"] = _fit_decay(t, edc, -5.0, -35.0)
        out["t30_valid"] = bool(np.isfinite(out["t30_s"]))
    return out


def decay_on_bed(x, fs: int, t_event: float, depth_db: float = 30.0, bed_margin_db: float = 3.0,
                 bed_window_s=(-2.0, -0.1), search_s: float = 0.5, env_s: float = 0.02,
                 max_s: float = 10.0) -> dict:
    """Decay of an isolated transient over a noisy bed (recordings, plan section 4): 20 ms RMS envelope (5 ms
    hop); peak = max in [t_event, t_event + `search_s`]; bed = median envelope dB in `bed_window_s` relative to
    t_event. decay_s = time from the peak until the envelope first falls to peak - `depth_db` (30) dB or to
    bed + `bed_margin_db` (3) dB, whichever comes first; `reached_db` states the depth actually reached and
    `stop` which criterion ended it. `t60_extrapolated_s` = 60/slope of a line fitted to the envelope over the
    measured decay; it is an extrapolation and must be labelled so."""
    te, env = rms_envelope(x, fs, env_s, hop_s=0.005)
    ed = 20 * np.log10(np.maximum(env, 1e-12))
    bs = (te >= t_event + bed_window_s[0]) & (te <= t_event + bed_window_s[1])
    bed = float(np.median(ed[bs])) if bs.any() else float("-inf")
    ps = (te >= t_event) & (te <= t_event + search_s)
    nan = float("nan")
    if not ps.any():
        return {"decay_s": nan, "reached_db": nan, "stop": None, "peak_dbfs": nan, "bed_dbfs": bed,
                "t60_extrapolated_s": nan}
    ip = np.flatnonzero(ps)[np.argmax(ed[ps])]
    pk = float(ed[ip])
    target = max(pk - depth_db, bed + bed_margin_db)
    stop = "depth" if pk - depth_db >= bed + bed_margin_db else "bed"
    after = np.flatnonzero((np.arange(len(ed)) > ip) & (ed <= target) & (te <= te[ip] + max_s))
    if not len(after):
        return {"decay_s": nan, "reached_db": nan, "stop": None, "peak_dbfs": pk, "bed_dbfs": bed,
                "t60_extrapolated_s": nan}
    j = after[0]
    seg_t, seg_d = te[ip:j + 1], ed[ip:j + 1]
    t60 = nan
    if len(seg_t) >= 3:
        k = np.polyfit(seg_t, seg_d, 1)[0]
        t60 = float(-60.0 / k) if k < 0 else nan
    return {"decay_s": float(te[j] - te[ip]), "reached_db": float(pk - ed[j]), "stop": stop, "peak_dbfs": pk,
            "bed_dbfs": bed, "t60_extrapolated_s": t60}


# ----------------------------------------------------------------------------------------------------------
# All-in-one
# ----------------------------------------------------------------------------------------------------------

def measure(x, fs: int = FS, loop: bool = True, decay: bool = True, onsets: bool = True) -> dict:
    """All metrics of plan section 4 for one signal (a clip or a recording segment). Clips shorter than 3 s get
    no LUFS-I / short-term / LRA (plan 4) but get the ungated K-weighted level, and max momentary if >= 400 ms.
    Keys follow clip_measurements.csv / measurements.csv where they exist."""
    x = as_2d(x)
    dur = len(x) / fs
    z = k_weighted_power(x, fs)
    r = {"version": __version__, "fs_hz": fs, "channels": int(x.shape[1]), "duration_s": dur,
         "peak_dbfs": sample_peak_dbfs(x), "true_peak_dbtp": true_peak_dbtp(x, fs), "rms_dbfs": rms_dbfs(x),
         "crest_db": crest_factor_db(x), "k_weighted_ungated_lufs": float(_lufs(z.mean())) if len(z) else None,
         "noise_floor_dbfs": noise_floor_dbfs(x, fs)}
    if dur >= 0.4:
        _, m = momentary(None, fs, z=z)
        r["momentary"] = series_stats(m)
        r["lufs_m_max"] = r["momentary"]["max"]
    if dur >= 3.0:
        r["lufs_i"] = integrated_loudness(None, fs, z=z)
        _, s = short_term(None, fs, z=z)
        r["short_term"] = series_stats(s)
        r["lra_lu"] = loudness_range(None, fs, z=z)
        r["silence_share"] = silence_share(None, fs, z=z)
    r["bands_db"] = band_energies(x, fs)
    r["centroid_hz"] = spectral_centroid(x, fs)
    r["rolloff85_hz"] = spectral_rolloff(x, fs)
    r["hf_cutoff_hz"] = hf_cutoff_hz(x, fs)
    r["stereo"] = stereo_metrics(x, fs)
    r["clipping"] = clipping(x)
    if loop:
        r["loop_seam"] = loop_seam(x, fs)
    if decay:
        bb = schroeder_decay(x, fs)
        r["decay"] = {"broadband": bb}
        for fc in (500, 1000, 2000):
            r["decay"][f"{fc}hz"] = schroeder_decay(x, fs, start_s=bb["start_s"], band_hz=fc) \
                if np.isfinite(bb["start_s"]) else None
    if onsets:
        fs_ = footstep_stats(x, fs)
        fs_.pop("events", None)
        if len(fs_["onsets_s"]) > 50:
            fs_["onsets_s"] = fs_["onsets_s"][:50] + ["..."]
        r["onsets"] = fs_
    return r


def loudness_stream(path: str, fs: int = FS, block_s: float = 10.0, weights=None) -> dict:
    """Loudness and peaks of a long file without loading it whole (for full longplays): the file is read in
    `block_s` blocks (converted to `fs` with `to_48k` first if needed), K-weighted with carried filter state,
    and reduced to 100 ms block powers. Momentary (4 blocks) and short-term (30 blocks) at 100 ms hop are then
    identical to `momentary`/`short_term`; LUFS-I and LRA follow `integrated_loudness`/`loudness_range`.
    Also sample peak, true peak (streamed Annex 2 FIR) and RMS. Returns a dict like part of `measure`."""
    info = sf.info(path)
    tmpdir = None
    if info.samplerate != fs:
        tmpdir = tempfile.TemporaryDirectory()
        path = to_48k(path, os.path.join(tmpdir.name, "conv.wav"), fs)
        info = sf.info(path)
    try:
        nch = info.channels
        sos = k_weighting_sos(fs)
        zi = np.zeros((sos.shape[0], 2, nch))
        g = _channel_weights(nch, weights)
        h100 = int(round(0.1 * fs))
        bs = h100 * max(1, int(round(block_s / 0.1)))
        tps = [_TruePeakState() for _ in range(nch)]
        p100, carry = [], np.zeros(0)
        sq = 0.0
        npk = 0.0
        n = 0
        for blk in sf.blocks(path, blocksize=bs, dtype="float64", always_2d=True):
            y, zi = signal.sosfilt(sos, blk, axis=0, zi=zi)
            z = np.concatenate([carry, (y * y) @ g])
            k = len(z) // h100
            p100.append(z[:k * h100].reshape(k, h100).mean(axis=1))
            carry = z[k * h100:]
            sq += float(np.sum(blk * blk))
            npk = max(npk, float(np.max(np.abs(blk))) if blk.size else 0.0)
            n += len(blk)
            for c in range(nch):
                tps[c].feed(blk[:, c])
        for st in tps:
            st.feed(np.zeros(11))
        p = np.concatenate(p100) if p100 else np.zeros(0)
        cs = np.concatenate([[0.0], np.cumsum(p)])

        def series(nb):
            return _lufs((cs[nb:] - cs[:-nb]) / nb) if len(p) >= nb else np.zeros(0)

        mo, st_ = series(4), series(30)
        # integrated: gating blocks = momentary windows at 100 ms hop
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
        return {"version": __version__, "fs_hz": fs, "channels": nch, "duration_s": n / fs, "streamed": True,
                "peak_dbfs": db_amp(npk), "true_peak_dbtp": max(db_amp(t.peak) for t in tps),
                "rms_dbfs": db_pow(sq / max(1, n * nch)), "lufs_i": I, "lra_lu": lra,
                "momentary": series_stats(mo), "short_term": series_stats(st_),
                "silence_share": float(np.mean(mo < I - 30)) if len(mo) and np.isfinite(I) else float("nan")}
    finally:
        if tmpdir is not None:
            tmpdir.cleanup()


# ----------------------------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------------------------

def _jsonable(v):
    if isinstance(v, dict):
        return {k: _jsonable(w) for k, w in v.items()}
    if isinstance(v, (list, tuple)):
        return [_jsonable(w) for w in v]
    if isinstance(v, (np.floating, float)):
        return float(v) if math.isfinite(v) else (None if math.isnan(v) else ("-inf" if v < 0 else "inf"))
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def _print_flat(d, prefix=""):
    for k, v in d.items():
        if isinstance(v, dict):
            _print_flat(v, f"{prefix}{k}.")
        else:
            if isinstance(v, float):
                v = f"{v:.3f}" if math.isfinite(v) else str(v)
            print(f"{prefix}{k}: {v}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Audio metrics per research_plan.md section 4.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("measure", help="measure a whole file")
    a.add_argument("wav")
    a.add_argument("--json", action="store_true")
    a.add_argument("--stream", action="store_true",
                   help="loudness and peaks only, read block-wise (automatic above --max-min minutes)")
    a.add_argument("--max-min", type=float, default=20.0)
    b = sub.add_parser("segment", help="measure [start, end) seconds of a file")
    b.add_argument("wav")
    b.add_argument("--start", type=float, required=True)
    b.add_argument("--end", type=float, required=True)
    b.add_argument("--json", action="store_true")
    b.add_argument("--out", help="also write the cut segment as float WAV")
    args = ap.parse_args(argv)
    if args.cmd == "measure":
        try:
            dur_min = sf.info(args.wav).duration / 60
        except Exception:
            dur_min = 0.0
        if args.stream or dur_min > args.max_min:
            r = loudness_stream(args.wav)
            r["file"] = os.path.basename(args.wav)
            print(json.dumps(_jsonable(r), indent=1)) if args.json else _print_flat(_jsonable(r))
            return 0
        x, fs = load(args.wav)
    else:
        try:
            info = sf.info(args.wav)
        except Exception:
            info = None
        if info is not None and info.samplerate == FS:  # read only the slice
            fs = FS
            x, _ = sf.read(args.wav, start=max(0, int(round(args.start * fs))),
                           stop=min(info.frames, int(round(args.end * fs))), dtype="float64", always_2d=True)
        else:
            x, fs = load(args.wav)
            x = segment(x, fs, args.start, args.end)
        if args.out:
            sf.write(args.out, x, fs, subtype="FLOAT")
    r = measure(x, fs)
    r["file"] = os.path.basename(args.wav)
    if args.cmd == "segment":
        r["segment_s"] = [args.start, args.end]
    if args.json:
        print(json.dumps(_jsonable(r), indent=1))
    else:
        _print_flat(_jsonable(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
