#!/usr/bin/env python3
"""ftf_synth - procedural, own-work audio assets for Phase B (needs N01-N04, N09, N10, N13, N15, N18, N20, N21,
plus the Step 0 test tones of S§11.1). Deterministic (fixed seeds). 48 kHz, 24-bit WAV (float32 fallback).

    python ftf_synth.py --out <dir> [--only name[,name...]]

Every looped asset is generated in the circular domain (FFT-filtered noise on a length-N buffer, tones and LFOs
with an integer number of cycles over N), so sample N-1 -> 0 is continuous (S§4.5).
Nothing here imitates a Fears to Fathom sound (project rule 5, S§13 exclusion list).
"""
import argparse
import os
import sys

import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "docs", "fears-to-fathom-audio", "tools"))
import audiometrics as am  # noqa: E402

FS = 48000
TAU = 2 * np.pi


# ---------------------------------------------------------------------------------------------- helpers
def rng_for(name):
    return np.random.default_rng(abs(hash_str(name)) % (2 ** 32))


def hash_str(s):  # stable (python's hash() is salted)
    h = 2166136261
    for ch in s.encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def circ_filter(rng, n, H, white=None):
    """Circular filtered noise: white noise of length n times amplitude response H(f), unit std."""
    if white is None:
        white = rng.standard_normal(n)
    f = np.fft.rfftfreq(n, 1 / FS)
    y = np.fft.irfft(np.fft.rfft(white) * H(f), n)
    return y / (np.std(y) + 1e-30)


def lp(f, f0, order):  # amplitude of a Butterworth-like low-pass
    return 1.0 / np.sqrt(1.0 + (f / f0) ** (2 * order))


def hp(f, f0, order):
    return 1.0 / np.sqrt(1.0 + (np.maximum(f, 1e-9) / f0) ** (-2 * order))


def lfo_noise(rng, n, fc, order=2):
    """Slow circular noise (unit std), cut off at fc Hz."""
    return circ_filter(rng, n, lambda f: lp(f, fc, order) * (f > 0))


def tone_cyc(n, cycles, phase):
    """Sine with an integer number of cycles over n samples (phase continuous at the wrap)."""
    t = np.arange(n) / n
    return np.sin(TAU * (cycles * t + phase))


def freq_to_cycles(f, dur):
    return int(round(f * dur))


def stereo_from(rng, n, H, rho, mod_l=None, mod_r=None):
    """Two circular noises with zero-lag correlation about rho."""
    c = circ_filter(rng, n, H)
    il = circ_filter(rng, n, H)
    ir = circ_filter(rng, n, H)
    l = np.sqrt(rho) * c + np.sqrt(1 - rho) * il
    r = np.sqrt(rho) * c + np.sqrt(1 - rho) * ir
    if mod_l is not None:
        l = l * mod_l
    if mod_r is not None:
        r = r * mod_r
    return l, r


def lufs_i(x):
    return float(am.integrated_loudness(x, FS))


def best_rotation(x, w_s=0.05):
    """Circular shift so that the RMS of the first and last 50 ms match (loop seam level step ~0 dB). The buffers
    are circular, so any rotation is itself a perfect loop; this only chooses where the file boundary falls."""
    w = int(w_s * FS)
    e = np.sum(as2d(x) ** 2, axis=1)
    c = np.concatenate([[0.0], np.cumsum(e)])
    n = len(e)
    s = np.arange(w, n - w)
    head = c[s + w] - c[s]
    tail = c[s] - c[s - w]
    step = np.abs(10 * np.log10((head + 1e-30) / (tail + 1e-30)))
    k = int(s[np.argmin(step)])
    return np.roll(x, -k, axis=0)


def as2d(x):
    return x if x.ndim == 2 else x[:, None]


def normalise_lufs(x, target=-24.0, tp_max=-3.0):
    """Gain to LUFS-I target; if the true peak would exceed tp_max, gain is limited by the peak instead."""
    g = target - lufs_i(x)
    y = x * 10 ** (g / 20)
    tp = float(am.true_peak_dbtp(y, FS))
    if tp > tp_max:
        y = y * 10 ** ((tp_max - tp) / 20)
    return y


