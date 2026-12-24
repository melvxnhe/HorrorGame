#!/usr/bin/env python3
"""game_foley - own-synthesis clips of the full pass (phase FR, package K): doors, drawers, switches, pickups, the phone in the hand
(findings 11-4, 11-14), the cafe's two room loops (11-5), the night crickets (11-16) and the machines of the street (FR-413). Deterministic (fixed seeds), 48 kHz, 24-bit.
No recordings, no ElevenLabs, nothing downloaded; helpers from ftf_synth.py.

    /home/user/ftf_audio_work/venv/bin/python Tools/audio_synth/game_foley.py [--only name[,name...]] [--out DIR] [--check]

Default output (--out DIR writes all of them flat into DIR; --check only measures the files that are there, exit 1 on a FAIL):
  Assets/Game/Resources/Audio/Interaction/   hinge_open hinge_close locked_rattle slide_open slide_close auto_open auto_close drawer_open
                                             drawer_close light_switch pick_up put_back phone_raise phone_lower phone_tap     (mono)
  Assets/Game/Audio/Cafe/                    cafe_fridge cafe_air                                              (mono, seamless loops)
  Assets/Iwatsuki/Audio/Town/                town_crickets_night                                             (stereo, seamless loop)
                                             town_vending_hum town_ac_unit town_transformer_hum              (mono, seamless loops)

How the one-shots are made: nothing is a tone with an envelope. A sound is a chain of small CONTACTS (short force pulses, metal 0.15 ms ..
rubber 6 ms, with their little bounces) and of FRICTION (random micro-impacts whose rate and strength follow the speed of the moving part),
both played through the ringing of the part they touch: dozens of closely spaced modes with random strength. Their decay follows the loss
factor of the material (tau = 1 / (pi eta f): wood 0.035, sheet metal 0.012, small steel parts 0.02, plastic 0.06), so highs die first, as
in the real thing. The timing follows the animations (Interaction/*.cs, ease-out 1 - (1 - u)^2): hinged 0.6 s, sliding 0.5 s, drawer
0.35 s, automatic door 0.8 s; the latch / end stop sits where the leaf arrives. Cloth = band noise broken up by a fast random envelope
plus fibre crackle.

Levels: the interaction clips are authored AT their play level (AudioSource volume 1, 1 m away = min distance): M max (400 ms, BS.1770)
R_E + 5 .. + 8 LU for everything in the world, phone R_E + 2 .. + 4 (R_E = -31.1 LUFS); true peak <= -3 dBTP. Loops: cafe -24 LUFS-I (as FtfRoomHum), crickets -23 LUFS-I (as the cicada beds in the same folder), street machines -24.
"""
import argparse
import os
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ftf_synth as fs  # noqa: E402

am, FS, TAU = fs.am, fs.FS, fs.TAU
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
DIR_INTERACTION = "Assets/Game/Resources/Audio/Interaction"
DIR_CAFE = "Assets/Game/Audio/Cafe"
DIR_TOWN = "Assets/Iwatsuki/Audio/Town"
R_E = -31.1
TP_MAX = -3.0


# ---------------------------------------------------------------------------------------------- measuring
def m_max(x):
    """Largest momentary loudness (400 ms) of a one-shot, silence around it included."""
    pad = np.zeros(int(0.4 * FS))
    _, v = am.momentary(np.concatenate([pad, x, pad])[:, None], FS)
    return float(np.max(v[np.isfinite(v)]))


def tp(x):
    return float(am.true_peak_dbtp(fs.as2d(x), FS))


def at_level(x, target, tp_max=TP_MAX):
    """Gain to M max = target. A clip whose crest does not allow it stops the build: change the sound, not the limit."""
    y = x * 10 ** ((target - m_max(x)) / 20)
    if tp(y) > tp_max:
        raise SystemExit("M max %.1f gives %.1f dBTP > %.1f" % (target, tp(y), tp_max))
    return y


# ---------------------------------------------------------------------------------------------- material and contact
WOOD, SHEET, STEEL, PLASTIC, GLASS = 0.035, 0.012, 0.02, 0.06, 0.02


def body(rng, f0, f1, n, eta, tilt=-0.5, secs=0.5, tau_max=0.12):
    """Impulse response of a part: n modes spread evenly over f0..f1 (a plate has a constant mode density), random strength and sign."""
    t = np.arange(int(secs * FS)) / FS
    f = f0 + (f1 - f0) * (np.arange(n) + rng.random(n)) / n
    tau = np.minimum(tau_max, 1.0 / (np.pi * eta * f))
    a = (f / f0) ** tilt * np.exp(np.minimum(0.6, 0.25 + 0.35 * f / (4 * f0)) * rng.standard_normal(n)) * rng.choice([-1.0, 1.0], n)
    y = np.zeros(len(t))
    for fi, ti, ai in zip(f, tau, a):
        k = min(len(t), int(9 * ti * FS) + 1)
        y[:k] += ai * np.sin(TAU * fi * t[:k]) * np.exp(-t[:k] / ti)
    return y / np.sqrt(np.sum(y ** 2))


def pulse(ms):
    """Force of one contact: a half sine; the shorter, the brighter."""
    n = max(3, int(ms * 1e-3 * FS))
    p = np.sin(np.pi * np.arange(1, n + 1) / (n + 1))
    return p / np.sum(p)


def add(buf, x, at, gain=1.0):
    i = int(round(at * FS))
    m = min(len(x), len(buf) - i)
    if m > 0:
        buf[i:i + m] += gain * x[:m]


def strike(rng, ir, ms, bounces=2, gap=0.012, keep=0.35):
    """A contact with its quick, weaker and shorter-spaced bounces, heard through `ir`; peak 1."""
    exc = np.zeros(int((gap * (bounces + 1) * 1.5 + 0.02) * FS))
    at, g = 0.0, 1.0
    for _ in range(bounces + 1):
        add(exc, pulse(ms * rng.uniform(0.85, 1.2)), at, g)
        at += gap * rng.uniform(0.6, 1.25)
        gap *= 0.62
        g *= keep * rng.uniform(0.7, 1.3)
    y = signal.fftconvolve(exc, ir)
    return y / np.max(np.abs(y))


def friction(rng, speed, ir, rate, ms=0.25, spread=0.9):
    """Rolling / sliding: Poisson micro-impacts, `rate` per second at full speed, log-normal strength ~ speed, through `ir`."""
    n = len(speed)
    exc = np.zeros(n)
    hits = np.flatnonzero(rng.random(n) < np.clip(speed, 0, None) * rate / FS)
    exc[hits] = np.exp(spread * rng.standard_normal(len(hits))) * speed[hits] ** 1.2 * rng.choice([-1.0, 1.0], len(hits))
    return signal.fftconvolve(signal.fftconvolve(exc, pulse(ms)), ir)[:n]


