#!/usr/bin/env python3
"""rail_audio.py - station and train sounds for the train ride, own synthesis (Design/Train/CONTRACT.md, "Helper 3").

    <venv>/bin/python -I Tools/world/station/rail_audio.py [--out Assets/Iwatsuki/Station/Audio] [--only id,id]

Needs numpy, scipy, soundfile (any venv; e.g. /home/user/ftf_audio_work/venv when it exists).
Writes 48 kHz 16-bit WAVs (mono; stereo only for the two room-type loops) and sounds.json
(array of {id, file, seconds, loop, channels, peakDbfs, truePeakDbtp, rmsDbfs, note}).

Rules (CLAUDE.md audio rules, Design/Train/SOUNDS.md):
- own synthesis only: no samples, no recordings, no external material; nothing imitates a Fears to Fathom sound (rule 5).
- deterministic: every random draw comes from a generator seeded by the sound id (FNV-1a hash), incl. the dither.
- true peak <= -1 dBTP on every file (4x oversampled, measured on the written 16-bit data; loops measured wrapped).
- loops are built in the circular domain (FFT-filtered noise on a length-N buffer, tones and LFOs with an integer number
  of cycles over N), so the wrap N-1 -> 0 is continuous: the same result as a perfect crossfade of the ends.
- depart_melody, approach_chime, announce_chime and door_chime are this project's own short note patterns; they are not
  copies of any real station melody or train chime.
Real-world behaviour each sound imitates (with the research citations): Design/Train/SOUNDS.md.
"""
import argparse
import json
import os

import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
DEFAULT_OUT = os.path.join(ROOT, "Assets", "Iwatsuki", "Station", "Audio")

FS = 48000
TAU = 2 * np.pi
TP_LIMIT = -1.0      # dBTP, CLAUDE.md audio key numbers
TP_SAFETY = -1.3     # we aim a little below the limit (16-bit rounding, dither)


# ---------------------------------------------------------------------------------------------- helpers
def fnv(s):
    h = 2166136261
    for ch in s.encode():
        h = ((h ^ ch) * 16777619) & 0xFFFFFFFF
    return h


def rng_for(name):
    return np.random.default_rng(fnv(name))


def secs(n):
    return np.arange(int(round(n * FS))) / FS


def db(x):
    return 20 * np.log10(max(x, 1e-12))


def sos_bp(lo, hi, order=2):
    return signal.butter(order, [lo, hi], btype="bandpass", fs=FS, output="sos")


def sos_lp(fc, order=2):
    return signal.butter(order, fc, btype="lowpass", fs=FS, output="sos")


def sos_hp(fc, order=2):
    return signal.butter(order, fc, btype="highpass", fs=FS, output="sos")


def filt(sos, x):
    return signal.sosfilt(sos, x)


def place(buf, x, t):
    """Add x into buf starting at time t (seconds), clipped to the buffer."""
    i = int(round(t * FS))
    if i >= len(buf):
        return buf
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n]
    return buf


def env_ar(n, attack, release, total=None):
    """Linear attack, flat, linear release envelope over n samples."""
    e = np.ones(n)
    a = max(1, int(attack * FS))
    r = max(1, int(release * FS))
    e[:a] = np.linspace(0, 1, a, endpoint=False)
    e[n - r:] *= np.linspace(1, 0, r)
    return e


def fade(x, fin=0.002, fout=0.010):
    x = x.copy()
    a, b = int(fin * FS), int(fout * FS)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def room_ir(name, rt60, length, predelay=0.012, lp=6000.0):
    """Deterministic synthetic room impulse response (decaying filtered noise), unit energy."""
    rng = rng_for("ir_" + name)
    t = secs(length)
    tau = rt60 / 6.91
    ir = rng.standard_normal(len(t)) * np.exp(-t / tau)
    ir = filt(sos_lp(lp, 2), ir)
    ir = np.concatenate([np.zeros(int(predelay * FS)), ir])
    return ir / np.sqrt(np.sum(ir ** 2))


def add_room(x, name, rt60=0.9, wet=0.22, tail=1.2):
    """Dry + wet (synthetic platform/concourse space) for loudspeaker sounds; extends x by the tail."""
    ir = room_ir(name, rt60, tail)
    y = np.concatenate([x, np.zeros(len(ir))])
    w = signal.fftconvolve(y, ir)[:len(y)]
    w *= np.std(x) / (np.std(w) + 1e-12)
    return y + wet * w


