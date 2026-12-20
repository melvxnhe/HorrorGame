"""car_audio.py - the cabin sounds of a ride car (a kei car, 660 cc 3-cylinder; Design/CarRides/BUILD_PROMPT.md 6.7, DECISIONS CR-8),
own synthesis, deterministic (fixed seeds, no external material, no ElevenLabs: CLAUDE.md audio rule 5 / A92).

Writes Assets/Game/Audio/Car/ (48 kHz / 24-bit mono WAV, like the bike clips), played by Assets/Game/Runtime/Car/CarCabinAudio.cs
(names = CarCabinAudio.ClipNames) on Foley > Props:
  Loops, 2D around the listener (built circularly: every component repeats exactly over the loop length, so the wrap needs no
  crossfade and is click-free by construction; the limiter runs on three tiled copies so it is circular too):
    Car_Engine_Idle   900 rpm   3-cylinder 4-stroke: firing = rpm / 60 x 1.5 (22.5 Hz), one engine cycle = 3 uneven firings
    Car_Engine_Low    2100 rpm  (52.5 Hz)   the three engine loops share one source-filter model (firing impulses through the same
    Car_Engine_Mid    3000 rpm  (75 Hz)     body / exhaust resonances, intake roar gated by the firings, a low hum, valve ticks,
                                            cabin low-pass), so they blend when CarCabinAudio crossfades and pitches them 1.0-1.35
                                            (low x 1.35 = 2835 rpm meets mid x 1.0 = 3000 rpm; the mid's resonances and pulse
                                            length are scaled by sqrt(3000 / 2100) to meet the pitched low's timbre half way;
                                            spectral centroid low x 1.35 200 Hz, mid 172 Hz); each loop is a whole number of
                                            engine cycles (6 s = 45 / 105 / 150 cycles)
    Car_Road_Cabin    tyre and road rumble as heard inside: low / mid noise with a tyre-cavity bump near 220 Hz, slow swell, 12 s
    Car_Radio_Bed     the radio placeholder: an own-composed chord bed (pad, soft electric-piano chords, bass, brushes; chords only,
                      no melody line) at 80 bpm, 8 bars = 24 s, band-limited 180 Hz - 5.5 kHz like a door speaker, soft hiss
    Car_Window_Motor  the power-window motor while the glass moves: rotor hum, commutator whine, gear mesh, glass rub, 3 s
  One-shots, 3D at the part:
    Car_Door_Open, Car_Door_Close   kei door: handle clack, latch, seal; light body thunk with a two-stage latch
    Car_Belt_Click, Car_Belt_Release  buckle; button, latch, webbing retracting, tongue against the pillar trim
    Car_Radio_Click, Car_Glovebox, Car_Visor
    Car_Navi_Chime    gentle two-tone navigation chime, own interval (E5 then C#6, a major sixth up), soft bell tone
    Car_Indicator_Tick  flasher relay tick (CarCabinAudio plays it on every blink edge)
    Car_Reverse_Beep  Japanese-style intermittent reverse buzzer heard in the cabin: three 0.3 s beeps at 1 s spacing (silent ends,
                      so it also repeats seamlessly)
Levels (bike house style, Tools/bike_audio/bike_audio.py): loops -22 LUFS-I (engine, road, window motor), quiet loop -26 (radio bed),
one-shots -16 LUFS-I, the sharp belt click -19 (as the bike lock), the two tiny clicks (radio button, indicator relay) -23: a 10 ms
click carries little loudness for its peak, and -23 is the highest level that keeps them under -1.5 dBTP without squashing them;
true peak <= -1.5 dBTP everywhere (asset limit -1.0, S§11.3).
The play gains live on CarCabinAudio (dB per sound, calibrated by the ride render: cabin bed at cruise about R_E - 4 +- 2 LU).
Prints one line per clip (length, LUFS-I, dBTP) and the loop-seam table (audiometrics.loop_seam: level step, jump_z, slope_z).
Import settings: Assets/Game/Editor/CarImportRules.cs.
Run:  /home/user/ftf_audio_work/venv/bin/python -I Tools/car_audio/car_audio.py
"""
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "town_life"))
import process as P  # noqa: E402

