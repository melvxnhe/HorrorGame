"""process.py - builds the place-beat clips of Living Iwatsuki M2 (Design/TownLife/BUILD_PROMPT.md 6.3) from the CC0 recordings in
Tools/town_life/raw/ (licence evidence: raw/SOURCES.json, CREDITS.md) into Assets/Iwatsuki/Audio/Beats/.

Deterministic (no randomness without a fixed seed), re-runnable. Same pipeline and helpers as Tools/town_audio (townlib: ffmpeg decode
into a pipe, soxr to 48 kHz, phase B loudness meter), 48 kHz / 24-bit mono WAV (the beats are 3D sources).
Every clip is already "placed": through a wall (low-pass ~1.2 kHz, a little room), through a window (low-pass ~2 kHz) or outdoors
(gentle 8 kHz roll-off). Loops end in an equal-power crossfade into their own start, so the wrap is seamless.
Levels: loops -17 LUFS-I, one-shots -14 LUFS-I (so the AudioSource volume stays <= 0 dB: a loop at 8 m with 2 m min distance lands near -29 LUFS, the evening bed R_E is -31.1), true peak <= -1.5 dBTP; the play level per beat lives in beats.json (dB), calibrated
against the town bed (check.py prints the table).
Run:  /home/user/ftf_audio_work/venv/bin/python -I Tools/town_life/process.py
"""
import os
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "town_audio"))
import townlib as tl  # noqa: E402

tl.RAW = os.path.join(HERE, "raw")
tl.OUT = os.path.join(tl.REPO, "Assets", "Iwatsuki", "Audio", "Beats")
FS = tl.FS
LOOP_LUFS, SHOT_LUFS, TP_MAX = -17.0, -14.0, -1.5


def mono(name):
    return tl.decode(name, mono=True)[:, 0]


def seg(x, a, b):
    return x[int(a * FS):int(b * FS)].copy()


