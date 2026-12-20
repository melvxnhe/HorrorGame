#!/usr/bin/env python3
"""simulate.py - offline level simulation of the player's bike sounds, mixed the way Assets/Game/Runtime/Ride/BikeAudio.cs plays them
(phase BK, DECISIONS BK-9, Design/Bike/B3.md). Replaces the planned in-player "e-ride" render (BUILD_PROMPT item 6): the render tooling
(Tools/unity/audio_render.sh) only drives the Look Lab demo, not the Iwatsuki scenes. Precedent: Tools/town_audio/simulate.py (phase T).

    /home/user/ftf_audio_work/venv/bin/python -I Tools/bike_audio/simulate.py               # report + target lines
    /home/user/ftf_audio_work/venv/bin/python -I Tools/bike_audio/simulate.py --calibrate   # also print the dB values that meet the targets
    options: --set tyreDb=-17.5,bellDb=-3   (try other levels)   --dist 1.2   --fps 60

Model (same rules as BikeAudio.Update / Shot; levels read from the field initialisers in BikeAudio.cs at run time):
  loops        per frame (60 fps) volume and pitch from BikeAudio.Update for the case's speed / pedal / brake / surface / condition:
                 tyre   Db(tyreDb) * clamp01(v/4.5)^0.8, pitch 0.8 + 0.35 v/5.8 (v > 0.2); grass clip on grass
                 chain  Db(chainDb) * clamp01(v/2), pitch 0.6 + 0.45 v/4.5 (only while pedalling)
                 free   Db(freewheelDb) * clamp01(v/3), pitch 0.7 + 0.5 v/5.8 (rolling, not pedalling, v > 0.5, chain on)
                 wind   Db(windDb) * clamp01((v-3)/2.8), pitch 0.9 + 0.2 u (ridden, v > 3)
                 rub    Db(rubDb) * brake * clamp01(v/2), pitch 0.9 + 0.2 u (ridden, brake > 0.05, v > 0.3)
                 squeal Db(squealDb) * clamp01((v-1.5)/2), pitch 0.97 + 0.06 u (ridden, brake > 0.6, v > 1.5)
                 flap   Db(flapDb), pitch clamp(v, 0.3, 2) (rolling, flat tyre, v > 0.2)
               a loop that starts plays from sample 0 (Run sets timeSamples = 0), stops when its volume falls to <= 1e-4.
  one-shots    PlayOneShot(clip, Db(xDb)) on the one-shot source (pitch 1).
  speed        hard brake: RideMath.StepSpeed with the mamachari profile (bike.json: brake 3.5 m/s^2 * input, drag 0.15 + 0.004 v^2),
               pedal released and brake input 1 from the brake frame; the rider lets go of the brake at the standstill (no walk-back).
  3D           FtfSource_Prop3D (read from the asset): logarithmic roll-off, gain = min(1, minDistance / d), d = 1.2 m (BikeAudio's header:
               the head is about 1.2 m from the bike's sources; pushing: the bike at the right side, also about 1.2 m); spread 0,
               Doppler 0, no spatializer (S§9.1).
  pan          ASSUMPTION (as phase T): Unity / FMOD pans a mono 3D source with an equal-power law. Riding, the sources sit below and
               ahead of the head, i.e. in the centre: L = R = x / sqrt 2. LUFS do not depend on the pan under an equal-power law (the
               channel powers add up to x^2); true peak does: "TP" is the centred value, "TPhard" the worst case of a source fully on one
               side (= the mono mix's true peak). The check uses TPhard.
  mixer        Foley > Props in the Play snapshot: leaf 0 dB, parents 0 dB (FtfAudioMixerBuilder.LeafDb / LeafDbRaw; exposed parents at
               their 0 dB default), no effects (S§2.1). Volume cap 1 per source (all levels are <= 0 dB).
  resampling   ASSUMPTION: pitch by linear-interpolation resampling (FMOD's default resampler); volume changes ramp linearly over one frame
               (FMOD ramps volume changes to avoid clicks).
Levels: phase B meter (docs/fears-to-fathom-audio/tools/audiometrics.py via Tools/town_audio/townlib.py). Anchor R_E = -31.1 LUFS ST p50.
Not modelled: Vorbis encoding of the imported clips, the surface check's 0.25 s delay (each case stays on one surface), the speed
smoothing of RollSpeed (steady push), the walker's own footsteps while pushing, other scene sounds (beds, traffic).
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "Tools", "town_audio"))

import numpy as np  # noqa: E402

import townlib as tl  # noqa: E402

FS = tl.FS
R_E = tl.R_E
BIKE_CS = os.path.join(REPO, "Assets", "Game", "Runtime", "Ride", "BikeAudio.cs")
PRESET = os.path.join(REPO, "Assets", "FtfAudio", "Presets", "Sources", "FtfSource_Prop3D.asset")
BIKE_DIR = os.path.join(REPO, "Assets", "Game", "Audio", "Bike")
TRAFFIC_DIR = os.path.join(REPO, "Assets", "Iwatsuki", "Audio", "Traffic")   # IwWorldBuilder.TrafficAudioDir
# clips as GameAssembler.Bike.WireBikeAudio wires them
CLIPS = {
    "tyreAsphalt": (BIKE_DIR, "Bike_Tyre_Asphalt"), "tyreGrass": (BIKE_DIR, "Bike_Tyre_Grass"), "chain": (BIKE_DIR, "Bike_Chain"),
    "wind": (BIKE_DIR, "Bike_Wind"), "brakeSqueal": (BIKE_DIR, "Bike_Brake_Squeal"), "brakeRub": (BIKE_DIR, "Bike_Brake_Rub"),
    "flatFlap": (BIKE_DIR, "Bike_Flat_Flap"), "chainRattle": (BIKE_DIR, "Bike_Chain_Rattle"), "standUp": (BIKE_DIR, "Bike_Stand_Up"),
    "standDown": (BIKE_DIR, "Bike_Stand_Down"), "lockClick": (BIKE_DIR, "Bike_Lock"), "basketRattle": (BIKE_DIR, "Bike_Basket_Rattle"),
    "freewheel": (TRAFFIC_DIR, "Traffic_Freewheel"), "bell": (TRAFFIC_DIR, "Traffic_Bell"),
}
# mamachari profile (Assets/Game/Content/bike.json)
CRUISE, HARD, BRAKE_DECEL, PUSH = 4.5, 5.8, 3.5, 1.2

# targets (BUILD_PROMPT 8.5 / B3.md), relative to R_E
T_BED = (R_E - 6.0, 2.0)          # riding bed at cruise, ST p50
T_BRAKE_MAX = R_E + 6.0           # brake "up to": a ceiling on M max of the hard-brake event
T_BELL = (R_E + 12.0, 3.0)        # bell M max
TP_MAX = -1.0                     # S§11.3 A-TP


def read_levels():
    """The dB field initialisers of BikeAudio.cs (name -> dB)."""
    src = open(BIKE_CS, encoding="utf-8").read()
    lv = {m.group(1): float(m.group(2)) for m in re.finditer(r"\b(\w+Db)\s*=\s*(-?\d+(?:\.\d+)?)f", src)}
    if "tyreDb" not in lv or "bellDb" not in lv:
        raise SystemExit("could not read the levels from " + BIKE_CS)
    return lv


def read_preset():
    txt = open(PRESET, encoding="utf-8").read()

    def f(k):
        return float(re.search(r"^\s*%s:\s*(-?[\d.]+)" % k, txt, re.M).group(1))
    p = {k: f(k) for k in ("spatialBlend", "rolloff", "minDistance", "maxDistance", "spread", "dopplerLevel", "volume")}
    if p["rolloff"] != 0:
        raise SystemExit("Prop3D roll-off is not Logarithmic (0): the distance model here does not apply")
    return p


def db(x):
    return 0.0 if x <= -79.0 else 10 ** (x / 20.0)        # BikeAudio.Db


def c01(x):
    return min(1.0, max(0.0, x))


class Sim:
    def __init__(self, levels, dist, fps):
        self.lv = dict(levels)
        self.pre = read_preset()
        self.dist = dist
        self.fps = fps
        self.clips = {}
        for k, (d, n) in CLIPS.items():
            x = tl.read(os.path.join(d, n + ".wav"))
            if x.shape[1] != 1:
                raise SystemExit(n + ": expected mono")
            self.clips[k] = x[:, 0]

    def dist_gain(self):
        return self.pre["volume"] * min(1.0, self.pre["minDistance"] / self.dist)

    # ---- BikeAudio.Update for one frame: {source: (clip key, volume, pitch)}
    def frame(self, v, ridden, pushed, pedal, brake, grass, cond):
        L = self.lv
        rolling = ridden or pushed
        u = c01(v / 4.5)
        pedal = ridden and pedal
        brake = brake if ridden else 0.0
        out = {}
        out["tyre"] = ("tyreGrass" if grass else "tyreAsphalt",
                       db(L["tyreDb"]) * u ** 0.8 if rolling and v > 0.2 else 0.0, 0.8 + 0.35 * v / 5.8)
        out["chain"] = ("chain", db(L["chainDb"]) * c01(v / 2.0) if pedal else 0.0, 0.6 + 0.45 * v / 4.5)
        out["free"] = ("freewheel", db(L["freewheelDb"]) * c01(v / 3.0) if rolling and not pedal and v > 0.5 and cond != "chainoff" else 0.0,
                       0.7 + 0.5 * v / 5.8)
        out["wind"] = ("wind", db(L["windDb"]) * c01((v - 3.0) / 2.8) if ridden and v > 3.0 else 0.0, 0.9 + 0.2 * u)
        out["rub"] = ("brakeRub", db(L["rubDb"]) * brake * c01(v / 2.0) if ridden and brake > 0.05 and v > 0.3 else 0.0, 0.9 + 0.2 * u)
        out["squeal"] = ("brakeSqueal", db(L["squealDb"]) * c01((v - 1.5) / 2.0) if ridden and brake > 0.6 and v > 1.5 else 0.0,
                         0.97 + 0.06 * u)
        out["flap"] = ("flatFlap", db(L["flapDb"]) if rolling and cond == "flat" and v > 0.2 else 0.0, min(2.0, max(0.3, v / 1.0)))
        out["rattle"] = ("chainRattle", db(L["rattleDb"]) * c01(v / 2.0) if rolling and cond == "chainoff" and v > 0.3 else 0.0,
                         0.9 + 0.2 * u)
        return out

    # ---- render a timeline: states = list of per-frame kwargs for frame(); shots = [(time s, clip key, level name)]
    def render(self, states, shots=(), only=None):
        n_f = FS // self.fps
        total = len(states) * n_f
        mix = np.zeros(total)
        srcs = {}                                    # source -> [playing, pos, last vol, clip key]
        ramp = np.arange(1, n_f + 1) / n_f
        for i, st in enumerate(states):
            for name, (ck, vol, pitch) in self.frame(**st).items():
                s = srcs.setdefault(name, [False, 0.0, 0.0, ck])
                if s[3] != ck:                       # surface change: clip swap keeps playing from 0 (BikeAudio: sTyre.Play())
                    s[3], s[1] = ck, 0.0
                if vol > 1e-4:
                    if not s[0]:
                        s[0], s[1], s[2] = True, 0.0, 0.0
                elif s[0]:
                    s[0], s[2] = False, 0.0
                    continue
                if not s[0] or (only is not None and name not in only):
                    s[2] = vol
                    if s[0]:
                        s[1] = (s[1] + pitch * n_f) % len(self.clips[ck])
                    continue
                x = self.clips[ck]
                pos = s[1] + pitch * np.arange(n_f)
                i0 = np.floor(pos).astype(np.int64)
                fr = pos - i0
                a, b = x[i0 % len(x)], x[(i0 + 1) % len(x)]
                g = s[2] + (vol - s[2]) * ramp
                mix[i * n_f:(i + 1) * n_f] += (a + (b - a) * fr) * g
                s[1] = (s[1] + pitch * n_f) % len(x)
                s[2] = vol
        for t, ck, lvl in shots:
            if only is not None and "shot" not in only:
                continue
            x = self.clips[ck] * db(self.lv[lvl])
            k = int(round(t * FS))
            m = min(len(x), total - k)
            mix[k:k + m] += x[:m]
        return mix * self.dist_gain()


def stereo(mono):
    """Equal-power centre pan of the mono mix (L = R = x / sqrt 2)."""
    y = mono / np.sqrt(2.0)
    return np.stack([y, y], axis=1)


def measure(mono, lo=None, hi=None):
    """ST p50 (between lo and hi s), M max (between lo and hi s), TP centred, TP hard-panned."""
    st = stereo(mono)
    t, v = tl.am.momentary(st, FS)
    sel = np.isfinite(v)
    if lo is not None:
        sel &= t >= lo
    if hi is not None:
        sel &= t <= hi
    mm = float(np.max(v[sel])) if sel.any() else -np.inf
    return {"st": tl.st_median(st, lo, hi), "mmax": mm, "tp": tl.tp_db(st), "tphard": tl.tp_db(mono)}


# ---- cases
def steady(secs, fps, **kw):
    return [dict(kw) for _ in range(int(secs * fps))]


def brake_states(fps, pre_s=6.0, post_s=2.0):
    """Cruise for pre_s, then pedal off + brake 1 until the standstill (RideMath.StepSpeed, flat), then brake released."""
    dt = 1.0 / fps
    st = steady(pre_s, fps, v=CRUISE, ridden=True, pushed=False, pedal=True, brake=0.0, grass=False, cond="ok")
    v, t_stop = CRUISE, None
    i = 0
    while v > 0.0:
        a = -((0.15 + 0.004 * v * v) + BRAKE_DECEL * 1.0)
        st.append(dict(v=v, ridden=True, pushed=False, pedal=False, brake=1.0, grass=False, cond="ok"))
        v = max(0.0, v + a * dt)
        i += 1
    t_stop = i * dt
    st += steady(post_s, fps, v=0.0, ridden=True, pushed=False, pedal=False, brake=0.0, grass=False, cond="ok")
    return st, pre_s, t_stop


def run_cases(sim, verbose=True):
    fps = sim.fps
    R = {}
    ride = dict(ridden=True, pushed=False, brake=0.0, cond="ok")
    # 1 cruise, pedalling, asphalt (tyre + chain + wind; BikeAudio plays the freewheel only when not pedalling)
    m = sim.render(steady(20, fps, v=CRUISE, pedal=True, grass=False, **ride))
    R["cruise"] = measure(m, 3.0, 20.0)
    R["cruise"]["parts"] = {k: measure(sim.render(steady(20, fps, v=CRUISE, pedal=True, grass=False, **ride), only={k}), 3.0, 20.0)["st"]
                            for k in ("tyre", "chain", "wind")}
    # 2 coasting at 4.5 m/s (tyre + freewheel + wind; steady, the loudest coast: real coasting slows by the drag)
    m = sim.render(steady(20, fps, v=CRUISE, pedal=False, grass=False, **ride))
    R["coast"] = measure(m, 3.0, 20.0)
    # 3 hard brake from cruise
    states, t0, t_stop = brake_states(fps)
    m = sim.render(states)
    R["brake"] = measure(m, t0, t0 + t_stop + 0.4)
    R["brake"]["squeal"] = measure(sim.render(states, only={"squeal"}), t0, t0 + t_stop + 0.4)["mmax"]
    R["brake"]["t_stop"] = t_stop
    # 4 bell ring (alone; and over the cruise bed)
    R["bell"] = measure(sim.render(steady(3, fps, v=0.0, pedal=False, grass=False, **ride), shots=[(0.5, "bell", "bellDb")]))
    R["bell"]["withbed"] = measure(sim.render(steady(10, fps, v=CRUISE, pedal=True, grass=False, **ride),
                                              shots=[(6.0, "bell", "bellDb")]), 5.5, 8.0)["mmax"]
    # 5 rolling on grass at cruise, pedalling
    R["grass"] = measure(sim.render(steady(20, fps, v=CRUISE, pedal=True, grass=True, **ride)), 3.0, 20.0)
    # 6 flat tyre, pushed at the push speed (tyre + freewheel + flap; not ridden: no chain, wind, brakes)
    R["flat"] = measure(sim.render(steady(20, fps, v=PUSH, ridden=False, pushed=True, pedal=False, brake=0.0, grass=False, cond="flat")),
                        3.0, 20.0)
    # one-shots (alone): stand, lock, basket
    for ck, lvl in (("standUp", "standDb"), ("standDown", "standDb"), ("lockClick", "lockDb"), ("basketRattle", "basketDb")):
        R["shot:" + ck] = measure(sim.render(steady(2, fps, v=0.0, pedal=False, grass=False, **ride), shots=[(0.5, ck, lvl)]))
    return R


def f(v):
    return "   -  " if v is None or not np.isfinite(v) else "%6.1f" % v


def report(sim, R):
    L = sim.lv
    print("BikeAudio levels (dB): " + "  ".join("%s %.1f" % (k, v) for k, v in L.items()))
    print("Prop3D: log roll-off, min %.1f m, max %.0f m; listener at %.2f m -> distance gain %.2f dB; Props/Foley/Master 0 dB (Play)."
          % (sim.pre["minDistance"], sim.pre["maxDistance"], sim.dist, 20 * np.log10(sim.dist_gain())))
    print("R_E = %.1f LUFS. ST p50 over 3-20 s of a steady 20 s run; M max over the event. TP = centred, TPhard = one side (mono)." % R_E)
    print()
    print("%-26s %7s %7s %7s %7s %7s" % ("case", "ST p50", "vs R_E", "M max", "TP", "TPhard"))

    def row(name, r, use_st=True):
        ref = r["st"] if use_st else r["mmax"]
        print("%-26s %s %s %s %s %s" % (name, f(r["st"] if use_st else None), ("%+7.1f" % (ref - R_E)) if np.isfinite(ref) else "     - ",
                                         f(r["mmax"]), f(r["tp"]), f(r["tphard"])))
    row("cruise 4.5 pedal asphalt", R["cruise"])
    print("   parts (ST p50): " + "  ".join("%s %s" % (k, f(v)) for k, v in R["cruise"]["parts"].items()))
    row("coast 4.5 asphalt", R["coast"])
    row("hard brake from 4.5", R["brake"], use_st=False)
    print("   squeal alone M max %s; stop after %.2f s" % (f(R["brake"]["squeal"]), R["brake"]["t_stop"]))
    row("bell (alone)", R["bell"], use_st=False)
    print("   bell over the cruise bed: M max %s" % f(R["bell"]["withbed"]))
    row("grass 4.5 pedal", R["grass"])
    row("flat tyre push 1.2", R["flat"])
    for k in R:
        if k.startswith("shot:"):
            row("one-shot " + k[5:], R[k], use_st=False)
    print()
    return targets(R)


def targets(R):
    res = []

    def line(ok, text):
        res.append(ok)
        print("  %s  %s" % ("PASS" if ok else "FAIL", text))
    print("Targets (BUILD_PROMPT 8.5 / B3.md):")
    v = R["cruise"]["st"]
    line(abs(v - T_BED[0]) <= T_BED[1], "riding bed at cruise ST p50 = R_E-6 +-2 (%.1f): %.1f (%+.1f)" % (T_BED[0], v, v - T_BED[0]))
    v = R["brake"]["mmax"]
    line(v <= T_BRAKE_MAX, "hard brake M max <= R_E+6 (%.1f): %.1f (%+.1f)" % (T_BRAKE_MAX, v, v - T_BRAKE_MAX))
    v = R["bell"]["mmax"]
    line(abs(v - T_BELL[0]) <= T_BELL[1], "bell M max = R_E+12 +-3 (%.1f): %.1f (%+.1f)" % (T_BELL[0], v, v - T_BELL[0]))
    for k, r in R.items():
        line(r["tphard"] <= TP_MAX, "true peak <= %.1f dBTP, %s: %.2f (hard-panned; centred %.2f)" % (TP_MAX, k, r["tphard"], r["tp"]))
    n_fail = res.count(False)
    print("TOTAL %d PASS %d FAIL" % (len(res) - n_fail, n_fail))
    return n_fail


def calibrate(sim, R):
    """Offsets to the target centres: one common offset for the riding bed (tyre, chain, wind keep their balance; gains are linear, so
    one measurement is exact), bellDb to the bell centre, squealDb only if the brake event is above its ceiling (bisection, the event
    is a mix). Then the report again with those values."""
    new = dict(sim.lv)
    d_bed = T_BED[0] - R["cruise"]["st"]
    for k in ("tyreDb", "chainDb", "windDb"):
        new[k] = sim.lv[k] + d_bed
    d_bell = T_BELL[0] - R["bell"]["mmax"]
    new["bellDb"] = sim.lv["bellDb"] + d_bell
    print("calibration (round to 0.1 dB and copy into BikeAudio.cs; one offset per target):")
    print("  riding bed: %+.2f dB on tyreDb, chainDb, windDb -> %s" % (d_bed, ", ".join("%s %.1f" % (k, new[k]) for k in ("tyreDb", "chainDb", "windDb"))))
    print("  bell: %+.2f dB -> bellDb %.1f" % (d_bell, new["bellDb"]))
    probe = Sim.__new__(Sim)
    probe.__dict__.update(sim.__dict__)
    probe.lv = dict(new)
    states, t0, t_stop = brake_states(sim.fps)
    mm = measure(probe.render(states), t0, t0 + t_stop + 0.4)["mmax"]
    if mm > T_BRAKE_MAX:
        lo, hi = -80.0, new["squealDb"]
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            probe.lv["squealDb"] = mid
            if measure(probe.render(states), t0, t0 + t_stop + 0.4)["mmax"] > T_BRAKE_MAX:
                hi = mid
            else:
                lo = mid
        new["squealDb"] = lo
        print("  brake: above the ceiling with the new bed -> squealDb %.1f (M max = R_E+6)" % lo)
    else:
        print("  brake: %.1f <= ceiling %.1f with the new bed, squealDb unchanged (%.1f)" % (mm, T_BRAKE_MAX, new["squealDb"]))
    for k, v in new.items():
        if v > 0.0:
            print("  WARNING %s = %.1f dB > 0: an AudioSource volume is capped at 1; the clip itself would have to be louder" % (k, v))
    print()
    print("---- report with the calibrated values (rounded to 0.1 dB) ----")
    sim.lv = {k: round(v, 1) for k, v in new.items()}
    return report(sim, run_cases(sim))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--set", default="", help="name=dB,... overrides of the BikeAudio levels")
    ap.add_argument("--dist", type=float, default=1.2, help="listener distance from the bike's sources (m)")
    ap.add_argument("--fps", type=int, default=60)
    a = ap.parse_args()
    lv = read_levels()
    for kv in filter(None, a.set.split(",")):
        k, v = kv.split("=")
        if k not in lv:
            raise SystemExit("unknown level " + k)
        lv[k] = float(v)
    sim = Sim(lv, a.dist, a.fps)
    R = run_cases(sim)
    n_fail = report(sim, R)
    if a.calibrate:
        print()
        calibrate(sim, R)
    sys.exit(0 if n_fail == 0 or a.calibrate else 1)


if __name__ == "__main__":
    main()
