"""bike_audio.py - the player's bike sounds (Design/Bike/BUILD_PROMPT.md 8.5, DECISIONS BK-9), own synthesis, deterministic.

Writes Assets/Game/Audio/Bike/ (48 kHz / 24-bit mono WAV, 3D sources on the bike, Foley > Props):
  Loops (BikeAudio pitches / fades them by speed and state; seamless equal-power wraps):
    Bike_Tyre_Asphalt   tyres rolling on asphalt / paving: two seeded noise bands, slow breathing, a faint tread tick
    Bike_Tyre_Grass     soft ground: lower, duller, with small seeded crackles
    Bike_Chain          chain over the sprockets while pedalling: a quiet whirr plus link ticks at 2 per crank tooth group
    Bike_Wind           wind past the ears: low-passed noise, slow gusting (faded in above 3 m/s)
    Bike_Brake_Squeal   band brake squeal (the mamachari rear "roller / band" brake): a 2.1 kHz partial with a wandering pitch
                        and its 2nd harmonic, rough amplitude; BikeAudio plays it under hard braking above 1.5 m/s
    Bike_Brake_Rub      brake pads rubbing: band-passed noise (any braking while moving)
    Bike_Flat_Flap      flat tyre: a soft flap once per wheel turn (at 1 m/s, pitched by speed)
    Bike_Chain_Rattle   chain off: loose links rattling against the guard
  One-shots:
    Bike_Stand_Up, Bike_Stand_Down   the centre stand: spring, metal clunk
    Bike_Lock                        the ring lock: a click and a short spring
    Bike_Basket_Rattle               the wire basket over a kerb
The freewheel ticking and the bell reuse the town clips Assets/Iwatsuki/Audio/Traffic/Traffic_Freewheel.wav (Freesound 274481,
yurkobb, CC0) and Traffic_Bell.wav (Freesound 405572, lechufly, CC0), both already in CREDITS.md.
Levels: loops -22 LUFS-I, quiet loops (wind, rub) -26, one-shots -16 LUFS-I (the sharp lock click and basket -19), true peak <= -1.5 dBTP (as Tools/town_life/traffic_audio.py);
the play gains live in BikeAudio (calibrated with the e-ride render: riding bed at cruise R_E - 6 +- 2 LU).
Run:  /home/user/ftf_audio_work/venv/bin/python -I Tools/bike_audio/bike_audio.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "town_life"))
import process as P  # noqa: E402

tl = P.tl
tl.OUT = os.path.join(tl.REPO, "Assets", "Game", "Audio", "Bike")
FS = P.FS
LOOP, QUIET, SHOT = -22.0, -26.0, -16.0


def noise(n, seed):
    return np.random.default_rng(seed).standard_normal(n)


def band(x, lo, hi, order=2):
    return tl.lp(tl.hp(x, lo, order), hi, order)


def rms_norm(x):
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def env_ad(n, a, d):
    """Attack / exponential decay envelope (seconds)."""
    t = np.arange(n) / FS
    e = np.minimum(1.0, t / max(a, 1e-4)) * np.exp(-np.maximum(0.0, t - a) / max(d, 1e-4))
    return e


def clank(f0, seconds, seed, decay=0.12, partials=(1.0, 2.76, 5.4, 8.9)):
    """A small struck metal part: inharmonic partials with their own decays plus a noise click."""
    n = int(seconds * FS)
    t = np.arange(n) / FS
    rng = np.random.default_rng(seed)
    y = np.zeros(n)
    for k, p in enumerate(partials):
        f = f0 * p * (1 + 0.01 * rng.standard_normal())
        y += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) * np.exp(-t / (decay / (1 + 0.6 * k))) / (1 + k)
    click = band(noise(n, seed + 7), 1500, 9000) * env_ad(n, 0.0005, 0.006)
    return y + 0.6 * click / (np.max(np.abs(click)) + 1e-9)


def place(x, at, total):
    out = np.zeros(total)
    i = int(at * FS)
    m = min(len(x), total - i)
    out[i:i + m] += x[:m]
    return out


def tyre_asphalt(seconds=12.0, seed=101):
    n = int(seconds * FS)
    t = np.arange(n) / FS
    lo = rms_norm(band(noise(n, seed), 90, 420))
    hi = rms_norm(band(noise(n, seed + 1), 900, 4200))
    x = 1.0 * lo + 0.45 * hi
    x *= 1.0 + 0.12 * np.sin(2 * np.pi * 0.31 * t) + 0.08 * np.sin(2 * np.pi * 0.83 * t + 1.3)
    # tread / joint ticks: very faint, irregular
    rng = np.random.default_rng(seed + 2)
    for at in np.cumsum(rng.uniform(0.25, 0.9, int(seconds * 3))):
        if at < seconds - 0.05:
            x += 0.25 * place(band(noise(int(0.01 * FS), seed + int(at * 100)), 600, 3000) * env_ad(int(0.01 * FS), 0.0005, 0.003), at, n)
    return P.loop(x, 1.0)


def tyre_grass(seconds=12.0, seed=201):
    n = int(seconds * FS)
    t = np.arange(n) / FS
    x = rms_norm(band(noise(n, seed), 60, 700)) * (1.0 + 0.2 * np.sin(2 * np.pi * 0.47 * t))
    rng = np.random.default_rng(seed + 1)
    for at in np.cumsum(rng.exponential(0.06, int(seconds / 0.06))):
        if at < seconds - 0.03:
            m = int(0.02 * FS)
            x += rng.uniform(0.3, 1.0) * place(band(noise(m, seed + int(at * 1000)), 1200, 6000) * env_ad(m, 0.001, 0.004), at, n)
    return P.loop(x, 1.0)


def chain(seconds=8.0, seed=301, cadence=1.0):
    """Chain whirr while pedalling; tick rate = 18 per crank turn (links over the chainring), cadence 1 turn/s at cruise."""
    n = int(seconds * FS)
    t = np.arange(n) / FS
    whirr = rms_norm(band(noise(n, seed), 300, 2500)) * 0.35
    ticks = np.zeros(n)
    rate = 18.0 * cadence
    rng = np.random.default_rng(seed + 1)
    m = int(0.004 * FS)
    tick = band(noise(m, seed + 2), 2000, 9000) * env_ad(m, 0.0003, 0.0012)
    for k in range(int(seconds * rate)):
        at = k / rate + 0.002 * rng.standard_normal()
        if 0 <= at < seconds - 0.01:
            ticks += rng.uniform(0.4, 1.0) * place(tick, at, n)
    # the crank's own once-per-turn creak, very quiet
    creak = 0.15 * rms_norm(band(noise(n, seed + 3), 150, 600)) * (0.5 + 0.5 * np.sin(2 * np.pi * cadence * t)) ** 4
    return P.loop(whirr + 2.5 * ticks / (np.max(np.abs(ticks)) + 1e-9) * 0.5 + creak, 0.5)


def wind(seconds=14.0, seed=401):
    n = int(seconds * FS)
    t = np.arange(n) / FS
    x = rms_norm(tl.lp(tl.hp(noise(n, seed), 40, 2), 700, 2))
    gust = 1.0 + 0.35 * np.sin(2 * np.pi * 0.11 * t) + 0.2 * np.sin(2 * np.pi * 0.29 * t + 2.0)
    return P.loop(x * gust, 1.5)


def brake_squeal(seconds=4.0, seed=501):
    n = int(seconds * FS)
    t = np.arange(n) / FS
    rng = np.random.default_rng(seed)
    wob = np.cumsum(rng.standard_normal(n)) / FS
    wob = tl.lp(wob - np.mean(wob), 6.0, 2)
    f = 2100.0 * (1 + 0.015 * wob / (np.max(np.abs(wob)) + 1e-9))
    ph = 2 * np.pi * np.cumsum(f) / FS
    am = 0.7 + 0.3 * tl.lp(rng.standard_normal(n), 18.0, 2) / 0.05
    am = np.clip(am, 0.2, 1.2)
    x = (np.sin(ph) + 0.35 * np.sin(2 * ph + 0.5) + 0.12 * np.sin(3 * ph)) * am
    x += 0.25 * rms_norm(band(noise(n, seed + 1), 800, 5000))
    return P.loop(x, 0.4)


def brake_rub(seconds=6.0, seed=601):
    n = int(seconds * FS)
    t = np.arange(n) / FS
    x = rms_norm(band(noise(n, seed), 500, 3500)) * (1 + 0.15 * np.sin(2 * np.pi * 2.3 * t))
    return P.loop(x, 0.5)


def flat_flap(seconds=6.0, seed=701, speed=1.0):
    """One flap per wheel turn (27-inch wheel: 2.15 m around) at `speed` m/s, a soft rubber slap with a low thump."""
    n = int(seconds * FS)
    per = 2.15 / speed
    x = np.zeros(n)
    m = int(0.08 * FS)
    tt = np.arange(m) / FS
    slap = band(noise(m, seed), 200, 1800) * env_ad(m, 0.002, 0.02) + 0.6 * np.sin(2 * np.pi * 70 * tt) * env_ad(m, 0.003, 0.03)
    rng = np.random.default_rng(seed + 1)
    k = 0
    while k * per < seconds - 0.1:
        x += rng.uniform(0.8, 1.0) * place(slap, k * per, n)
        k += 1
    x += 0.15 * rms_norm(band(noise(n, seed + 2), 100, 500))
    return P.loop(x, 0.3)


def chain_rattle(seconds=6.0, seed=801):
    n = int(seconds * FS)
    x = np.zeros(n)
    rng = np.random.default_rng(seed)
    for at in np.cumsum(rng.exponential(0.045, int(seconds / 0.045))):
        if at < seconds - 0.05:
            x += rng.uniform(0.3, 1.0) * place(clank(rng.uniform(1800, 3200), 0.04, seed + int(at * 1000), decay=0.01), at, n)
    return P.loop(x, 0.3)


def stand(up, seed):
    total = int(0.9 * FS)
    spring = band(noise(int(0.18 * FS), seed), 1500, 6000) * env_ad(int(0.18 * FS), 0.02, 0.06)
    hit = clank(420 if up else 380, 0.5, seed + 1, decay=0.09)
    x = place(0.35 * spring, 0.0, total) + place(hit, 0.12 if up else 0.08, total)
    if not up:
        x += place(0.4 * clank(160, 0.4, seed + 2, decay=0.06, partials=(1.0, 2.3, 3.9)), 0.1, total)   # the bike settling on the stand
    return P.fade(x, 0.002, 0.15)


def ring_lock(seed=901):
    total = int(0.6 * FS)
    click = clank(3100, 0.08, seed, decay=0.012)
    slide = band(noise(int(0.12 * FS), seed + 1), 2500, 9000) * env_ad(int(0.12 * FS), 0.01, 0.04)
    x = place(0.4 * slide, 0.0, total) + place(click, 0.11, total) + place(0.5 * clank(2600, 0.06, seed + 2, decay=0.01), 0.16, total)
    return P.fade(x, 0.002, 0.1)


def basket_rattle(seed=951):
    total = int(0.7 * FS)
    x = np.zeros(total)
    rng = np.random.default_rng(seed)
    for k in range(9):
        at = 0.01 + k * 0.035 + 0.01 * rng.standard_normal()
        x += (0.9 ** k) * place(clank(rng.uniform(1400, 2600), 0.15, seed + k, decay=0.03), max(0.0, at), total)
    return P.fade(x, 0.001, 0.2)


def build():
    os.makedirs(tl.OUT, exist_ok=True)
    P.write("Bike_Tyre_Asphalt.wav", P.level(tyre_asphalt(), LOOP))
    P.write("Bike_Tyre_Grass.wav", P.level(tyre_grass(), LOOP))
    P.write("Bike_Chain.wav", P.level(chain(), LOOP))
    P.write("Bike_Wind.wav", P.level(wind(), QUIET))
    P.write("Bike_Brake_Squeal.wav", P.level(brake_squeal(), LOOP))
    P.write("Bike_Brake_Rub.wav", P.level(brake_rub(), QUIET))
    P.write("Bike_Flat_Flap.wav", P.level(flat_flap(), LOOP))
    P.write("Bike_Chain_Rattle.wav", P.level(chain_rattle(), LOOP))
    P.write("Bike_Stand_Up.wav", P.level(stand(True, 1001), SHOT))
    P.write("Bike_Stand_Down.wav", P.level(stand(False, 1101), SHOT))
    P.write("Bike_Lock.wav", P.level(ring_lock(), SHOT - 3.0))           # a sharp click: -19 keeps the true peak under -1.5
    P.write("Bike_Basket_Rattle.wav", P.level(basket_rattle(), SHOT - 3.0))


if __name__ == "__main__":
    build()
