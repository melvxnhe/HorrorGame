"""transit_audio.py - taxi and community-bus sounds (Design/Transit/BUILD_PROMPT.md section 13), own synthesis, deterministic.

Writes Assets/Iwatsuki/Audio/Transit/ (48 kHz / 24-bit WAV; mono = 3D source on the vehicle, stereo = 2D cabin bed only).
No samples, no recordings, no ElevenLabs: every sound below is built from seeded noise, sines and damped resonances here. The two
chimes and the beeps are our own generic intervals (no operator's chime is copied); no voices.

Loops are periodic by construction: every noise layer is made and filtered circularly (FFT), every tone has a whole number of
cycles over the loop, every pitch wander has zero mean, every pulse train has a whole number of pulses (wrapped), so sample N-1
runs into sample 0 with no crossfade and no seam. Each loop is then DC-filtered circularly and rotated to the start whose first and
last 50 ms match best (best_rotation), so the loop_seam heuristic does not misread slow engine pulses. The two relay loops are one
period long with silent ends. One-shots start at zero (2-5 ms fade in) and end at zero (fade out).
Character is baked in (no run-time reverb / EQ, CLAUDE.md audio rule 8): outside sounds lose the top end (air), cabin sounds get a
short seeded cabin reflection, chimes and beeps go through a small loudspeaker band-pass.

Levels (the clip level; the play gain lives in the runtime and is calibrated by the lead on a render):
  LOOP  -22 LUFS-I (as Tools/town_life/traffic_audio.py and Tools/bike_audio), quiet loops lower as noted;
  sustained one-shots (pull-away) in LUFS so they join the loops; short one-shots by sample peak (-4 dBFS transients, -6 dBFS tonal
  beeps / chimes / relay clicks); every clip true peak <= -1.5 dBTP (the project limit is -1.0).
Intended in-game levels relative to the evening town bed R_E (-31.1 LUFS ST p50, CLAUDE.md audio key numbers) are estimates for the
lead's first calibration, not measurements:

 clip                 kind     len    ch  seed  level in file  intended in game             purpose
 Taxi_Idle_Loop       loop     8.0 s  1   1101  -30 LUFS-I     R_E-8 at 3 m outside; R_E-4  hybrid at rest, engine off: AC fan, faint
                                                               in the cabin                 inverter whine, 100 Hz hum, near silence
 Taxi_Drive_Loop      loop    10.0 s  2   1201  -22 LUFS-I     cabin bed at 40 km/h R_E+6   rear seat while driving: road rumble, tyre
                                                               (runtime pitches by speed)   roar, e-motor whine, two road joints
 Taxi_Engine_Loop     loop     6.0 s  1   1301  -22 LUFS-I     R_E at 5 m; +2 LU over the   the 1.5 L petrol engine when it cuts in,
                                                               drive bed in the cabin       1300 rpm (43.3 Hz firing), a little muffled
 Taxi_Door_Motor      shot     2.6 s  1   1401  peak -4 dBFS   R_E+6 at 1.5 m               power sliding rear door opening run: lock
                                                                                            release, motor, rail, end stop
 Taxi_Door_Close      shot     3.2 s  1   1501  peak -4 dBFS   R_E+8 at 1.5 m               motor run, latch thunk, cinch motor, click
 Taxi_Meter_Beep      shot     0.15 s 1   1601  peak -6 dBFS   R_E+4 in the cabin           2.6 kHz piezo tick when the fare steps up
 Taxi_Meter_Start     shot     0.8 s  1   1701  peak -6 dBFS   R_E+6 in the cabin           meter started: rising C6-E6-G6 piezo notes
 Taxi_Indicator       loop     0.75 s 1   1801  peak -6 dBFS   R_E in the cabin; R_E-6 at   relay tick (0.002 s) and tock (0.377 s),
                      (period)                                 3 m outside                  one 0.75 s cycle, loop it while signalling
 Taxi_Belt_Click      shot     0.5 s  1   1901  peak -4 dBFS   R_E+6 (at the seat)          tongue slides in, latch double click
 Taxi_Pay_Beep        shot     0.45 s 1   2001  peak -6 dBFS   R_E+8 (terminal at arm's     card terminal accept: B6 then E7 beep
                                                               length)
 Taxi_AC_Loop         loop    10.0 s  2   2101  -26 LUFS-I     R_E-4 in the cabin           air from the vents: blower and airflow
 Bus_Idle_Loop        loop     8.0 s  1   3101  -22 LUFS-I     R_E+4 at 5 m outside; R_E+6  4-cyl diesel idle 660 rpm (22 Hz firing),
                                                               inside (one clip for both)   knock, panel rattle, glass buzz, fan
 Bus_Drive_Loop       loop     8.0 s  1   3201  -22 LUFS-I     inside R_E+10; passing at    pulling / cruising at 1500 rpm: diesel,
                                                               8 m R_E+8 (runtime pitches)  turbo whistle, gear whine, road, rattles
 Bus_PullAway         shot     4.0 s  1   3301  -21 LUFS-I     like Bus_Drive_Loop +2 LU    rev from idle (22 Hz) to 1740 rpm, turbo
                                                               (crossfade idle > this >     spooling, throttle lift at 3.3 s
                                                               drive loop)
 Bus_AirBrake         shot     1.4 s  1   3401  peak -4 dBFS   R_E+14 at 5 m (loud, short)  valve click and the release "pssh"
 Bus_Kneel            shot     3.0 s  1   3501  peak -4 dBFS   R_E+8 at the door            solenoid, air suspension lowering hiss,
                                                                                            body settling, valve close
 Bus_Door_Open        shot     2.2 s  1   3601  peak -4 dBFS   R_E+8 at the door / inside   valve, short hiss, door travel, rubber stop
 Bus_Door_Close       shot     2.4 s  1   3701  peak -4 dBFS   R_E+8 at the door / inside   valve, hiss, travel, closing thump, latch
 Bus_Door_Chime       shot     1.3 s  1   3801  peak -6 dBFS   R_E+6 inside (small PA       two-tone E5 > B5 before the doors close
                                                               speaker)
 Bus_Stop_Chime       shot     1.6 s  1   3901  peak -6 dBFS   R_E+8 inside                 stop request "ping-pong": A5 > E5, bell-like
 Bus_IC_Beep          shot     0.3 s  1   4001  peak -6 dBFS   R_E+6 at the reader          card reader "pi", 1.8 kHz
 Bus_Coins            shot     1.6 s  1   4101  peak -4 dBFS   R_E+6 at the fare box        three coins drop and bounce, sorter whirr
 Bus_Indicator        loop     0.9 s  1   4201  peak -6 dBFS   R_E+2 inside; R_E-4 at 5 m   relay, slower and lower than the taxi's:
                      (period)                                                              tick 0.002 s, tock 0.452 s
 Bus_Cabin_Engine     loop     8.0 s  1   4301  -22 LUFS-I     R_E+3 driving (pitched by    the diesel at the back at 1500 rpm as the
                                                               the gears, x 0.5 to 1.3)     seats hear it: dull, body boom, gear whine
 Bus_Cabin_Road       loop    10.0 s  2   4401  -22 LUFS-I     R_E+1 at 12 m/s              tyres and floor, two bridge joints
 Bus_Cabin_Rattle     loop     9.0 s  2   4501  -26 LUFS-I     R_E-3 at 12 m/s              grab handles, seat frames, a window pane
 Bus_Cabin_Vent       loop    10.0 s  2   4601  -26 LUFS-I     R_E-5, always                ceiling air conditioner: two blowers, ducts

Run:    /home/user/ftf_audio_work/venv/bin/python -I Tools/transit_audio/transit_audio.py
Check:  /home/user/ftf_audio_work/venv/bin/python -I Tools/transit_audio/check.py   (measure table, hygiene check, spectrograms)
"""
import os
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "town_audio"))
import townlib as tl  # noqa: E402