tl = P.tl
am = tl.am
tl.OUT = os.path.join(tl.REPO, "Assets", "Game", "Audio", "Car")
FS = P.FS
LOOP, QUIET, SHOT, SHARP, CLICK = -22.0, -26.0, -16.0, -19.0, -23.0
LOOPS = ("Car_Engine_Idle", "Car_Engine_Low", "Car_Engine_Mid", "Car_Road_Cabin", "Car_Radio_Bed", "Car_Window_Motor")


# ------------------------------------------------------------------ helpers (time domain, as bike_audio.py)

def noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def band(x, lo, hi, order=2):
    return tl.lp(tl.hp(x, lo, order), hi, order)


def rms_norm(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def peak_norm(x):
    return x / (np.max(np.abs(x)) + 1e-12)


def env_ad(n, a, d):
    """Attack / exponential decay envelope (seconds)."""
    t = np.arange(n) / FS
    return np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-np.maximum(0.0, t - a) / max(d, 1e-4))


def place(x, at, total):
    out = np.zeros(total)
    i = int(round(at * FS))
    m = min(len(x), total - i)
    out[i:i + m] += x[:m]
    return out


def clank(f0, seconds, seed, decay=0.12, partials=(1.0, 2.76, 5.4, 8.9), click=0.6):
    """A small struck part (metal by default): inharmonic partials with their own decays plus a noise click."""
    n = int(seconds * FS)
    t = np.arange(n) / FS
    rng = np.random.default_rng(seed)
    y = np.zeros(n)
    for k, p in enumerate(partials):
        f = f0 * p * (1 + 0.01 * rng.standard_normal())
        if f < FS / 2 - 1000:
            y += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / (decay / (1 + 0.6 * k))) / (1 + k)
    c = band(noise(n, seed + 7), 1500, 9000) * env_ad(n, 0.0005, 0.006)
    return y + click * c / (np.max(np.abs(c)) + 1e-9)


PLASTIC = (1.0, 1.93, 3.1, 4.6)       # duller, closer partials than metal


def thump(f, seconds, decay, seed, noise_amt=0.4, lo=80, hi=900):
    """A damped panel / body resonance with a soft onset and a burst of band noise (door, lid)."""
    n = int(seconds * FS)
    t = np.arange(n) / FS
    y = np.sin(2 * np.pi * f * t) * np.exp(-t / decay) * (1 - np.exp(-t / 0.0015))
    y += 0.5 * np.sin(2 * np.pi * 1.9 * f * t + 0.4) * np.exp(-t / (0.6 * decay)) * (1 - np.exp(-t / 0.001))
    nz = band(noise(n, seed), lo, hi) * env_ad(n, 0.001, 0.6 * decay)
    return y + noise_amt * nz / (np.max(np.abs(nz)) + 1e-9)


# ------------------------------------------------------------------ helpers (circular: for the loops)

def _mask(n, lo=None, hi=None, order=2, bumps=()):
    """Magnitude response on the rfft grid: Butterworth-shaped high / low pass, plus log-frequency gaussian bumps (f0, octaves, dB)."""
    f = np.fft.rfftfreq(n, 1.0 / FS)
    f[0] = 1e-3
    m = np.ones_like(f)
    if lo:
        m *= 1.0 / np.sqrt(1.0 + (lo / f) ** (2 * order))
    if hi:
        m *= 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))
    for f0, bw, db in bumps:
        m *= 1.0 + (10 ** (db / 20.0) - 1.0) * np.exp(-0.5 * (np.log2(f / f0) / bw) ** 2)
    m[0] = 0.0
    return m


def cfilter(x, lo=None, hi=None, order=2, bumps=()):
    """Zero-phase filter applied circularly (FFT), so a periodic signal stays periodic over its length."""
    return np.fft.irfft(np.fft.rfft(x) * _mask(len(x), lo, hi, order, bumps), len(x))


def cnoise(n, seed, lo=None, hi=None, order=2, bumps=()):
    """Band noise that repeats exactly over n samples (white noise filtered circularly), RMS 1."""
    return rms_norm(cfilter(noise(n, seed), lo, hi, order, bumps))


def cconv(x, h):
    """Circular convolution of x with the (shorter) impulse response h."""
    hp = np.zeros(len(x))
    hp[:len(h)] = h
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(hp), len(x))


def cplace(buf, x, at):
    """Adds x into buf at time `at` (s), wrapping around the end (circular)."""
    n = len(buf)
    i0 = int(round(at * FS)) % n
    idx = (i0 + np.arange(len(x))) % n
    np.add.at(buf, idx, x)


