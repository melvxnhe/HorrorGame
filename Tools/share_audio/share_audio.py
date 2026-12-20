"""share_audio.py - the rental e-scooter sounds (Design/Scooter/BUILD_PROMPT.md 8.3, Stage SC3), own synthesis, deterministic.

Same pipeline as Tools/bike_audio/bike_audio.py (Tools/town_life/process.py helpers on top of Tools/town_audio/townlib.py, the phase B
loudness / true-peak meter), A92: no ElevenLabs for foley, no external material.

Writes Assets/Game/Audio/Share/ (48 kHz / 24-bit mono WAV like the bike clips; 3D sources on the scooter, Foley > Props, played by
Assets/Game/Runtime/Share/ShareAudio.cs, wired by GameAssembler.Share.WireShareAudio):
  Loops (4.0 s; built periodic: every tone sits on a multiple of 1 / 4 s = 0.25 Hz and every noise layer is filtered circularly in
  the frequency domain, so the last sample runs into the first one with no crossfade and no seam; checked with audiometrics.loop_seam):
    Share_Motor        brushless hub-motor whine at mid speed (ShareAudio pitches it 0.6..1.5 by speed, 1.0 = about 2.5 m/s):
                       a 520 Hz whine with harmonics 2-4 and a weak 6th (slot ripple), a quiet PWM buzz on the 130 Hz electrical
                       rate, a faint gearless hum at 65 / 130 Hz, a faint high inverter tone, a little bearing / air noise;
                       slow periodic wobble (wheel turn 2.25 Hz)
    Share_Tyre         small solid tyre on asphalt: harder and grittier than Bike_Tyre_Asphalt (more 1-9 kHz, a low 35-140 Hz
                       rumble from the unsprung solid tyre, dense grit crackles, a few pebble ticks, a soft flat-spot thump once
                       per wheel turn)
  One-shots (fades in and out, so no click at the ends):
    Share_Unlock       lock solenoid click, then a rising two-note chime (E6 -> A6), 0.6 s
    Share_Lock         lock click, then a falling two-note beep (A6 -> E6), 0.5 s
    Share_Mode         one short beep (pavement mode on / off), 0.45 s file
    Share_LowBattery   three short low beeps, 0.55 s
    Share_Horn         a small electronic two-tone beeper (no bell on an e-scooter), 0.42 s
    Share_Error        a buzzy low double beep ("could not unlock"), 0.45 s
    Share_Stand        the side stand flipping: a short spring and a metal clack with one bounce, 0.45 s file
  Short one-shots are at least 0.45 s long so that LUFS-I (400 ms blocks, BS.1770) can measure them; the tail is the decay / silence.
Levels (bike_audio.py convention): loops -22 LUFS-I (Share_Tyre is a quiet loop, -26), one-shots -16 LUFS-I (Mode and Stand -19),
true peak <= -1.5 dBTP inside the build (process.level), the hard limit checked below is -1.0 dBTP (CLAUDE.md audio, S§11.3 A-TP).
The play gains live in ShareAudio (first values, calibrated later with a ride render).
The script fails (exit 1) when a clip misses its target by more than 1 LU, exceeds -1.0 dBTP, carries DC, starts / ends with a
step (one-shots) or a loop seam fails.
Run:  /home/user/ftf_audio_work/venv/bin/python -I Tools/share_audio/share_audio.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "town_life"))
import process as P  # noqa: E402

tl = P.tl
am = tl.am
tl.OUT = os.path.join(tl.REPO, "Assets", "Game", "Audio", "Share")
FS = P.FS
LOOP, QUIET, SHOT = -22.0, -26.0, -16.0
LOOP_S = 4.0
TP_LIMIT = -1.0      # hard limit (CLAUDE.md audio rules); the build itself aims at process.TP_MAX = -1.5
LU_TOL = 1.0


# ------------------------------------------------------------------ helpers

def noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def band(x, lo, hi, order=2):
    return tl.lp(tl.hp(x, lo, order), hi, order)


def rms_norm(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def cband(x, lo, hi, order=2):
    """Circular band-pass (Butterworth magnitude applied in the frequency domain): the result is exactly periodic over len(x)."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1.0 / FS)
    h = np.ones_like(f)
    if lo:
        with np.errstate(divide="ignore"):
            h *= 1.0 / np.sqrt(1.0 + (lo / np.maximum(f, 1e-9)) ** (2 * order))
        h[0] = 0.0
    if hi:
        h *= 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(x) * h, n)