tl.OUT = os.path.join(tl.REPO, "Assets", "Iwatsuki", "Audio", "Transit")
FS = tl.FS
LOOP = -22.0
TP_MAX = -1.5
PEAK_HIT, PEAK_TONE = -4.0, -6.0
TAU = 2.0 * np.pi


def R(seed):
    return np.random.default_rng(seed)


# ------------------------------------------------------------------------------------------------------------------------------
# circular (periodic) building blocks: a signal of length n made only of these wraps without a seam
# ------------------------------------------------------------------------------------------------------------------------------
def _mag(n, lo, hi, order):
    f = np.fft.rfftfreq(n, 1.0 / FS)
    h = np.ones_like(f)
    if hi:
        h /= np.sqrt(1.0 + (f / hi) ** (2 * order))
    if lo:
        h[1:] /= np.sqrt(1.0 + (lo / f[1:]) ** (2 * order))
        h[0] = 0.0
    return h


def cfilt(x, lo=None, hi=None, order=2):
    """Zero-phase Butterworth-magnitude band filter applied circularly (FFT): keeps a periodic signal periodic."""
    X = np.fft.rfft(x, axis=0)
    h = _mag(len(x), lo, hi, order)
    X *= h if x.ndim == 1 else h[:, None]
    return np.fft.irfft(X, n=len(x), axis=0)


def rms(x):
    return float(np.sqrt(np.mean(np.square(x))) + 1e-12)


def unit(x):
    return x / rms(x)


def cnoise(n, seed, lo=None, hi=None, order=2):
    """Periodic band-limited noise, RMS 1."""
    return unit(cfilt(R(seed).standard_normal(n), lo, hi, order))


def cconv(x, ir):
    """Circular convolution (ir shorter than x)."""
    n = len(x)
    return np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(ir, n), n=n)


def ctone(n, f, phase=0.0):
    """Sine snapped to a whole number of cycles over n samples."""
    k = max(1, int(round(f * n / FS)))
    return np.sin(TAU * k * np.arange(n) / n + phase)


def cwander(n, seed, hz):
    """Smooth periodic random curve, zero mean, max |.| = 1 (pitch / level wander of a loop)."""
    w = cfilt(R(seed).standard_normal(n), None, hz, 2)
    w -= np.mean(w)
    return w / (np.max(np.abs(w)) + 1e-12)


def lfo(n, cycles, phase=0.0):
    return np.sin(TAU * cycles * np.arange(n) / n + phase)


def fm_phase(f):
    """Phase of a tone with instantaneous frequency f (array). For a loop: f = snapped f0 + zero-mean wander -> whole cycles."""
    ph = TAU * np.cumsum(f) / FS
    return ph - ph[0]


def c_fm(n, f0, depth, seed, hz, harmonics=((1, 1.0),)):
    """Periodic FM tone: f0 (snapped) * (1 + depth * wander), sum of harmonics (k, gain), all below 20 kHz."""
    k = max(1, int(round(f0 * n / FS)))
    f0 = k * FS / n
    w = cwander(n, seed, hz)
    ph = fm_phase(f0 * (1.0 + depth * w))
    y = np.zeros(n)
    for h, g in harmonics:
        if h * f0 * (1 + depth) < 20000:
            y += g * np.sin(h * ph + 0.7 * h)
    return y


def place_wrap(x, at, n):
    """Add x at sample `at` into a length-n buffer, wrapping around (loops)."""
    out = np.zeros(n)
    idx = (int(at) + np.arange(len(x))) % n
    np.add.at(out, idx, x)
    return out


# ------------------------------------------------------------------------------------------------------------------------------
# one-shot building blocks
# ------------------------------------------------------------------------------------------------------------------------------
def noise(n, seed):
    return R(seed).standard_normal(n)


def band(x, lo, hi, order=2):
    return tl.lp(tl.hp(x, lo, order), hi, order)


def env_ad(n, a, d):
    """Attack / exponential decay envelope (seconds)."""
    t = np.arange(n) / FS
    return np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-np.maximum(0.0, t - a) / max(d, 1e-4))


def place(x, at, total):
    out = np.zeros(total)
    i = int(round(at * FS))
    m = min(len(x), total - i)
    if m > 0:
        out[i:i + m] += x[:m]
    return out


def clank(f0, seconds, seed, decay=0.12, partials=(1.0, 2.76, 5.4, 8.9), click=0.6):
    """A small struck part: inharmonic partials with their own decays plus a noise click (as Tools/bike_audio)."""
    n = int(seconds * FS)
    t = np.arange(n) / FS
    rng = R(seed)
    y = np.zeros(n)
    for k, p in enumerate(partials):
        f = f0 * p * (1 + 0.01 * rng.standard_normal())
        if f < 20000:
            y += np.sin(TAU * f * t + rng.uniform(0, TAU)) * np.exp(-t / (decay / (1 + 0.6 * k))) / (1 + k)
    y *= np.minimum(1.0, t / 0.0004)
    c = band(noise(n, seed + 7), 1500, 12000) * env_ad(n, 0.0004, 0.005)
    return y + click * c / (np.max(np.abs(c)) + 1e-9)


def thump(f0, seconds, decay, seed, f_drop=0.25):
    """A low body / panel hit: a damped sine falling slightly in pitch plus a short dull noise burst."""
    n = int(seconds * FS)
    t = np.arange(n) / FS
    f = f0 * (1 + f_drop * np.exp(-t / 0.015))
    y = np.sin(fm_phase(f)) * env_ad(n, 0.001, decay)
    nb = band(noise(n, seed), 60, 900) * env_ad(n, 0.0008, decay * 0.4)
    return y + 0.35 * nb / (np.max(np.abs(nb)) + 1e-9)