def noise_band(rng, n, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], "bandpass", fs=FS, output="sos")
    y = signal.sosfiltfilt(sos, rng.standard_normal(n + 4800))[2400:2400 + n]
    return y / np.std(y)


def fast_env(rng, n, fc, depth=1.0):
    """A random, always positive envelope that moves with up to fc Hz (log-normal): what breaks a hiss up into a rustle."""
    return np.exp(depth * fs.lfo_noise(rng, n, fc) - 0.5 * depth ** 2)


def ease_speed(secs, n, lead=0.0):
    """Speed of a part that moves with the ease-out of InteractionUtil (1 -> 0 over secs), with a 15 ms start."""
    t = np.arange(n) / FS - lead
    v = np.where((t >= 0) & (t < secs), 1.0 - t / secs, 0.0)
    return v * np.clip(t / 0.015, 0, 1)


def cloth(rng, env, lo=900, hi=7500, crackle=500.0):
    """Fabric rubbing on fabric: noise in the cloth band, broken up at 15-70 Hz, plus single fibre crackles."""
    n = len(env)
    y = noise_band(rng, n, lo, hi, 1) * fast_env(rng, n, 24, 0.55) * fast_env(rng, n, 70, 0.45)
    y += 0.5 * noise_band(rng, n, 250, 900, 1) * fast_env(rng, n, 14, 0.7)
    ir = body(rng, 1200, 6500, 24, 0.12, -0.2, 0.01)
    c = friction(rng, env ** 0.7, ir, crackle, 0.12, 0.6)
    return (y + 0.7 * c / (np.std(c[env > 0.05]) + 1e-9)) * env


def bump(n, t0, t1, rise=0.35):
    """A smooth swell from t0 to t1 (s) with its top at the fraction `rise`."""
    u = np.clip((np.arange(n) / FS - t0) / (t1 - t0), 0, 1)
    u = np.where(u < rise, 0.5 * u / rise, 0.5 + 0.5 * (u - rise) / (1 - rise))
    return np.sin(np.pi * u) ** 1.5


def near_room(rng, x, secs=0.16, gain=0.16):
    """The nearest surfaces: a short, dark, dense tail baked into the file (no run-time reverb, CLAUDE.md audio rule 8)."""
    n = int(secs * FS)
    ir = rng.standard_normal(n) * np.exp(-6.9 * np.arange(n) / n)
    ir[:int(0.003 * FS)] = 0
    ir = signal.sosfilt(signal.butter(2, 3200, "lowpass", fs=FS, output="sos"), ir)
    ir *= gain / np.sqrt(np.sum(ir ** 2))
    return x + signal.fftconvolve(x, ir)[:len(x)]


def finish(rng, x, target, tail=0.08, room=0.16, tp_max=TP_MAX):
    x = near_room(rng, x, gain=room)
    x = signal.sosfiltfilt(signal.butter(2, 45, "highpass", fs=FS, output="sos"), x)
    x = fs.fade_head(fs.fade_tail(x, tail), 0.001)
    return at_level(x, target, tp_max)


def seconds(s):
    return np.zeros(int(round(s * FS)))


# ---------------------------------------------------------------------------------------------- hinged door
def door_parts(rng):
    """A light interior door: hollow panel, its frame, the steel latch, the lever handle."""
    return dict(panel=body(rng, 82, 2600, 115, WOOD, -0.36, 0.6, 0.042), frame=body(rng, 210, 3800, 85, 0.045, -0.30, 0.3, 0.035),
                latch=body(rng, 850, 9000, 46, STEEL * 1.4, -0.25, 0.12, 0.018), lever=body(rng, 420, 5200, 30, 0.03, -0.35, 0.2, 0.03))


def creak(rng, speed, ir, f_lo, f_hi):
    """Dry hinge: stick-slip. The pin sticks and lets go some 60-140 times a second, irregularly, and each slip kicks the panel."""
    n = len(speed)
    exc = np.zeros(n)
    i = 0.0
    wander = fs.lfo_noise(rng, n, 7)
    while i < n - 1:
        v = speed[int(i)]
        if v > 0.02:
            exc[int(i)] = v ** 0.6 * np.exp(0.45 * rng.standard_normal()) * (1.0 if wander[int(i)] > -0.35 else 0.12)
        f = (f_lo + (f_hi - f_lo) * v) * (1 + 0.10 * wander[int(i)])
        i += FS / f * (1 + 0.10 * rng.standard_normal())
    return signal.fftconvolve(signal.fftconvolve(exc, pulse(0.7)), ir)[:n]


def hinge_open():
    rng = fs.rng_for("hinge_open")
    x, p = seconds(0.95), door_parts(rng)
    n = len(x)
    add(x, strike(rng, p["lever"], 0.5, 2, 0.011), 0.004, 0.34)                    # the lever goes down
    add(x, strike(rng, p["latch"], 0.22, 1, 0.008), 0.050, 0.70)                    # the bolt leaves the strike plate
    add(x, strike(rng, p["panel"], 1.1, 1, 0.02), 0.058, 0.80)                     # the leaf comes free of the frame
    add(x, strike(rng, p["frame"], 0.6, 1, 0.014), 0.064, 0.55)
    v = ease_speed(0.58, n, 0.07)
    hinge = body(rng, 260, 3400, 46, 0.06, -0.35, 0.12, 0.02)
    c = creak(rng, v * bump(n, 0.09, 0.60, 0.3), hinge, 58, 132)
    x += 0.20 * c / np.max(np.abs(c))
    x += 0.022 * noise_band(rng, n, 160, 1100, 1) * v ** 1.5 * fast_env(rng, n, 12, 0.35)            # air and seals
    add(x, strike(rng, p["lever"], 0.6, 3, 0.017, 0.5), 0.245, 0.13)               # the lever springs back
    add(x, strike(rng, p["latch"], 0.35, 2, 0.013, 0.45), 0.252, 0.10)
    add(x, strike(rng, p["panel"], 2.5, 0), 0.63, 0.06)                            # the leaf settles on its hinges
    return finish(rng, x, R_E + 5.8, 0.12)


