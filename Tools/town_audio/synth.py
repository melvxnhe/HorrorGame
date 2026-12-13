#!/usr/bin/env python3
"""synth.py - own synthesis of the town's 17:00 loudspeaker chime (phase T, Design/TownAudio/PLAN.md; RESEARCH R1, R1b, R1c).

    /home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/synth.py                     # Town_Chime.wav, melody yuyake
    /home/user/ftf_audio_work/venv/bin/python -I Tools/town_audio/synth.py --melody westminster
    options: --bpm 76  --out <file name in Assets/Iwatsuki/Audio/Town/>

Deterministic (no randomness at all). 48 kHz 24-bit stereo WAV, true peak -1.5 dBTP.

Melody (default): 「夕やけこやけ」 (Yuyake Koyake), music 草川信 (Kusakawa Shin, 1893-1948), 1923. The melody is public domain
(RESEARCH R1b: Japanese term ended in 1998; also free in the US and EU). The lyrics (中村雨紅, d. 1972) are protected and NOT used:
the chime has no words. Note list: transcribed from the melody track of the "basic arrangement" MIDI on mu-tech.org's free score page
https://www.mu-tech.org/Traditional/colors_of_the_sunset.html (file colors_of_the_sunset_bon.mid, read with an own parser, melody
track only; C major, 4/4, 8 bars), cross-checked against the note set listed for it in the score index
https://www.asahi-net.or.jp/~hb9t-ktd/music/Japan/Studio/Score/more_notes.html (ド レ ミ ソ ラ ド' レ', ハ長調, 8 bars).
Only the bare melody (pitches and durations, public domain) is taken; no arrangement, harmony or sound from that file.
Westminster (--melody westminster): the four hour phrases of the Westminster Quarters (public domain), as a plain chime.

Sound: an electronic chime-bell / music-box tone (additive partials 1 : 2 : 3 : 4.07 : 5.95 with faster decay for the higher ones,
6 ms raised-cosine attack, about 1.8 s T60 on the fundamental), melody one octave above the score with a soft octave-below doubling.
Then the outdoor loudspeakers (RESEARCH R1c: 30 W trumpet horns, about 180 Hz-6.5 kHz): band-pass 180 Hz-6.5 kHz, a horn resonance
(+4 dB near 1.1 kHz, +2 dB near 2.6 kHz), mild tanh saturation; four poles at different distances (delays 0 / 0.35 / 0.9 / 1.6 s, each
further one quieter and duller, panned apart) plus a faint long slapback off buildings (2.7 s), so it comes over the rooftops from
several speakers. No run-time reverb in Unity (CLAUDE.md audio rule 8): the echoes live in the clip.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import numpy as np  # noqa: E402
from scipy import signal  # noqa: E402

import townlib as tl  # noqa: E402

FS = tl.FS

# ------------------------------------------------------------------------------------------------ melodies
# (note, duration in eighths). Rests: "R". Score pitch (the synth plays it one octave higher). Bars separated by "|".
YUYAKE = """
G4 1  G4 1  G4 1  A4 1  G4 1  G4 1  G4 1  E4 1 |
C4 1  C4 1  D4 1  E4 1  D4 2  R 2 |
E4 2  E4 1  G4 1  A4 1  C5 1  C5 1  A4 1 |
G4 1  G4 1  A4 1  G4 1  C5 4 |
C5 1.5 D5 0.5 C5 1  A4 1  C5 1  C5 1  G4 1  G4 1 |
A4 1  G4 1  A4 1  G4 1  E4 4 |
G4 1  E4 1  D4 1  C4 1  D4 1  D4 1  C4 1  D4 1 |
E4 1  G4 1  A4 1  G4 1  C5 4
"""
# Westminster Quarters, hour sequence (changes 2, 3, 4, 5 transposed to C): quarter notes, last note of each phrase a half note.
WESTMINSTER = """
C5 2  E5 2  D5 2  G4 4  R 2 |
C5 2  D5 2  E5 2  C5 4  R 2 |
E5 2  C5 2  D5 2  G4 4  R 2 |
G4 2  D5 2  E5 2  C5 6
"""
MELODIES = {"yuyake": (YUYAKE, 76.0), "westminster": (WESTMINSTER, 60.0)}
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse(text):
    tok = text.replace("|", " ").split()
    notes, t = [], 0.0
    for name, d in zip(tok[0::2], tok[1::2]):
        d = float(d)
        if name != "R":
            midi = 12 * (int(name[-1]) + 1) + NAMES[name[0]] + (1 if "#" in name else 0)
            notes.append((t, d, midi))
        t += d
    return notes, t


# ------------------------------------------------------------------------------------------------ tone
PARTIALS = [(1.0, 1.0, 1.8), (2.0, 0.42, 1.0), (3.0, 0.22, 0.65), (4.07, 0.14, 0.45), (5.95, 0.07, 0.28)]  # ratio, amp, T60 s


def bell_note(f0, dur_s, amp):
    n = int((dur_s + 2.2) * FS)
    t = np.arange(n) / FS
    y = np.zeros(n)
    for r, a, t60 in PARTIALS:
        f = f0 * r
        if f > 9000:
            continue
        y += a * np.exp(-6.91 * t / t60) * np.sin(2 * np.pi * f * t)
    na = int(0.006 * FS)
    y[:na] *= 0.5 * (1 - np.cos(np.linspace(0, np.pi, na)))       # soft attack
    nr = int(0.05 * FS)
    y[-nr:] *= np.linspace(1, 0, nr)
    return amp * y


def render_melody(text, bpm):
    notes, total_8 = parse(text)
    e8 = 60.0 / bpm / 2                                            # one eighth (s)
    n = int((total_8 * e8 + 3.0) * FS)
    y = np.zeros(n)
    for t8, d8, midi in notes:
        f = 440.0 * 2 ** ((midi + 12 - 69) / 12)                   # one octave above the score
        p = int(round(t8 * e8 * FS))
        for ff, a in ((f, 1.0), (f / 2, 0.30)):                    # light octave-below doubling
            s = bell_note(ff, d8 * e8, a)
            m = min(len(s), n - p)
            y[p:p + m] += s[:m]
    return y


# ------------------------------------------------------------------------------------------------ loudspeakers
def peaking(f0, gain_db, q):
    A = 10 ** (gain_db / 40)
    w = 2 * np.pi * f0 / FS
    al = np.sin(w) / (2 * q)
    b = np.array([1 + al * A, -2 * np.cos(w), 1 - al * A])
    a = np.array([1 + al / A, -2 * np.cos(w), 1 - al / A])
    return b / a[0], a / a[0]


def horn(x):
    """30 W trumpet horn: 180 Hz-6.5 kHz band-pass, horn resonances, mild saturation (RESEARCH R1c)."""
    y = signal.sosfilt(signal.butter(4, [180.0, 6500.0], "bandpass", fs=FS, output="sos"), x)
    for f0, g, q in ((1100.0, 4.0, 1.4), (2600.0, 2.0, 2.0)):
        b, a = peaking(f0, g, q)
        y = signal.lfilter(b, a, y)
    y = y / (np.max(np.abs(y)) + 1e-20)
    drive = 1.8
    y = np.tanh(drive * y) / np.tanh(drive)
    return signal.sosfilt(signal.butter(2, 150.0, "highpass", fs=FS, output="sos"), y)   # a horn passes no DC


# pole: delay s, gain dB, low-pass Hz (distance and air), pan
POLES = [(0.00, 0.0, 6500.0, -0.25), (0.35, -4.5, 4800.0, 0.55), (0.90, -8.5, 3400.0, -0.65), (1.60, -12.5, 2500.0, 0.20)]
SLAP = (2.70, -19.0, 1800.0)                                       # long slapback off a building row (delay, dB, low-pass)


def outdoors(h):
    tail = int(6.0 * FS)
    n = len(h) + tail
    out = np.zeros((n, 2))
    dry_sum = np.zeros(n)
    for d, g, fc, pan in POLES:
        y = signal.sosfilt(signal.butter(2, fc, "lowpass", fs=FS, output="sos"), h) * 10 ** (g / 20)
        p = int(round(d * FS))
        gl, gr = tl.pan_gains(pan)
        out[p:p + len(y), 0] += gl * y
        out[p:p + len(y), 1] += gr * y
        dry_sum[p:p + len(y)] += y
    d, g, fc = SLAP
    s = signal.sosfilt(signal.butter(2, fc, "lowpass", fs=FS, output="sos"), dry_sum) * 10 ** (g / 20)
    p = int(round(d * FS))
    s = s[:n - p]
    gl, gr = tl.pan_gains(0.7)                                     # from the other side of the street
    out[p:, 0] += gl * s
    out[p:, 1] += gr * s
    nz = np.flatnonzero(np.max(np.abs(out), axis=1) > 1e-5 * np.max(np.abs(out)))
    out = out[:nz[-1] + 1]
    nf = int(1.0 * FS)
    out[-nf:] *= np.linspace(1, 0, nf)[:, None]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--melody", choices=sorted(MELODIES), default="yuyake")
    ap.add_argument("--bpm", type=float, default=None, help="quarter notes per minute (default: 76 yuyake, 60 westminster)")
    ap.add_argument("--out", default="Town_Chime.wav")
    a = ap.parse_args()
    if os.path.basename(a.out) != a.out or not a.out.endswith(".wav"):
        ap.error("--out is a .wav file name inside Assets/Iwatsuki/Audio/Town/ (no folders)")
    text, bpm = MELODIES[a.melody]
    bpm = a.bpm or bpm
    y = render_melody(text, bpm)
    y = outdoors(horn(y))
    y = tl.norm_tp(y, -1.5)
    path = tl.write(a.out, y)
    print("%s  %s at %.0f bpm  %.1f s  2 ch  M-max %.2f LUFS  LUFS-I %.2f  TP %.2f dBTP" % (
        os.path.relpath(path, tl.REPO), a.melody, bpm, len(y) / FS, tl.m_max(y), tl.lufs_i(y), tl.tp_db(y)))


if __name__ == "__main__":
    main()