def cnoise(n, seed, lo, hi, order=2):
    return rms_norm(cband(noise(n, seed), lo, hi, order))


def env_ad(n, a, d):
    """Attack / exponential decay envelope (seconds)."""
    t = np.arange(n) / FS
    return np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-np.maximum(0.0, t - a) / max(d, 1e-4))


def env_gate(n, a, r):
    """Raised-cosine attack a and release r (seconds) around a flat sustain: a beep with no click."""
    e = np.ones(n)
    na, nr = max(1, int(a * FS)), max(1, int(r * FS))
    e[:na] = np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    e[-nr:] *= np.cos(np.linspace(0, np.pi / 2, nr)) ** 2
    return e


def place(x, at, total):
    out = np.zeros(total)
    i = int(at * FS)
    m = min(len(x), total - i)
    out[i:i + m] += x[:m]
    return out


def cplace(x, at, total):
    """Place x at `at` seconds, wrapping around the end (for periodic loops)."""
    out = np.zeros(total)
    idx = (int(at * FS) + np.arange(len(x))) % total
    np.add.at(out, idx, x)
    return out


def square(f, n, fmax=9000.0, phase=0.0):
    """Band-limited square wave (odd harmonics up to fmax)."""
    t = np.arange(n) / FS
    y = np.zeros(n)
    k = 1
    while k * f < fmax:
        y += np.sin(2 * np.pi * k * f * t + k * phase) / k
        k += 2
    return y * (4 / np.pi)


def beep(f, dur, kind="square", a=0.004, r=0.012, fmax=9000.0):
    """A device beep: band-limited square (piezo / small speaker) or a softer sine with a little 2nd and 3rd harmonic."""
    n = int(dur * FS)
    t = np.arange(n) / FS
    if kind == "square":
        y = tl.lp(square(f, n, fmax), 6000.0, 2)
    else:
        y = np.sin(2 * np.pi * f * t) + 0.18 * np.sin(4 * np.pi * f * t + 0.4) + 0.06 * np.sin(6 * np.pi * f * t + 1.1)
    return y * env_gate(n, a, r)


def chime(f, dur, tau, seed):
    """A soft electronic chime note: sine with weak harmonics and an exponential decay, released to zero at the end."""
    n = int(dur * FS)
    t = np.arange(n) / FS
    rng = np.random.default_rng(seed)
    y = np.sin(2 * np.pi * f * t) + 0.28 * np.sin(4 * np.pi * f * t + rng.uniform(0, 6.28)) + 0.08 * np.sin(6 * np.pi * f * t + rng.uniform(0, 6.28))
    return y * env_ad(n, 0.004, tau) * env_gate(n, 0.001, 0.03)


def clank(f0, seconds, seed, decay=0.12, partials=(1.0, 2.76, 5.4, 8.9)):
    """A small struck metal part: inharmonic partials with their own decays plus a noise click (as bike_audio.clank)."""
    n = int(seconds * FS)
    t = np.arange(n) / FS
    rng = np.random.default_rng(seed)
    y = np.zeros(n)
    for k, p in enumerate(partials):
        f = f0 * p * (1 + 0.01 * rng.standard_normal())
        y += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / (decay / (1 + 0.6 * k))) / (1 + k)
    click = band(noise(n, seed + 7), 1500, 9000) * env_ad(n, 0.0005, 0.006)
    return y + 0.6 * click / (np.max(np.abs(click)) + 1e-9)


def solenoid(seed, f_click=2900.0, f_thunk=170.0):
    """Lock solenoid / latch: a bright metallic tick on a short low thunk."""
    n = int(0.09 * FS)
    t = np.arange(n) / FS
    tick = clank(f_click, 0.09, seed, decay=0.010)
    thunk = np.sin(2 * np.pi * f_thunk * t) * env_ad(n, 0.001, 0.022) + 0.5 * band(noise(n, seed + 1), 120, 900) * env_ad(n, 0.0005, 0.010)
    return 0.7 * tick + 0.9 * thunk