def hinge_close():
    rng = fs.rng_for("hinge_close")
    x, p = seconds(1.05), door_parts(rng)
    n = len(x)
    v = ease_speed(0.60, n)
    hinge = body(rng, 220, 2900, 46, 0.06, -0.4, 0.12, 0.02)
    c = creak(rng, v * bump(n, 0.0, 0.42, 0.25), hinge, 50, 104)
    x += 0.10 * c / np.max(np.abs(c))
    x += 0.020 * noise_band(rng, n, 140, 900, 1) * v * fast_env(rng, n, 12, 0.35)
    hit = 0.492                                                                     # 97 % of the way: the bolt meets the strike plate
    ride = np.zeros(n)
    ride[int((hit - 0.022) * FS):int(hit * FS)] = np.linspace(0.3, 1.0, int(hit * FS) - int((hit - 0.022) * FS))
    r = friction(rng, ride, p["latch"], 2600, 0.15)
    x += 0.10 * r / np.max(np.abs(r))
    add(x, strike(rng, p["panel"], 1.3, 1, 0.024, 0.3), hit, 1.0)                  # the leaf lands in the rebate
    add(x, strike(rng, p["frame"], 0.7, 2, 0.013), hit + 0.001, 0.75)
    add(x, strike(rng, p["latch"], 0.22, 2, 0.009, 0.4), hit + 0.019, 0.85)         # the bolt snaps home
    add(x, strike(rng, p["frame"], 0.8, 0), hit + 0.020, 0.20)
    add(x, strike(rng, p["lever"], 0.5, 3, 0.021, 0.5), hit + 0.062, 0.18)          # the loose lever answers
    return finish(rng, x, R_E + 7.8, 0.15)


def locked_rattle():
    rng = fs.rng_for("locked_rattle")
    x, p = seconds(0.62), door_parts(rng)
    add(x, strike(rng, p["lever"], 0.6, 2, 0.012), 0.003, 0.42)                     # the lever goes down and meets the lock
    add(x, strike(rng, p["latch"], 0.3, 1, 0.009), 0.026, 0.26)
    # the leaf shakes 1.2 degrees at 80 rad/s for 0.3 s (DoorHinged.Step): a knock at every turning point, weaker each time
    for at, g in ((0.052, 1.0), (0.093, 0.62), (0.131, 0.80), (0.171, 0.45), (0.212, 0.52), (0.250, 0.22)):
        at += 0.004 * rng.standard_normal()
        add(x, strike(rng, p["panel"], 1.3 * rng.uniform(0.7, 1.3), 0), at, 0.62 * g)
        add(x, strike(rng, p["frame"], 0.65 * rng.uniform(0.7, 1.3), 1, 0.009), at + 0.001, 0.62 * g)
        add(x, strike(rng, p["latch"], 0.35, 2, 0.007, 0.5), at + 0.003, 0.52 * g * rng.uniform(0.7, 1.2))
    add(x, strike(rng, p["lever"], 0.6, 3, 0.019, 0.5), 0.335, 0.24)                # let go
    return finish(rng, x, R_E + 7.3, 0.12)


# ---------------------------------------------------------------------------------------------- sliding door, automatic door
def rail_noise(rng, speed, rumble, wheel_hz=17.0, bright=0.30, grit=0.40):
    """Rollers in a rail: rough rumble through the leaf, once-per-turn unevenness of the wheels, a fine metal hiss, grit."""
    n = len(speed)
    ph = np.cumsum(speed) / FS * wheel_hz * TAU
    turn = 1 + 0.30 * np.sin(ph + 1.0) + 0.18 * np.sin(2.03 * ph) + 0.12 * np.sin(3.1 * ph + 2)
    leaf = friction(rng, speed * np.clip(turn, 0.1, None), rumble, 2400, 0.55, 0.7)
    hiss = noise_band(rng, n, 1700, 6800, 1) * speed ** 1.6 * fast_env(rng, n, 45, 0.4) * turn
    steel = body(rng, 900, 7000, 40, 0.05, -0.3, 0.06, 0.01)
    g = friction(rng, speed, steel, 260, 0.2, 1.1)
    w = speed > 0.05
    return leaf / np.std(leaf[w]) + bright * hiss / np.std(hiss[w]) + grit * g / np.std(g[w])


def slide_open():
    rng = fs.rng_for("slide_open")
    x = seconds(0.85)
    n = len(x)
    leaf, jamb = body(rng, 90, 2300, 95, 0.045, -0.42, 0.4, 0.045), body(rng, 230, 4200, 70, 0.045, -0.3, 0.25, 0.03)
    pull = body(rng, 600, 6500, 34, 0.035, -0.35, 0.12, 0.015)
    add(x, strike(rng, pull, 0.5, 2, 0.010), 0.002, 0.30)                           # fingers in the recessed pull
    add(x, strike(rng, leaf, 1.6, 1, 0.02), 0.012, 0.42)                            # the leaf breaks loose
    x += 0.075 * rail_noise(rng, ease_speed(0.50, n, 0.014), leaf)
    add(x, strike(rng, jamb, 1.0, 2, 0.022, 0.42), 0.455, 0.48)                     # soft arrival at the stop, a small rebound
    add(x, strike(rng, leaf, 1.9, 1, 0.026, 0.4), 0.456, 0.55)
    add(x, strike(rng, pull, 0.5, 3, 0.016, 0.5), 0.470, 0.07)
    return finish(rng, x, R_E + 6.3, 0.12)


def slide_close():
    rng = fs.rng_for("slide_close")
    x = seconds(0.90)
    n = len(x)
    leaf, jamb = body(rng, 90, 2300, 95, 0.045, -0.42, 0.4, 0.045), body(rng, 210, 4200, 70, 0.045, -0.3, 0.25, 0.032)
    hook = body(rng, 700, 7500, 38, 0.035, -0.3, 0.12, 0.015)
    add(x, strike(rng, leaf, 1.8, 0), 0.004, 0.30)
    x += 0.068 * rail_noise(rng, ease_speed(0.50, n, 0.004), leaf, 16.0)
    add(x, strike(rng, jamb, 0.75, 2, 0.017, 0.35), 0.452, 0.85)                     # edge against the jamb
    add(x, strike(rng, leaf, 1.5, 1, 0.024, 0.35), 0.453, 0.90)
    add(x, strike(rng, hook, 0.3, 2, 0.010, 0.4), 0.466, 0.42)                      # the catch
    add(x, strike(rng, jamb, 0.8, 1, 0.02, 0.4), 0.515, 0.14)
    return finish(rng, x, R_E + 7.0, 0.12)


