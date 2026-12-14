"""train_audio.py - builds the train and level-crossing clips of Living Iwatsuki M4 (Design/TownLife/BUILD_PROMPT.md 8.3) into
Assets/Iwatsuki/Audio/Trains/. Same pipeline as process.py (townlib, 48 kHz / 24-bit mono, deterministic, seeded noise).

  Crossing_Bell.wav  the electronic bell of a Japanese level crossing: Freesound 650317 (JotrainG, CC0, recorded in Japan, already a
                     seamless 2 s loop), repeated to 8 s so the AudioSource loops a longer file (no audible change), outdoor filter.
  Train_Roll.wav     wheel-rail roll of a passing train: Freesound 798831 (rthijs, CC0), the steady 5.5 s while the cars pass the
                     microphone, looped; pitched by speed in IwTrainSystem.
  Train_Motor.wav    own synthesis: the whine of an inverter-driven EMU (a few sine partials that wander a little, over a soft
                     band of noise), looped; IwTrainSystem raises its pitch with speed and its level with acceleration / braking.
  Train_Clack.wav    own synthesis: one bogie over the crossing's flangeways (two axle hits 0.13 s apart, "ga-tan"), one-shot.
  Train_Squeal.wav   own synthesis: a short brake squeal (a narrow 3.1 kHz tone with vibrato) for arrivals, one-shot.
  Train_Horn.wav     own synthesis: the air horn a driver sounds at a person on the track: one reedy tone (about 370 Hz, band-limited
                     saw; Japanese EMUs sound a single tone, not the two-tone chord of a European / American horn, review M5), a
                     short pitch scoop on the attack, 2.4 s long; IwTrainSystem repeats it about 1 s apart while the train waits.
Levels: loops -20 LUFS-I (bell -18), one-shots -16, true peak <= -1.5 dBTP.
Run:  /home/user/ftf_audio_work/venv/bin/python -I Tools/town_life/train_audio.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process as P  # noqa: E402

tl = P.tl
tl.OUT = os.path.join(tl.REPO, "Assets", "Iwatsuki", "Audio", "Trains")
FS = P.FS


def motor(seconds=6.0, seed=21):
    rng = np.random.default_rng(seed)
    n = int(seconds * FS)
    t = np.arange(n) / FS
    y = np.zeros(n)
    # partials of the inverter whine at the reference speed (about 40 km/h); a slow shared wander so it breathes
    wander = 1.0 + 0.004 * np.sin(2 * np.pi * (1.0 / seconds) * t) + 0.002 * np.sin(2 * np.pi * (3.0 / seconds) * t + 1.3)
    for f, a in ((420.0, 1.0), (840.0, 0.45), (1260.0, 0.22), (1890.0, 0.12), (2730.0, 0.05)):
        ph = 2 * np.pi * f * np.cumsum(wander) / FS
        y += a * np.sin(ph + rng.uniform(0, 2 * np.pi))
    noise = tl.lp(tl.hp(rng.standard_normal(n), 300.0, 2), 1800.0, 2)
    y = y / np.sqrt(np.mean(y ** 2)) + 0.6 * noise / np.sqrt(np.mean(noise ** 2))
    return P.loop(y, 0.5)


def clack(seed=31):
    rng = np.random.default_rng(seed)
    n = int(0.5 * FS)
    out = np.zeros(n)
    for k, (at, g) in enumerate(((0.0, 1.0), (0.13, 0.85))):     # leading and trailing axle of one bogie
        m = int(0.09 * FS)
        burst = rng.standard_normal(m) * np.exp(-np.arange(m) / (0.012 * FS))
        body = np.zeros(m)
        for f, q, a in ((240.0, 0.06, 1.0), (760.0, 0.03, 0.6), (2300.0, 0.015, 0.3)):   # wheel / rail ring
            tt = np.arange(m) / FS
            body += a * np.sin(2 * np.pi * f * tt) * np.exp(-tt / q)
        hit = tl.lp(burst, 3500.0, 2) * 0.7 + body * 0.5 * np.max(np.abs(burst))
        i = int((0.01 + at) * FS)
        out[i:i + m] += g * hit
    return P.fade(out, 0.002, 0.15)


def squeal(seconds=2.2, seed=41):
    rng = np.random.default_rng(seed)
    n = int(seconds * FS)
    t = np.arange(n) / FS
    f = 3100.0 * (1 + 0.006 * np.sin(2 * np.pi * 5.5 * t)) * (1 - 0.02 * t / seconds)
    ph = 2 * np.pi * np.cumsum(f) / FS
    env = np.minimum(1.0, t / 0.25) * np.minimum(1.0, (seconds - t) / 0.8) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t + 0.4))
    y = (np.sin(ph) + 0.25 * np.sin(2 * ph + 0.7)) * env
    y += 0.05 * tl.lp(tl.hp(rng.standard_normal(n), 2000.0, 2), 6000.0, 2) * env
    return P.fade(y, 0.01, 0.3)


def horn(seconds=2.4, seed=51):
    rng = np.random.default_rng(seed)
    n = int(seconds * FS)
    t = np.arange(n) / FS
    scoop = 1.0 - 0.035 * np.exp(-t / 0.06)                     # the air valve opening: a quick rise into pitch
    y = np.zeros(n)
    for f0, a in ((370.0, 1.0),):
        f = f0 * scoop * (1 + 0.002 * np.sin(2 * np.pi * 4.0 * t + rng.uniform(0, 6.28)))
        ph = 2 * np.pi * np.cumsum(f) / FS
        for k in range(1, 12):                                    # band-limited saw: reedy, bright
            if f0 * k > 6000.0:
                break
            y += a * np.sin(k * ph) / k
    y = tl.lp(y, 3200.0, 2)
    y += 0.04 * tl.lp(tl.hp(rng.standard_normal(n), 800.0, 2), 4000.0, 2) * np.max(np.abs(y))   # air
    env = np.minimum(1.0, t / 0.04) * np.minimum(1.0, (seconds - t) / 0.18)
    return P.fade(y * env, 0.005, 0.12)


def build():
    os.makedirs(tl.OUT, exist_ok=True)
    b = P.outdoors(P.mono("crossingbell_freesound_650317.ogg"))
    P.write("Crossing_Bell.wav", P.level(np.tile(b, 4), -18.0))
    r = P.mono("trainpass_freesound_798831.ogg")
    P.write("Train_Roll.wav", P.level(P.loop(P.outdoors(P.seg(r, 15.0, 21.5)), 1.0), -20.0))
    P.write("Train_Motor.wav", P.level(motor(), -20.0))
    P.write("Train_Clack.wav", P.level(clack(), -16.0))
    P.write("Train_Squeal.wav", P.level(squeal(), -16.0))
    P.write("Train_Horn.wav", P.level(horn(), -16.0))


if __name__ == "__main__":
    build()