def fade(x, fin=0.003, fout=0.05):
    y = x.copy()
    n = len(y)
    a = min(int(fin * FS), n // 2)
    b = min(int(fout * FS), n // 2)
    if a:
        w = np.sin(np.linspace(0, np.pi / 2, a)) ** 2
        y[:a] *= w if y.ndim == 1 else w[:, None]
    if b:
        w = np.cos(np.linspace(0, np.pi / 2, b)) ** 2
        y[-b:] *= w if y.ndim == 1 else w[:, None]
    if y.ndim == 1:
        y[0] = 0.0
        y[-1] = 0.0
    else:
        y[0, :] = 0.0
        y[-1, :] = 0.0
    return y


def smooth_curve(points, n):
    """Piecewise curve through (t_s, value) points with cosine easing between them (rpm, load, envelopes)."""
    t = np.arange(n) / FS
    ts = [p[0] for p in points]
    vs = [p[1] for p in points]
    out = np.full(n, float(vs[-1]))
    out[t < ts[0]] = vs[0]
    for (t0, v0), (t1, v1) in zip(points[:-1], points[1:]):
        s = (t >= t0) & (t < t1)
        u = (t[s] - t0) / max(t1 - t0, 1e-9)
        out[s] = v0 + (v1 - v0) * (0.5 - 0.5 * np.cos(np.pi * u))
    return out


def sat(x, drive=2.0):
    """Soft saturation (pointwise, so a loop stays periodic): the diesel's knock peaks would otherwise rule the loudness."""
    y = x / (np.max(np.abs(x)) + 1e-12)
    return np.tanh(drive * y) / np.tanh(drive)


def speaker(x, lo=450.0, hi=6500.0, drive=1.4):
    """A small loudspeaker / piezo housing: band-pass and a little saturation."""
    y = band(x, lo, hi, 2)
    y = y / (np.max(np.abs(y)) + 1e-12)
    return np.tanh(drive * y) / np.tanh(drive)


def bl_square(f, t, odd_max=9, soft=0.0):
    """Band-limited square-ish wave (odd harmonics 1/k below 20 kHz); soft > 0 rolls the upper harmonics off further."""
    y = np.zeros_like(t)
    for k in range(1, odd_max + 1, 2):
        if k * f < 20000:
            y += np.sin(TAU * k * f * t) / k * np.exp(-soft * (k - 1))
    return y


# ------------------------------------------------------------------------------------------------------------------------------
# shared: engine pulse model, cabin reflection
# ------------------------------------------------------------------------------------------------------------------------------
def modes_ir(modes, seconds, seed):
    """Exhaust / body resonances: sum of damped sines (f Hz, decay s, gain)."""
    t = np.arange(int(seconds * FS)) / FS
    rng = R(seed)
    ir = np.zeros_like(t)
    for f, d, g in modes:
        ir += g * np.sin(TAU * f * t + rng.uniform(0, TAU)) * np.exp(-t / d)
    return ir * np.minimum(1.0, t / 0.0005)


def engine(n, seed, modes, pattern, rate=None, rate_curve=None, load=None, knock=0.0, knock_band=(1200.0, 5000.0),
           knock_decay=0.004, clatter=0.0, mech=0.0, mech_band=(700.0, 3500.0), jitter_ms=0.15):
    """Four-stroke engine as a firing pulse train through exhaust resonances, plus combustion knock / clatter noise and a
    mechanical noise layer, both shaped by the firing envelope.
    Loop: give `rate` (Hz, snapped so a whole number of 4-pulse groups fits), everything circular.
    One-shot: give `rate_curve` (Hz per sample) and `load` (0..1 per sample), linear convolution."""
    rng = R(seed)
    circular = rate_curve is None
    m = len(pattern)
    if circular:
        k = int(round(rate * n / FS / m)) * m
        idx = np.arange(k) * n / k
        amps = np.array([pattern[i % m] for i in range(k)], float)
    else:
        ph = np.cumsum(rate_curve) / FS
        idx = (np.flatnonzero(np.diff(np.floor(ph)) > 0) + 1).astype(float)
        k = len(idx)
        amps = np.array([pattern[i % m] for i in range(k)], float) * (0.35 + 0.65 * load[idx.astype(int)])
    idx = idx + rng.normal(0.0, jitter_ms * 1e-3 * FS, k)
    amps *= 1.0 + 0.07 * rng.standard_normal(k)
    idx = np.round(idx).astype(int)
    if circular:
        idx %= n
    else:
        keep = (idx >= 0) & (idx < n)
        idx, amps = idx[keep], amps[keep]
    p = np.zeros(n)
    np.add.at(p, idx, amps)

    def conv(x, ir):
        return cconv(x, ir) if circular else signal.fftconvolve(x, ir)[:n]

    def exp_ir(d):
        tt = np.arange(int(8 * d * FS) + 1) / FS
        return np.exp(-tt / d)

    body = unit(conv(p, modes_ir(modes, 0.35, seed + 1)))
    y = body
    if knock:
        y = y + knock * unit(cnoise(n, seed + 2, *knock_band) * conv(p, exp_ir(knock_decay)))
    if clatter:
        y = y + clatter * unit(cnoise(n, seed + 3, 2500.0, 8000.0) * conv(p, exp_ir(0.0012)))
    if mech:
        y = y + mech * unit(cnoise(n, seed + 4, *mech_band) * (0.4 + conv(p, exp_ir(0.02))))
    return y


def cabin_ir(seed, rt=0.05):
    """A car / bus cabin: a very short, dull, seeded reflection tail (baked, not a run-time reverb)."""
    m = int(rt * FS)
    ir = R(seed).standard_normal(m) * np.exp(-6.9 * np.arange(m) / m)
    ir = tl.lp(ir, 4000.0, 2)
    return ir / np.sqrt(np.sum(ir ** 2))


def cabin_loop(x, seed, mix=0.18):
    return (1 - mix) * x + mix * cconv(x, cabin_ir(seed))


def cabin_shot(x, seed, mix=0.15, rt=0.05):
    return (1 - mix) * x + mix * signal.fftconvolve(x, cabin_ir(seed, rt))[:len(x)]


def outside_loop(x, hi=6000.0):
    return cfilt(x, 30.0, hi, 2)


# ------------------------------------------------------------------------------------------------------------------------------
# taxi
# ------------------------------------------------------------------------------------------------------------------------------
def taxi_idle(seconds=8.0, seed=1101):
    n = int(seconds * FS)
    fan = cnoise(n, seed, 140.0, 2400.0) * (1.0 + 0.06 * lfo(n, 2) + 0.04 * cwander(n, seed + 1, 0.6))
    blade = 0.10 * c_fm(n, 218.0, 0.004, seed + 2, 0.4, ((1, 1.0), (2, 0.35), (3, 0.1)))
    inverter = 0.035 * c_fm(n, 7400.0, 0.0015, seed + 3, 0.3, ((1, 1.0),)) + 0.02 * ctone(n, 2466.0, 0.3)
    hum = 0.05 * ctone(n, 100.0) + 0.02 * ctone(n, 200.0, 1.0)
    relay_ticks = np.zeros(n)                         # the auxiliary systems' faint clicks, twice per loop
    for at, s in ((1.9, 1), (5.7, 2)):
        relay_ticks += place_wrap(0.25 * clank(3200.0, 0.03, seed + 10 + s, decay=0.004), at * FS, n)
    x = fan + blade + inverter + hum + relay_ticks
    return outside_loop(x, 9000.0)


def taxi_drive(seconds=10.0, seed=1201):
    """Rear-seat cabin bed (stereo): common low rumble, partly decorrelated tyre roar and hiss, e-motor and gear whine centred."""
    n = int(seconds * FS)
    breathe = 1.0 + 0.10 * lfo(n, 1, 0.3) + 0.06 * cwander(n, seed + 9, 0.5)
    rumble = cnoise(n, seed, 22.0, 170.0, 2) * breathe
    chans = []
    for c in range(2):
        roar = 0.5 * (0.6 * cnoise(n, seed + 1, 170.0, 950.0) + 0.8 * cnoise(n, seed + 20 + c, 170.0, 950.0))
        hiss = 0.11 * cnoise(n, seed + 30 + c, 1500.0, 6000.0) * (1.0 + 0.2 * cwander(n, seed + 40 + c, 0.8))
        chans.append(rumble + roar * breathe + hiss)
    whine = 0.075 * c_fm(n, 1240.0, 0.006, seed + 2, 0.5, ((1, 1.0), (2, 0.4), (3, 0.12)))
    gear = 0.025 * c_fm(n, 3110.0, 0.004, seed + 3, 0.5, ((1, 1.0),))
    joints = np.zeros(n)
    for j, at in enumerate((2.7, 7.35)):              # two expansion joints: a double thud (front axle, rear axle 0.1 s later)
        for dt, g in ((0.0, 1.0), (0.105, 0.8)):
            joints += place_wrap(g * thump(48.0, 0.4, 0.07, seed + 50 + j), (at + dt) * FS, n)
    joints = 1.2 * joints / (np.max(np.abs(joints)) + 1e-9)
    out = np.stack([cabin_loop(ch + whine + gear + joints, seed + 60 + c) for c, ch in enumerate(chans)], axis=1)
    return out


def taxi_engine(seconds=6.0, seed=1301):
    n = int(seconds * FS)
    x = engine(n, seed, modes=((92.0, 0.035, 1.0), (235.0, 0.022, 0.6), (520.0, 0.011, 0.32), (1150.0, 0.005, 0.15)),
               pattern=(1.0, 0.86, 0.95, 0.8), rate=1300.0 / 60.0 * 2.0, knock=0.18, knock_band=(1500.0, 5000.0),
               mech=0.22, mech_band=(900.0, 4000.0))
    x = x * (1.0 + 0.05 * cwander(n, seed + 7, 0.7))
    return outside_loop(x, 5000.0)


def motor_run(total, start, length, seed, f_motor=380.0, ramp=0.15, slow=0.25):
    """DC motor and gear train of a power door: whine with harmonics, brush noise, rail rumble with joints."""
    n = int(length * FS)
    t = np.arange(n) / FS
    rng = R(seed)
    spin = smooth_curve([(0.0, 0.55), (ramp, 1.0), (length - slow, 0.97), (length, 0.65)], n)
    spin *= 1.0 + 0.006 * tl.lp(rng.standard_normal(n), 8.0, 2) / 0.02
    amp = smooth_curve([(0.0, 0.0), (0.05, 1.0), (length - 0.06, 0.9), (length, 0.0)], n)
    ph = fm_phase(f_motor * spin)
    whine = sum(np.sin(k * ph + 0.3 * k) / k ** 1.2 for k in range(1, 13) if k * f_motor * 1.05 < 18000)
    brush = band(noise(n, seed + 1), 2000.0, 7000.0) * (0.6 + 0.4 * np.sin(ph * 6) ** 2)
    rail = band(noise(n, seed + 2), 70.0, 600.0)
    for j in range(int(length / 0.31)):
        rail += 4.0 * place(band(noise(int(0.03 * FS), seed + 10 + j), 100.0, 900.0) * env_ad(int(0.03 * FS), 0.001, 0.008),
                            0.12 + j * 0.31 + 0.03 * rng.standard_normal(), n)
    y = (0.5 * whine / rms(whine) + 0.12 * brush / rms(brush) + 0.55 * rail / rms(rail)) * amp
    return place(y, start, total)


def taxi_door_motor(seed=1401):
    total = int(2.6 * FS)
    x = place(1.0 * clank(900.0, 0.12, seed, decay=0.02, partials=(1.0, 2.3, 4.1)), 0.0, total)
    x += place(0.8 * thump(120.0, 0.15, 0.025, seed + 1), 0.002, total)
    x += motor_run(total, 0.07, 2.2, seed + 2)
    x += place(1.4 * thump(88.0, 0.35, 0.05, seed + 3), 2.27, total)                 # end stop
    x += place(0.6 * clank(620.0, 0.25, seed + 4, decay=0.04, partials=(1.0, 2.1, 3.7)), 2.272, total)
    x = cabin_shot(x, seed + 5, 0.12)
    return fade(tl.lp(x, 9000.0, 2), 0.003, 0.15)


def taxi_door_close(seed=1501):
    total = int(3.2 * FS)
    x = motor_run(total, 0.0, 2.1, seed, f_motor=360.0)
    x += place(2.2 * thump(70.0, 0.5, 0.08, seed + 1), 2.13, total)                    # door meets the seal
    x += place(0.8 * thump(145.0, 0.3, 0.04, seed + 2), 2.135, total)
    x += place(0.9 * clank(1800.0, 0.12, seed + 3, decay=0.015), 2.15, total)           # latch
    cinch = motor_run(total, 2.3, 0.42, seed + 4, f_motor=880.0, ramp=0.05, slow=0.1)   # power latch pulls the door shut
    x += 0.45 * cinch
    x += place(0.7 * clank(2300.0, 0.1, seed + 5, decay=0.01), 2.73, total)
    x = cabin_shot(x, seed + 6, 0.12)
    return fade(tl.lp(x, 9000.0, 2), 0.003, 0.25)


def taxi_meter_beep(seed=1601):
    total = int(0.15 * FS)
    m = int(0.06 * FS)
    t = np.arange(m) / FS
    b = bl_square(2600.0, t, 7, soft=0.15) * smooth_curve([(0.0, 0.0), (0.003, 1.0), (0.056, 1.0), (0.06, 0.0)], m)
    x = place(b, 0.004, total)
    return fade(speaker(x, 600.0, 9000.0, 1.2), 0.002, 0.02)


def piezo_note(f, seconds, ring, seed):
    m = int(seconds * FS)
    t = np.arange(m) / FS
    e = smooth_curve([(0.0, 0.0), (0.004, 1.0), (seconds - ring, 0.85), (seconds, 0.0)], m)
    return (np.sin(TAU * f * t) + 0.18 * np.sin(TAU * 3 * f * t) + 0.05 * np.sin(TAU * 5 * f * t)) * e


def taxi_meter_start(seed=1701):
    total = int(0.8 * FS)
    x = np.zeros(total)
    for at, f, d in ((0.005, 1046.5, 0.13), (0.15, 1318.5, 0.13), (0.295, 1568.0, 0.38)):
        x += place(piezo_note(f, d, 0.08 if d < 0.2 else 0.3, seed), at, total)
    return fade(speaker(x, 500.0, 8000.0, 1.3), 0.002, 0.05)


def relay(period, tick_at, tock_at, tick_parts, tock_parts, tick_f, tock_f, body_f, seed, tick_decay, tock_decay, tock_gain):
    """One relay cycle (tick = contact closes, tock = opens) of exactly `period` s; silent ends, so it loops period-exact."""
    n = int(round(period * FS))
    x = np.zeros(n)
    tick = clank(tick_f, 0.06, seed, decay=tick_decay, partials=tick_parts, click=0.5) \
        + 0.6 * thump(body_f, 0.06, 0.01, seed + 1, 0.1)
    tock = clank(tock_f, 0.06, seed + 2, decay=tock_decay, partials=tock_parts, click=0.3) \
        + 0.5 * thump(body_f * 0.8, 0.06, 0.008, seed + 3, 0.1)
    for s, at in ((tick, tick_at), (tock_gain * tock, tock_at)):
        s = fade(s, 0.0003, 0.02)
        x += place(s, at, n)
    x = cabin_shot(x, seed + 4, 0.1, 0.03)
    x[:int(0.001 * FS)] *= np.linspace(0.0, 1.0, int(0.001 * FS))
    x[-int(0.01 * FS):] *= np.linspace(1.0, 0.0, int(0.01 * FS))
    return x


def taxi_indicator(seed=1801):
    return relay(0.75, 0.002, 0.377, (1.0, 1.68, 2.32, 3.9), (1.0, 1.85, 3.1), 2200.0, 1400.0, 420.0, seed, 0.006, 0.005, 0.7)


def taxi_belt_click(seed=1901):
    total = int(0.5 * FS)
    m = int(0.075 * FS)
    slide = band(noise(m, seed), 2000.0, 7500.0) * smooth_curve([(0.0, 0.0), (0.05, 1.0), (0.075, 0.3)], m)
    x = place(0.25 * slide, 0.003, total)
    x += place(clank(2900.0, 0.12, seed + 1, decay=0.008, partials=(1.0, 1.9, 3.3, 4.7), click=0.9), 0.08, total)
    x += place(0.7 * thump(650.0, 0.06, 0.01, seed + 2, 0.05), 0.08, total)                     # plastic housing
    x += place(0.55 * clank(3700.0, 0.08, seed + 3, decay=0.006, click=0.8), 0.094, total)       # the latch catches
    x = cabin_shot(x, seed + 4, 0.12, 0.04)
    return fade(x, 0.002, 0.15)


def taxi_pay_beep(seed=2001):
    total = int(0.45 * FS)
    x = np.zeros(total)
    for at, f, d in ((0.005, 1975.5, 0.09), (0.125, 2637.0, 0.16)):
        m = int(d * FS)
        t = np.arange(m) / FS
        x += place(bl_square(f, t, 5, soft=0.35) * smooth_curve([(0.0, 0.0), (0.003, 1.0), (d - 0.006, 1.0), (d, 0.0)], m),
                   at, total)
    return fade(speaker(x, 700.0, 7000.0, 1.5), 0.002, 0.08)


def taxi_ac(seconds=10.0, seed=2101):
    n = int(seconds * FS)
    common = cnoise(n, seed, 150.0, 4500.0)
    breathe = 1.0 + 0.05 * lfo(n, 1, 1.1) + 0.04 * cwander(n, seed + 9, 0.4)
    blower = 0.06 * c_fm(n, 283.0, 0.003, seed + 2, 0.3, ((1, 1.0), (2, 0.4)))
    chans = []
    for c in range(2):
        own = cnoise(n, seed + 10 + c, 150.0, 4500.0)
        whistle = 0.06 * cnoise(n, seed + 20 + c, 1850.0 + 90 * c, 2000.0 + 90 * c, 4)   # air past a vent louvre
        chans.append(cabin_loop((0.55 * common + 0.8 * own) * breathe + whistle + blower, seed + 30 + c, 0.15))
    return np.stack(chans, axis=1)


# ------------------------------------------------------------------------------------------------------------------------------
# bus (small low-floor bus, 4-cylinder diesel)
# ------------------------------------------------------------------------------------------------------------------------------
DIESEL_MODES = ((58.0, 0.06, 1.0), (138.0, 0.04, 0.7), (315.0, 0.02, 0.4), (690.0, 0.01, 0.25), (1450.0, 0.004, 0.1))
DIESEL_PATTERN = (1.0, 0.82, 0.93, 0.78)


def panel_rattle(n, seed, rate_hz, circular=True, env=None):
    """Loose panels / seat frames: short metal-plastic hits at random times (Poisson, `rate_hz`)."""
    rng = R(seed)
    y = np.zeros(n)
    at = 0.0
    k = 0
    while True:
        at += rng.exponential(1.0 / rate_hz)
        if at * FS >= n - (0 if circular else int(0.06 * FS)):
            break
        hit = clank(rng.uniform(350.0, 1600.0), 0.05, seed + 100 + k, decay=rng.uniform(0.008, 0.02),
                    partials=(1.0, 2.2, 3.6), click=0.3) * rng.uniform(0.3, 1.0)
        hit = fade(hit, 0.0003, 0.015)
        y += place_wrap(hit, at * FS, n) if circular else place(hit, at, n)
        k += 1
    if env is not None:
        y *= env
    return y


def bus_idle(seconds=8.0, seed=3101):
    n = int(seconds * FS)
    eng = engine(n, seed, DIESEL_MODES, DIESEL_PATTERN, rate=22.0, knock=0.75, knock_band=(1100.0, 4500.0), knock_decay=0.005,
                 clatter=0.35, mech=0.2, mech_band=(500.0, 2500.0))
    fr = 22.0
    shake = 0.5 + 0.5 * ctone(n, fr * 0.5) ** 2                       # the body shakes with the engine's half order
    rattle = 0.5 * unit(panel_rattle(n, seed + 5, 9.0)) * shake
    glass = 0.07 * cnoise(n, seed + 6, 2100.0, 2900.0, 4) * (0.5 + 0.5 * ctone(n, fr)) ** 6 * 4
    fan = 0.18 * cnoise(n, seed + 7, 90.0, 700.0) + 0.04 * c_fm(n, 176.0, 0.003, seed + 8, 0.3)
    x = sat(eng, 2.5) * 2.0 + rattle + glass + fan
    x *= 1.0 + 0.04 * cwander(n, seed + 9, 0.5)
    return outside_loop(sat(x, 1.5), 7000.0)


def bus_drive(seconds=8.0, seed=3201):
    n = int(seconds * FS)
    eng = engine(n, seed, DIESEL_MODES, DIESEL_PATTERN, rate=50.0, knock=0.45, knock_band=(1000.0, 4000.0), knock_decay=0.004,
                 clatter=0.15, mech=0.3, mech_band=(500.0, 3000.0))
    turbo = 0.045 * c_fm(n, 3400.0, 0.015, seed + 1, 0.4, ((1, 1.0), (2, 0.15)))
    gear = 0.03 * c_fm(n, 905.0, 0.008, seed + 2, 0.5, ((1, 1.0), (2, 0.3)))
    road = 0.75 * cnoise(n, seed + 3, 25.0, 260.0) + 0.35 * cnoise(n, seed + 4, 260.0, 1400.0)
    rattle = 0.35 * unit(panel_rattle(n, seed + 5, 7.0))
    x = (sat(eng, 2.0) * 2.0 + road) * (1.0 + 0.05 * cwander(n, seed + 6, 0.5)) + turbo + gear + rattle
    return outside_loop(sat(x, 1.5), 7000.0)


def bus_pullaway(seed=3301):
    seconds = 4.0
    n = int(seconds * FS)
    t = np.arange(n) / FS
    rate = smooth_curve([(0.0, 22.0), (0.35, 22.0), (0.6, 27.0), (3.15, 58.0), (3.35, 58.0), (3.75, 45.0), (4.0, 44.0)], n)
    load = smooth_curve([(0.0, 0.2), (0.35, 0.25), (0.6, 1.0), (3.2, 1.0), (3.4, 0.3), (4.0, 0.3)], n)
    eng = engine(n, seed, DIESEL_MODES, DIESEL_PATTERN, rate_curve=rate, load=load, knock=0.6, knock_band=(1000.0, 4200.0),
                 knock_decay=0.0045, clatter=0.25, mech=0.3, mech_band=(500.0, 3000.0))
    gain = 0.55 + 0.45 * load
    spool = signal.lfilter([1 - np.exp(-1 / (0.7 * FS))], [1, -np.exp(-1 / (0.7 * FS))], (rate - 22.0) / 36.0, zi=[0.0])[0]
    f_turbo = 1400.0 + 2400.0 * np.clip(spool, 0, 1)
    turbo = 0.05 * np.clip(spool, 0, 1) ** 1.5 * np.sin(fm_phase(f_turbo))
    gear = 0.025 * np.clip(load * (t > 0.6), 0, 1) * np.sin(fm_phase(380.0 + 900.0 * np.clip((t - 0.6) / 2.6, 0, 1)))
    road = (0.6 * unit(band(noise(n, seed + 3), 25.0, 260.0)) + 0.3 * unit(band(noise(n, seed + 4), 260.0, 1400.0))) \
        * np.clip((t - 0.5) / 3.0, 0, 1) ** 0.7
    rattle = 0.35 * unit(panel_rattle(n, seed + 5, 8.0, circular=False))
    x = sat(eng, 2.0) * 2.0 * gain + turbo + gear + road + rattle
    x = sat(x, 1.5)
    x = tl.lp(tl.hp(x, 30.0, 2), 7000.0, 2)
    return fade(x, 0.03, 0.6)


def hiss(n, seed, bands, weights_curves):
    """Air: several noise bands, each with its own level curve (spectral tilt changing over time)."""
    y = np.zeros(n)
    for k, ((lo, hi), w) in enumerate(zip(bands, weights_curves)):
        y += unit(band(noise(n, seed + k), lo, hi, 2)) * w
    return y


def bus_airbrake(seed=3401):
    seconds = 1.4
    n = int(seconds * FS)
    t = np.arange(n) / FS
    attack = np.minimum(1.0, t / 0.015)
    env = attack * (0.35 + 0.65 * np.exp(-t / 0.12)) * np.exp(-np.maximum(0, t - 0.25) / 0.28)
    bright = np.exp(-t / 0.35)
    x = hiss(n, seed, ((3000.0, 12000.0), (1200.0, 5000.0), (3900.0, 4500.0)),
             (bright, 0.55 + 0.25 * (1 - bright), 0.35 * bright)) * env
    x = x / np.max(np.abs(x))
    x += place(0.6 * clank(1500.0, 0.06, seed + 5, decay=0.006, partials=(1.0, 2.4, 3.9)), 0.0, n)
    x += place(0.45 * thump(160.0, 0.1, 0.02, seed + 6), 0.0, n)
    x = tl.lp(x, 11000.0, 2)
    return fade(x, 0.002, 0.12)


def bus_kneel(seed=3501):
    seconds = 3.0
    n = int(seconds * FS)
    t = np.arange(n) / FS
    env = smooth_curve([(0.0, 0.0), (0.05, 0.0), (0.16, 0.8), (0.5, 0.75), (2.4, 0.3), (2.6, 0.0)], n)
    lower = smooth_curve([(0.0, 1.0), (2.5, 0.0)], n)
    x = hiss(n, seed, ((2500.0, 9000.0), (700.0, 3500.0)), (0.6 + 0.3 * lower, 0.6 + 0.2 * (1 - lower))) * env
    x = x / np.max(np.abs(x)) * 0.7
    rng = R(seed + 1)                                                   # body settling: stick-slip creaks of the bushings
    creak = np.zeros(n)
    at = 0.45
    k = 0
    while at < 2.2:
        g = 0.5 + 0.5 * np.sin(np.pi * (at - 0.45) / 1.75)
        creak += place(g * clank(rng.uniform(260.0, 420.0), 0.04, seed + 10 + k, decay=0.008, partials=(1.0, 2.0, 3.1),
                                 click=0.1), at, n)
        at += rng.uniform(0.035, 0.07)
        k += 1
    x += 0.18 * creak / (np.max(np.abs(creak)) + 1e-9)
    x += place(0.8 * clank(2000.0, 0.06, seed + 2, decay=0.005, partials=(1.0, 2.6, 4.2)), 0.0, n)       # solenoid opens
    x += place(0.6 * thump(180.0, 0.1, 0.015, seed + 3), 0.0, n)
    x += place(0.6 * thump(58.0, 0.5, 0.09, seed + 4), 2.48, n)                                           # body comes to rest
    x += place(0.6 * clank(1800.0, 0.06, seed + 5, decay=0.005, partials=(1.0, 2.6, 4.2)), 2.6, n)       # valve closes
    x = tl.lp(x, 10000.0, 2)
    return fade(x, 0.002, 0.2)


def bus_door(opening, seed):
    seconds = 2.2 if opening else 2.4
    n = int(seconds * FS)
    t = np.arange(n) / FS
    x = place(0.8 * clank(1700.0, 0.06, seed, decay=0.006, partials=(1.0, 2.5, 4.0)), 0.0, n)            # valve
    x += place(0.5 * thump(170.0, 0.1, 0.015, seed + 1), 0.0, n)
    h_len = 0.5 if opening else 0.35
    m = int(h_len * FS)
    he = smooth_curve([(0.0, 0.0), (0.012, 1.0), (h_len * 0.4, 0.6), (h_len, 0.0)], m)
    x += place(0.55 * unit(band(noise(m, seed + 2), 1500.0, 9000.0)) * he / 3.0, 0.015, n)
    t0, t1 = (0.15, 1.5) if opening else (0.1, 1.3)
    m = int((t1 - t0) * FS)
    me = smooth_curve([(0.0, 0.0), (0.15, 1.0), ((t1 - t0) * 0.7, 0.9), (t1 - t0, 0.25)], m)
    travel = 0.35 * unit(band(noise(m, seed + 3), 80.0, 500.0)) + 0.06 * unit(band(noise(m, seed + 4), 500.0, 2500.0))
    tt = np.arange(m) / FS
    squeak = 0.03 * np.sin(fm_phase(1300.0 * (1 + 0.04 * np.sin(TAU * 0.7 * tt)))) * np.sin(np.pi * tt / tt[-1]) ** 2
    x += place((travel / 3.0 + squeak) * me, t0, n)
    x += 0.3 * panel_rattle(n, seed + 5, 6.0, circular=False, env=smooth_curve([(t0, 0.0), (t0 + 0.2, 1.0), (t1, 0.6), (t1 + 0.1, 0.0)], n)) \
        / 3.0
    if opening:
        x += place(1.0 * thump(85.0, 0.4, 0.06, seed + 6), t1 + 0.05, n)                                  # rubber end stop
        x += place(0.35 * clank(700.0, 0.2, seed + 7, decay=0.03, partials=(1.0, 2.2, 3.5)), t1 + 0.055, n)
    else:
        x += place(1.4 * thump(70.0, 0.5, 0.08, seed + 6), t1 + 0.05, n)                                  # leaves meet
        x += place(0.7 * thump(150.0, 0.3, 0.03, seed + 8), t1 + 0.052, n)
        x += place(0.35 * unit(band(noise(int(0.05 * FS), seed + 9), 300.0, 2000.0)) * env_ad(int(0.05 * FS), 0.001, 0.012) / 3,
                   t1 + 0.05, n)                                                                          # seal slap
        x += place(0.6 * clank(1500.0, 0.1, seed + 10, decay=0.012), t1 + 0.12, n)                         # latch
        m = int(0.4 * FS)
        x += place(0.12 * unit(band(noise(m, seed + 11), 1500.0, 8000.0)) * smooth_curve([(0, 0), (0.05, 1), (0.4, 0)], m) / 3,
                   t1 + 0.2, n)                                                                           # exhaust of the cylinder
    x = cabin_shot(x, seed + 12, 0.12, 0.08)
    x = tl.lp(x, 9000.0, 2)
    return fade(x, 0.002, 0.2)


def vibes_note(f, seconds, decay, seed):
    """Soft metallophone: fundamental plus the 4th and 10th partials that die quickly (struck bar)."""
    m = int(seconds * FS)
    t = np.arange(m) / FS
    y = np.sin(TAU * f * t) * np.exp(-t / decay) + 0.25 * np.sin(TAU * 4.0 * f * t) * np.exp(-t / (decay * 0.12)) \
        + 0.05 * np.sin(TAU * 10.0 * f * t) * np.exp(-t / (decay * 0.04)) * (10.0 * f < 19000)
    return y * np.minimum(1.0, t / 0.002)


def bell_note(f, seconds, decay, seed):
    """Electronic bell ("ping-pong" type): fundamental, octave and a slightly sharp 3rd partial."""
    m = int(seconds * FS)
    t = np.arange(m) / FS
    y = np.sin(TAU * f * t) * np.exp(-t / decay) + 0.3 * np.sin(TAU * 2.0 * f * t) * np.exp(-t / (decay * 0.5)) \
        + 0.12 * np.sin(TAU * 3.01 * f * t) * np.exp(-t / (decay * 0.25))
    return y * np.minimum(1.0, t / 0.0015)


def pa(x, seed):
    """The bus's small interior speaker and cabin."""
    return cabin_shot(speaker(x, 280.0, 6500.0, 1.2), seed, 0.15, 0.08)


def bus_door_chime(seed=3801):
    total = int(1.3 * FS)
    x = place(vibes_note(659.26, 0.6, 0.28, seed), 0.005, total) + place(vibes_note(987.77, 1.0, 0.4, seed), 0.33, total)
    return fade(pa(x, seed + 1), 0.002, 0.25)


def bus_stop_chime(seed=3901):
    total = int(1.6 * FS)
    x = place(bell_note(880.0, 0.6, 0.35, seed), 0.005, total) + place(0.9 * bell_note(659.26, 1.3, 0.55, seed), 0.29, total)
    return fade(pa(x, seed + 1), 0.002, 0.3)


def bus_ic_beep(seed=4001):
    total = int(0.3 * FS)
    d = 0.16
    m = int(d * FS)
    t = np.arange(m) / FS
    b = bl_square(1800.0, t, 7, soft=0.3) * smooth_curve([(0.0, 0.0), (0.003, 1.0), (d - 0.008, 1.0), (d, 0.0)], m)
    return fade(speaker(place(b, 0.005, total), 600.0, 6000.0, 1.6), 0.002, 0.06)


def coin(f0, at, total, seed, bounces=3):
    """One coin into the box: a hit on the chute, a few bounces that get closer and quieter, a short slide."""
    rng = R(seed)
    y = np.zeros(total)
    gap, g, tt = 0.06, 1.0, at
    for b in range(bounces + 1):
        y += place(g * clank(f0 * (1 + 0.01 * rng.standard_normal()), 0.18, seed + b, decay=0.05,
                             partials=(1.0, 1.47, 2.09, 2.56, 3.18), click=0.4), tt, total)
        tt += gap
        gap *= 0.62
        g *= 0.5
    m = int(0.12 * FS)
    y += place(0.12 * band(noise(m, seed + 9), 2500.0, 9000.0) * env_ad(m, 0.01, 0.04), tt, total)
    return y


def bus_coins(seed=4101):
    total = int(1.6 * FS)
    x = coin(3900.0, 0.01, total, seed) + 0.8 * coin(5200.0, 0.085, total, seed + 20) + 0.9 * coin(3400.0, 0.17, total, seed + 40, 2)
    m = int(0.7 * FS)
    tt = np.arange(m) / FS
    e = smooth_curve([(0.0, 0.0), (0.06, 1.0), (0.6, 0.9), (0.7, 0.0)], m)
    whirr = (sum(np.sin(TAU * k * 160.0 * tt + k) / k for k in range(1, 9)) * 0.5 + unit(band(noise(m, seed + 60), 400.0, 2200.0)) * 0.3) * e
    rng = R(seed + 61)
    for k in range(6):                                                   # coins shuffled in the sorter
        whirr += place(0.25 * clank(rng.uniform(3500.0, 6000.0), 0.06, seed + 70 + k, decay=0.015, click=0.2),
                       0.08 + k * 0.1 + 0.02 * rng.standard_normal(), m)
    x += place(0.22 * whirr, 0.6, total)
    x = cabin_shot(x, seed + 80, 0.15, 0.06)
    return fade(tl.lp(x, 14000.0, 2), 0.002, 0.15)


def bus_indicator(seed=4201):
    return relay(0.9, 0.002, 0.452, (1.0, 1.75, 2.75), (1.0, 2.0), 1200.0, 800.0, 250.0, seed, 0.009, 0.007, 0.75)


def bus_cabin_engine(seconds=8.0, seed=4301):
    """The rear engine through its cover and the floor (the player sits in the middle of the bus): little knock, no turbo hiss, the
    whole number of firings of bus_drive (50 Hz = 1500 rpm), so the runtime's pitch is the engine speed over 1500 rpm."""
    n = int(seconds * FS)
    eng = engine(n, seed, DIESEL_MODES, DIESEL_PATTERN, rate=50.0, knock=0.2, knock_band=(700.0, 2200.0), knock_decay=0.006,
                 mech=0.3, mech_band=(250.0, 1400.0))
    boom = 0.55 * c_fm(n, 50.0, 0.003, seed + 1, 0.4, ((1, 1.0), (2, 0.6))) * (1.0 + 0.2 * cwander(n, seed + 2, 0.7))      # panels of the body
    gear = 0.05 * c_fm(n, 610.0, 0.006, seed + 3, 0.5, ((1, 1.0), (2, 0.4)))
    x = (sat(eng, 2.0) * 2.0 + boom) * (1.0 + 0.05 * cwander(n, seed + 4, 0.5)) + gear
    return cfilt(cabin_loop(sat(x, 1.4), seed + 5, 0.25), 30.0, 1800.0, 2)


def bus_cabin_road(seconds=10.0, seed=4401):
    """Tyres and floor of a light bus body (stereo): deeper and rougher than the taxi, two joints of a bridge deck."""
    n = int(seconds * FS)
    breathe = 1.0 + 0.12 * lfo(n, 1, 0.9) + 0.08 * cwander(n, seed + 9, 0.5)
    rumble = cnoise(n, seed, 24.0, 210.0, 2) * breathe
    joints = np.zeros(n)
    for j, at in enumerate((3.1, 8.2)):               # front axle, rear axle 0.35 s later (4 m wheelbase at 11 m/s)
        for dt, g in ((0.0, 0.8), (0.35, 1.0)):
            joints += place_wrap(g * thump(41.0, 0.5, 0.09, seed + 50 + j), (at + dt) * FS, n)
    joints = 1.3 * joints / (np.max(np.abs(joints)) + 1e-9)
    chans = []
    for c in range(2):
        roar = 0.55 * (0.6 * cnoise(n, seed + 1, 200.0, 1100.0) + 0.8 * cnoise(n, seed + 20 + c, 200.0, 1100.0))
        hiss = 0.08 * cnoise(n, seed + 30 + c, 1500.0, 5000.0) * (1.0 + 0.2 * cwander(n, seed + 40 + c, 0.8))
        chans.append(cabin_loop(rumble + roar * breathe + hiss + joints, seed + 60 + c, 0.22))
    return np.stack(chans, axis=1)


def bus_cabin_rattle(seconds=9.0, seed=4501):
    """What is loose inside: panels and seat frames left and right, the straps' plastic handles knocking, one window pane buzzing in
    gusts (stereo, sparse and uneven, so the loop does not read as a rhythm)."""
    n = int(seconds * FS)
    gust = np.clip(0.55 + 0.45 * cwander(n, seed + 9, 0.6), 0.0, 1.0)
    chans = []
    for c in range(2):
        loose = unit(panel_rattle(n, seed + 1000 * (c + 1), 8.0))
        straps = np.zeros(n)
        rng = R(seed + 20 + c)
        for k in range(7):
            straps += place_wrap(rng.uniform(0.4, 1.0) * fade(clank(rng.uniform(700.0, 1100.0), 0.07, seed + 200 + 20 * c + k, decay=0.012,
                                 partials=(1.0, 1.9, 2.7), click=0.15), 0.0003, 0.02), rng.uniform(0.0, n), n)
        pane = cnoise(n, seed + 30 + c, 1900.0, 2700.0, 4) * (0.5 + 0.5 * ctone(n, 27.0)) ** 5 * gust ** 3
        chans.append(cabin_loop(loose * (0.4 + 0.6 * gust) + 0.8 * unit(straps) + 0.25 * pane, seed + 60 + c, 0.25))
    y = cfilt(np.stack(chans, axis=1), 120.0, 6000.0, 2)
    return np.tanh(y / (2.5 * rms(y)))                # a rattle, not single cracks


def bus_cabin_vent(seconds=10.0, seed=4601):
    """The air conditioner in the ceiling: two blowers a little apart (left, right), air out of the long ducts."""
    n = int(seconds * FS)
    common = cnoise(n, seed, 110.0, 3200.0)
    breathe = 1.0 + 0.04 * lfo(n, 1, 0.4) + 0.05 * cwander(n, seed + 9, 0.4)
    chans = []
    for c in range(2):
        own = cnoise(n, seed + 10 + c, 110.0, 3200.0)
        blower = 0.10 * c_fm(n, 196.0 + 4.5 * c, 0.003, seed + 2 + c, 0.3, ((1, 1.0), (2, 0.5), (3, 0.15)))
        chans.append(cabin_loop((0.6 * common + 0.75 * own) * breathe + blower, seed + 30 + c, 0.2))
    return np.stack(chans, axis=1)


# ------------------------------------------------------------------------------------------------------------------------------
# levelling and writing
# ------------------------------------------------------------------------------------------------------------------------------
def by_lufs(x, target):
    return tl.norm_lufs(x if x.ndim == 2 else x[:, None], target, TP_MAX)


def by_peak(x, peak_db):
    y = x * 10 ** (peak_db / 20) / np.max(np.abs(x))
    y = y if y.ndim == 2 else y[:, None]
    tp = tl.tp_db(y)
    if tp > TP_MAX:
        raise SystemExit("peak %.1f dBFS gives %.2f dBTP > %.1f" % (peak_db, tp, TP_MAX))
    return y


# name, builder, kind ("loop" | "shot"), levelling ("lufs" | "peak"), target
CLIPS = [
    ("Taxi_Idle_Loop", taxi_idle, "loop", "lufs", -30.0),
    ("Taxi_Drive_Loop", taxi_drive, "loop", "lufs", LOOP),
    ("Taxi_Engine_Loop", taxi_engine, "loop", "lufs", LOOP),
    ("Taxi_Door_Motor", taxi_door_motor, "shot", "peak", PEAK_HIT),
    ("Taxi_Door_Close", taxi_door_close, "shot", "peak", PEAK_HIT),
    ("Taxi_Meter_Beep", taxi_meter_beep, "shot", "peak", PEAK_TONE),
    ("Taxi_Meter_Start", taxi_meter_start, "shot", "peak", PEAK_TONE),
    ("Taxi_Indicator", taxi_indicator, "loop", "peak", PEAK_TONE),
    ("Taxi_Belt_Click", taxi_belt_click, "shot", "peak", PEAK_HIT),
    ("Taxi_Pay_Beep", taxi_pay_beep, "shot", "peak", PEAK_TONE),
    ("Taxi_AC_Loop", taxi_ac, "loop", "lufs", -26.0),
    ("Bus_Idle_Loop", bus_idle, "loop", "lufs", LOOP),
    ("Bus_Drive_Loop", bus_drive, "loop", "lufs", LOOP),
    ("Bus_PullAway", bus_pullaway, "shot", "lufs", -21.0),
    ("Bus_AirBrake", bus_airbrake, "shot", "peak", PEAK_HIT),
    ("Bus_Kneel", bus_kneel, "shot", "peak", PEAK_HIT),
    ("Bus_Door_Open", lambda: bus_door(True, 3601), "shot", "peak", PEAK_HIT),
    ("Bus_Door_Close", lambda: bus_door(False, 3701), "shot", "peak", PEAK_HIT),
    ("Bus_Door_Chime", bus_door_chime, "shot", "peak", PEAK_TONE),
    ("Bus_Stop_Chime", bus_stop_chime, "shot", "peak", PEAK_TONE),
    ("Bus_IC_Beep", bus_ic_beep, "shot", "peak", PEAK_TONE),
    ("Bus_Coins", bus_coins, "shot", "peak", PEAK_HIT),
    ("Bus_Indicator", bus_indicator, "loop", "peak", PEAK_TONE),
    ("Bus_Cabin_Engine", bus_cabin_engine, "loop", "lufs", LOOP),
    ("Bus_Cabin_Road", bus_cabin_road, "loop", "lufs", LOOP),
    ("Bus_Cabin_Rattle", bus_cabin_rattle, "loop", "lufs", -26.0),
    ("Bus_Cabin_Vent", bus_cabin_vent, "loop", "lufs", -26.0),
]


def best_rotation(x, tries=96):
    """A loop made here is periodic, so any circular shift is still seamless; pick the start whose first and last 50 ms match best
    (level, step, slope), so the edge-window seam heuristic of audiometrics.loop_seam does not read the firing pulses of a slow
    engine as a level step. Deterministic (fixed candidate grid)."""
    n = len(x)
    best, best_k = None, 0
    for k in range(tries):
        sh = (k * n) // tries
        s = tl.am.loop_seam(np.roll(x, -sh, axis=0), FS)
        score = max(abs(s["level_step_db"]) / 1.5, s["jump_z"] / 3.0, s["slope_z"] / 4.0)
        if best is None or score < best - 1e-12:
            best, best_k = score, sh
    return np.roll(x, -best_k, axis=0)


def build(only=None):
    os.makedirs(tl.OUT, exist_ok=True)
    for name, fn, kind, how, target in CLIPS:
        if only and name not in only:
            continue
        x = fn()
        if kind == "loop" and how == "lufs":
            x = best_rotation(cfilt(x, 20.0, None, 2))             # DC / subsonic out, circularly (stays periodic)
        else:
            x = fade(tl.hp(x, 25.0, 2), 0.001, 0.005)              # DC out of the thumps; edges back to exact zero
        y = by_lufs(x, target) if how == "lufs" else by_peak(x, target)
        tl.write(name + ".wav", y)
        print("%-18s %-4s %6.2f s  %dch  %6.1f LUFS-I  peak %6.1f dBFS  %5.1f dBTP"
              % (name, kind, len(y) / FS, y.shape[1], tl.lufs_i(y), 20 * np.log10(np.max(np.abs(y))), tl.tp_db(y)))


if __name__ == "__main__":
    build(sys.argv[1:] or None)