def auto_run(rng, x, t0, secs, shape):
    """Belt drive of an automatic door: a small geared motor behind a cover. Rotor and gear lines wander and are smeared by the bearing
    noise, the belt slaps, the rollers run in the rail."""
    n = len(x)
    t = np.arange(n) / FS - t0
    u = np.clip(t / secs, 0, 1)
    v = np.where((t >= 0) & (u < 1), shape(u), 0.0)
    v = signal.sosfiltfilt(signal.butter(1, 14, "lowpass", fs=FS, output="sos"), v)
    ph = np.cumsum(v * (1 + 0.012 * fs.lfo_noise(rng, n, 9))) / FS
    cover = body(rng, 140, 2600, 60, 0.05, -0.4, 0.2, 0.03)
    motor = np.zeros(n)
    for ratio, a in ((46, 0.55), (92, 0.7), (138, 0.35), (231, 0.55), (312, 0.30), (462, 0.28), (655, 0.16), (1010, 0.10)):
        motor += a * np.sin(TAU * ratio * ph + 0.9 * fs.lfo_noise(rng, n, 38) + 6 * rng.random())
    brush = noise_band(rng, n, 500, 3800, 1) * (1 + 0.5 * np.sin(TAU * 92 * ph))
    motor = signal.fftconvolve((motor + 1.3 * brush) * v, cover)[:n]
    slap = friction(rng, v, cover, 38, 1.2, 0.5)
    leaf = body(rng, 105, 2100, 80, 0.045, -0.45, 0.35, 0.04)
    w = v > 0.05
    x += 0.030 * motor / np.std(motor[w]) + 0.012 * slap / np.std(slap[w]) + 0.030 * rail_noise(rng, v, leaf, 11.0, 0.34, 0.22)
    return leaf


def auto_open():
    rng = fs.rng_for("auto_open")
    x = seconds(1.30)
    relay = body(rng, 700, 5200, 30, 0.05, -0.3, 0.08, 0.008)
    add(x, strike(rng, relay, 0.4, 1, 0.006), 0.002, 0.15)                          # relay in the header box
    leaf = auto_run(rng, x, 0.045, 0.80, lambda u: np.clip(u / 0.09, 0, 1) * (1.0 - 0.45 * u))
    add(x, strike(rng, leaf, 3.2, 0), 0.050, 0.22)                                  # the seals part, the leaves start
    x += 0.020 * noise_band(rng, len(x), 250, 1600, 1) * bump(len(x), 0.03, 0.22, 0.25)
    add(x, strike(rng, leaf, 2.6, 1, 0.03, 0.35), 0.835, 0.30)                      # end buffers
    add(x, strike(rng, relay, 0.4, 0), 0.900, 0.08)
    return finish(rng, x, R_E + 5.2, 0.25)


def auto_close():
    rng = fs.rng_for("auto_close")
    x = seconds(1.40)
    n = len(x)
    relay = body(rng, 700, 5200, 30, 0.05, -0.3, 0.08, 0.008)
    add(x, strike(rng, relay, 0.4, 1, 0.006), 0.002, 0.13)
    leaf = auto_run(rng, x, 0.045, 0.80, lambda u: np.clip(u / 0.12, 0, 1) * np.where(u < 0.62, 0.92, 0.92 - 1.5 * (u - 0.62)))
    glass = body(rng, 190, 2300, 34, GLASS * 1.6, -0.5, 0.35, 0.05)
    add(x, strike(rng, leaf, 2.8, 1, 0.028, 0.3), 0.842, 0.42)                      # rubber edges meet
    add(x, strike(rng, glass, 1.3, 1, 0.02, 0.3), 0.844, 0.20)                      # the panes answer
    x += 0.030 * noise_band(rng, n, 200, 1300, 1) * bump(n, 0.80, 0.98, 0.3)        # air pressed out of the gap
    add(x, strike(rng, relay, 0.4, 0), 0.93, 0.08)
    return finish(rng, x, R_E + 5.6, 0.25)


# ---------------------------------------------------------------------------------------------- drawer
def contents(rng, x, times, gain):
    """Small loose things in the drawer: thin, short, each one different."""
    for at in times:
        ir = body(rng, rng.uniform(1300, 2600), rng.uniform(6000, 9500), 18, rng.uniform(0.015, 0.05), -0.2, 0.08, 0.012)
        add(x, strike(rng, ir, rng.uniform(0.15, 0.4), 1, 0.008), at, gain * np.exp(0.5 * rng.standard_normal()))


def drawer_run(rng, x, lead, box):
    n = len(x)
    v = ease_speed(0.34, n, lead)
    runner = body(rng, 500, 5200, 50, 0.04, -0.35, 0.08, 0.014)
    a, b = friction(rng, v, box, 1900, 0.5, 0.7), friction(rng, v, runner, 1300, 0.2, 0.8)
    w = v > 0.05
    x += 0.052 * a / np.std(a[w]) + 0.026 * b / np.std(b[w])
    x += 0.010 * noise_band(rng, n, 2200, 7500, 1) * v ** 1.4 * fast_env(rng, n, 50, 0.45)


def drawer_open():
    rng = fs.rng_for("drawer_open")
    x = seconds(0.62)
    box, grip = body(rng, 140, 3000, 80, 0.045, -0.42, 0.3, 0.038), body(rng, 500, 5200, 30, 0.035, -0.35, 0.1, 0.014)
    add(x, strike(rng, grip, 0.5, 1, 0.010), 0.002, 0.24)
    add(x, strike(rng, box, 1.8, 1, 0.015), 0.010, 0.42)
    drawer_run(rng, x, 0.010, box)
    contents(rng, x, (0.03, 0.055, 0.30, 0.318, 0.345), 0.045)
    add(x, strike(rng, box, 0.7, 2, 0.017, 0.4), 0.303, 0.62)                       # the runners reach their stop
    add(x, strike(rng, grip, 0.4, 2, 0.012, 0.45), 0.305, 0.26)
    return finish(rng, x, R_E + 5.6, 0.10)


def drawer_close():
    rng = fs.rng_for("drawer_close")
    x = seconds(0.70)
    box, case = body(rng, 140, 3000, 80, 0.045, -0.42, 0.3, 0.038), body(rng, 95, 2100, 75, 0.045, -0.5, 0.35, 0.045)
    drawer_run(rng, x, 0.002, box)
    contents(rng, x, (0.02, 0.29, 0.306, 0.33, 0.352), 0.05)
    add(x, strike(rng, box, 0.65, 2, 0.015, 0.35), 0.296, 0.90)                      # the front lands on the case
    add(x, strike(rng, case, 1.3, 1, 0.02, 0.3), 0.297, 0.70)
    return finish(rng, x, R_E + 6.6, 0.12)