def cimpulse(buf, at, a):
    """A fractional-position impulse (linear split between two samples), circular."""
    n = len(buf)
    p = (at * FS) % n
    i = int(np.floor(p)); fr = p - i
    buf[i % n] += a * (1 - fr)
    buf[(i + 1) % n] += a * fr


def lfo(n, cycles, phase=0.0):
    """A sine with a whole number of cycles over n samples (periodic over the loop)."""
    return np.sin(2 * np.pi * cycles * np.arange(n) / n + phase)


def level_loop(x, target):
    """P.level on three tiled copies, middle copy kept: loudness and any limiting are the same at both ends of the loop."""
    n = len(x)
    return P.level(np.tile(x, 3), target)[n:2 * n]


# ------------------------------------------------------------------ loops

def engine(rpm, seed, seconds=6.0):
    """Kei 3-cylinder 4-stroke as heard in the cabin. One engine cycle (720 deg crank) = 120 / rpm s with three firings 240 deg apart:
    firing frequency = rpm / 60 x 1.5. Slightly uneven cylinders (amplitude and timing) give the half-order lump of a three."""
    n = int(round(seconds * FS))
    ncyc = seconds * rpm / 120.0
    assert abs(ncyc - round(ncyc)) < 1e-9, "the loop must hold a whole number of engine cycles"
    ncyc = int(round(ncyc))
    T = seconds / ncyc
    rng = np.random.default_rng(seed)
    amps, offs = (1.0, 0.84, 0.93), (0.0, 0.014, -0.009)        # per cylinder: strength, timing (fraction of 240 deg)
    exc = np.zeros(n)
    for c in range(ncyc):
        for k in range(3):
            at = c * T + (k + offs[k]) * T / 3 + 0.00012 * rng.standard_normal()
            cimpulse(exc, at, amps[k] * (1 + 0.06 * rng.standard_normal()))
    s = (2100.0 / rpm) ** 0.5                                     # pulse time scale: low x 1.35 and mid x 1.0 meet half way
    fsc = max(1.0, rpm / 2100.0) ** 0.5                           # mid only: resonances and bands a little up, towards low x 1.35
    m = int(0.3 * FS)
    tt = np.arange(m) / FS
    tau = 0.003 * s
    h = 1.2 * (tt / tau) ** 2 * np.exp(2 * (1 - tt / tau))      # the pressure thump of one firing
    for f, d, g in ((68, 0.05, 0.8), (135, 0.035, 0.6), (240, 0.02, 0.35), (430, 0.012, 0.18), (790, 0.006, 0.08)):
        h += g * np.sin(2 * np.pi * f * fsc * tt) * np.exp(-tt / (d * s)) * (1 - np.exp(-tt / 0.0008))   # body / exhaust resonances
    body = cconv(exc, h)
    ge = (tt / (0.005 * s)) * np.exp(1 - tt / (0.005 * s))
    env = cconv(np.abs(exc), ge)
    env = env / (np.max(env) + 1e-12)
    roar = cnoise(n, seed + 1, 150 * fsc, 1800 * fsc) * (0.25 + env)                      # intake / combustion roar, gated by the firings
    hum = cnoise(n, seed + 2, 45 * fsc, 260 * fsc, 2, ((110 * fsc, 0.5, 4.0),)) * (0.6 + 0.4 * env)  # exhaust drone through the floor
    ticks = np.zeros(n)                                                       # valve train: six light ticks per engine cycle
    q = int(0.004 * FS)
    for c in range(ncyc):
        for j in range(6):
            at = c * T + (j + 0.35) * T / 6 + 0.0002 * rng.standard_normal()
            clk = band(noise(q, seed + 1000 + c * 6 + j), 2500, 7000) * env_ad(q, 0.0002, 0.0008)
            cplace(ticks, rng.uniform(0.5, 1.0) * clk, at)
    load = (rpm - 900.0) / 2100.0
    y = rms_norm(body) + (0.2 + 0.12 * load) * rms_norm(roar) + 0.35 * rms_norm(hum) + 0.05 * rms_norm(ticks)
    y = cfilter(y, 28, 1600 * fsc, 2)                                             # the cabin: bulkhead and glass take the highs
    y *= 1.0 + 0.05 * lfo(n, 2) + 0.03 * lfo(n, 5, 0.7)                       # a slow, small surge (whole cycles per loop)
    return y