def loudspeaker(x, lo=280.0, hi=7000.0):
    """Station PA horn character: band-limited."""
    return filt(sos_lp(hi, 2), filt(sos_hp(lo, 2), x))


def trim_tail(x, thresh_db=-70.0, keep=0.05):
    """Cut trailing near-silence (relative to the peak), keep a short margin, fade out."""
    pk = np.max(np.abs(x))
    a = np.abs(x) > pk * 10 ** (thresh_db / 20)
    last = np.nonzero(a)[0][-1] if np.any(a) else len(x) - 1
    end = min(len(x), last + int(keep * FS))
    return fade(x[:end], 0.0, min(0.05, end / FS / 4))


# circular (loop) helpers
def circ_noise(rng, n, H):
    """Circular filtered white noise of length n with amplitude response H(f); unit std."""
    w = rng.standard_normal(n)
    f = np.fft.rfftfreq(n, 1 / FS)
    y = np.fft.irfft(np.fft.rfft(w) * H(f), n)
    return y / (np.std(y) + 1e-30)


def h_lp(f, f0, order):
    return 1.0 / np.sqrt(1.0 + (f / f0) ** (2 * order))


def h_hp(f, f0, order):
    return 1.0 / np.sqrt(1.0 + (np.maximum(f, 1e-9) / f0) ** (-2 * order))


def h_pink(f, f_ref=100.0):
    return 1.0 / np.sqrt(np.maximum(f, 20.0) / f_ref)


def ctone(n, f, phase=0.0):
    """Sine with an integer number of cycles over n samples (frequency rounded to the loop grid)."""
    dur = n / FS
    cyc = max(1, int(round(f * dur)))
    t = np.arange(n) / n
    return np.sin(TAU * (cyc * t + phase))


def clfo(rng, n, fc):
    """Slow circular noise LFO, unit std."""
    return circ_noise(rng, n, lambda f: h_lp(f, fc, 2) * (f > 0))


# ---------------------------------------------------------------------------------------------- measurement / output
def true_peak_db(x, loop=False):
    """4x oversampled peak (dBTP); x is (n,) or (n, ch)."""
    xs = x if x.ndim == 2 else x[:, None]
    worst = 0.0
    for c in range(xs.shape[1]):
        ch = xs[:, c]
        if loop:
            pad = 256
            ch = np.concatenate([ch[-pad:], ch, ch[:pad]])
        else:
            ch = np.concatenate([np.zeros(64), ch, np.zeros(64)])
        up = signal.resample_poly(ch, 4, 1)
        worst = max(worst, float(np.max(np.abs(up))))
    return db(worst)


def to_int16(x, rng):
    """TPDF dither (seeded), round, clip."""
    d = (rng.random(x.shape) - rng.random(x.shape))
    y = np.round(x * 32767.0 + d)
    return np.clip(y, -32768, 32767).astype(np.int16)


RESULTS = []