# ---------------------------------------------------------------------------------------------- switch, pickup, phone
def light_switch():
    rng = fs.rng_for("light_switch")
    x = seconds(0.32)
    rocker, plate = body(rng, 1100, 8600, 56, PLASTIC, -0.2, 0.06, 0.006), body(rng, 260, 2600, 46, 0.09, -0.35, 0.12, 0.011)
    add(x, strike(rng, plate, 1.6, 0), 0.002, 0.34)                                 # the finger arrives
    add(x, strike(rng, rocker, 0.5, 0), 0.003, 0.10)
    add(x, strike(rng, rocker, 0.22, 2, 0.0034, 0.45), 0.027, 0.95)                 # the spring snaps over, the contacts chatter
    add(x, strike(rng, plate, 0.6, 1, 0.006), 0.028, 0.80)
    add(x, strike(rng, plate, 1.6, 0), 0.093, 0.10)                                 # the finger leaves
    return finish(rng, x, R_E + 5.0, 0.10, 0.12)


def pick_up():
    rng = fs.rng_for("pick_up")
    x = seconds(0.52)
    n = len(x)
    top, thing = body(rng, 160, 2300, 56, 0.07, -0.5, 0.2, 0.025), body(rng, 650, 5200, 30, 0.07, -0.4, 0.08, 0.008)
    for at, g in ((0.004, 0.42), (0.031, 0.26)):                                    # fingertips
        add(x, strike(rng, top, 2.6, 0), at, g)
        add(x, strike(rng, thing, 1.1, 0), at + 0.002, 0.30 * g)
    v = bump(n, 0.045, 0.16, 0.4)                                                   # a short scrape as it leaves the surface
    s = friction(rng, v, body(rng, 300, 3600, 44, 0.09, -0.5, 0.06, 0.01), 1500, 0.35, 0.8)
    x += 0.050 * s / np.std(s[v > 0.05])
    add(x, strike(rng, top, 2.4, 1, 0.012, 0.4), 0.128, 0.30)                       # its last edge lets go
    add(x, strike(rng, thing, 0.7, 1, 0.009, 0.4), 0.129, 0.10)
    x += 0.050 * cloth(rng, bump(n, 0.10, 0.46, 0.35), 700, 6000)                   # sleeve, pocket
    return finish(rng, x, R_E + 5.0, 0.10, 0.10)


def put_back():
    rng = fs.rng_for("put_back")
    x = seconds(0.52)
    n = len(x)
    top, thing = body(rng, 150, 2600, 64, 0.055, -0.45, 0.25, 0.028), body(rng, 650, 5200, 30, 0.07, -0.4, 0.08, 0.008)
    x += 0.032 * cloth(rng, bump(n, 0.0, 0.24, 0.45), 700, 5500)
    for at, g, ms in ((0.195, 0.55, 1.0), (0.228, 1.0, 1.3), (0.262, 0.22, 2.0)):   # one edge, then flat, then still
        add(x, strike(rng, top, ms, 0), at, 0.7 * g)
        add(x, strike(rng, thing, 0.6, 0), at + 0.001, 0.36 * g)
    v = bump(n, 0.24, 0.33, 0.3)
    s = friction(rng, v, body(rng, 300, 3000, 40, 0.09, -0.5, 0.06, 0.01), 1100, 0.4, 0.8)
    x += 0.028 * s / np.std(s[v > 0.05])
    return finish(rng, x, R_E + 5.3, 0.12, 0.10)


def phone_raise():
    rng = fs.rng_for("phone_raise")
    x = seconds(0.42)
    n = len(x)
    x += 0.10 * cloth(rng, bump(n, 0.0, 0.24, 0.55), 900, 6500)                     # out of the pocket
    x += 0.035 * cloth(rng, bump(n, 0.16, 0.38, 0.3), 1500, 8000, 250)              # the sleeve follows
    grip = body(rng, 240, 2400, 36, 0.10, -0.6, 0.08, 0.012)
    add(x, strike(rng, grip, 2.2, 1, 0.02, 0.4), 0.205, 0.26)                       # it settles in the hand
    return finish(rng, x, R_E + 2.8, 0.08, 0.05)


def phone_lower():
    rng = fs.rng_for("phone_lower")
    x = seconds(0.40)
    n = len(x)
    x += 0.10 * cloth(rng, bump(n, 0.0, 0.26, 0.4), 600, 4200)                      # back into the pocket: duller
    pocket = body(rng, 130, 1500, 40, 0.13, -0.6, 0.12, 0.018)
    add(x, strike(rng, pocket, 3.5, 1, 0.03, 0.3), 0.190, 0.36)
    return finish(rng, x, R_E + 2.3, 0.08, 0.05)


def phone_tap():
    rng = fs.rng_for("phone_tap")
    x = seconds(0.14)
    pad, pane = body(rng, 190, 2600, 52, 0.11, -0.4, 0.06, 0.010), body(rng, 1300, 6000, 34, 0.08, -0.3, 0.03, 0.004)
    add(x, strike(rng, pad, 1.7, 0), 0.002, 1.0)                                    # a fingertip, not a click
    add(x, strike(rng, pane, 0.4, 0), 0.0022, 0.34)
    add(x, strike(rng, pad, 4.0, 0), 0.058, 0.13)
    return finish(rng, x, R_E + 2.0, 0.05, 0.04)