def speaker(x, lo=450.0, hi=5500.0, drive=1.4):
    """A small sealed speaker / beeper housing: band-pass and a light saturation."""
    y = band(x, lo, hi, 2)
    y = y / (np.max(np.abs(y)) + 1e-9)
    return np.tanh(drive * y) / np.tanh(drive)


def best_start(x, edge_s=0.05, step_s=0.01):
    """A periodic loop has no natural start: rotate it so that the first and last 50 ms carry the same level (the level-step part of
    audiometrics.loop_seam), i.e. the start does not fall next to a single grit / pebble tick. Deterministic (first best shift)."""
    w = int(edge_s * FS)
    best, best_k = None, 0
    for k in range(0, len(x), int(step_s * FS)):
        y = np.roll(x, -k)
        d = abs(10 * np.log10(np.mean(y[:w] ** 2) / np.mean(y[-w:] ** 2)))
        if best is None or d < best - 1e-9:
            best, best_k = d, k
    return np.roll(x, -best_k)


def shot_out(x, fin, fout):
    """One-shot finish: 25 Hz high-pass (no DC from decaying partials / thumps), then the fades (zero first and last sample)."""
    return P.fade(tl.hp(x, 25.0, 2), fin, fout)


# ------------------------------------------------------------------ loops (periodic over LOOP_S)

def motor(seconds=LOOP_S, seed=1201):
    n = int(seconds * FS)
    t = np.arange(n) / FS
    f0 = 520.0                                                    # multiple of 0.25 Hz: periodic in 4 s
    # slow periodic pitch wobble (load / controller), zero mean over the loop so the phase closes on whole cycles
    fm = 1.0 + 0.0025 * np.sin(2 * np.pi * 0.5 * t) + 0.0015 * np.sin(2 * np.pi * 1.25 * t + 0.7)
    ph = 2 * np.pi * np.cumsum(f0 * fm) / FS
    whine = (np.sin(ph) + 0.45 * np.sin(2 * ph + 0.3) + 0.22 * np.sin(3 * ph + 1.1) + 0.08 * np.sin(4 * ph + 2.0)
             + 0.05 * np.sin(6 * ph + 0.5))
    am_ = 1.0 + 0.06 * np.sin(2 * np.pi * 2.25 * t) + 0.03 * np.sin(2 * np.pi * 4.5 * t + 1.0)   # wheel turn at about 2.5 m/s
    whine *= am_
    # PWM buzz on the electrical rate (f0 / 4 = 130 Hz): a pulse-like harmonic series, weighted towards 0.4-3 kHz
    phb = ph / 4.0
    buzz = np.zeros(n)
    for k in range(2, 26):
        fk = 130.0 * k
        w = (1.0 / k) * (1.0 / np.sqrt(1 + (400.0 / fk) ** 4)) * (1.0 / np.sqrt(1 + (fk / 3000.0) ** 4))
        buzz += w * np.sin(k * phb + 0.37 * k * k)
    buzz = rms_norm(buzz) * (1.0 + 0.25 * np.sin(2 * np.pi * 2.25 * t + 0.4))
    hum = np.sin(ph / 8.0) + 0.5 * np.sin(ph / 4.0 + 0.9)          # gearless hum, 65 / 130 Hz
    inverter = np.sin(15.0 * ph + 0.2) * (1.0 + 0.3 * np.sin(2 * np.pi * 4.5 * t))   # faint high tone, 7.8 kHz
    air = cnoise(n, seed, 400, 3000) * (1.0 + 0.1 * np.sin(2 * np.pi * 2.25 * t))
    hiss = cnoise(n, seed + 1, 3000, 9000)
    x = 1.0 * rms_norm(whine) + 0.14 * buzz + 0.22 * rms_norm(hum) + 0.035 * rms_norm(inverter) + 0.10 * air + 0.035 * hiss
    return x - np.mean(x)