def normalise_peak(x, peak_db):
    """Scale so that the sample peak is peak_db, then correct for the true peak if it overshoots."""
    y = x * 10 ** (peak_db / 20) / np.max(np.abs(x))
    tp = float(am.true_peak_dbtp(y, FS))
    if tp > peak_db:
        y = y * 10 ** ((peak_db - tp) / 20)
    return y


def fade_tail(x, secs):
    n = int(secs * FS)
    w = 0.5 * (1 + np.cos(np.linspace(0, np.pi, n)))
    x = x.copy()
    x[-n:] *= w if x.ndim == 1 else w[:, None]
    x[-1] = 0
    return x


def fade_head(x, secs=0.05):
    n = int(secs * FS)
    w = 0.5 * (1 - np.cos(np.linspace(0, np.pi, n)))
    x = x.copy()
    x[:n] *= w if x.ndim == 1 else w[:, None]
    return x


def write(out, name, x, subtype="PCM_24"):
    path = os.path.join(out, name + ".wav")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    try:
        sf.write(path, x, FS, subtype=subtype)
    except Exception as e:  # noqa
        print("  24-bit write failed (%s), float32" % e)
        sf.write(path, x, FS, subtype="FLOAT")
    print("wrote", path, x.shape)


# ---------------------------------------------------------------------------------------------- beds
def bed_evening(out):
    dur = 180
    n = dur * FS
    rng = rng_for("bed_evening")
    # body: dark low room tone, steep low-pass; light mid layer = the "house" around it
    body = lambda f: hp(f, 32, 2) * lp(f, 170, 3)
    mid = lambda f: hp(f, 200, 2) * lp(f, 750, 3)
    bl, br = stereo_from(rng, n, body, 0.72)
    ml, mr = stereo_from(rng, n, mid, 0.6)
    # slow movement: circular noise envelopes (per channel, partly shared)
    e_c = lfo_noise(rng, n, 0.08)
    e_l = 1 + 0.10 * e_c + 0.06 * lfo_noise(rng, n, 0.12)
    e_r = 1 + 0.10 * e_c + 0.06 * lfo_noise(rng, n, 0.12)
    L = bl * e_l + 0.40 * ml
    R = br * e_r + 0.40 * mr
    # faint drone partials (integer cycles over 180 s; no melody: one low cluster, slowly breathing)
    for f, a, k in ((55.0, 0.22, 3), (82.5, 0.10, 5), (110.0, 0.07, 7)):
        c = freq_to_cycles(f, dur)
        am_l = 1 + 0.35 * tone_cyc(n, k, rng.random())
        am_r = 1 + 0.35 * tone_cyc(n, k + 1, rng.random())
        L += a * am_l * tone_cyc(n, c, rng.random())
        R += a * am_r * tone_cyc(n, c + 1, rng.random())  # +1 cycle over 180 s = 0.0056 Hz detune
    x = np.stack([L, R], 1)
    return {"bed_evening": normalise_lufs(best_rotation(x), -24.0, -3.0)}