# ---------------------------------------------------------------------------------------------- cafe room (loops)
def cafe_fridge():
    """Under-counter fridge, 50 Hz mains: the 2-pole compressor slips (48.7 Hz), so its lines beat slowly against the mains hum; the steel
    case, the small condenser fan and some refrigerant in the pipe."""
    dur, rng = 24, fs.rng_for("cafe_fridge")
    n = dur * FS
    x = np.zeros(n)
    for f, a in ((100, 0.62), (200, 0.34), (300, 0.30), (400, 0.10), (500, 0.08), (600, 0.05)):
        x += a * fs.tone_cyc(n, f * dur, rng.random())
    for k, a in ((1, 0.18), (2, 0.20), (3, 0.24), (4, 0.16), (5, 0.12), (6, 0.12), (7, 0.07), (9, 0.05)):
        c = fs.freq_to_cycles(48.71 * k, dur)
        x += a * (1 + 0.14 * fs.lfo_noise(rng, n, 0.7)) * fs.tone_cyc(n, c, rng.random())
    case = body(rng, 90, 1500, 46, SHEET, -0.5, 0.5, 0.10)                          # rattling and airflow through the sheet metal
    rough = fs.circ_filter(rng, n, lambda f: fs.hp(f, 90, 2) * fs.lp(f, 1100, 3))
    h = np.zeros(n)
    h[:len(case)] = case
    rough = np.fft.irfft(np.fft.rfft(rough) * np.fft.rfft(h), n)
    x += 0.36 * rough / np.std(rough) * (1 + 0.10 * fs.lfo_noise(rng, n, 1.2))
    fan = fs.circ_filter(rng, n, lambda f: fs.hp(f, 260, 1) * fs.lp(f, 1900, 2) * (1 + 1.4 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 640) / 0.35) ** 2)))
    x += 0.30 * fan * (1 + 0.06 * fs.tone_cyc(n, 27 * dur, 0.1))
    pipe = fs.circ_filter(rng, n, lambda f: fs.hp(f, 420, 2) * fs.lp(f, 1500, 2)) * np.clip(fs.lfo_noise(rng, n, 9), 0, None) ** 2
    x += 0.045 * pipe * np.clip(fs.lfo_noise(rng, n, 0.35), 0, None)
    return fs.normalise_lufs(fs.best_rotation(x), -24.0, TP_MAX)


def cafe_air():
    """Ceiling cassette air conditioner: air through louvres (broad, no whistle), the fan's slow unevenness, a little hum behind the grille."""
    dur, rng = 24, fs.rng_for("cafe_air")
    n = dur * FS

    def shape(f):
        g = np.maximum(f, 1.0)
        hump = 1 + 0.9 * np.exp(-0.5 * (np.log2(g / 310) / 0.55) ** 2) + 0.5 * np.exp(-0.5 * (np.log2(g / 1250) / 0.45) ** 2)
        return fs.hp(f, 70, 2) * fs.lp(f, 900, 1) * fs.lp(f, 5200, 2) * hump
    x = fs.circ_filter(rng, n, shape) * (1 + 0.07 * fs.lfo_noise(rng, n, 0.5) + 0.05 * fs.lfo_noise(rng, n, 5))
    x += 0.16 * fs.circ_filter(rng, n, lambda f: fs.hp(f, 1800, 2) * fs.lp(f, 6500, 2)) * (1 + 0.25 * fs.lfo_noise(rng, n, 3))
    for f, a in ((100, 0.10), (23.5, 0.03), (141, 0.05), (282, 0.03)):
        x += a * (1 + 0.3 * fs.lfo_noise(rng, n, 0.6)) * fs.tone_cyc(n, fs.freq_to_cycles(f, dur), rng.random())
    return fs.normalise_lufs(fs.best_rotation(x), -24.0, TP_MAX)


# ---------------------------------------------------------------------------------------------- night crickets (loop)
def cadd(buf, x, i):
    """Adds x into the circular buffer at sample i."""
    k = (i + np.arange(len(x))) % len(buf)
    np.add.at(buf, k, x)


def syllable(rng, f, ms):
    """One closing stroke of the wings: a carrier that falls a little, quick swell, slower fade."""
    m = int(ms * 1e-3 * FS)
    u = np.arange(m) / m
    env = np.sin(np.pi * u ** 0.7) ** 1.4
    ph = TAU * f * (np.arange(m) / FS) * (1.0 - 0.012 * u)
    return env * (np.sin(ph) + 0.05 * np.sin(2 * ph + 1.0))


def emma(rng, n, f):
    """Emma field cricket (enma-korogi) song: "koro-koro-koro riii": some paired soft syllables, then a denser run, a short breath."""
    y = np.zeros(n)
    i = int(rng.integers(n))
    end = i + n
    rate = rng.uniform(0.94, 1.06)
    while True:
        parts = [(0.052, 24, 0.55 + 0.05 * k) for k in range(2 * int(rng.integers(3, 6)))] + [(0.036, 27, 0.9)] * int(rng.integers(9, 16))
        length = int(FS * (sum(p[0] for p in parts) / rate + 0.35))
        if i + length > end:
            break
        t = i
        for k, (gap, ms, g) in enumerate(parts):
            cadd(y, g * rng.uniform(0.85, 1.1) * syllable(rng, f * (1 + 0.004 * rng.standard_normal()), ms), t % n)
            t += int(FS * (gap + (0.030 if gap > 0.05 and k % 2 else 0.0)) / rate * (1 + 0.03 * rng.standard_normal()))
        i = t + int(FS * rng.uniform(0.12, 0.5))
    return y


def trill(rng, n, f, rate, ms, run):
    """A steady small singer (tsuzuresase-korogi / kusa-hibari kind): even syllables, tiny breaths."""
    y = np.zeros(n)
    count = int(round(n / FS * rate))
    start = rng.integers(n)
    breath = fs.lfo_noise(rng, n, 0.5)
    for k in range(count):
        i = int(start + (k + 0.05 * rng.standard_normal()) * n / count)
        g = (1.0 if run <= 1 or k % run else 0.25) * (0.85 + 0.12 * breath[i % n])
        cadd(y, g * syllable(rng, f * (1 + 0.003 * rng.standard_normal()), ms), i % n)
    return y


def through_garden(rng, y, far):
    """Leaves, walls and ground between the singer and the ear: many short paths, different for each ear; air takes the highs."""
    m = int((0.03 + 0.05 * far) * FS)
    out = []
    for _ in range(2):
        ir = np.zeros(m)
        ir[0] = 1.0 - 0.75 * far
        k = rng.integers(1, m, 60)
        ir[k] += rng.standard_normal(60) * np.exp(-3.5 * k / m) * (0.10 + 0.30 * far)
        h = np.zeros(len(y))
        h[:m] = ir / np.sqrt(np.sum(ir ** 2))
        f = np.fft.rfftfreq(len(y), 1 / FS)
        out.append(np.fft.irfft(np.fft.rfft(y) * np.fft.rfft(h) * fs.lp(f, 9000 - 4200 * far, 2), len(y)))
    return out