def tyre(seconds=LOOP_S, seed=1301):
    n = int(seconds * FS)
    t = np.arange(n) / FS
    rumble = cnoise(n, seed, 35, 140)
    lo = cnoise(n, seed + 1, 120, 500)
    mid = cnoise(n, seed + 2, 900, 3500)
    hi = cnoise(n, seed + 3, 3500, 9000)
    x = 0.55 * rumble + 1.0 * lo + 0.6 * mid + 0.3 * hi
    x *= 1.0 + 0.10 * np.sin(2 * np.pi * 0.5 * t) + 0.08 * np.sin(2 * np.pi * 2.25 * t + 1.3)
    rng = np.random.default_rng(seed + 4)
    # dense grit: tiny bright bursts, exponential gaps around 12 ms (placed circularly, so the loop stays periodic)
    grit = np.zeros(n)
    m = int(0.003 * FS)
    at = 0.0
    k = 0
    while True:
        at += rng.exponential(0.012)
        if at >= seconds:
            break
        b = band(noise(m, seed + 100 + k), 1500, 8000) * env_ad(m, 0.0003, 0.0008)
        grit += rng.uniform(0.2, 1.0) * cplace(b, at, n)
        k += 1
    x += 0.9 * rms_norm(grit)
    # a few pebble ticks
    pm = int(0.012 * FS)
    at = 0.0
    while True:
        at += rng.uniform(0.2, 0.6)
        if at >= seconds:
            break
        b = band(noise(pm, seed + 5000 + int(at * 1000)), 900, 6000) * env_ad(pm, 0.0004, 0.002)
        x += rng.uniform(1.5, 3.0) * cplace(b / (np.max(np.abs(b)) + 1e-9), at, n)
    # soft flat-spot thump once per wheel turn: 9 in 4 s (2.25 Hz), exactly periodic
    tm = int(0.05 * FS)
    tt = np.arange(tm) / FS
    thump = np.sin(2 * np.pi * 85 * tt) * env_ad(tm, 0.002, 0.012)
    for j in range(9):
        x += 0.9 * cplace(thump, j * seconds / 9.0 + 0.11, n)
    x = cband(x, 25, None, 2)                                      # no DC, still periodic
    return best_start(x - np.mean(x))


# ------------------------------------------------------------------ one-shots

def unlock(seed=1401):
    total = int(0.6 * FS)
    x = place(solenoid(seed), 0.0, total)
    x += 0.55 * place(chime(1318.5, 0.17, 0.10, seed + 1), 0.09, total)
    x += 0.6 * place(chime(1760.0, 0.31, 0.16, seed + 2), 0.26, total)
    return shot_out(x, 0.002, 0.03)


def lock(seed=1501):
    total = int(0.5 * FS)
    x = place(solenoid(seed, 3100.0, 150.0), 0.0, total)
    x += 0.30 * place(speaker(beep(1760.0, 0.09), 500, 6000, 1.2), 0.12, total)
    x += 0.30 * place(speaker(beep(1318.5, 0.13), 500, 6000, 1.2), 0.25, total)
    return shot_out(x, 0.002, 0.03)


def mode(seed=1601):
    total = int(0.45 * FS)
    x = place(beep(2093.0, 0.07, "sine", 0.003, 0.012), 0.01, total)
    return shot_out(x, 0.002, 0.03)


def low_battery(seed=1701):
    total = int(0.55 * FS)
    x = np.zeros(total)
    for j in range(3):
        x += place(speaker(beep(587.3, 0.10), 300, 5000, 1.2), 0.01 + 0.17 * j, total)
    return shot_out(x, 0.002, 0.03)


def horn(seed=1801):
    total = int(0.42 * FS)
    n = int(0.385 * FS)
    t = np.arange(n) / FS
    y = square(1180.0, n, 7000.0) + 0.8 * square(1490.0, n, 7000.0, 0.6)
    y *= 1.0 + 0.04 * np.sin(2 * np.pi * 28.0 * t)               # a little driver flutter
    y = speaker(y, 550.0, 5000.0, 1.8) * env_gate(n, 0.008, 0.045)
    return shot_out(place(y, 0.005, total), 0.002, 0.02)


def error(seed=1901):
    total = int(0.45 * FS)
    x = np.zeros(total)
    for j in range(2):
        n = int(0.11 * FS)
        y = square(220.0, n, 6000.0) + 0.7 * square(233.0, n, 6000.0, 1.0)   # beating 13 Hz: a buzz
        x += place(speaker(y, 280.0, 4500.0, 1.6) * env_gate(n, 0.004, 0.015), 0.01 + 0.18 * j, total)
    return shot_out(x, 0.002, 0.03)


