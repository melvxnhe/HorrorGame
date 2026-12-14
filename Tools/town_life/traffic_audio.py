"""traffic_audio.py - builds the traffic clips of Living Iwatsuki M3 (Design/TownLife/BUILD_PROMPT.md 7) from the CC0 recordings in
Tools/town_life/raw/ (licence evidence: raw/SOURCES.json, CREDITS.md) into Assets/Iwatsuki/Audio/Traffic/.

Same pipeline as process.py (townlib decode, 48 kHz / 24-bit mono WAV, seamless equal-power loops, deterministic).
Loops (engine + rolling tyres, pitched by speed in IwTrafficSystem: pitchIdle..pitchFast):
  Traffic_Kei       small petrol engine (kei cars)          369054 car_idle_ext_loop (AndrewAlexander)
  Traffic_KeiVan    van engine (kei vans and trucks)        444261 Idling HandiVan
  Traffic_Car       ordinary car (minivan, hatchback)       522225 Peugeot 308 idle exterior (Nox_Sound)
  Traffic_Scooter   50 cc scooter                           140384 Gilera Runner cold idle (lovretta), the steady idle stretch
  Traffic_Freewheel bicycle freewheel ticking               274481 bike-wheel-free-looped (yurkobb)
One-shots: Traffic_Horn (a short tap, 436589 Mini Countryman, Julien_Matthey), Traffic_Bell (405572 bicycle ring bell, lechufly).
Road voice (review M5): Traffic_Road, own synthesis, tyres rolling on asphalt (two seeded noise bands, the lower one rumbling, the
upper one hissing, slowly breathing), looped 12 s; IwTrafficSystem plays it at the nearest vehicle that moves faster than 3 m/s and
raises it with speed, so a car passing at 40 km/h is mostly tyre noise and not an idling engine.
Car loops get a quiet seeded tyre-roll layer (band-passed noise, -14 dB under the engine): at town speed the tyres are half of what
you hear from a passing car, and an idle recording alone sounds parked.
Levels: loops -22 LUFS-I (the phase B passing-car clip FtfCar_Drive is -24 LUFS-I at cue -0.1 dB; the town loops play at
0.35..1.0 of the clip by speed), freewheel -24, one-shots -16 LUFS-I, true peak <= -1.5 dBTP.
Run:  /home/user/ftf_audio_work/venv/bin/python -I Tools/town_life/traffic_audio.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process as P  # noqa: E402

tl = P.tl
tl.OUT = os.path.join(tl.REPO, "Assets", "Iwatsuki", "Audio", "Traffic")
FS = P.FS
LOOP, WHEEL, SHOT = -22.0, -24.0, -16.0


def tyres(n, seed, lo=180.0, hi=1400.0):
    """Rolling tyres on asphalt: seeded noise, band-passed, slowly breathing (road texture)."""
    rng = np.random.default_rng(seed)
    x = tl.lp(tl.hp(rng.standard_normal(n), lo, 2), hi, 2)
    t = np.arange(n) / FS
    x *= 1.0 + 0.15 * np.sin(2 * np.pi * 0.37 * t) + 0.1 * np.sin(2 * np.pi * 1.13 * t + 1.0)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-12)


def engine_loop(x, seed, tyre_db=-14.0, xf=0.8):
    e = P.outdoors(x)
    rms = np.sqrt(np.mean(e ** 2))
    y = e + tyres(len(e), seed) * rms * 10 ** (tyre_db / 20)
    return P.loop(y, xf)


def tile(x, seconds):
    """Repeat a short take (equal-power crossfaded) until it is at least `seconds` long, so the loop does not buzz at its own rate."""
    n = int(0.25 * FS)
    out = x.copy()
    while len(out) < seconds * FS:
        t = np.linspace(0, np.pi / 2, n)
        out = np.concatenate([out[:-n], out[-n:] * np.cos(t) + x[:n] * np.sin(t), x[n:]])
    return out


def build():
    os.makedirs(tl.OUT, exist_ok=True)
    # ---- kei car: the 4.3 s exterior idle, tiled to ~12 s with a varied start so the repeat is not obvious
    k = P.mono("kei_freesound_369054.ogg")
    k = tile(np.concatenate([k[int(1.1 * FS):], k[:int(1.1 * FS)]]), 12.0)
    P.write("Traffic_Kei.wav", P.level(engine_loop(k, 11), LOOP))
    # ---- kei van / truck: the HandiVan idle (steady over its whole length)
    v = P.mono("van_freesound_444261.ogg")
    P.write("Traffic_KeiVan.wav", P.level(engine_loop(P.seg(v, 1.0, 17.0), 12), LOOP))
    # ---- ordinary car
    c = P.mono("car_freesound_522225.ogg")
    P.write("Traffic_Car.wav", P.level(engine_loop(P.seg(c, 1.0, 17.0), 13), LOOP))
    # ---- scooter: the steady cold-idle stretch (before the revs), lighter tyres
    s = P.mono("scooteridle_freesound_140384.ogg")
    P.write("Traffic_Scooter.wav", P.level(engine_loop(P.seg(s, 3.4, 9.6), 14, -18.0, 0.5), LOOP))
    # ---- bicycle freewheel (already a loop: tiled to ~8 s)
    w = P.outdoors(P.mono("freewheel_freesound_274481.ogg"))
    P.write("Traffic_Freewheel.wav", P.level(P.loop(tile(w, 8.5), 0.25), WHEEL))
    # ---- horn tap: the first ~0.45 s blip of the short horn, with a natural tail
    h = P.mono("horn_freesound_436589.ogg")
    on = P.onsets(h)
    t0 = max(0.0, (on[0] if on else 0.0) - 0.01)
    P.write("Traffic_Horn.wav", P.level(P.fade(P.outdoors(P.seg(h, t0, t0 + 0.9)), 0.003, 0.4), SHOT))
    # ---- bicycle bell: one ring
    b = P.mono("bikebell_freesound_405572.ogg")
    on = P.onsets(b)
    t0 = max(0.0, (on[0] if on else 0.0) - 0.02)
    P.write("Traffic_Bell.wav", P.level(P.fade(P.outdoors(P.seg(b, t0, t0 + 1.4)), 0.004, 0.5), SHOT))
    # ---- road voice: tyre roll on asphalt (own synthesis): a rumble band and a hiss band, slowly breathing, loop 12 s
    n = int(12.0 * FS)
    road = tyres(n, 21, 60.0, 420.0) * 0.8 + tyres(n, 22, 500.0, 3200.0) * 0.6
    P.write("Traffic_Road.wav", P.level(P.loop(P.outdoors(road), 0.8), LOOP))


if __name__ == "__main__":
    build()