def town_crickets_night():
    """Mid-August night, 48 s loop: many crickets in gardens and verges all around, none near. An even bed: no singer stands out."""
    dur, rng = 48, fs.rng_for("town_crickets_night")
    n = dur * FS
    out = np.zeros((n, 2))
    singers = []
    for k in range(18):                                                             # six in the next gardens, twelve further off
        far = rng.uniform(0.30, 0.42) if k % 3 == 0 else rng.uniform(0.6, 1.0)
        f = 4180 * 2 ** (-0.14 + 0.28 * ((k * 7) % 18 + rng.random()) / 18)         # every pitch taken once, so no note stands out
        singers.append((emma(rng, n, f), far))
    for k in range(8):
        singers.append((0.7 * trill(rng, n, 5000 * 2 ** rng.uniform(-0.09, 0.11), rng.uniform(8.5, 11.5), 38, 4), rng.uniform(0.5, 1.0)))
    for k in range(4):
        singers.append((0.16 * trill(rng, n, 7200 * 2 ** rng.uniform(-0.10, 0.09), rng.uniform(22, 27), 24, 1), rng.uniform(0.4, 0.9)))
    for k, (y, far) in enumerate(singers):
        th = (np.clip(-0.9 + 1.8 * ((k * 0.618) % 1.0), -0.9, 0.9) + 1) * np.pi / 4    # spread evenly over the width (golden steps)
        g = 0.40 / (0.15 + far)
        l, r = through_garden(rng, y, far)
        out[:, 0] += g * np.cos(th) * l
        out[:, 1] += g * np.sin(th) * r
    # the far field: too many to tell apart, a soft band of sound around their pitch, moving a little
    for c in range(2):
        far = fs.circ_filter(rng, n, lambda f: np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 4300) / 0.16) ** 2) + 0.35 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 5300) / 0.14) ** 2))
        grass = fs.circ_filter(rng, n, lambda f: fs.hp(f, 1500, 1) * fs.lp(f, 6000, 1))
        s = np.std(out[:, c])
        out[:, c] += s * (0.36 * far * (1 + 0.10 * fs.lfo_noise(rng, n, 0.8)) + 0.06 * grass)
    # hold the bed even: divide by its own slow envelope (circular, half of the deviation in dB)
    e = np.sqrt(np.maximum(1e-12, np.fft.irfft(np.fft.rfft(np.sum(out ** 2, 1)) * fs.lp(np.fft.rfftfreq(n, 1 / FS), 1.2, 1), n)))
    out *= ((np.mean(e) / e) ** 0.5)[:, None]
    return fs.normalise_lufs(fs.best_rotation(out), -23.0, TP_MAX)


# ---------------------------------------------------------------------------------------------- street machines (loops, 50 Hz mains)
def through_case(x, case):
    """Circular convolution with the ringing of a sheet-metal case: the loop stays seamless."""
    h = np.zeros(len(x))
    h[:len(case)] = case
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(h), len(x))


def gate_curve(n, on, off, rise, fall):
    """1 from `on` to `off` seconds, 0 for the rest of the loop, with rounded ends."""
    t = np.arange(n) / FS
    u = np.clip((t - on) / rise, 0, 1) * np.clip((off + fall - t) / fall, 0, 1)
    return 0.5 - 0.5 * np.cos(np.pi * u)


def town_vending_hum():
    """A drinks machine at the kerb, 60 s: the ballasts and power supplies of the lit front buzz all the time (100 Hz and its overtones), the
    small evaporator fan runs, and behind the door the compressor works for 38 s, shudders to a stop and starts again."""
    dur, rng = 60, fs.rng_for("town_vending_hum")
    n = dur * FS
    case = body(rng, 80, 1700, 52, SHEET, -0.5, 0.5, 0.09)
    front = np.zeros(n)
    for f, a in ((100, 0.40), (200, 0.30), (300, 0.22), (400, 0.20), (500, 0.10), (600, 0.11), (800, 0.06), (1000, 0.045), (1200, 0.03), (1600, 0.018)):
        front += a * (1 + 0.05 * fs.lfo_noise(rng, n, 0.4)) * fs.tone_cyc(n, f * dur, rng.random())
    fan = fs.circ_filter(rng, n, lambda f: fs.hp(f, 220, 1) * fs.lp(f, 2100, 2) * (1 + 1.2 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 720) / 0.3) ** 2)))
    on = gate_curve(n, 6.0, 44.0, 0.25, 0.55)
    # the rotor slips behind the mains and is slower for the first moments: its lines beat with the hum of the front
    turn = 48.6 * (1 - 0.10 * np.exp(-np.maximum(0, np.arange(n) / FS - 6.0) / 0.35))
    ph = TAU * np.cumsum(turn) / FS
    comp = np.zeros(n)
    for k, a in ((1, 0.30), (2, 0.42), (3, 0.36), (4, 0.24), (5, 0.16), (6, 0.15), (8, 0.08), (10, 0.05)):
        comp += a * (1 + 0.12 * fs.lfo_noise(rng, n, 0.9)) * np.sin(k * ph + TAU * rng.random())
    rough = fs.circ_filter(rng, n, lambda f: fs.hp(f, 80, 2) * fs.lp(f, 900, 3))
    x = 0.8 * front + 0.26 * fan / np.std(fan) + 0.55 * through_case(rough, case) / np.std(through_case(rough, case)) * (0.35 + 0.65 * on) + 0.95 * comp * on
    for at, g in ((6.0, 0.9), (44.3, 1.3), (44.42, 0.8), (44.55, 0.5)):               # relay and kick at the start; it rocks on its springs at the end
        cadd(x, g * strike(rng, case, 5.0, 1, 0.03, 0.4), int(at * FS))
    return fs.normalise_lufs(fs.best_rotation(x), -24.0, TP_MAX)


def town_ac_unit():
    """The outdoor unit of a split air conditioner, 30 s: three blades turning slowly behind a grille, a rotary compressor under it, a panel
    that is not screwed on tightly."""
    dur, rng = 30, fs.rng_for("town_ac_unit")
    n = dur * FS
    blades = fs.tone_cyc(n, fs.freq_to_cycles(41.4, dur), 0.2)
    air = fs.circ_filter(rng, n, lambda f: fs.hp(f, 60, 1) * fs.lp(f, 480, 1) * fs.lp(f, 3600, 2))
    x = 0.85 * air / np.std(air) * (1 + 0.16 * blades + 0.07 * fs.lfo_noise(rng, n, 0.8))
    for f, a in ((41.4, 0.16), (82.8, 0.12), (124.2, 0.07), (57.3, 0.20), (114.6, 0.26), (171.9, 0.14), (229.2, 0.10), (343.8, 0.06), (100, 0.10), (200, 0.06)):
        x += a * (1 + 0.15 * fs.lfo_noise(rng, n, 0.6)) * fs.tone_cyc(n, fs.freq_to_cycles(f, dur), rng.random())
    case = body(rng, 110, 1900, 40, SHEET, -0.5, 0.4, 0.06)
    buzz = fs.circ_filter(rng, n, lambda f: fs.hp(f, 180, 2) * fs.lp(f, 1500, 2)) * np.clip(fs.tone_cyc(n, fs.freq_to_cycles(57.3, dur), 0.4), 0, None) ** 4
    buzz = through_case(buzz, case)
    x += 0.22 * buzz / np.std(buzz) * np.clip(0.5 + 0.9 * fs.lfo_noise(rng, n, 0.25), 0, 1.4)
    return fs.normalise_lufs(fs.best_rotation(x), -24.0, TP_MAX)