def road_cabin(seconds=12.0, seed=2101):
    n = int(round(seconds * FS))
    x = cnoise(n, seed, 35, 900, 2, ((95, 0.6, 3.0), (220, 0.35, 5.0)))       # rumble + tyre-cavity bump
    x += 0.12 * cnoise(n, seed + 1, 1000, 3200, 2)                            # a little tread hiss through the doors
    x *= 1.0 + 0.08 * lfo(n, 3) + 0.05 * lfo(n, 7, 1.0) + 0.03 * lfo(n, 17, 2.1)
    rng = np.random.default_rng(seed + 2)                                     # a few soft patch / joint bumps
    m = int(0.12 * FS)
    for k in range(5):
        at = (k + rng.uniform(0.1, 0.9)) * seconds / 5
        b = band(noise(m, seed + 10 + k), 50, 300) * env_ad(m, 0.004, 0.03)
        cplace(x, rng.uniform(1.2, 2.0) * b / (np.sqrt(np.mean(b ** 2)) + 1e-12), at)
    return x


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def radio_bed(seed=2201):
    """Own chord bed, 80 bpm, 8 bars of 4/4 = 24 s: D maj9 | D maj9 | B m9 | B m9 | G maj7 | G maj7 | E m7 | A 7sus4. Chords, bass and
    brushes only; no lead line, so nothing that could resemble a known song's melody. Then a door speaker (180 Hz - 5.5 kHz, a little
    saturation) and soft hiss."""
    beat = 0.75
    bar = 4 * beat
    L = 8 * bar
    n = int(round(L * FS))
    chords = [(50, (54, 57, 61, 64)), (50, (54, 57, 61, 64)), (47, (54, 57, 61, 62)), (47, (54, 57, 61, 62)),
              (43, (54, 59, 62, 67)), (43, (54, 59, 62, 67)), (40, (55, 59, 62, 64)), (45, (55, 57, 62, 64))]
    pad, keys, bass, brush = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    rng = np.random.default_rng(seed)

    def pad_note(f, dur):
        m = int((dur + 1.0) * FS)
        t = np.arange(m) / FS
        y = np.zeros(m)
        for det in (-0.0017, 0.0017):                                         # two voices +-3 cents
            for k in range(1, 7):
                y += np.sin(2 * np.pi * f * (1 + det) * k * t + k) / k
        e = np.minimum(1.0, t / 0.5) * np.where(t > dur, np.exp(-(t - dur) / 0.35), 1.0)
        return y * e

    def key_note(f, dur=2.0):
        m = int(dur * FS)
        t = np.arange(m) / FS
        y = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * k / 0.9) / k ** 1.5 for k in range(1, 6))
        y += 0.15 * np.sin(2 * np.pi * f * 7.1 * t) * np.exp(-t / 0.05)       # the tine
        return y * np.minimum(1.0, t / 0.003) * P.fade(np.ones(m), 0.0, 0.2)

    def bass_note(f, dur=1.4):
        m = int(dur * FS)
        t = np.arange(m) / FS
        y = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t) + 0.15 * np.sin(6 * np.pi * f * t)
        return y * np.minimum(1.0, t / 0.005) * np.exp(-t / 0.5) * P.fade(np.ones(m), 0.0, 0.1)

    q = int(0.06 * FS)
    for b, (root, tones) in enumerate(chords):
        t0 = b * bar
        if b % 2 == 0 or chords[b] != chords[b - 1]:                         # one pad per chord (two bars, or one)
            dur = 2 * bar if (b + 1 < 8 and chords[b + 1] == chords[b]) else bar
            for m_ in tones:
                cplace(pad, pad_note(midi(m_), dur - 0.2), t0)
        for at in (0.0, 1.5 * beat, 3.0 * beat):                              # soft chord stabs, the top three tones an octave up
            for m_ in tones[1:]:
                cplace(keys, (0.8 if at == 0.0 else 0.55) * key_note(midi(m_ + 12)), t0 + at + 0.004 * rng.standard_normal())
        for at in (0.0, 2.0 * beat):
            cplace(bass, bass_note(midi(root)), t0 + at)
        for k in range(8):                                                    # brushes on the eighths, offbeats a touch louder
            hit = band(noise(q, seed + 100 + b * 8 + k), 4000, 11000) * env_ad(q, 0.002, 0.025)
            cplace(brush, (1.0 if k % 2 else 0.6) * rng.uniform(0.8, 1.0) * hit, t0 + k * beat / 2)
    y = 0.45 * rms_norm(pad) + 0.7 * rms_norm(keys) + 0.75 * rms_norm(bass) + 0.18 * rms_norm(brush)
    y = cfilter(y, 180, 5500, 4)                                              # door speaker band
    y = np.tanh(1.3 * y / np.max(np.abs(y))) / np.tanh(1.3)                   # a little cone saturation (memoryless: stays periodic)
    y = rms_norm(y) + 0.08 * cnoise(n, seed + 1, 300, 7000, 2)                # soft hiss (about -22 dB under the music)
    # the file starts (and wraps) between two brush hits of bar 1 (beat 2.75), not on a downbeat: the wrap is then as smooth as any
    # other point of the music (a downbeat wrap would read as an 8 dB level step in the seam check); CarCabinAudio starts at a random
    # point anyway
    return np.roll(y, -int(round(2.75 * beat * FS)))


