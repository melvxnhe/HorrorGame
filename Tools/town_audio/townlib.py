"""townlib - shared helpers of the phase T town-audio tools (process.py, synth.py, simulate.py, check.py).

Loudness and true peak come from docs/fears-to-fathom-audio/tools/audiometrics.py (the phase B meter, imported, never edited), so
the numbers match Tools/audio_check.py. 48 kHz, 24-bit PCM WAV like the FtfAudio clips (checked: pcm_s24le, 48000 Hz).
Raw downloads are untrusted data: they are only decoded by ffmpeg into a pipe, never executed; run these scripts with `python -I`.
"""
import os
import subprocess
import sys

import numpy as np
import soundfile as sf
import soxr
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(HERE, "raw")
OUT = os.path.join(REPO, "Assets", "Iwatsuki", "Audio", "Town")
JSON_PATH = os.path.join(OUT, "town_sound.json")
sys.path.insert(0, os.path.join(REPO, "docs", "fears-to-fathom-audio", "tools"))
import audiometrics as am  # noqa: E402

FS = 48000
R_E = -31.1  # CLAUDE.md audio key numbers: evening loud bed, LUFS ST p50 (S§0)


def hash_str(s):
    """Stable 32-bit FNV-1a (python's hash() is salted), as in Tools/audio_synth/ftf_synth.py."""
    h = 2166136261
    for ch in s.encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def rng_for(name):
    return np.random.default_rng(hash_str(name))


def decode(name, mono=False):
    """Decode a raw file (Tools/town_audio/raw/<name>) with ffmpeg into float32 at its own rate, then resample to 48 kHz with soxr
    (deterministic). Returns (n, ch) float64."""
    path = os.path.join(RAW, name)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate,channels",
                            "-of", "csv=p=0", path], capture_output=True, text=True, check=True).stdout.strip().split(",")
    sr, ch = int(probe[0]), int(probe[1])
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype="<f4").astype(np.float64).reshape(-1, ch)
    if sr != FS:
        x = soxr.resample(x, sr, FS, quality="VHQ")
    if mono:
        x = x.mean(axis=1, keepdims=True)
    return x


def as2d(x):
    return x if x.ndim == 2 else x[:, None]


def hp(x, f0, order=4):
    sos = signal.butter(order, f0, "highpass", fs=FS, output="sos")
    return signal.sosfiltfilt(sos, x, axis=0)


def lp(x, f0, order=2, zero_phase=True):
    sos = signal.butter(order, f0, "lowpass", fs=FS, output="sos")
    return signal.sosfiltfilt(sos, x, axis=0) if zero_phase else signal.sosfilt(sos, x, axis=0)


def lufs_i(x):
    return float(am.integrated_loudness(as2d(x), FS))


def tp_db(x):
    return float(am.true_peak_dbtp(as2d(x), FS))


def st_median(x, lo_s=None, hi_s=None):
    """Median of the short-term loudness (3 s window, 0.1 s hop) between lo_s and hi_s (s)."""
    t, v = am.short_term(as2d(x), FS)
    sel = np.ones_like(v, dtype=bool)
    if lo_s is not None:
        sel &= t >= lo_s
    if hi_s is not None:
        sel &= t <= hi_s
    v = v[sel]
    v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else -np.inf


def m_max(x):
    t, v = am.momentary(as2d(x), FS)
    v = v[np.isfinite(v)]
    return float(np.max(v)) if len(v) else -np.inf


def norm_lufs(x, target, tp_max=-1.5):
    g = target - lufs_i(x)
    y = x * 10 ** (g / 20)
    tp = tp_db(y)
    if tp > tp_max:
        raise SystemExit("normalising to %.1f LUFS gives %.2f dBTP > %.1f: lower the target" % (target, tp, tp_max))
    return y


def norm_tp(x, peak_db):
    """Scale so that the true peak is exactly peak_db."""
    return x * 10 ** ((peak_db - tp_db(x)) / 20)


def pan_gains(p):
    """Equal-power pan, p in [-1, 1] (-1 = left)."""
    th = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.cos(th), np.sin(th)


def write(name, x):
    path = os.path.join(OUT, name)
    os.makedirs(OUT, exist_ok=True)
    x = np.asarray(x, dtype=np.float64)
    if np.max(np.abs(x)) >= 1.0:
        raise SystemExit(name + ": sample peak >= 0 dBFS")
    sf.write(path, x if x.shape[-1] > 1 or x.ndim == 1 else x[:, 0], FS, subtype="PCM_24")
    return path


def read(path):
    x, fs = sf.read(path, always_2d=True)
    if fs != FS:
        raise SystemExit(path + ": not 48 kHz")
    return x