def town_transformer_hum():
    """The grey can on the pole, 20 s: the core hums at twice the mains frequency, the tank gives the overtones a hollow ring; it breathes a
    little with the load and is otherwise the steadiest sound of the street."""
    dur, rng = 20, fs.rng_for("town_transformer_hum")
    n = dur * FS
    x = np.zeros(n)
    for f, a in ((100, 0.70), (200, 0.52), (300, 0.40), (400, 0.24), (500, 0.13), (600, 0.13), (700, 0.05), (900, 0.035)):
        x += a * (1 + 0.10 * fs.lfo_noise(rng, n, 0.3)) * fs.tone_cyc(n, f * dur, rng.random())
    tank = body(rng, 140, 1300, 26, 0.02, -0.5, 0.4, 0.08)
    rough = through_case(fs.circ_filter(rng, n, lambda f: fs.hp(f, 90, 2) * fs.lp(f, 1200, 2)) * (0.5 + 0.5 * fs.tone_cyc(n, 100 * dur, 0.0)) ** 3, tank)
    return fs.normalise_lufs(fs.best_rotation(x + 0.16 * rough / np.std(rough)), -24.0, TP_MAX)


# ---------------------------------------------------------------------------------------------- build and check
CLIPS = {
    DIR_INTERACTION: (hinge_open, hinge_close, locked_rattle, slide_open, slide_close, auto_open, auto_close, drawer_open, drawer_close,
                      light_switch, pick_up, put_back, phone_raise, phone_lower, phone_tap),
    DIR_CAFE: (cafe_fridge, cafe_air),
    DIR_TOWN: (town_crickets_night, town_vending_hum, town_ac_unit, town_transformer_hum),
}
LOOPS = {"town_crickets_night": (2, -23.0, 40)}                                   # channels, LUFS-I, least seconds; the others (1, -24, 20)


# M max relative to R_E (LU) of the interaction clips as committed: what the player hears at 1 m with volume 1
WINDOW = {"phone_raise": (2, 4), "phone_lower": (2, 4), "phone_tap": (2, 4)}      # the others (5, 8)
# where the leaf arrives (s from the start of the animation, +-40 ms): the loudest 10 ms have to be there
LANDS = {"hinge_close": 0.50, "slide_close": 0.46, "auto_close": 0.845, "drawer_close": 0.30}


def loudest(x):
    k = len(x) // 480
    return float(np.argmax(np.sum(x[:k * 480].reshape(k, 480) ** 2, 1))) * 0.01


def tone_share(x):
    """Share of the energy in the strongest semitone band: about 1 for a beep, under 0.3 for wood, metal parts, rollers and cloth."""
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / FS)
    lo = 60 * 2 ** (np.arange(96) / 12)
    c = np.concatenate([[0.0], np.cumsum(p)])
    i, j = np.searchsorted(f, lo), np.searchsorted(f, lo * 2 ** (1 / 12))
    return float(np.max(c[j] - c[i]) / np.sum(p))


def check(out):
    """Measures the files that are there. One PASS / FAIL line per clip."""
    import soundfile as sf
    bad = 0
    for folder, makers in CLIPS.items():
        for f in makers:
            name, notes, err = f.__name__, [], []
            path = os.path.join(out or os.path.join(REPO, folder), name + ".wav")
            if not os.path.isfile(path) or os.path.getsize(path) < 1000:
                print("FAIL %-22s missing (or an LFS pointer): %s" % (name, path))
                bad += 1
                continue
            x, rate = sf.read(path, always_2d=True)
            want, loud, least = LOOPS.get(name, (1, -24.0, 20))
            if rate != FS or x.shape[1] != want:
                err.append("%d Hz / %d ch" % (rate, x.shape[1]))
            peak = tp(x)
            notes.append("%.2f s" % (len(x) / FS))
            notes.append("TP %.1f" % peak)
            if peak > TP_MAX + 0.05:
                err.append("true peak")
            if folder == DIR_INTERACTION:
                y = x[:, 0]
                lu, (lo, hi) = m_max(y) - R_E, WINDOW.get(name, (5, 8))
                notes += ["R_E %+.1f" % lu, "semitone share %.2f" % tone_share(y)]
                if not lo - 0.05 <= lu <= hi + 0.05:
                    err.append("level not in %g..%g" % (lo, hi))
                if tone_share(y) > 0.30:
                    err.append("sounds like a tone")
                if abs(y[0]) > 1e-3 or abs(y[-1]) > 1e-3 or abs(np.mean(y)) > 1e-3:
                    err.append("click at an end / DC")
                if name in LANDS and abs(loudest(y) - LANDS[name]) > 0.04:
                    err.append("lands at %.2f s, not %.2f" % (loudest(y), LANDS[name]))
            else:
                lufs, target = fs.lufs_i(x), loud
                seam = am.loop_seam(x, FS)
                _, v = am.momentary(x, FS)
                v = v[np.isfinite(v)]
                even = float(np.max(v) - np.median(v))
                notes += ["%.1f LUFS-I" % lufs, "loudest 0.4 s %+.1f LU over the median" % even]
                if abs(lufs - target) > 0.3:
                    err.append("not %.0f LUFS-I" % target)
                if len(x) < least * FS or not seam["seamless"]:
                    err.append("too short or a seam: %s" % seam)
                if even > 2.5:
                    err.append("something stands out of the bed")
            print("%s %-22s %s%s" % ("FAIL" if err else "PASS", name, ", ".join(notes), "  <- " + "; ".join(err) if err else ""))
            bad += bool(err)
    print("game_foley: %s" % ("%d FAIL" % bad if bad else "ALL PASS"))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check(a.out)
    only = set(s for s in a.only.split(",") if s)
    for folder, makers in CLIPS.items():
        for f in makers:
            if only and f.__name__ not in only:
                continue
            fs.write(a.out or os.path.join(REPO, folder), f.__name__, f())
    return 0


if __name__ == "__main__":
    sys.exit(main())