def bed_night(out):
    dur = 180
    n = dur * FS
    rng = rng_for("bed_night")
    body = lambda f: hp(f, 28, 2) * lp(f, 150, 3)
    mid = lambda f: hp(f, 180, 2) * lp(f, 800, 2)
    sub = lambda f: hp(f, 22, 2) * lp(f, 60, 3)
    bl, br = stereo_from(rng, n, body, 0.48)
    ml, mr = stereo_from(rng, n, mid, 0.25)
    sl, sr = stereo_from(rng, n, sub, 0.3)
    # deeper, slower, independent per-channel motion on the rumble
    e_l = 1 + 0.22 * lfo_noise(rng, n, 0.05)
    e_r = 1 + 0.22 * lfo_noise(rng, n, 0.05)
    # sparse slow swells: a few wrapped gaussian bumps (circular distance) that lift the 100-300 Hz region
    t = np.arange(n) / FS
    bump = np.zeros(n)
    for c0, w, a in ((22.0, 5.0, 1.0), (71.0, 6.5, 0.8), (118.0, 5.5, 0.9), (157.0, 4.5, 0.7)):
        d = (t - c0 + dur / 2) % dur - dur / 2
        bump += a * np.exp(-0.5 * (d / w) ** 2)
    swl = circ_filter(rng, n, lambda f: hp(f, 90, 2) * lp(f, 260, 3))
    swr = circ_filter(rng, n, lambda f: hp(f, 90, 2) * lp(f, 260, 3))
    L = bl * e_l + 0.30 * sl + 0.36 * ml + 0.34 * swl * bump
    R = br * e_r + 0.30 * sr + 0.36 * mr + 0.34 * swr * bump
    for f, a, k in ((41.0, 0.16, 2), (61.5, 0.07, 4)):
        c = freq_to_cycles(f, dur)
        L += a * (1 + 0.4 * tone_cyc(n, k, rng.random())) * tone_cyc(n, c, rng.random())
        R += a * (1 + 0.4 * tone_cyc(n, k + 1, rng.random())) * tone_cyc(n, c + 2, rng.random())
    x = np.stack([L, R], 1)
    return {"bed_night": normalise_lufs(best_rotation(x), -24.0, -3.0)}


def drone_night_open(out):
    dur = 82
    n = dur * FS
    rng = rng_for("drone_night_open")
    t = np.arange(n) / FS
    body = lambda f: hp(f, 26, 2) * lp(f, 125, 3)
    air = lambda f: hp(f, 140, 2) * lp(f, 700, 2)
    bl, br = stereo_from(rng, n, body, 0.55)
    al, ar = stereo_from(rng, n, air, 0.4)
    prog = np.clip(t / 64.0, 0, 1)  # build over 64 s
    swell = lfo_noise(rng, n, 0.07)
    L = bl * (1 + 0.1 * swell)
    R = br * (1 + 0.1 * lfo_noise(rng, n, 0.07))
    # partials that fade in over the build, slightly detuned between channels (beating = slow movement)
    for f, a, t0 in ((49.0, 0.20, 0.0), (73.5, 0.12, 0.2), (98.0, 0.10, 0.4), (116.0, 0.07, 0.6), (146.5, 0.05, 0.75)):
        g = np.clip((prog - t0) / (1 - t0 + 1e-9), 0, 1) ** 1.3
        ph = rng.random(2)
        L += a * g * np.sin(TAU * f * t + TAU * ph[0])
        R += a * g * np.sin(TAU * (f + 0.17) * t + TAU * ph[1])
    L += 0.05 * prog ** 2 * al
    R += 0.05 * prog ** 2 * ar
    # build envelope in dB (rise to t=64 s), then own 18 s fade-out to digital silence
    env_db = -13.5 + 13.5 * prog ** 1.5
    env = 10 ** (env_db / 20)
    fo = 18.0
    ft = np.clip((t - (dur - fo)) / fo, 0, 1)
    env = env * (0.5 * (1 + np.cos(np.pi * ft))) ** 2
    x = np.stack([L * env, R * env], 1)
    x = fade_head(x, 0.05)
    x[-1] = 0
    # reference level: loudest 3 s ~ -24 LUFS-ST ; use integrated of the whole file as the normaliser, TP <= -3
    return {"drone_night_open": normalise_lufs(x, -24.0, -3.0)}


def room_hum(out):
    dur = 60
    n = dur * FS
    rng = rng_for("room_hum")
    t = np.arange(n) / FS
    x = np.zeros(n)
    harm = {50: 0.12, 100: 0.55, 150: 0.70, 200: 0.60, 250: 0.50, 300: 0.85, 350: 0.40, 400: 0.55, 500: 0.40, 600: 0.30, 700: 0.18, 800: 0.10}
    for f, a in harm.items():
        x += a * np.sin(TAU * f * t + TAU * rng.random())  # f*60 integer -> periodic
    # slight inharmonic motor content (k/60 Hz grid) with slow breathing
    for f, a, k in ((137.35, 0.13, 2), (211.7, 0.10, 3), (323.4, 0.06, 5), (443.2, 0.04, 4)):
        c = freq_to_cycles(f, dur)
        x += a * (1 + 0.25 * tone_cyc(n, k, rng.random())) * tone_cyc(n, c, rng.random())
    # light broadband
    x += 0.07 * circ_filter(rng, n, lambda f: hp(f, 90, 2) * lp(f, 1400, 2))
    x *= 1 + 0.012 * tone_cyc(n, 5, rng.random())  # +-0.1 dB compressor breathing, integer cycles
    return {"room_hum": normalise_lufs(best_rotation(x), -24.0, -3.0)}