def fade(x, fin=0.01, fout=0.05):
    n = len(x); y = x.copy()
    a = min(int(fin * FS), n // 2); b = min(int(fout * FS), n // 2)
    if a: y[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    if b: y[-b:] *= np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    return y


def room(x, rt=0.25, mix=0.12, seed=1):
    """A small room: exponentially decaying noise impulse (seeded), low-passed. Not a reverb plug-in: baked into the file."""
    rng = np.random.default_rng(seed)
    n = int(rt * FS)
    ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    ir = tl.lp(ir, 3000.0)
    ir /= np.sqrt(np.sum(ir ** 2))
    wet = signal.fftconvolve(x, ir)[:len(x)]
    return x * (1 - mix) + wet * mix


def through_wall(x):
    return room(tl.lp(tl.hp(x, 90.0, 2), 1200.0, 4), 0.3, 0.18)


def through_window(x):
    return room(tl.lp(tl.hp(x, 120.0, 2), 2000.0, 4), 0.25, 0.12)


def outdoors(x):
    return tl.lp(tl.hp(x, 60.0, 2), 8000.0, 2)


def tv_speaker(x):
    """A small TV speaker: band-pass 250 Hz - 4 kHz, light saturation."""
    y = tl.lp(tl.hp(x, 250.0, 4), 4000.0, 4)
    y = y / (np.max(np.abs(y)) + 1e-9)
    return np.tanh(1.6 * y) / np.tanh(1.6)


def loop(x, xf=1.5):
    """Seamless loop: the last xf seconds crossfade (equal power) into the first xf seconds, which are then dropped."""
    n = int(xf * FS)
    head, body, tail = x[:n], x[n:-n], x[-n:]
    t = np.linspace(0, np.pi / 2, n)
    mixed = tail * np.cos(t) + head * np.sin(t)
    return np.concatenate([body, mixed])


def limit(x, ceil_db):
    """Look-ahead peak limiter (5 ms window max, 120 ms release): bumps and door slams in a take stop ruling the loudness."""
    from scipy.ndimage import maximum_filter1d
    c = 10 ** (ceil_db / 20)
    env = maximum_filter1d(np.abs(x), int(0.005 * FS) * 2 + 1)
    g = np.minimum(1.0, c / np.maximum(env, 1e-9))
    a = np.exp(-1.0 / (0.12 * FS))
    out = np.empty_like(g); cur = 1.0
    for i, v in enumerate(g):                         # instant attack, exponential release
        cur = v if v < cur else v + (cur - v) * a
        out[i] = cur
    return x * out


def level(x, target):
    g = 10 ** ((target - tl.lufs_i(x[:, None])) / 20)
    y = x * g
    if tl.tp_db(y[:, None]) > TP_MAX:
        for k in range(8):                            # limit, re-measure, re-gain (loudness moves a little with each pass)
            y = limit(y, TP_MAX - 1.0 - 0.5 * k)
            y = y * 10 ** ((target - tl.lufs_i(y[:, None])) / 20)
            if tl.tp_db(y[:, None]) <= TP_MAX: break
    return tl.norm_lufs(y[:, None], target, TP_MAX)[:, 0]


def write(name, x):
    p = tl.write(name, x[:, None])
    print("%-28s %5.1f s  %6.1f LUFS-I  %5.1f dBTP" % (name, len(x) / FS, tl.lufs_i(x[:, None]), tl.tp_db(x[:, None])))
    return p


def onsets(x, thr_below_p90=6.0, hop=0.05):
    h = int(hop * FS)
    env = np.array([np.sqrt(np.mean(x[i:i + h] ** 2) + 1e-12) for i in range(0, len(x) - h, h)])
    db = 20 * np.log10(env); thr = np.percentile(db, 90) - thr_below_p90
    out, on = [], False
    for i, v in enumerate(db):
        if v > thr and not on: out.append(i * hop); on = True
        elif v < thr - 6: on = False
    return out


def build():
    # ---- neighbours talking (through a wall): a 30 s stretch of the Montreal "heard through wall" take
    x = mono("neighbours_freesound_453486.ogg")
    write("Beat_Neighbours_Wall.wav", level(loop(through_wall(seg(x, 2.0, 35.0))), LOOP_LUFS))
    # ---- a family at the table (through an open window)
    x = mono("family_freesound_32368.ogg")
    write("Beat_Family_Window.wav", level(loop(through_window(seg(x, 0.0, 33.0))), LOOP_LUFS))
    # ---- kitchen: dishes being washed (through a window)
    x = mono("dishes_freesound_82444.ogg")
    write("Beat_Kitchen_Window.wav", level(loop(through_window(seg(x, 0.0, 33.0))), LOOP_LUFS))
    # ---- TV A: an unintelligible presenter (speech through a TV speaker and a window) with a short applause at 14 s and 31 s
    v = tv_speaker(mono("tv_voice_freesound_382581.ogg"))
    ap = tv_speaker(mono("tv_applause_freesound_32260.ogg"))
    body = seg(v, 0.5, 42.0)
    for at in (14.0, 31.0):
        a = fade(seg(ap, 0.4, 5.6), 0.05, 0.8) * 0.8
        i = int(at * FS); body[i:i + len(a)] = body[i:i + len(a)] * 0.35 + a
    write("Beat_TV_Talk.wav", level(loop(through_window(body)), LOOP_LUFS))
    # ---- TV B: brass band practice on a TV (no real programme or broadcaster)
    b = tv_speaker(mono("tv_brass_freesound_65142.ogg"))
    write("Beat_TV_Brass.wav", level(loop(through_window(seg(b, 40.0, 82.0))), LOOP_LUFS))
    # ---- bicycle bells: three single rings from the first take (outdoors)
    x = mono("bikebell_freesound_330956.ogg")
    on = onsets(x)
    k = 0
    for t0 in on[:6]:
        if k == 3: break
        s = seg(x, max(0.0, t0 - 0.03), t0 + 1.6)
        if len(s) < int(1.0 * FS): continue
        k += 1
        write("Beat_BikeBell_%d.wav" % k, level(fade(outdoors(s), 0.005, 0.5), SHOT_LUFS))
    # ---- scooter start (kick / starter, idle, pulls away)
    x = mono("scooter_freesound_127592.ogg")
    write("Beat_Scooter_Start.wav", level(fade(outdoors(seg(x, 5.0, 13.0)), 0.02, 1.5), SHOT_LUFS))
    # ---- dog behind a gate (a wooden gate between: a little duller)
    x = mono("dog_freesound_499483.ogg")
    write("Beat_Dog_Gate.wav", level(fade(tl.lp(outdoors(x), 5000.0, 2), 0.01, 0.4), SHOT_LUFS))
    # ---- wind chime (風鈴) under an eave
    x = mono("furin_freesound_501168.ogg")
    write("Beat_Furin.wav", level(fade(outdoors(x), 0.005, 0.6), SHOT_LUFS))
    # ---- shop shutter rolled down
    x = mono("shutter_freesound_394951.ogg")
    write("Beat_Shutter_Down.wav", level(fade(outdoors(x), 0.01, 0.3), SHOT_LUFS))


if __name__ == "__main__":
    build()
