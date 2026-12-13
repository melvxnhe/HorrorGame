#!/usr/bin/env python3
"""process.py - turns the chosen raw town recordings into the Unity clips of phase T (Design/TownAudio/PLAN.md, sound designer).

    /home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/process.py --all          # every clip (cicadas + bell)
    /home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/process.py --only Town_Bell.wav
    (the chime is own synthesis: Tools/town_audio/synth.py)

Output: Assets/Iwatsuki/Audio/Town/, 48 kHz 24-bit PCM WAV (same format as the FtfAudio clips). Deterministic: every random choice
comes from a numpy Generator seeded by the clip name (FNV-1a), ffmpeg decodes, soxr resamples.
Inputs: Tools/town_audio/raw/ (untrusted data: decoded by ffmpeg into a pipe, never executed; run with `python -I`).
Which raw file and which seconds go into each clip: RECIPES below and Tools/town_audio/README.md.

Cicada beds (2D, stereo): K "individuals" (layers); each layer is a circular collage of sections of the take (cut points snapped to
quiet moments between phrases, equal-power crossfades, the last section crossfading into the first, so the wrap is seamless), with its
own small pitch offset (soxr resample, a different individual), level and pan (equal power). Quieter layers are a little duller (they
are further away). High-pass removes rumble and traffic. Normalised to BED_LUFS (LUFS-I).
Cicada hotspots (3D, mono): one or two layers of a close take, same collage, normalised to SPOT_LUFS. Mixed levels: town_sound.json.
Bell: Edo-style pattern (lead decision): 3 sute-gane (捨て鐘) strikes 4 s apart, then 6 hour strikes 9 s apart; one CC0 strike, its cut
decay continued by a phase-matched decaying-partial model, per strike +-1 dB and +-0.3 % pitch (seeded), gentle 7 kHz low-pass
(distance), mono, true peak -1.5 dBTP. No reverb at run time (CLAUDE.md audio rule 8): what the clip has is what is heard.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # -I drops the script folder from sys.path; raw/ is never on it

import numpy as np  # noqa: E402
import soxr  # noqa: E402
from scipy import signal  # noqa: E402

import townlib as tl  # noqa: E402

FS = tl.FS
BED_LUFS = -23.0    # every bed loop, LUFS-I (stereo)
SPOT_LUFS = -23.0   # every hotspot loop, LUFS-I (mono file)

# ------------------------------------------------------------------------------------------------ recipes
# source: (raw file, [(start_s, end_s), ...] usable regions); hp: high-pass Hz; layers: individuals; length_s: loop length.
# Regions were chosen from per-2 s band shares (README "Section choice"): no speech-band (250 Hz-2 kHz) bursts, no handling clicks.
RECIPES = {
    "Town_Cicada_Aburazemi_Bed.wav": dict(
        kind="bed", sources=[("aburazemi_inaturalist_1804904.mp3", [(0.3, 23.2)])], hp=250, length_s=48.0, layers=6,
        pitch=0.035, seg=(5.0, 9.0)),
    "Town_Cicada_Aburazemi_Hotspot.wav": dict(
        kind="spot", sources=[("aburazemi_inaturalist_1804904.mp3", [(0.3, 23.2)])], hp=250, length_s=32.0, layers=2,
        pitch=0.02, seg=(6.0, 10.0)),
    "Town_Cicada_Minminzemi_Bed.wav": dict(
        kind="bed", sources=[("minminzemi_commons_20726207.ogg", [(16.0, 85.5)])], hp=300, length_s=52.0, layers=6,
        pitch=0.03, seg=(6.0, 11.0)),
    "Town_Cicada_Minminzemi_Hotspot.wav": dict(
        kind="spot", sources=[("minminzemi_commons_294285.ogg", [(0.2, 32.3)])], hp=300, length_s=30.0, layers=1,
        pitch=0.0, seg=(7.0, 11.0)),
    "Town_Cicada_Tsukutsukuboshi_Bed.wav": dict(
        kind="bed", sources=[("tsukutsukuboshi_inaturalist_1205611.mp3", [(2.5, 28.5), (38.5, 66.5)])], hp=300, length_s=56.0,
        layers=5, pitch=0.03, seg=(7.0, 12.0)),
    "Town_Cicada_Higurashi_Bed.wav": dict(
        kind="bed", sources=[("higurashi_inaturalist_2077609.m4a", [(0.5, 69.8)])], hp=400, length_s=56.0, layers=5,
        pitch=0.025, seg=(6.0, 11.0)),
    "Town_Cicada_Higurashi_Hotspot.wav": dict(
        kind="spot", sources=[("higurashi_commons_16466424.ogg", [(25.0, 69.0), (73.0, 85.0)])], hp=1500, length_s=36.0,
        layers=1, pitch=0.0, seg=(6.0, 10.0)),
    "Town_Cicada_Niiniizemi_Bed.wav": dict(
        kind="bed", sources=[("niiniizemi_inaturalist_1544629.wav", [(1.6, 15.4)]),
                             ("niiniizemi_inaturalist_1544900.m4a", [(2.0, 29.0), (31.5, 47.0)])], hp=2500, length_s=44.0,
        layers=6, pitch=0.03, seg=(4.0, 8.0)),
    "Town_Bell.wav": dict(kind="bell", source="bell_freesound_397352.ogg"),
}

XFADE_S = 0.6        # collage crossfade (equal power: the sections are uncorrelated)
SNAP_S = 0.8         # cut points move to the quietest 50 ms within +- this


# ------------------------------------------------------------------------------------------------ collage (seamless loops)
def env_db(x, win_s=0.05):
    w = int(win_s * FS)
    c = np.concatenate([[0.0], np.cumsum(x ** 2)])
    i = np.clip(np.arange(len(x)) - w // 2, 0, len(x) - w)
    return 10 * np.log10((c[i + w] - c[i]) / w + 1e-20)


def snap(e, i, lo, hi):
    """Index of the quietest point of envelope e within +-SNAP_S of i, kept inside [lo, hi]."""
    a, b = max(lo, i - int(SNAP_S * FS)), min(hi, i + int(SNAP_S * FS))
    if b <= a:
        return int(np.clip(i, lo, hi))
    return a + int(np.argmin(e[a:b]))


def collage(src, regions, n_out, rng, seg):
    """Circular collage of n_out samples from the mono signal src (sections inside `regions`, sample ranges). Each section is
    src[s - X/2 : e + X/2]; consecutive sections overlap by X with sin/cos (equal-power) fades; positions wrap modulo n_out, so
    the first section's fade-in overlaps the last one's fade-out: the file boundary is an ordinary crossfade."""
    X = int(XFADE_S * FS)
    h = X // 2
    e = env_db(src)
    fade_in = np.sin(np.linspace(0, np.pi / 2, X, endpoint=False) + np.pi / (4 * X))
    fade_out = fade_in[::-1]
    out = np.zeros(n_out)
    pos, used = 0, []
    while pos < n_out:
        left = n_out - pos
        want = int(rng.uniform(*seg) * FS)
        if left - want < int(seg[0] * FS * 0.6):   # do not leave a stub: the last section takes the rest
            want = left
        want = min(want, left)
        # pick a region that can hold the section, then a start in it
        fits = [(a, b) for a, b in regions if (b - a) - X >= want]
        if not fits:
            raise SystemExit("collage: no region holds %.1f s" % (want / FS))
        a, b = fits[int(rng.integers(len(fits)))]
        s = int(rng.uniform(a + h, b - h - want))
        s = snap(e, s, a + h, b - h - want)
        if want == left:
            en = s + want                          # exact length for the wrap
        else:
            en = snap(e, s + want, s + int(seg[0] * FS * 0.7), b - h)
        piece = src[s - h: en + h].copy()
        piece[:X] *= fade_in
        piece[-X:] *= fade_out
        idx = (pos - h + np.arange(len(piece))) % n_out
        np.add.at(out, idx, piece)
        used.append((s / FS, en / FS))
        pos += en - s
    return out, used


def build_cicada(name, r, log):
    rng = tl.rng_for(name)
    srcs = []
    for fname, regs in r["sources"]:
        x = tl.decode(fname, mono=True)[:, 0]
        x = tl.hp(x, r["hp"])
        x = x - np.mean(x)
        srcs.append((fname, x, [(int(a * FS), int(b * FS)) for a, b in regs]))
    n = int(r["length_s"] * FS)
    K = r["layers"]
    stereo = r["kind"] == "bed"
    out = np.zeros((n, 2 if stereo else 1))
    # individuals left and right of the listener (|pan| 0.6-1.0, alternating sides): a wide, decorrelated chorus, nothing in the centre
    pans = np.array([(1 if k % 2 else -1) * (0.6 + 0.4 * k / max(1, K - 1)) for k in range(K)]) if K > 1 else np.array([0.0])
    pans = rng.permutation(pans)
    for k in range(K):
        fname, x, regs = srcs[k % len(srcs)]
        ratio = 1.0 + (rng.uniform(-r["pitch"], r["pitch"]) if r["pitch"] > 0 else 0.0)
        xs = soxr.resample(x, FS, FS / ratio, quality="VHQ") if ratio != 1.0 else x   # played back at FS: pitch x ratio
        regs_s = [(int(a / ratio), int(b / ratio)) for a, b in regs]
        lay, used = collage(xs, regs_s, n, rng, r["seg"])
        lay /= np.sqrt(np.mean(lay ** 2)) + 1e-20
        g_db = 0.0 if k == 0 else rng.uniform(-6.0, -1.0)
        if stereo and g_db < -3.0:
            lay = tl.lp(lay, 9000.0, 2)                                       # further away: a little duller
        g = 10 ** (g_db / 20)
        if stereo:
            gl, gr = tl.pan_gains(pans[k])
            out[:, 0] += g * gl * lay
            out[:, 1] += g * gr * lay
        else:
            out[:, 0] += g * lay
        log.append("  layer %d: %s pitch x%.4f gain %+.1f dB pan %+.2f sections %s" % (
            k, fname, ratio, g_db, pans[k] if stereo else 0.0,
            " ".join("%.1f-%.1f" % (a * ratio, b * ratio) for a, b in used)))
    out -= out.mean(axis=0)
    target = BED_LUFS if stereo else SPOT_LUFS
    return tl.norm_lufs(out, target, tp_max=-1.5)


# ------------------------------------------------------------------------------------------------ bell
def find_partials(x, nmax=24, rel_db=35.0):
    """Strongest spectral peaks (Hz) of x within rel_db of the strongest one (above 90 Hz), parabolic-interpolated on a 4x zero-padded Hann FFT."""
    N = len(x)
    nfft = 1 << int(np.ceil(np.log2(N * 4)))
    X = np.abs(np.fft.rfft(x * np.hanning(N), nfft))
    f = np.fft.rfftfreq(nfft, 1 / FS)
    L = 20 * np.log10(X + 1e-20)
    pk, _ = signal.find_peaks(L, prominence=12, distance=max(1, int(0.3 / (f[1] - f[0]))))
    pk = [p for p in pk if 90 < f[p] < 8000]
    top = max(L[p] for p in pk)
    pk = sorted([p for p in pk if L[p] > top - rel_db], key=lambda p: -L[p])[:nmax]   # partials still above the noise floor
    out = []
    for p in pk:
        a, b, c = L[p - 1], L[p], L[p + 1]
        d = 0.5 * (a - c) / (a - 2 * b + c + 1e-20)
        out.append((p + d) * (f[1] - f[0]))
    return np.array(sorted(out))


def band_decay_db_s(x, fc, t_fit=12.0):
    """Decay rate (dB/s, positive) of the 1/3-octave band around fc over the last t_fit s (1 s RMS frames, linear fit)."""
    lo, hi = fc / 2 ** (1 / 6), min(fc * 2 ** (1 / 6), FS / 2 - 100)
    sos = signal.butter(3, [lo, hi], "bandpass", fs=FS, output="sos")
    y = signal.sosfiltfilt(sos, x[-int(t_fit * FS):])
    w = FS
    lev = np.array([10 * np.log10(np.mean(y[i:i + w] ** 2) + 1e-20) for i in range(0, len(y) - w + 1, w // 2)])
    t = np.arange(len(lev)) * 0.5
    slope = np.polyfit(t, lev, 1)[0]
    return float(np.clip(-slope, 0.3, 8.0))


def extend_strike(x, log, floor_db=-50.0, fade_s=4.0):
    """Continue the cut decay of a bell strike: decaying-partial model fitted to the last 2 s (least squares, known frequencies and
    per-band decay rates), so it is phase-matched; 1 s raised-cosine crossfade at the junction; runs until the strike's level is
    floor_db below its first-second RMS, then a fade_s cosine fade to digital silence."""
    T_fit = 2.0
    seg8 = x[-int(8 * FS):]
    freqs = find_partials(seg8)
    alphas = np.array([band_decay_db_s(x, f) for f in freqs])          # dB/s
    k = alphas * np.log(10) / 20                                        # 1/s amplitude decay
    nf = int(T_fit * FS)
    t = np.arange(nf) / FS - T_fit                                      # t = 0 at the junction (end of the file)
    cols = []
    for f, kk in zip(freqs, k):
        env = np.exp(-kk * t)
        cols += [env * np.cos(2 * np.pi * f * t), env * np.sin(2 * np.pi * f * t)]
    A = np.stack(cols, axis=1)
    coef, *_ = np.linalg.lstsq(A, x[-nf:], rcond=None)
    fit = A @ coef
    resid_db = 10 * np.log10(np.mean((x[-nf:] - fit) ** 2) / np.mean(x[-nf:] ** 2))
    ref = 10 * np.log10(np.mean(x[:FS] ** 2))
    end_lev = 10 * np.log10(np.mean(x[-FS:] ** 2))
    kmin = max(np.min(alphas), 0.3)
    ext_s = max(0.0, (end_lev - (ref + floor_db)) / kmin) + fade_s
    ne = int(ext_s * FS)
    te = np.arange(ne) / FS
    ext = np.zeros(ne)
    for i, (f, kk) in enumerate(zip(freqs, k)):
        ext += np.exp(-kk * te) * (coef[2 * i] * np.cos(2 * np.pi * f * te) + coef[2 * i + 1] * np.sin(2 * np.pi * f * te))
    # crossfade over the last 1 s of the recording: the model is evaluated there too (same coefficients)
    nx = FS
    tx = np.arange(-nx, 0) / FS
    mdl = np.zeros(nx)
    for i, (f, kk) in enumerate(zip(freqs, k)):
        mdl += np.exp(-kk * tx) * (coef[2 * i] * np.cos(2 * np.pi * f * tx) + coef[2 * i + 1] * np.sin(2 * np.pi * f * tx))
    w = 0.5 * (1 - np.cos(np.linspace(0, np.pi, nx)))
    y = x.copy()
    y[-nx:] = x[-nx:] * (1 - w) + mdl * w
    nfade = int(fade_s * FS)
    ext[-nfade:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, nfade)))
    ext[-1] = 0.0
    log.append("  strike tail: %d partials %s Hz, decay %.2f-%.2f dB/s, fit residual %.1f dB, extended by %.1f s" % (
        len(freqs), " ".join("%.0f" % f for f in freqs[:8]) + (" ..." if len(freqs) > 8 else ""), alphas.min(), alphas.max(),
        resid_db, ext_s))
    return np.concatenate([y, ext])


SUTE_GANE = [0.0, 4.0, 8.0]                         # 3 捨て鐘, about 4 s apart (lead decision)
HOUR_FIRST_S = 20.0                                 # pause after the sute-gane (own choice: 12 s after the last one)
HOUR_STRIKES = 6                                    # 6 strikes (dawn / dusk count of Edo time bells; lead decision)
HOUR_GAP_S = 9.0


def build_bell(name, r, log):
    rng = tl.rng_for(name)
    x = tl.decode(r["source"], mono=True)[:, 0]
    x = tl.hp(x, 45.0, 2)
    x -= np.mean(x)
    on = int(np.argmax(np.abs(x) > 0.2 * np.max(np.abs(x))))
    pre = int(0.004 * FS)
    s0 = max(0, on - pre)
    strike = x[s0:].copy()
    strike[:pre] *= np.linspace(0, 1, pre) if s0 > 0 else 1.0
    log.append("  strike onset at %.3f s of %s, recording ends %.1f s after it" % (on / FS, r["source"], len(strike) / FS))
    strike = extend_strike(strike, log)
    times = SUTE_GANE + [HOUR_FIRST_S + i * HOUR_GAP_S for i in range(HOUR_STRIKES)]
    pieces = []
    for i, t0 in enumerate(times):
        g_db = rng.uniform(-1.0, 1.0)
        ratio = 1.0 + rng.uniform(-0.003, 0.003)
        s = soxr.resample(strike, FS, FS / ratio, quality="VHQ")
        pieces.append((int(round(t0 * FS)), 10 ** (g_db / 20) * s))
        log.append("  strike %d at %5.1f s: gain %+.2f dB, pitch x%.4f" % (i + 1, t0, g_db, ratio))
    n = max(p + len(s) for p, s in pieces)
    out = np.zeros(n)
    for p, s in pieces:
        out[p:p + len(s)] += s
    out = tl.lp(out, 7000.0, 2, zero_phase=False)   # distance: gentle 12 dB/oct above 7 kHz
    out[-int(0.05 * FS):] *= np.linspace(1, 0, int(0.05 * FS))
    out -= np.mean(out)
    return tl.norm_tp(out[:, None], -1.5)


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", default="", help="comma-separated clip names")
    a = ap.parse_args()
    names = list(RECIPES) if a.all else [s.strip() for s in a.only.split(",") if s.strip()]
    if not names:
        ap.error("--all or --only")
    for name in names:
        r = RECIPES[name]
        log = []
        y = build_bell(name, r, log) if r["kind"] == "bell" else build_cicada(name, r, log)
        path = tl.write(name, y)
        print("%s  %.1f s  %d ch  LUFS-I %.2f  TP %.2f dBTP" % (os.path.relpath(path, tl.REPO), len(y) / FS, y.shape[1],
                                                            tl.lufs_i(y), tl.tp_db(y)))
        for line in log:
            print(line)


if __name__ == "__main__":
    main()