# ---------------------------------------------------------------------------------------------- alarm
def alarm(out):
    # 4 s = 4 ring cycles: long enough for the short-term check of S§4.5 (3 s window); was 2 s in the first AM1 version
    dur = 4.0
    n = int(dur * FS)
    t = np.arange(n) / FS
    f0 = 2700.0  # 10800 cycles over 4 s -> phase continuous at the wrap
    carrier = np.sin(TAU * f0 * t) + 0.22 * np.sin(TAU * 3 * f0 * t) / 1.0 * 0  # sine core
    sq = np.sin(TAU * f0 * t) + np.sin(TAU * 3 * f0 * t) / 3.0 * 0.45 + np.sin(TAU * 5 * f0 * t) / 5.0 * 0.0
    gate = np.zeros(n)
    ramp = int(0.003 * FS)
    for cyc in range(4):
        for b in range(4):
            s = int((cyc * 1.0 + b * 0.15) * FS)
            e = s + int(0.1 * FS)
            g = np.ones(e - s)
            g[:ramp] = 0.5 * (1 - np.cos(np.linspace(0, np.pi, ramp)))
            g[-ramp:] = g[-ramp:] * 0.5 * (1 + np.cos(np.linspace(0, np.pi, ramp)))
            gate[s:e] = g
    x = sq * gate
    # faint speaker hiss 60 dB under the beeps (circular, so the wrap stays seamless): the gaps between beeps are
    # no digital silence (S§4.5: no run below 1e-5 longer than 50 ms)
    hiss = circ_filter(rng_for("alarm_loop_hiss"), n, lambda f: hp(f, 300, 2) * lp(f, 8000, 2))
    x = x + hiss * 10 ** (-60 / 20)
    # roll the circular buffer so the file boundary falls inside a beep (no level step at the wrap)
    x = np.roll(x, -(int((0.45 + 0.05) * FS)))  # middle of the 4th beep of cycle 1
    x = normalise_peak(x, -6.0)
    res = {"alarm_loop": x}
    # off click: 0.15 s button click
    m = int(0.15 * FS)
    tt = np.arange(m) / FS
    rng = rng_for("alarm_off_click")
    nz = rng.standard_normal(m)
    sos = signal.butter(2, [900, 4200], "bandpass", fs=FS, output="sos")
    nzb = signal.sosfilt(sos, nz)
    c = nzb * np.exp(-tt / 0.004) + 0.55 * np.sin(TAU * 780 * tt) * np.exp(-tt / 0.022)
    c[:int(0.0004 * FS)] *= np.linspace(0, 1, int(0.0004 * FS))
    c = fade_tail(c, 0.02)
    res["alarm_off_click"] = normalise_peak(c, -4.0)
    return res


# ---------------------------------------------------------------------------------------------- stingers
def heartbeat(out):
    dur = 6.0
    n = int(dur * FS)
    t = np.arange(n) / FS
    x = np.zeros(n)

    def thump(t0, f_hi, f_lo, tau_f, amp, tau):
        tt = t - t0
        m = tt >= 0
        ph = TAU * (f_lo * tt[m] + (f_hi - f_lo) * tau_f * (1 - np.exp(-tt[m] / tau_f)))
        env = (1 - np.exp(-tt[m] / 0.006)) * np.exp(-tt[m] / tau)
        x[m] += amp * np.sin(ph) * env

    period = 60.0 / 55.0
    for k in range(5):
        b = 0.005 + k * period                      # first beat at once: the death stack layer starts on the frame of the X press (A-X, S§11.3: onset within 20 ms)
        thump(b, 64, 44, 0.03, 1.0, 0.075)
        thump(b + 0.30, 70, 50, 0.025, 0.62, 0.065)
    sos = signal.butter(4, 110, "lowpass", fs=FS, output="sos")
    x = signal.sosfilt(sos, x)
    x = fade_head(x, 0.01)
    x = fade_tail(x, 0.05)
    return {"heartbeat": normalise_peak(x, -1.5)}