def finish(sid, x, loop, note, peak_db=None, rms_db=None):
    """Normalise (to a sample peak for one-shots, to an RMS for loops), keep true peak below the limit, write."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 2:
        x = x - np.mean(x, axis=0, keepdims=True) if loop else x
    elif loop:
        x = x - np.mean(x)
    if not loop:
        x = fade(x, 0.001, 0.008) if x.ndim == 1 else x
    if rms_db is not None:
        g = 10 ** (rms_db / 20) / (np.sqrt(np.mean(x ** 2)) + 1e-30)
    else:
        g = 10 ** (peak_db / 20) / (np.max(np.abs(x)) + 1e-30)
    x = x * g
    tp = true_peak_db(x, loop)
    if tp > TP_SAFETY:
        x *= 10 ** ((TP_SAFETY - tp) / 20)
    rng = rng_for("dither_" + sid)
    pcm = to_int16(x, rng)
    path = os.path.join(OUT, sid + ".wav")
    sf.write(path, pcm, FS, subtype="PCM_16")
    # measure what was written
    y, fs = sf.read(path, dtype="float64", always_2d=False)
    assert fs == FS
    peak = db(float(np.max(np.abs(y))))
    tp = true_peak_db(y, loop)
    rms = db(float(np.sqrt(np.mean(y ** 2))))
    assert tp <= TP_LIMIT, "%s true peak %.2f dBTP" % (sid, tp)
    seam = None
    if loop:
        yy = y if y.ndim == 1 else y[:, 0]
        seam = float(abs(yy[0] - yy[-1]) / (np.median(np.abs(np.diff(yy))) + 1e-12))
    RESULTS.append(dict(id=sid, file=sid + ".wav", seconds=round(len(y) / FS, 3), loop=loop,
                        channels=1 if y.ndim == 1 else y.shape[1], peakDbfs=round(peak, 2),
                        truePeakDbtp=round(tp, 2), rmsDbfs=round(rms, 2), note=note, _seam=seam))


# ---------------------------------------------------------------------------------------------- voices
def piezo_beep(dur, f0=2400.0):
    """Gate reader beep: a piezo-like tone (fundamental + odd harmonics), hard but click-free edges."""
    t = secs(dur)
    x = np.sin(TAU * f0 * t) + 0.22 * np.sin(TAU * 3 * f0 * t) + 0.07 * np.sin(TAU * 5 * f0 * t)
    return x * env_ar(len(t), 0.003, 0.006)


def beeps(pattern, f0=2400.0, tail=0.12):
    """pattern: list of (start, length) seconds."""
    total = max(s + l for s, l in pattern) + tail
    buf = np.zeros(int(total * FS))
    for s, l in pattern:
        place(buf, piezo_beep(l, f0), s)
    # small housing resonance so it does not sound like a test tone
    return add_room(buf, "gate", rt60=0.25, wet=0.08, tail=0.25)


def bell_note(f, dur, partials, strike=0.0, rng=None):
    """Additive bell / tine: partials = [(ratio, amp, decay_s)], optional strike noise."""
    t = secs(dur)
    x = np.zeros(len(t))
    for ratio, amp, dec in partials:
        if f * ratio < FS * 0.45:
            x += amp * np.sin(TAU * f * ratio * t) * np.exp(-t / dec)
    a = int(0.002 * FS)
    x[:a] *= np.linspace(0, 1, a)
    r = int(min(0.25, dur / 3) * FS)                  # raised-cosine release: no click where the note is cut
    x[-r:] *= 0.5 * (1 + np.cos(np.linspace(0, np.pi, r)))
    if strike and rng is not None:
        n = int(0.012 * FS)
        burst = filt(sos_bp(2500, 9000), rng.standard_normal(n)) * np.exp(-np.arange(n) / (0.003 * FS))
        x[:n] += strike * burst / (np.max(np.abs(burst)) + 1e-12)
    return x


MUSIC_BOX = [(1.0, 1.0, 0.9), (2.0, 0.10, 0.35), (6.27, 0.22, 0.12), (17.55, 0.06, 0.03)]   # cantilever tine
GLOCK = [(1.0, 1.0, 1.1), (2.76, 0.35, 0.30), (5.40, 0.12, 0.10)]                             # free bar
VIBE = [(1.0, 1.0, 1.4), (4.0, 0.22, 0.25), (10.0, 0.05, 0.06)]                               # tuned bar
CHIME = [(1.0, 1.0, 0.8), (2.0, 0.18, 0.30), (3.0, 0.05, 0.15)]                               # electronic chime

D5 = 587.33


def note_hz(semi, base=D5):
    return base * 2 ** (semi / 12.0)


def impact(dur, freqs, rng, click_band=(1500, 5000), click_amp=0.5, click_dec=0.008):
    """Low thump (decaying sines) + short filtered-noise click."""
    t = secs(dur)
    x = np.zeros(len(t))
    for f, a, d in freqs:
        x += a * np.sin(TAU * f * t) * np.exp(-t / d)
    n = len(t)
    click = filt(sos_bp(*click_band), rng.standard_normal(n)) * np.exp(-t / click_dec)
    x += click_amp * click / (np.max(np.abs(click)) + 1e-12)
    a = int(0.0015 * FS)
    x[:a] *= np.linspace(0, 1, a)
    return x


def noise_env(rng, dur, lo, hi, attack, decay, order=2):
    t = secs(dur)
    nz = filt(sos_bp(lo, hi, order), rng.standard_normal(len(t)))
    nz /= np.std(nz) + 1e-12
    e = np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-np.maximum(t - attack, 0) / decay)
    return nz * e


# ---------------------------------------------------------------------------------------------- sounds
def s_gate_ok():
    x = beeps([(0.0, 0.065), (0.105, 0.065)])
    finish("gate_ok", trim_tail(x), False,
           "IC gate 'pi-pi' (ピピッ): stored-value card read, gate stays open. Two 65 ms piezo beeps, 2.4 kHz",
           peak_db=-6.0)


def s_gate_low():
    x = beeps([(0.0, 0.85)])
    finish("gate_low", trim_tail(x), False,
           "IC gate long 'pii' (ピー): low balance / cannot pass; check the display. One 0.85 s beep, 2.4 kHz",
           peak_db=-6.0)


def s_gate_error():
    x = beeps([(i * 0.09, 0.055) for i in range(5)])
    finish("gate_error", trim_tail(x), False,
           "IC gate five fast beeps (ピピピピピ): card not read, red lamp, touch again. 5 x 55 ms every 90 ms",
           peak_db=-6.0)


def s_machine_beep():
    t = secs(0.09)
    x = (np.sin(TAU * 1760 * t) + 0.15 * np.sin(TAU * 3520 * t)) * env_ar(len(t), 0.002, 0.02)
    x = add_room(np.concatenate([x, np.zeros(int(0.05 * FS))]), "machine", rt60=0.2, wet=0.06, tail=0.2)
    finish("machine_beep", trim_tail(x), False,
           "ticket / fare-adjustment machine touch-screen confirm tone, 90 ms at 1.76 kHz", peak_db=-9.0)


def s_coin():
    rng = rng_for("coin")
    total = 1.1
    buf = np.zeros(int(total * FS))
    # chute rattle: the coins running down the return chute
    rattle = noise_env(rng, 0.30, 1800, 6500, 0.01, 0.10) * 0.25
    am = 0.5 + 0.5 * np.sign(np.sin(TAU * 38 * secs(0.30)))   # irregular-ish chatter
    place(buf, rattle * am, 0.0)
    # clinks: coins landing in the tray, intervals shrinking
    t0 = 0.12
    gaps = [0.0, 0.13, 0.10, 0.075, 0.06, 0.05, 0.11]
    for k, g in enumerate(gaps):
        t0 += g
        base = rng.uniform(3200, 5200)
        parts = [(1.0, 1.0, rng.uniform(0.05, 0.12)), (1.0 + rng.uniform(0.47, 0.6), 0.6, rng.uniform(0.03, 0.08)),
                 (2.0 + rng.uniform(0.2, 0.5), 0.4, rng.uniform(0.02, 0.05)), (3.1 + rng.uniform(0, 0.4), 0.25, 0.02)]
        clink = bell_note(base, 0.25, parts, strike=0.6, rng=rng) * (1.0 - 0.07 * k) * rng.uniform(0.6, 1.0)
        place(buf, clink, t0)
    # tray: a dull plastic knock under the first landing
    place(buf, impact(0.12, [(180, 0.5, 0.03), (420, 0.25, 0.015)], rng, click_amp=0.2), 0.12)
    x = add_room(buf, "coin", rt60=0.3, wet=0.08, tail=0.3)
    finish("coin", trim_tail(x), False,
           "coins / change dropping into the ticket-machine tray: chute rattle + 7 metallic clinks + tray knock",
           peak_db=-6.0)


def pa_sequence(sid, notes, timbre, total, base_amp=1.0):
    """notes: (start_s, freq_hz, amp, dur_s)."""
    rng = rng_for(sid)
    total = max(total, max(st + d for st, _, _, d in notes) + 0.01)   # never cut a note at the buffer end
    buf = np.zeros(int(total * FS))
    for st, f, a, d in notes:
        place(buf, a * base_amp * bell_note(f, d, timbre, strike=0.08, rng=rng), st)
    return add_room(loudspeaker(buf), sid, rt60=1.0, wet=0.22, tail=1.3)


def s_approach_chime():
    # own 4-note rising figure (E5-G#5-B5-E6, last note held), soft vibraphone; generic, no real chime copied
    notes = [(0.00, note_hz(2), 0.9, 1.6), (0.20, note_hz(6), 0.85, 1.6), (0.40, note_hz(9), 0.85, 1.6),
             (0.62, note_hz(14), 1.0, 2.0)]
    x = pa_sequence("approach_chime", notes, VIBE, 2.4)
    finish("approach_chime", trim_tail(x), False,
           "platform PA chime played before the 'train approaching' announcement (own 4-note rising figure, "
           "vibraphone-like, through a band-limited loudspeaker + synthetic platform space)", peak_db=-6.0)


def s_announce_chime():
    # short two-note 'ding-dong' (falling major third), the generic PA attention tone
    notes = [(0.00, 880.0, 1.0, 1.4), (0.42, 698.46, 0.95, 1.8)]
    x = pa_sequence("announce_chime", notes, CHIME, 2.2)
    finish("announce_chime", trim_tail(x), False,
           "short PA attention 'ding-dong' before a station or on-board announcement (A5 -> F5), loudspeaker + space",
           peak_db=-6.0)


# depart_melody: this project's own 4-bar tune in D major, 150 bpm (eighth = 0.2 s). Scale degrees as semitones
# above D5; durations in eighths. Not a copy of any real departure melody.
MELODY = [
    (4, 1), (7, 1), (12, 2), (11, 1), (9, 1), (7, 2),               # bar 1  (I)
    (9, 1), (12, 1), (14, 2), (12, 1), (9, 1), (7, 2),              # bar 2  (IV  V)
    (5, 1), (9, 1), (12, 1), (16, 1), (14, 1), (12, 1), (9, 1), (11, 1),   # bar 3  (ii  V)
    (12, 2), (7, 1), (4, 1), (12, 4),                               # bar 4  (I)
]
# accompaniment: one chord per half bar, broken in eighths, one octave lower (semitones above D5; played -12)
CHORDS = [
    [0, 4, 7, 12], [0, 4, 7, 12],             # bar 1: D
    [5, 9, 12, 17], [7, 11, 14, 19],          # bar 2: G, A
    [4, 7, 11, 16], [7, 11, 14, 19],          # bar 3: Em, A
    [0, 4, 7, 12], [0, 7, 12, 16],            # bar 4: D
]


def s_depart_melody():
    rng = rng_for("depart_melody")
    eighth = 0.2
    total = 32 * eighth + 1.6
    buf = np.zeros(int(total * FS))
    t = 0.0
    for semi, dur in MELODY:
        f = note_hz(semi)
        place(buf, 0.9 * bell_note(f, max(1.2, dur * eighth + 0.9), MUSIC_BOX, strike=0.12, rng=rng), t)
        t += dur * eighth
    # accompaniment: one chord per half bar, its four notes broken in eighths
    for half, chord in enumerate(CHORDS):
        t0 = half * 4 * eighth
        for k in range(4):
            semi = chord[k] - 12
            if half == len(CHORDS) - 1 and k > 0:
                break                                  # last chord: one low note under the final melody note
            amp = 0.30 if k else 0.38
            place(buf, amp * bell_note(note_hz(semi), 1.4, GLOCK, strike=0.05, rng=rng), t0 + k * eighth)
    # final ring: low tonic + fifth
    end = 28 * eighth
    place(buf, 0.35 * bell_note(note_hz(-12), 1.9, GLOCK, rng=rng), end)
    place(buf, 0.22 * bell_note(note_hz(-5), 1.9, GLOCK, rng=rng), end)
    x = add_room(loudspeaker(buf, lo=250.0, hi=8000.0), "depart_melody", rt60=1.0, wet=0.22, tail=1.2)
    x = trim_tail(x)
    finish("depart_melody", x, False,
           "departure melody while the doors are open: own 4-bar tune (D major, 150 bpm, music-box lead + glockenspiel "
           "broken chords), not a copy of any real melody; one-shot with its own ending (the code may fade it early)",
           peak_db=-4.0)


def s_door_chime():
    rng = rng_for("door_chime")
    total = 1.9
    buf = np.zeros(int(total * FS))
    hi_f, lo_f = 1046.5, 830.6           # C6 -> G#5: own two-tone pair
    for k in range(2):
        t0 = k * 0.62
        place(buf, bell_note(hi_f, 0.7, CHIME, rng=rng), t0)
        place(buf, 0.95 * bell_note(lo_f, 0.9, CHIME, rng=rng), t0 + 0.26)
    x = loudspeaker(buf, lo=350.0, hi=6500.0)
    x = add_room(x, "door_chime", rt60=0.35, wet=0.10, tail=0.4)
    finish("door_chime", trim_tail(x), False,
           "in-car two-tone door chime before the doors close (high-low pair, played twice), small car-interior space",
           peak_db=-6.0)


def door_slide(rng, dur, strength=1.0):
    """Door leaves running on their rail: low rumble + mid whir with a rise-fall envelope."""
    t = secs(dur)
    e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 0.8
    rum = filt(sos_bp(70, 380), rng.standard_normal(len(t)))
    whir = filt(sos_bp(400, 1400), rng.standard_normal(len(t)))
    rum /= np.std(rum) + 1e-12
    whir /= np.std(whir) + 1e-12
    wob = 1.0 + 0.15 * np.sin(TAU * 11 * t)
    return strength * e * (0.8 * rum + 0.25 * whir) * wob


def s_door_open():
    rng = rng_for("door_open")
    total = 1.6
    buf = np.zeros(int(total * FS))
    place(buf, 0.5 * impact(0.05, [(900, 0.3, 0.01)], rng, click_band=(2000, 6000), click_amp=1.0, click_dec=0.004),
          0.0)                                                     # valve click
    place(buf, 0.55 * noise_env(rng, 0.55, 1500, 9000, 0.02, 0.16), 0.01)     # air release 'pshu'
    place(buf, 0.6 * door_slide(rng, 0.85), 0.10)
    place(buf, 0.7 * impact(0.18, [(62, 1.0, 0.06), (130, 0.4, 0.03)], rng, click_band=(300, 1200),
                            click_amp=0.25, click_dec=0.01), 0.93)           # leaves reach the stops
    x = add_room(buf, "door_open", rt60=0.35, wet=0.10, tail=0.4)
    finish("door_open", trim_tail(x), False,
           "pneumatic sliding door opening: valve click, air release, leaves sliding, soft stop", peak_db=-5.0)


def s_door_close():
    rng = rng_for("door_close")
    total = 1.5
    buf = np.zeros(int(total * FS))
    place(buf, 0.5 * impact(0.05, [(900, 0.3, 0.01)], rng, click_band=(2000, 6000), click_amp=1.0, click_dec=0.004),
          0.0)
    place(buf, 0.45 * noise_env(rng, 0.35, 1500, 8000, 0.015, 0.10), 0.01)
    place(buf, 0.6 * door_slide(rng, 0.70), 0.08)
    place(buf, 1.0 * impact(0.30, [(78, 1.0, 0.08), (155, 0.5, 0.04), (310, 0.15, 0.02)], rng,
                            click_band=(200, 1500), click_amp=0.45, click_dec=0.012), 0.76)   # rubber edges meet
    place(buf, 0.35 * impact(0.15, [(85, 1.0, 0.05)], rng, click_band=(200, 900), click_amp=0.2), 0.84)  # rebound
    x = add_room(buf, "door_close", rt60=0.35, wet=0.10, tail=0.4)
    finish("door_close", trim_tail(x), False,
           "pneumatic sliding door closing: valve click, short air, leaves sliding, rubber-edge thump + small rebound",
           peak_db=-4.0)


def s_joint_clack():
    rng = rng_for("joint_clack")
    x = impact(0.35, [(72, 1.0, 0.06), (140, 0.55, 0.035), (900, 0.08, 0.025)], rng,
               click_band=(1500, 5000), click_amp=0.35, click_dec=0.007)
    x = filt(sos_lp(4500, 2), x)
    finish("joint_clack", trim_tail(x), False,
           "one wheel over a rail joint, heard inside the car (low thump + metallic tick); the code plays it once per "
           "axle (two per bogie) at the speed-dependent spacing", peak_db=-4.0)


def joint_variant(sid, modes, note, click_band, click_amp, click_dec, peak_db, again=None):
    """Another rail joint (FR-416): same wheel and floor, another gap and another rail end. again = (seconds, level) of a second, softer hit."""
    rng = rng_for(sid)
    x = impact(0.35, modes, rng, click_band=click_band, click_amp=click_amp, click_dec=click_dec)
    if again:
        x = place(np.concatenate([x, np.zeros(int(again[0] * FS))]), again[1] * x, again[0])
    x = filt(sos_lp(4500, 2), x)
    finish(sid, trim_tail(x), False, note, peak_db=peak_db)


def s_joint_clack_2():
    joint_variant("joint_clack_2", [(66, 1.0, 0.07), (126, 0.6, 0.04), (640, 0.10, 0.03)],
                  "rail joint, narrow gap: lower and duller than joint_clack", (1100, 3400), 0.24, 0.009, -4.9)


def s_joint_clack_3():
    joint_variant("joint_clack_3", [(79, 1.0, 0.045), (158, 0.5, 0.03), (1180, 0.10, 0.02)],
                  "rail joint, wide gap: harder and shorter than joint_clack", (1900, 6000), 0.45, 0.006, -4.2)


def s_joint_clack_4():
    joint_variant("joint_clack_4", [(70, 1.0, 0.05), (137, 0.55, 0.035), (820, 0.09, 0.025)],
                  "worn rail joint: the wheel drops in and hits the next rail end 55 ms later (played now and then)",
                  (1400, 4600), 0.32, 0.007, -5.0, again=(0.055, 0.6))


def s_brake_squeal():
    rng = rng_for("brake_squeal")
    dur = 2.6
    t = secs(dur)
    n = len(t)
    fm = filt(sos_lp(5, 2), rng.standard_normal(n))
    fm = fm / (np.max(np.abs(fm)) + 1e-12)
    f0 = 3350.0 + 40.0 * fm + 60.0 * (t / dur)
    ph = TAU * np.cumsum(f0) / FS
    am = filt(sos_lp(3, 2), rng.standard_normal(n))
    am = 0.65 + 0.35 * am / (np.max(np.abs(am)) + 1e-12)
    env = np.minimum(1.0, t / 0.35) * np.clip((dur - 0.15 - t) / 0.5, 0, 1)
    squeal = (np.sin(ph) + 0.18 * np.sin(2 * ph) + 0.05 * np.sin(3 * ph)) * am * env
    grind = filt(sos_bp(180, 900), rng.standard_normal(n))
    grind = grind / (np.std(grind) + 1e-12) * 0.12 * np.minimum(1.0, t / 0.2) * np.clip((dur - t) / 0.4, 0, 1)
    buf = np.zeros(int((dur + 0.9) * FS))
    buf[:n] += 0.8 * squeal + grind
    place(buf, 0.18 * noise_env(rng, 0.8, 1200, 7000, 0.04, 0.25), dur - 0.05)   # brake release 'pshuu' at the stop
    x = add_room(buf, "brake_squeal", rt60=0.5, wet=0.10, tail=0.5)
    finish("brake_squeal", trim_tail(x), False,
           "brake squeal in the last metres before the stop (3.35 kHz tone with slow wobble + low grind), "
           "ending with the brake-release air", peak_db=-6.0)


def s_cabin_roll():
    rng = rng_for("cabin_roll")
    n = 8 * FS
    H = lambda f: (h_pink(f) * h_lp(f, 650, 2) + 1.6 * h_lp(f, 110, 3) * h_hp(f, 28, 2)
                   + 0.06 * h_hp(f, 1200, 2) * h_lp(f, 3500, 2)) * (f > 0)
    wheel = 1.0 + 0.07 * ctone(n, 6.5)                 # wheel turn at mid speed (about 20 m/s / 3 m)
    chans = []
    common = circ_noise(rng, n, H)
    sway = clfo(rng, n, 0.35)
    for c in range(2):
        own = circ_noise(rng, n, H)
        x = np.sqrt(0.6) * common + np.sqrt(0.4) * own
        x *= wheel * (1.0 + 0.10 * sway)
        chans.append(x)
    x = np.stack(chans, axis=1)
    finish("cabin_roll", x, True,
           "inside the car at cruising speed: wheel/rail roll and body rumble (pink noise under 650 Hz + 40-110 Hz "
           "rumble + faint rail hiss), 6.5 Hz wheel-turn and slow sway modulation; stereo; the code sets volume/pitch "
           "by speed", rms_db=-20.0)


def s_cabin_motor():
    rng = rng_for("cabin_motor")
    n = 4 * FS
    x = np.zeros(n)
    # inverter / traction-motor tones (pitch 1.0 = mid speed); integer cycles over 4 s
    for f, a in [(220, 0.5), (440, 0.35), (660, 0.5), (880, 0.18), (1320, 0.22)]:
        x += a * ctone(n, f, phase=rng.random())
    # carrier whine with sidebands
    for f, a in [(1650, 0.30), (1650 - 220, 0.12), (1650 + 220, 0.12), (2200, 0.10)]:
        x += a * ctone(n, f, phase=rng.random())
    x *= 1.0 + 0.06 * ctone(n, 1.5)
    nz = circ_noise(rng, n, lambda f: h_lp(f, 2200, 2) * h_hp(f, 120, 2) * (f > 0))
    x = x / np.std(x) + 0.35 * nz
    finish("cabin_motor", x, True,
           "traction motor / inverter whine under the floor at pitch 1.0 (220 Hz harmonic stack + 1.65 kHz whine "
           "with sidebands + gear noise); the code pitches it with speed (about 0.3 at start to 1.6 at top speed) "
           "and fades it out when coasting", rms_db=-22.0)


def s_platform_hum():
    rng = rng_for("platform_hum")
    n = 10 * FS
    air = circ_noise(rng, n, lambda f: h_pink(f) * h_lp(f, 2500, 2) * h_hp(f, 60, 2) * (f > 0))
    rumble = circ_noise(rng, n, lambda f: h_lp(f, 120, 3) * h_hp(f, 25, 2) * (f > 0))
    hum = 0.0
    for f, a in [(100, 1.0), (200, 0.45), (300, 0.25), (400, 0.10)]:   # 50 Hz mains in Kanto -> 100 Hz hum
        hum = hum + a * ctone(n, f, phase=rng.random())
    hum = hum / np.std(hum)
    slow = 1.0 + 0.15 * clfo(rng, n, 0.2)
    x = (air * slow + 0.6 * rumble + 0.22 * hum)
    finish("platform_hum", x, True,
           "covered platform at rest: soft open air, distant low rumble, faint 100 Hz light/transformer hum "
           "(50 Hz mains in eastern Japan); mono, for positional sources under the canopies", rms_db=-22.0)


def s_concourse_room():
    rng = rng_for("concourse_room")
    n = 12 * FS
    H = lambda f: h_pink(f) * h_lp(f, 1100, 2) * h_hp(f, 45, 2) * (f > 0)
    hvac = clfo(rng, n, 0.15)
    common = circ_noise(rng, n, H)
    chans = []
    for c in range(2):
        own = circ_noise(rng, n, H)
        x = np.sqrt(0.3) * common + np.sqrt(0.7) * own
        x = x * (1.0 + 0.08 * hvac)
        hum = ctone(n, 100, phase=0.1 * c) + 0.4 * ctone(n, 200, phase=0.3 + 0.1 * c)
        x = x + 0.10 * hum / np.std(hum)
        chans.append(x)
    finish("concourse_room", np.stack(chans, axis=1), True,
           "indoor concourse room tone: air handling (pink noise under 1.1 kHz, slow drift), faint 100 Hz light hum; "
           "stereo, decorrelated (2D bed for the 2F deck)", rms_db=-22.0)


SOUNDS = [
    ("gate_ok", s_gate_ok), ("gate_low", s_gate_low), ("gate_error", s_gate_error), ("machine_beep", s_machine_beep),
    ("coin", s_coin), ("approach_chime", s_approach_chime), ("announce_chime", s_announce_chime),
    ("depart_melody", s_depart_melody), ("door_chime", s_door_chime), ("door_open", s_door_open),
    ("door_close", s_door_close), ("cabin_roll", s_cabin_roll), ("cabin_motor", s_cabin_motor),
    ("joint_clack", s_joint_clack), ("brake_squeal", s_brake_squeal), ("platform_hum", s_platform_hum),
    ("concourse_room", s_concourse_room),
    ("joint_clack_2", s_joint_clack_2), ("joint_clack_3", s_joint_clack_3), ("joint_clack_4", s_joint_clack_4),
]

OUT = DEFAULT_OUT


def main():
    global OUT
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    OUT = a.out
    os.makedirs(OUT, exist_ok=True)
    only = set(s for s in a.only.split(",") if s)
    for sid, fn in SOUNDS:
        if not only or sid in only:
            fn()
    for r in RESULTS:
        seam = "" if r["_seam"] is None else "  seam %.2f x median step" % r["_seam"]
        print("%-15s %6.3f s  %s  ch %d  peak %6.2f dBFS  TP %6.2f dBTP  RMS %6.2f dBFS%s" % (
            r["id"], r["seconds"], "loop" if r["loop"] else "    ", r["channels"], r["peakDbfs"], r["truePeakDbtp"],
            r["rmsDbfs"], seam))
    if not only:
        entries = [{k: v for k, v in r.items() if not k.startswith("_")} for r in RESULTS]
        with open(os.path.join(OUT, "sounds.json"), "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("%d sounds -> %s" % (len(entries), OUT))


if __name__ == "__main__":
    main()