def window_motor(seconds=3.0, seed=2301):
    n = int(round(seconds * FS))
    t = np.arange(n) / FS
    fr = 95.0                                                                 # rotor hum; 95, 380, 1140 Hz: whole cycles in 3 s
    motor = sum(np.sin(2 * np.pi * fr * k * t + 0.7 * k) / k ** 1.2 for k in range(1, 9))
    motor += 0.25 * np.sin(2 * np.pi * 1140.0 * t) + 0.08 * np.sin(2 * np.pi * 2280.0 * t + 1.0)   # commutator whine
    motor += 0.3 * np.sin(2 * np.pi * 380.0 * t + 0.3)                                              # gear mesh
    motor += 0.15 * cnoise(n, seed, 2000, 8000) * (1 + 0.5 * np.sin(2 * np.pi * fr * t))            # brushes
    motor *= 1.0 + 0.08 * lfo(n, 4) + 0.04 * lfo(n, 9, 1.3)
    rub = cnoise(n, seed + 1, 700, 4500) * (0.6 + 0.4 * lfo(n, 5, 0.4))                             # glass in the run channel
    squeak = cnoise(n, seed + 2, 1750, 1950, 4) * np.clip(lfo(n, 3, 2.0), 0, None) ** 2
    y = rms_norm(motor) + 0.55 * rms_norm(rub) + 0.25 * rms_norm(squeak)
    return cfilter(y, 60, 5000, 2)                                            # behind the door card


# ------------------------------------------------------------------ one-shots

def door_close(seed=2401):
    total = int(0.9 * FS)
    swish = band(noise(int(0.14 * FS), seed), 200, 1500) * np.linspace(0, 1, int(0.14 * FS)) ** 2
    hit = 0.14
    x = place(0.12 * peak_norm(swish), 0.0, total)
    x += place(thump(118, 0.5, 0.05, seed + 1, 0.5, 80, 900), hit, total)                         # light kei door: higher body
    x += place(0.5 * thump(240, 0.3, 0.025, seed + 2, 0.3, 200, 1500), hit + 0.002, total)
    x += place(0.45 * clank(1900, 0.12, seed + 3, decay=0.02), hit + 0.004, total)                 # latch, first stage
    x += place(0.35 * clank(2300, 0.1, seed + 4, decay=0.015), hit + 0.019, total)                 # latch, second stage
    x += place(0.12 * clank(2700, 0.08, seed + 5, decay=0.01, click=0.3), hit + 0.05, total)        # a little trim rattle
    return P.fade(x, 0.002, 0.15)


def door_open(seed=2501):
    total = int(0.9 * FS)
    x = place(0.6 * clank(1400, 0.1, seed, decay=0.012, partials=PLASTIC), 0.0, total)              # handle pulled
    x += place(0.7 * clank(1100, 0.15, seed + 1, decay=0.03), 0.06, total)                         # latch lets go
    x += place(0.6 * thump(150, 0.3, 0.03, seed + 2, 0.3), 0.062, total)                           # door springs off the seal
    m = int(0.2 * FS)
    seal = band(noise(m, seed + 3), 300, 2500) * env_ad(m, 0.01, 0.06)
    x += place(0.25 * peak_norm(seal), 0.07, total)
    x += place(0.3 * clank(800, 0.1, seed + 4, decay=0.02, partials=PLASTIC), 0.38, total)          # check strap detent
    x += place(0.25 * thump(210, 0.2, 0.02, seed + 5, 0.2), 0.381, total)
    return P.fade(x, 0.002, 0.15)