def glitch(out):
    dur = 6.0
    n = int(dur * FS)
    rng = rng_for("glitch_swell")
    t = np.arange(n) / FS
    pk = 3.7
    env = np.where(t < pk, np.clip((t - 0.5) / (pk - 0.5), 0, 1) ** 2.2, np.exp(-(t - pk) / 0.75))
    env = np.maximum(env, 0.0)
    y = np.zeros(n)
    i = 0
    while i < n:
        e = env[min(i, n - 1)]
        seg = int(rng.uniform(0.003, 0.06 - 0.04 * e) * FS)
        seg = max(seg, 24)
        j = min(n, i + seg)
        on = rng.random() < 0.25 + 0.7 * e
        if on:
            kind = rng.integers(0, 4)
            m = j - i
            if kind == 0:
                s = rng.standard_normal(m)
            elif kind == 1:  # stutter: repeat a tiny grain (digital buzz)
                g = rng.standard_normal(int(rng.uniform(0.0004, 0.004) * FS) + 4)
                s = np.tile(g, m // len(g) + 1)[:m]
            elif kind == 2:  # sample-and-hold at a reduced rate
                h = int(rng.integers(3, 12))
                s = np.repeat(rng.standard_normal(m // h + 1), h)[:m]
            else:  # bit-crushed noise
                s = np.round(rng.standard_normal(m) * 1.2) / 1.2
            y[i:j] = s * rng.uniform(0.4, 1.0)
        i = j
    y *= env
    y += 0.06 * env * rng.standard_normal(n)  # static bed under the gating
    sos = signal.butter(10, 6500, "lowpass", fs=FS, output="sos")
    y = signal.sosfiltfilt(sos, y)
    y = fade_head(y, 0.01)
    y = fade_tail(y, 0.05)
    return {"glitch_swell": normalise_peak(y, -1.5)}


def doorbell(out):
    dur = 5.0
    n = int(dur * FS)
    t = np.arange(n) / FS
    x = np.zeros(n)
    # partial ratios and decay times of a small tuned chime (inharmonic upper partials), own parameters
    partials = ((1.0, 1.0, 2.6), (2.0, 0.35, 1.5), (2.76, 0.28, 1.0), (4.17, 0.14, 0.55), (5.43, 0.08, 0.35), (0.5, 0.18, 2.2))

    def strike(t0, f0, amp):
        tt = t - t0
        m = tt >= 0
        for r, a, tau in partials:
            env = (1 - np.exp(-tt[m] / 0.0007)) * np.exp(-tt[m] / tau)
            x[m] += amp * a * np.sin(TAU * f0 * r * tt[m] + 0.7 * r) * env

    strike(0.02, 659.26, 1.0)   # E5 "ding"
    strike(0.62, 523.25, 1.0)   # C5 "dong"
    x = fade_tail(x, 0.4)
    return {"doorbell": normalise_peak(x, -1.5)}


# ---------------------------------------------------------------------------------------------- music, car, ui
def menu_drone(out):
    dur = 120
    n = dur * FS
    rng = rng_for("menu_drone")
    t = np.arange(n) / FS
    # chord sets as voices with slow swells (integer cycles over 120 s): a drifting D-minor-ish pad, no melody
    notes = (58.27, 73.42, 87.31, 110.0, 146.83, 174.61, 220.0, 261.63, 329.63)
    L = np.zeros(n)
    R = np.zeros(n)
    harm_amp = (1.0, 0.45, 0.25, 0.12, 0.06)
    for idx, f in enumerate(notes):
        k = 1 + (idx % 3)
        ph = rng.random()
        sw = (0.5 - 0.5 * np.cos(TAU * (k * t / dur + ph))) ** 1.5 * 0.85 + 0.15
        a_v = 1.0 / (1 + 0.004 * f)
        cs = freq_to_cycles(f, dur)
        for h, ah in enumerate(harm_amp, start=1):
            fh = f * h
            if fh > 1800:
                break
            c = freq_to_cycles(fh, dur)
            pc = rng.random()
            common = np.sin(TAU * (c * t / dur + pc))
            # detuned independent copies per channel (+-1..2 cycles over 120 s ~ 0.01-0.02 Hz, plus ~0.2 Hz)
            dl = int(rng.integers(8, 30))
            dr = int(rng.integers(8, 30))
            il = np.sin(TAU * ((c + dl) * t / dur + rng.random()))
            ir = np.sin(TAU * ((c - dr) * t / dur + rng.random()))
            w_c, w_i = 0.78, 0.63
            L += a_v * ah * sw * (w_c * common + w_i * il)
            R += a_v * ah * sw * (w_c * common + w_i * ir)
    nz = lambda f: hp(f, 60, 2) * lp(f, 700, 2)
    nl, nr = stereo_from(rng, n, nz, 0.5)
    sc = 0.55 * np.sqrt(np.mean(L ** 2))
    breath = 1 + 0.2 * lfo_noise(rng, n, 0.1)
    L = L + 0.10 * sc * nl * breath
    R = R + 0.10 * sc * nr * breath
    x = np.stack([L, R], 1)
    return {"menu_drone": normalise_lufs(best_rotation(x), -24.0, -3.0)}


def car_drive_loop(out):
    dur = 12
    n = dur * FS
    rng = rng_for("car_drive_loop")
    t = np.arange(n) / FS
    f0 = 34.0  # 408 cycles over 12 s
    wob = 0.012 * np.sin(TAU * (3 * t / dur + 0.2)) + 0.006 * np.sin(TAU * (7 * t / dur + 0.6))
    ph = TAU * f0 * t + 0.0
    ph_mod = ph + TAU * f0 * np.cumsum(wob) / FS * 0  # keep exact periodicity (no cumsum drift)
    ph_mod = TAU * (f0 * t) + 0.9 * np.sin(TAU * (3 * t / dur + 0.2)) + 0.4 * np.sin(TAU * (7 * t / dur + 0.6))
    eng = np.zeros(n)
    for h in range(1, 15):
        eng += (1.0 / h ** 1.1) * np.sin(h * ph_mod + 0.7 * h) * lp(np.array([f0 * h]), 420, 2)[0]
    eng *= 1 + 0.10 * np.sin(TAU * (5 * t / dur + 0.1))
    tyre = circ_filter(rng, n, lambda f: hp(f, 200, 2) * lp(f, 2000, 2) / np.sqrt(np.maximum(f, 100) / 200))
    tyre *= 1 + 0.12 * lfo_noise(rng, n, 3.0)
    wind = circ_filter(rng, n, lambda f: hp(f, 60, 2) * lp(f, 250, 2))
    eng = eng / np.std(eng)
    x = 0.85 * eng + 0.9 * tyre + 0.35 * wind
    return {"car_drive_loop": normalise_lufs(best_rotation(x), -24.0, -3.0)}


def ui_sounds(out):
    res = {}
    rng = rng_for("ui")
    # hover: 0.07 s soft tick
    m = int(0.07 * FS)
    tt = np.arange(m) / FS
    nz = signal.sosfilt(signal.butter(2, [1500, 5000], "bandpass", fs=FS, output="sos"), rng.standard_normal(m))
    x = nz * np.exp(-tt / 0.006) * 0.7 + 0.5 * np.sin(TAU * 1750 * tt) * np.exp(-tt / 0.016)
    x[:int(0.0006 * FS)] *= np.linspace(0, 1, int(0.0006 * FS))
    x = fade_tail(x, 0.015)
    res["ui_hover"] = normalise_peak(x, -1.5)
    # click: 0.3 s soft low click
    m = int(0.3 * FS)
    tt = np.arange(m) / FS
    nz = signal.sosfilt(signal.butter(2, [200, 1800], "bandpass", fs=FS, output="sos"), rng.standard_normal(m))
    f = 105 + 60 * np.exp(-tt / 0.02)
    ph = TAU * np.cumsum(f) / FS
    x = np.sin(ph) * np.exp(-tt / 0.07) + 0.45 * nz * np.exp(-tt / 0.006)
    x[:int(0.0008 * FS)] *= np.linspace(0, 1, int(0.0008 * FS))
    x = fade_tail(x, 0.06)
    res["ui_click"] = normalise_peak(x, -1.5)
    return res


# ---------------------------------------------------------------------------------------------- test tones
def tests(out):
    n = 10 * FS
    t = np.arange(n)
    # 48 samples per cycle, peak lands exactly on a sample (index 12 mod 48)
    s = np.sin(TAU * (t - 12) / 48 + np.pi / 2)
    s16 = np.round(s * (0.1 * 32768)) / 32768  # nearest code to -20.00 dBFS (3277/32768 = -19.9995)
    s16 = np.clip(s16, -1, 32767 / 32768)
    res = {"test_sine_1k_stereo_m20": (np.stack([s16, s16], 1), "PCM_16"),
           "test_sine_1k_mono_m20": (s16, "PCM_16")}
    rng = rng_for("test_pink_mono")
    m = 3 * FS
    p = circ_filter(rng, m, lambda f: np.where(f >= 20, 1 / np.sqrt(np.maximum(f, 1)), 0.0))
    p = p * 10 ** (-20 / 20)  # unit std -> RMS -20 dBFS
    res["test_pink_mono"] = (p, "PCM_24")
    return res



# ---------------------------------------------------------------------------------------------- footsteps
def _step_clip(kind, rng):
    """One synthesised step: heel + toe transients with modal body resonances. Dry, no reverb (S§5.3, S§5.5)."""
    n = int(0.9 * FS)
    t = np.arange(n) / FS
    x = np.zeros(n)
    P = {  # modal freq range, tau range (s), noise band, attack s, heel-toe gap s, toe gain
        "wood": dict(modes=(125, 300), n=4, tau=(0.030, 0.070), nb=(150, 700), att=0.0015, gap=(0.040, 0.070), toe=(0.55, 0.85), na=0.10),
        "carpet": dict(modes=(90, 200), n=4, tau=(0.020, 0.040), nb=(100, 360), att=0.005, gap=(0.045, 0.070), toe=(0.5, 0.8), na=0.05),
        "grass": dict(modes=(150, 420), n=2, tau=(0.015, 0.03), nb=(900, 5000), att=0.004, gap=(0.045, 0.070), toe=(0.6, 0.9), na=0.5),
        "paving": dict(modes=(300, 900), n=4, tau=(0.012, 0.03), nb=(600, 3000), att=0.0015, gap=(0.040, 0.065), toe=(0.6, 0.85), na=0.20),
    }[kind]
    onset = 0.003
    freqs = np.exp(rng.uniform(np.log(P["modes"][0]), np.log(P["modes"][1]), P["n"]))
    taus = rng.uniform(*P["tau"], P["n"])
    amps = rng.uniform(0.4, 1.0, P["n"])
    nb = P["nb"]
    nlo, nhi = nb[0] * rng.uniform(0.8, 1.25), nb[1] * rng.uniform(0.8, 1.25)
    gap = rng.uniform(*P["gap"])

    def impact(t0, g, bright):
        tt = t - t0
        m = tt >= 0
        env_a = 1 - np.exp(-tt[m] / P["att"])
        body = np.zeros(m.sum())
        for f, tau, a in zip(freqs * (1 + 0.04 * rng.standard_normal()) * bright, taus, amps):
            body += a * np.sin(TAU * f * tt[m] + rng.random() * TAU) * np.exp(-tt[m] / tau)
        sos = signal.butter(2, [nlo, min(nhi * bright, 20000)], "bandpass", fs=FS, output="sos")
        nz = signal.sosfilt(sos, rng.standard_normal(m.sum()))
        tn = rng.uniform(0.006, 0.014) if kind in ("wood", "paving") else rng.uniform(0.012, 0.03)
        nzc = nz * np.exp(-tt[m] / tn)
        if kind == "grass":  # crunchy crackle: a few random micro-bursts
            for _ in range(rng.integers(5, 10)):
                k = int(rng.uniform(0, 0.10) * FS)
                L = int(rng.uniform(0.001, 0.004) * FS)
                if k + L < len(nzc):
                    nzc[k:k + L] += 1.2 * rng.standard_normal(L) * np.hanning(L)
        bw = {"wood": 1.0, "carpet": 1.0, "grass": 0.25, "paving": 0.6}[kind]
        x[m] += g * env_a * (bw * body / np.sqrt(P["n"]) + P["na"] * nzc / (np.std(nzc) + 1e-9) * np.exp(-tt[m] / 0.02))
        if kind == "wood":  # slight board knock: low short thud
            fk = rng.uniform(70, 120)
            x[m] += g * 0.45 * np.sin(TAU * fk * tt[m]) * np.exp(-tt[m] / 0.05)

    impact(onset, 1.0, 1.0)
    impact(onset + gap, rng.uniform(*P["toe"]), rng.uniform(1.0, 1.25))
    # trim where the smoothed envelope is 40 dB under the peak; length 0.15-0.40 s
    w = int(0.004 * FS)
    env = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same"))
    idx = np.flatnonzero(env > env.max() * 0.01)
    end = int(np.clip(idx[-1] + 0.004 * FS, 0.15 * FS, 0.40 * FS))
    y = x[:end].copy()
    f = int(0.008 * FS)
    y[-f:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, f)))
    y[:int(0.0005 * FS)] *= np.linspace(0, 1, int(0.0005 * FS))
    if kind == "grass":
        y = signal.sosfilt(signal.butter(4, 7000, "lowpass", fs=FS, output="sos"), y)
    # low rumble below 60 Hz is not footstep content
    y = signal.sosfilt(signal.butter(2, 60, "highpass", fs=FS, output="sos"), y)
    return y


def footsteps(out):
    res = {}
    sets = (("wood", 8), ("carpet", 8), ("grass", 5), ("paving", 5))
    for kind, count in sets:
        rng = rng_for("steps_" + kind)
        clips = [_step_clip(kind, rng) for _ in range(count)]
        # level-match: each clip to -20 LUFS K-weighted (ungated) +- 0.5 LU natural spread, then TP <= -1
        for i, c in enumerate(clips):
            target = -20.0 + rng.uniform(-0.5, 0.5)
            g = target - am.k_weighted_level(c, FS)
            c = c * 10 ** (g / 20)
            tp = float(am.true_peak_dbtp(c, FS))
            if tp > -1.05:
                c = c * 10 ** ((-1.05 - tp) / 20)
            res["footsteps/%s/step_%s_%02d" % (kind, kind, i + 1)] = c
    return res


ASSETS = [footsteps, bed_evening, bed_night, drone_night_open, room_hum, alarm, heartbeat, glitch, doorbell, menu_drone,
          car_drive_loop, ui_sounds, tests]


NAMES = {"footsteps": "step", "bed_evening": "bed_evening", "bed_night": "bed_night", "drone_night_open": "drone",
         "room_hum": "room_hum", "alarm": "alarm", "heartbeat": "heartbeat", "glitch": "glitch", "doorbell": "doorbell",
         "menu_drone": "menu", "car_drive_loop": "car", "ui_sounds": "ui", "tests": "test"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    only = set(s for s in a.only.split(",") if s)
    for fn in ASSETS:
        if only and not any(o in fn.__name__ or fn.__name__ in o or o.startswith(NAMES.get(fn.__name__, "~")) for o in only):
            continue
        res = fn(a.out)
        for name, v in res.items():
            if only and not any(o in name for o in only):
                continue
            if isinstance(v, tuple):
                write(a.out, name, v[0], v[1])
            else:
                write(a.out, name, v.astype(np.float64))


if __name__ == "__main__":
    main()