def stand(seed=2001):
    total = int(0.45 * FS)
    sm = int(0.05 * FS)
    spring = band(noise(sm, seed), 2000, 7000) * env_ad(sm, 0.008, 0.015)
    tm = int(0.12 * FS)
    tt = np.arange(tm) / FS
    thud = np.sin(2 * np.pi * 120 * tt) * env_ad(tm, 0.001, 0.025)
    x = place(0.25 * spring, 0.0, total)
    x += place(clank(520.0, 0.35, seed + 1, decay=0.05), 0.04, total)
    x += place(0.6 * thud, 0.04, total)
    x += place(0.4 * clank(560.0, 0.25, seed + 2, decay=0.035), 0.115, total)     # one bounce
    return shot_out(x, 0.001, 0.12)


# ------------------------------------------------------------------ build + measure

CLIPS = [   # name, builder, target LUFS-I, loop
    ("Share_Motor", motor, LOOP, True),
    ("Share_Tyre", tyre, QUIET, True),
    ("Share_Unlock", unlock, SHOT, False),
    ("Share_Lock", lock, SHOT, False),
    ("Share_Mode", mode, SHOT - 3.0, False),
    ("Share_LowBattery", low_battery, SHOT, False),
    ("Share_Horn", horn, SHOT, False),
    ("Share_Error", error, SHOT, False),
    ("Share_Stand", stand, SHOT - 3.0, False),
]


def measure(name, target, is_loop):
    path = os.path.join(tl.OUT, name + ".wav")
    x = tl.read(path)[:, 0]
    li = tl.lufs_i(x)
    tp = tl.tp_db(x)
    mm = tl.m_max(x)
    dc = 20 * np.log10(abs(np.mean(x)) + 1e-12)
    row = dict(name=name, loop=is_loop, sec=len(x) / FS, lufs=li, target=target, d=li - target, mmax=mm, tp=tp, dc=dc,
               edge=max(abs(x[0]), abs(x[-1])), seam=None)
    fails = []
    if not np.isfinite(li) or abs(li - target) > LU_TOL:
        fails.append("LUFS-I %.2f vs %.1f" % (li, target))
    if tp > TP_LIMIT:
        fails.append("true peak %.2f dBTP > %.1f" % (tp, TP_LIMIT))
    if dc > -60.0:
        fails.append("DC %.1f dBFS" % dc)
    if is_loop:
        sm = am.loop_seam(x[:, None], FS)
        row["seam"] = sm
        if sm["seamless"] is not True:
            fails.append("loop seam step %.2f dB jump_z %.2f slope_z %.2f" % (sm["level_step_db"], sm["jump_z"], sm["slope_z"]))
    elif row["edge"] > 1e-3:
        fails.append("edge sample %.4f (click)" % row["edge"])
    return row, fails


def build():
    os.makedirs(tl.OUT, exist_ok=True)
    for name, fn, target, _ in CLIPS:
        tl.write(name + ".wav", P.level(fn(), target)[:, None])
    rows, fails = [], []
    for name, _, target, is_loop in CLIPS:
        r, f = measure(name, target, is_loop)
        rows.append(r)
        fails += ["%s: %s" % (name, m) for m in f]
    print("%-18s %-4s %6s %8s %7s %6s %7s %7s %7s  %s" % ("clip", "kind", "len_s", "LUFS-I", "target", "delta", "M_max", "dBTP", "DC_dB", "loop seam / edge"))
    for r in rows:
        if r["loop"]:
            s = r["seam"]
            extra = "step %+.2f dB, jump_z %.2f, slope_z %.2f" % (s["level_step_db"], s["jump_z"], s["slope_z"])
        else:
            extra = "edge %.1e" % r["edge"]
        print("%-18s %-4s %6.2f %8.2f %7.1f %+6.2f %7.2f %7.2f %7.1f  %s" % (r["name"], "loop" if r["loop"] else "shot", r["sec"], r["lufs"],
                                                                         r["target"], r["d"], r["mmax"], r["tp"], r["dc"], extra))
    if fails:
        print("FAIL:\n  " + "\n  ".join(fails))
        sys.exit(1)
    print("OK: %d clips, every LUFS-I within %.1f LU of its target, true peak <= %.1f dBTP, loops seamless" % (len(rows), LU_TOL, TP_LIMIT))


if __name__ == "__main__":
    build()