def belt_click(seed=2601):
    total = int(0.5 * FS)
    m = int(0.1 * FS)
    slide = band(noise(m, seed), 2000, 7000) * env_ad(m, 0.03, 0.03)
    x = place(0.15 * peak_norm(slide), 0.0, total)
    x += place(clank(3400, 0.08, seed + 1, decay=0.012, click=0.35), 0.09, total)                             # the latch
    x += place(0.6 * clank(2300, 0.1, seed + 2, decay=0.02, click=0.35), 0.095, total)
    x += place(0.3 * thump(400, 0.1, 0.01, seed + 3, 0.2, 200, 2000), 0.09, total)
    return P.fade(x, 0.002, 0.1)


def belt_release(seed=2701):
    total = int(1.0 * FS)
    x = place(0.5 * clank(1800, 0.06, seed, decay=0.008, partials=PLASTIC), 0.0, total)            # button pressed
    x += place(0.7 * clank(2800, 0.08, seed + 1, decay=0.012), 0.02, total)                        # latch springs open
    m = int(0.6 * FS)
    t = np.arange(m) / FS
    web = band(noise(m, seed + 2), 1500, 6000) * np.exp(-t / 0.25) * np.minimum(1, t / 0.02)
    web *= 1 + 0.4 * np.sin(2 * np.pi * (45 - 25 * t) * t)                                          # retractor spool, slowing
    x += place(0.3 * peak_norm(web), 0.05, total)
    x += place(0.5 * clank(900, 0.15, seed + 3, decay=0.02, partials=PLASTIC), 0.66, total)        # tongue against the pillar trim
    return P.fade(x, 0.002, 0.15)


def radio_click(seed=2801):
    total = int(0.5 * FS)
    x = place(clank(4200, 0.04, seed, decay=0.006, partials=PLASTIC, click=0.35), 0.0, total)                  # press
    x += place(0.6 * clank(3600, 0.04, seed + 1, decay=0.006, partials=PLASTIC, click=0.35), 0.07, total)      # release
    x += place(0.5 * thump(700, 0.12, 0.02, seed + 2, 0.2, 400, 3000), 0.0, total)            # the knob body in the dash
    x += place(0.3 * thump(820, 0.1, 0.015, seed + 3, 0.2, 400, 3000), 0.07, total)
    return P.fade(band(x, 150, 7000), 0.001, 0.1)


def glovebox(seed=2901):
    total = int(0.9 * FS)
    x = place(0.6 * clank(2000, 0.06, seed, decay=0.01, partials=PLASTIC), 0.0, total)              # latch
    m = int(0.33 * FS)
    t = np.arange(m) / FS
    swing = band(noise(m, seed + 1), 300, 1800) * np.sin(np.pi * t / t[-1]) ** 2                   # damped lid swinging down
    x += place(0.1 * peak_norm(swing), 0.04, total)
    x += place(thump(220, 0.3, 0.03, seed + 2, 0.4, 100, 1200), 0.38, total)                      # lid at its stop
    x += place(0.4 * clank(700, 0.15, seed + 3, decay=0.03, partials=PLASTIC), 0.381, total)
    rng = np.random.default_rng(seed + 4)
    for k in range(4):                                                                             # papers and a pen inside
        x += place(0.12 * clank(rng.uniform(1200, 2400), 0.06, seed + 10 + k, decay=0.01), 0.40 + 0.025 * k + 0.008 * rng.standard_normal(), total)
    return P.fade(x, 0.002, 0.15)


def visor(seed=3001):
    total = int(0.6 * FS)
    x = np.zeros(total)
    rng = np.random.default_rng(seed)
    at, k = 0.0, 0
    q = int(0.004 * FS)
    while at < 0.16:                                                                               # hinge friction: stick-slip
        g = band(noise(q, seed + 100 + k), 1000, 4000) * env_ad(q, 0.0003, 0.0012)
        x += place(0.25 * rng.uniform(0.6, 1.0) * g, at, total)
        at += 1.0 / (120 - 300 * at) + 0.0005 * rng.standard_normal()
        k += 1
    x += place(0.5 * clank(1200, 0.15, seed + 1, decay=0.03, partials=PLASTIC, click=0.2), 0.2, total)  # against the headliner
    x += place(0.6 * thump(300, 0.2, 0.03, seed + 2, 0.3, 150, 1500), 0.2, total)
    return P.fade(band(x, 100, 7000), 0.002, 0.12)


def navi_chime():
    """Two soft bell tones a major sixth apart (E5 -> C#6), through the dash speaker; own interval, not any product's jingle."""
    total = int(1.6 * FS)

    def tone(f, dur=1.3):
        m = int(dur * FS)
        t = np.arange(m) / FS
        y = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) * np.exp(-t / 0.2)
             + 0.1 * np.sin(6 * np.pi * f * t) * np.exp(-t / 0.1) + 0.05 * np.sin(2 * np.pi * 4.1 * f * t) * np.exp(-t / 0.05))
        return y * np.minimum(1.0, t / 0.006) * np.exp(-t / 0.45)

    x = place(tone(midi(76)), 0.0, total) + place(0.9 * tone(midi(85)), 0.28, total)
    return P.fade(band(x, 300, 6000), 0.001, 0.2)


def indicator_tick(seed=3101):
    total = int(0.5 * FS)
    x = place(clank(2600, 0.06, seed, decay=0.012, click=0.3), 0.0, total)                        # relay armature
    x += place(0.6 * thump(600, 0.12, 0.02, seed + 1, 0.2, 300, 3000), 0.0, total)                 # its housing behind the dash
    return P.fade(band(x, 150, 6000), 0.0005, 0.1)                                                # heard through the dash


def reverse_beep():
    """Japanese in-cabin reverse buzzer: 'pi ... pi ... pi', 2.05 kHz soft square-ish tone, 0.3 s on / 0.7 s off, three beeps (3.0 s)."""
    total = int(3.0 * FS)
    m = int(0.3 * FS)
    t = np.arange(m) / FS
    f = 2050.0
    b = np.sin(2 * np.pi * f * t) + 0.2 * np.sin(6 * np.pi * f * t) + 0.06 * np.sin(10 * np.pi * f * t)
    b = P.fade(b, 0.004, 0.012)
    x = np.zeros(total)
    for k in range(3):
        x += place(b, 0.05 + k * 1.0, total)
    return band(x, 400, 9000)


# ------------------------------------------------------------------ build

def seam_table(names):
    print("\n%-22s %10s %8s %8s %8s" % ("loop seam", "step_dB", "jump_z", "slope_z", "ok"))
    for nm in names:
        x, fs = sf.read(os.path.join(tl.OUT, nm + ".wav"), always_2d=True)
        s = am.loop_seam(x, fs)
        print("%-22s %10.2f %8.2f %8.2f %8s" % (nm, s["level_step_db"], s["jump_z"], s["slope_z"], s["seamless"]))


def build():
    os.makedirs(tl.OUT, exist_ok=True)
    P.write("Car_Engine_Idle.wav", level_loop(engine(900, 2001), LOOP))
    P.write("Car_Engine_Low.wav", level_loop(engine(2100, 2002), LOOP))
    P.write("Car_Engine_Mid.wav", level_loop(engine(3000, 2003), LOOP))
    P.write("Car_Road_Cabin.wav", level_loop(road_cabin(), LOOP))
    P.write("Car_Radio_Bed.wav", level_loop(radio_bed(), QUIET))
    P.write("Car_Window_Motor.wav", level_loop(window_motor(), LOOP))
    P.write("Car_Door_Open.wav", P.level(door_open(), SHOT))
    P.write("Car_Door_Close.wav", P.level(door_close(), SHOT))
    P.write("Car_Belt_Click.wav", P.level(belt_click(), SHARP))
    P.write("Car_Belt_Release.wav", P.level(belt_release(), SHOT))
    P.write("Car_Radio_Click.wav", P.level(radio_click(), CLICK))
    P.write("Car_Glovebox.wav", P.level(glovebox(), SHOT))
    P.write("Car_Visor.wav", P.level(visor(), SHOT))
    P.write("Car_Navi_Chime.wav", P.level(navi_chime(), SHOT))
    P.write("Car_Indicator_Tick.wav", P.level(indicator_tick(), CLICK))
    P.write("Car_Reverse_Beep.wav", P.level(reverse_beep(), SHOT))
    seam_table(LOOPS)


if __name__ == "__main__":
    build()
