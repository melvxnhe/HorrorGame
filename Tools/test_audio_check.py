#!/usr/bin/env python3
"""test_audio_check.py - proves audio_check.py on synthetic signals (no game data).

    /home/user/ftf_audio_work/venv/bin/python Tools/test_audio_check.py

Positive controls must give no FAIL on the checks they target, negative controls must FAIL the targeted check:
asset hygiene (good bed / dual-mono bed / click at the loop seam / 44.1 kHz / clipped sting / footstep set spread),
and render targets (anchor, bed levels, +12 dB step with 0.75 s ramp, step train at 0.725 s with event log, repeats, jitter,
night - evening steps, pre-dip + big sting ratio, true peak, LRA, roll-off, mono pan law, silence share, menu cut, rig switch).
Exit code 0 only if every test passes.
"""
from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import audio_check as ac  # noqa: E402

am = ac.am
FS = 48000


# ---------------------------------------------------------------------------------------------------
# signal builders
# ---------------------------------------------------------------------------------------------------
def periodic_noise(dur, shape, seed):
    """Noise with magnitude `shape(f)`, built in the frequency domain with random phases: exactly periodic (a seamless loop)."""
    n = int(dur * FS)
    f = np.fft.rfftfreq(n, 1 / FS)
    ph = np.random.default_rng(seed).uniform(0, 2 * np.pi, len(f))
    spec = shape(f) * np.exp(1j * ph)
    spec[0] = 0
    return np.fft.irfft(spec, n)


def bed_shape(f):  # 40-240 Hz at 0 dB, everything else -50 dB: >99 % below 250 Hz, centroid ~140 Hz
    return np.where((f >= 40) & (f <= 240), 1.0, 10 ** (-50 / 20)) * (f < 12000)


def stereo_bed(dur, corr, seed=1, peak_db=-8.0):
    a, b = periodic_noise(dur, bed_shape, seed), periodic_noise(dur, bed_shape, seed + 100)
    L, R = a, corr * a + np.sqrt(max(0.0, 1 - corr ** 2)) * b
    x = np.stack([L, R], 1)
    return x * 10 ** (peak_db / 20) / np.max(np.abs(x))


def lp_noise(dur, seed, fc=250.0, stereo=True):
    rng = np.random.default_rng(seed)
    n = int(dur * FS)
    sos = signal.butter(4, fc, fs=FS, output="sos")
    x = np.stack([signal.sosfilt(sos, rng.standard_normal(n)) for _ in range(2 if stereo else 1)], 1)
    return x


def set_k_level(x, target):
    """Scale so that the ungated K-weighted level (= ST p50 for a steady signal) is `target` LUFS."""
    return x * 10 ** ((target - am.k_weighted_level(x, FS)) / 20)


def write(path, x, fs=FS):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sf.write(path, x, fs, subtype="FLOAT")
    return path


def write_events(path, rows):
    """rows: dicts with t,cue,clip,gainDb,pitch,x,y,z,group,surface,note."""
    cols = ["t", "cue", "clip", "gainDb", "pitch", "x", "y", "z", "group", "surface", "note"]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write(",".join(str(r.get(c, "")) for c in cols) + "\n")
    return path


def band_sting(dur, t60, seed, lo=1000, hi=3000, attack=0.02):
    n = int(dur * FS)
    rng = np.random.default_rng(seed)
    sos = signal.butter(4, [lo, hi], btype="band", fs=FS, output="sos")
    x = signal.sosfilt(sos, rng.standard_normal(n))
    t = np.arange(n) / FS
    env = 10 ** (-3.0 * t / t60) * np.minimum(1.0, t / attack)  # amplitude decays 60 dB in t60 s
    return x * env


def burst(dur=0.15, seed=0, tau=0.03):
    n = int(dur * FS)
    t = np.arange(n) / FS
    x = np.random.default_rng(seed).standard_normal(n)
    x = signal.sosfilt(signal.butter(2, [100, 900], btype="band", fs=FS, output="sos"), x)
    return x * np.exp(-t / tau) * np.minimum(1.0, t / 0.002)


def step_train(period, n, total, level_db=None, seed=3, start=1.0):
    """Stereo (dual-ish) train of bursts at start + k*period."""
    x = np.zeros((int(total * FS), 2))
    times = [start + k * period for k in range(n)]
    for k, t in enumerate(times):
        b = burst(seed=seed + k % 5)
        i = int(round(t * FS))
        x[i:i + len(b), 0] += b
        x[i:i + len(b), 1] += b
    if level_db is not None:
        seg = am.segment(x, FS, times[0], times[0] + 0.30)
        x *= 10 ** ((level_db - am.k_weighted_level(seg, FS)) / 20)
    return x, times


def feet_rows(times, clips=("a", "b", "c", "d", "e"), seed=5, repeat_at=None, pitch=(0.97, 1.03), gain=(-1.0, 1.0)):
    rng = np.random.default_rng(seed)
    rows, last = [], None
    for k, t in enumerate(times):
        c = clips[k % len(clips)]
        if repeat_at is not None and k == repeat_at:
            c = rows[-1]["clip"]
        rows.append(dict(t=f"{t:.4f}", cue="footstep", clip=c, gainDb=f"{rng.uniform(*gain):.3f}",
                         pitch=f"{rng.uniform(*pitch):.4f}", surface="wood", group="Footsteps"))
    return rows


def run(*argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = ac.main(list(argv))
    rows = [ln.split(" ") for ln in buf.getvalue().splitlines() if ln.split(" ")[0] in ("PASS", "FAIL", "INFO", "WAIVE")]
    return code, rows, buf.getvalue()


def status(rows, check_prefix, file=None):
    """Statuses of every PASS/FAIL row whose check starts with the prefix."""
    return [r[0] for r in rows if r[2].startswith(check_prefix) and r[0] != "INFO" and (file is None or r[1] == file)]


def value(rows, check_prefix):
    for r in rows:
        if r[2].startswith(check_prefix):
            return float(r[3])
    raise KeyError(check_prefix)


# ---------------------------------------------------------------------------------------------------
class AssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        r = cls.td.name
        cls.beds = os.path.join(r, "Ambience", "Beds")
        write(os.path.join(cls.beds, "bed_night_good.wav"), stereo_bed(130, 0.45, 1))
        write(os.path.join(cls.beds, "bed_night_dualmono.wav"), np.repeat(stereo_bed(130, 0.45, 2)[:, :1], 2, 1))
        click = stereo_bed(130, 0.45, 3)
        click[-8:, :] = 0.6  # step at the wrap
        write(os.path.join(cls.beds, "bed_night_click.wav"), click)
        write(os.path.join(cls.beds, "bed_night_44k.wav"), stereo_bed(130, 0.45, 4)[::1][:int(130 * 44100)], 44100)
        gap = stereo_bed(130, 0.45, 5)
        gap[60 * FS:80 * FS] = 0  # 20 s dropout (15 % of the loop: moves ST p10)
        write(os.path.join(cls.beds, "bed_night_gap.wav"), gap)
        write(os.path.join(cls.beds, "bed_evening_wrongwidth.wav"), stereo_bed(130, 0.2, 6))
        st = os.path.join(r, "Stingers")
        s = band_sting(9.0, 4.0, 7)
        s *= 10 ** (-3.0 / 20) / np.max(np.abs(s))
        write(os.path.join(st, "big_sting_good.wav"), s)
        c = s.copy()
        c[10000:10040] = 1.0
        c = np.clip(c * 3, -1, 1)
        write(os.path.join(st, "big_sting_clipped.wav"), c)
        short = band_sting(1.5, 0.8, 8)
        short *= 10 ** (-3.0 / 20) / np.max(np.abs(short))
        write(os.path.join(st, "big_sting_short.wav"), short)
        # AM4c RA-5: located events (S§6.2: mono, rise <= 10 ms): a sharp knock (two hits, the second louder), a bark that swells for 100 ms, a stereo knock
        def hit(at, amp, n=int(0.2 * FS), seed=0):
            h = np.zeros(n)
            m = int(0.12 * FS)
            h[at:at + m] += amp * np.random.default_rng(seed).standard_normal(m) * np.exp(-np.arange(m) / (0.03 * FS)) * np.minimum(1.0, np.arange(m) / (0.003 * FS))
            return h
        kn = np.zeros(int(0.8 * FS))
        kn[:int(0.12 * FS)] += hit(0, 0.3, int(0.12 * FS), 21)[:int(0.12 * FS)]
        kn[int(0.3 * FS):int(0.42 * FS)] += hit(0, 0.6, int(0.12 * FS), 22)[:int(0.12 * FS)]
        kn *= 10 ** (-3.0 / 20) / np.max(np.abs(kn))
        write(os.path.join(st, "FtfEvent_TestKnock.wav"), kn[:, None])
        write(os.path.join(st, "FtfEvent_TestKnockStereo.wav"), np.stack([kn, kn * 0.9], 1))
        nb = int(0.8 * FS)
        bark = np.random.default_rng(23).standard_normal(nb) * np.exp(-np.arange(nb) / (0.15 * FS)) * np.minimum(1.0, np.arange(nb) / (0.1 * FS))
        bark *= 10 ** (-3.0 / 20) / np.max(np.abs(bark))
        os.makedirs(os.path.join(r, "Ambience"), exist_ok=True)
        write(os.path.join(r, "Ambience", "FtfDog_Test.wav"), bark[:, None])
        good = os.path.join(r, "Foley", "Footsteps", "Wood")
        bad = os.path.join(r, "Foley", "Footsteps", "Carpet")
        for k in range(5):
            b = np.pad(burst(0.25, seed=10 + k, tau=0.05), (0, 0))
            write(os.path.join(good, f"w{k}.wav"), set_k_level(b, -30.0 + 0.2 * k))
            write(os.path.join(bad, f"c{k}.wav"), set_k_level(b, -30.0 - 1.4 * k))  # 5.6 LU spread
        cls.root = r

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def test_located_events_mono_and_rise(self):
        """AM4c RA-5 (S§6.2 "located events: mono, rise <= 10 ms"): the knock is judged on its FIRST attack (its later hit is louder), the swelling bark fails, a stereo file fails."""
        _, rows, out = run("assets", os.path.join(self.root, "Stingers", "FtfEvent_TestKnock.wav"))
        self.assertIn("category located", out)
        self.assertEqual(status(rows, "A-RISE.rise_ms"), ["PASS"], out)
        self.assertEqual(status(rows, "A-ASSET.channels"), ["PASS"], out)
        _, rows, out = run("assets", os.path.join(self.root, "Stingers", "FtfEvent_TestKnockStereo.wav"))
        self.assertEqual(status(rows, "A-ASSET.channels"), ["FAIL"], out)
        code, rows, out = run("assets", os.path.join(self.root, "Ambience", "FtfDog_Test.wav"))
        self.assertIn("category located", out)
        self.assertEqual(status(rows, "A-RISE.rise_ms"), ["FAIL"], out)
        self.assertEqual(code, 1)

    def test_good_bed_passes_everything(self):
        code, rows, _ = run("assets", os.path.join(self.beds, "bed_night_good.wav"))
        f = [r for r in rows if r[0] == "FAIL"]
        self.assertEqual(f, [], f)
        for chk in ("A-ASSET.rate_hz", "A-ASSET.true_peak", "A-ASSET.clip_runs", "A-ASSET.stereo_corr", "A-LOOP.seamless",
                    "A-LOOP.silence_run", "A-LOOP.st_p10", "A-SPEC.share_below_250hz", "A-SPEC.presence_db", "A-SPEC.centroid_hz",
                    "A-WIDTH.corr", "A-LOOP.min_length"):
            self.assertEqual(status(rows, chk), ["PASS"], chk)
        self.assertEqual(code, 0)

    def test_dual_mono_rejected(self):
        code, rows, _ = run("assets", os.path.join(self.beds, "bed_night_dualmono.wav"))
        self.assertEqual(status(rows, "A-ASSET.stereo_corr"), ["FAIL"])
        self.assertEqual(status(rows, "A-WIDTH.corr"), ["FAIL"])
        self.assertEqual(code, 1)

    def test_click_at_loop_seam(self):
        code, rows, _ = run("assets", os.path.join(self.beds, "bed_night_click.wav"))
        self.assertEqual(status(rows, "A-LOOP.seamless"), ["FAIL"])
        self.assertEqual(code, 1)

    def test_wrong_rate(self):
        _, rows, _ = run("assets", os.path.join(self.beds, "bed_night_44k.wav"))
        self.assertEqual(status(rows, "A-ASSET.rate_hz"), ["FAIL"])

    def test_dropout_in_loop(self):
        _, rows, _ = run("assets", os.path.join(self.beds, "bed_night_gap.wav"))
        self.assertEqual(status(rows, "A-LOOP.silence_run"), ["FAIL"])
        self.assertEqual(status(rows, "A-LOOP.st_p10"), ["FAIL"])

    def test_evening_bed_width_target(self):
        _, rows, _ = run("assets", os.path.join(self.beds, "bed_evening_wrongwidth.wav"))
        self.assertEqual(status(rows, "A-WIDTH.corr"), ["FAIL"])  # corr 0.2 outside 0.5-0.85

    def test_sidecar_overrides_category(self):
        p = os.path.join(self.beds, "bed_night_good.wav")
        sc = p + ".check.json"
        with open(sc, "w") as fh:
            fh.write('{"category": "bed_evening"}')
        try:
            _, rows, _ = run("assets", p)
            self.assertEqual(status(rows, "A-WIDTH.corr"), ["FAIL"])  # 0.45 is outside the evening range 0.5-0.85
        finally:
            os.remove(sc)

    def test_sting(self):
        _, rows, _ = run("assets", os.path.join(self.root, "Stingers", "big_sting_good.wav"))
        self.assertEqual([r for r in rows if r[0] == "FAIL"], [], rows)
        for chk in ("A-STING-SPEC.centroid_hz", "A-STING-SPEC.share_below_250hz", "A-RISE.rise_ms", "A-T20.t20_s", "A-ASSET.true_peak"):
            self.assertEqual(status(rows, chk), ["PASS"], chk)
        t20 = value(rows, "A-T20.t20_s")
        self.assertAlmostEqual(t20, 4.0, delta=0.5)

    def test_clipped_sting_fails(self):
        _, rows, _ = run("assets", os.path.join(self.root, "Stingers", "big_sting_clipped.wav"))
        self.assertEqual(status(rows, "A-ASSET.clip_runs"), ["FAIL"])
        self.assertEqual(status(rows, "A-ASSET.true_peak"), ["FAIL"])

    def test_short_sting_not_enough_tail(self):
        _, rows, _ = run("assets", os.path.join(self.root, "Stingers", "big_sting_short.wav"))
        self.assertIn("FAIL", status(rows, "A-T20"))

    def test_footstep_set_spread(self):
        code, rows, _ = run("assets", os.path.join(self.root, "Foley"))
        self.assertEqual(status(rows, "A-FEET-SET", "Wood/"), ["PASS"])
        self.assertEqual(status(rows, "A-FEET-SET", "Carpet/"), ["FAIL"])
        self.assertEqual(status(rows, "A-UNIQ"), ["PASS", "PASS"])
        self.assertEqual(code, 1)

    def test_voice_edges(self):
        # S§7 trim: 50 ms of silence before / after the speech (AM3e); a take that starts on the first consonant has 0 ms
        fs = 48000
        rng = np.random.default_rng(7)
        speech = 0.1 * rng.standard_normal(fs)
        lead, tail = ac.voice_edges_ms(np.concatenate([np.zeros(2400), speech, np.zeros(2400)]), fs)
        self.assertEqual((round(lead), round(tail)), (50, 50))
        lead, tail = ac.voice_edges_ms(np.concatenate([speech, np.zeros(2400)]), fs)
        self.assertEqual((round(lead), round(tail)), (0, 50))
        lo, hi = ac.lim("VOICE-EDGE")
        self.assertTrue(lo <= 50 <= hi and not lo <= 0 <= hi)


# ---------------------------------------------------------------------------------------------------
class RenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.TemporaryDirectory()
        cls.d = cls.td.name

    @classmethod
    def tearDownClass(cls):
        cls.td.cleanup()

    def p(self, name):
        return os.path.join(self.d, name)

    # ---- levels ---------------------------------------------------------------------------------
    def test_anchor_and_bed_levels(self):
        x = set_k_level(lp_noise(60, 1), -30.0)
        w = write(self.p("anch.wav"), x)
        code, rows, _ = run("render", w, "--target", "A-ANCH,A-TP")
        self.assertEqual(status(rows, "A-ANCH"), ["PASS"])
        bed = write(self.p("bed.wav"), set_k_level(lp_noise(60, 2), -31.1))
        _, rows, _ = run("render", bed, "--target", "A-BED-E")
        self.assertEqual(status(rows, "A-BED"), ["PASS"])
        _, rows, _ = run("render", bed, "--target", "A-BED-N")
        self.assertEqual(status(rows, "A-BED"), ["FAIL"])  # 8.5 LU too loud for night
        loud = write(self.p("loud.wav"), set_k_level(lp_noise(60, 2), -27.0))
        _, rows, _ = run("render", loud, "--target", "A-ANCH")
        self.assertEqual(status(rows, "A-ANCH"), ["FAIL"])

    def test_quiet(self):
        w = write(self.p("quiet_n.wav"), set_k_level(lp_noise(60, 3), -53.6))
        _, rows, _ = run("render", w, "--target", "A-QUIET-N,A-SIL")
        self.assertEqual(status(rows, "A-QUIET"), ["PASS"])
        self.assertEqual(status(rows, "A-SIL"), ["PASS"])
        x = lp_noise(60, 3)
        x[20 * FS:26 * FS] = 0
        w = write(self.p("quiet_hole.wav"), set_k_level(x, -53.6))
        _, rows, _ = run("render", w, "--target", "A-SIL")
        self.assertEqual(status(rows, "A-SIL"), ["FAIL"])

    @staticmethod
    def stepped_bed(db_step, ramp_s, t=20.0, total=50.0, seed=4, fc=8000.0):
        # broadband bed: the 50 ms envelope of noise below 250 Hz scatters by +-0.1 s in the 10-90 % reading (see ramp_10_90)
        base = set_k_level(lp_noise(total, seed, fc=fc), -43.1)
        tt = np.arange(len(base)) / FS
        g = np.clip((tt - t) / ramp_s, 0, 1) * db_step
        return base * (10 ** (g / 20))[:, None]

    def test_bed_step_and_ramp(self):
        w = write(self.p("step_ok.wav"), self.stepped_bed(12.0, 0.75))
        _, rows, _ = run("render", w, "--target", "A-STEP-BED-E,A-RAMP", "--t", "20")
        self.assertEqual(status(rows, "A-STEP-BED"), ["PASS"], rows)
        self.assertEqual(status(rows, "A-RAMP"), ["PASS"], rows)
        self.assertAlmostEqual(value(rows, "A-RAMP.t10_90"), 0.60, delta=0.08)
        w = write(self.p("step_bad_db.wav"), self.stepped_bed(9.0, 0.75))
        _, rows, _ = run("render", w, "--target", "A-STEP-BED-E", "--t", "20")
        self.assertEqual(status(rows, "A-STEP-BED"), ["FAIL"])
        w = write(self.p("step_slow.wav"), self.stepped_bed(12.0, 1.5))
        _, rows, _ = run("render", w, "--target", "A-RAMP", "--t", "20")
        self.assertEqual(status(rows, "A-RAMP"), ["FAIL"], rows)
        w = write(self.p("step_n.wav"), self.stepped_bed(14.0, 0.75))
        _, rows, _ = run("render", w, "--target", "A-STEP-BED-N", "--t", "20")
        self.assertEqual(status(rows, "A-STEP-BED"), ["PASS"])

    # ---- footsteps --------------------------------------------------------------------------------
    def test_footsteps(self):
        x, times = step_train(0.725, 40, 33.0, level_db=-35.5)
        w = write(self.p("feet_e.wav"), x)
        ev = write_events(self.p("feet_e.csv"), feet_rows(times))
        code, rows, _ = run("render", w, "--target", "A-INT,A-REP,A-JIT,A-FEET-E", "--events", ev, "--mode", "walk",
                            "--window", "0.5,29.0")
        for chk in ("A-INT.log_mean", "A-INT.log_sd", "A-INT.detected_mean", "A-REP", "A-JIT", "A-FEET-E"):
            self.assertTrue(status(rows, chk) and all(s == "PASS" for s in status(rows, chk)), (chk, rows))
        # wrong interval
        x2, t2 = step_train(0.80, 36, 33.0, level_db=-35.5)
        w2 = write(self.p("feet_slow.wav"), x2)
        ev2 = write_events(self.p("feet_slow.csv"), feet_rows(t2))
        _, rows, _ = run("render", w2, "--target", "A-INT", "--events", ev2)
        self.assertIn("FAIL", status(rows, "A-INT.log_mean"))
        self.assertIn("FAIL", status(rows, "A-INT.detected_mean"))
        # sprint
        x3, t3 = step_train(0.599, 40, 28.0, level_db=-35.5)
        w3 = write(self.p("feet_sprint.wav"), x3)
        ev3 = write_events(self.p("feet_sprint.csv"), feet_rows(t3))
        _, rows, _ = run("render", w3, "--target", "A-INT", "--events", ev3, "--mode", "sprint")
        self.assertTrue(all(s == "PASS" for s in status(rows, "A-INT")), rows)

    def test_int_by_speed(self):
        # AM2 Lead condition 5: a slow leg (0.9 s gaps, minspd 0.4) is excluded by the measured speed, the rest is judged; old logs fall back to the window
        t = [1.0]
        for k in range(40):
            t.append(t[-1] + (0.9 if k in (10, 11, 25) else 0.725))
        x, _ = step_train(0.725, 40, 33.0, level_db=-35.5)
        rows_ = feet_rows(t)
        for k, r in enumerate(rows_):
            slow = k in (11, 12, 26)
            r["note"] = "foot %d speed %s minspd %s sprint 0 idx %d" % (k % 2, "1.5", "0.4" if slow else "1.5", k)
        ev = write_events(self.p("int_speed.csv"), rows_)
        w = write(self.p("int_speed.wav"), np.zeros((FS * 40, 2)))
        _, rows, out = run("render", w, "--target", "A-INT", "--events", ev, "--mode", "walk")
        self.assertEqual(status(rows, "A-INT.log_mean"), ["PASS"], out)
        self.assertEqual(status(rows, "A-INT.log_sd"), ["PASS"], out)
        self.assertIn("kept_37_excluded_3_of_40", out)
        # sprint mode: no interval at 2 m/s
        _, rows, out = run("render", w, "--target", "A-INT", "--events", ev, "--mode", "sprint")
        self.assertEqual(status(rows, "A-INT.log_mean"), ["FAIL"], out)

    def test_still_detects_steps(self):
        x, times = step_train(0.725, 10, 12.0, level_db=-35.5)
        w = write(self.p("still_bad.wav"), x)
        _, rows, _ = run("render", w, "--target", "A-STILL", "--window", "1,8")
        self.assertEqual(status(rows, "A-STILL"), ["FAIL"])

    def test_repeat_and_jitter(self):
        t = [1 + 0.725 * k for k in range(20)]
        ev = write_events(self.p("rep.csv"), feet_rows(t, repeat_at=7))
        w = write(self.p("rep.wav"), np.zeros((FS, 2)))
        _, rows, _ = run("render", w, "--target", "A-REP", "--events", ev)
        self.assertEqual(status(rows, "A-REP"), ["FAIL"])
        ev = write_events(self.p("jit_bad.csv"), feet_rows(t, pitch=(0.9, 1.1), gain=(-3, 3)))
        _, rows, _ = run("render", w, "--target", "A-JIT", "--events", ev)
        self.assertEqual(set(status(rows, "A-JIT")), {"FAIL"})
        ev = write_events(self.p("jit_exact.csv"), feet_rows(t, pitch=(1.0, 1.0), gain=(0.0, 0.0)))
        _, rows, _ = run("render", w, "--target", "A-JIT", "--events", ev, "--ep1-exact")
        self.assertEqual(set(status(rows, "A-JIT")), {"PASS"})

    def test_feet_night_vs_evening(self):
        x, times = step_train(0.725, 30, 25.0, level_db=-35.5)
        ev = write_events(self.p("fe.csv"), feet_rows(times))
        we = write(self.p("fe.wav"), x)
        wn = write(self.p("fn.wav"), x * 10 ** (-10.4 / 20))
        _, rows, _ = run("render", wn, "--target", "A-FEET-N", "--events", ev, "--ref", we, "--ref-events", ev)
        self.assertEqual(status(rows, "A-FEET-N"), ["PASS"], rows)
        wn2 = write(self.p("fn2.wav"), x * 10 ** (-6.0 / 20))
        _, rows, _ = run("render", wn2, "--target", "A-FEET-N", "--events", ev, "--ref", we, "--ref-events", ev)
        self.assertEqual(status(rows, "A-FEET-N"), ["FAIL"])
        # pairing only where the clip is equal: shift the night clip names by one -> no equal pair, a FAIL with the reason
        rows_ = feet_rows(times); rows_[3]["clip"] = "z"
        evz = write_events(self.p("fz.csv"), rows_)
        _, rows, out = run("render", wn, "--target", "A-FEET-N", "--events", evz, "--ref", we, "--ref-events", ev)
        self.assertEqual(status(rows, "A-FEET-N"), ["PASS"], out)
        self.assertIn("equal_clip_n=29_of_30", out)
        # evening level 5 LU too loud
        wl = write(self.p("fl.wav"), x * 10 ** (5.0 / 20))
        _, rows, _ = run("render", wl, "--target", "A-FEET-E", "--events", ev)
        self.assertEqual(status(rows, "A-FEET-E.median"), ["FAIL"])

    def test_feet_window_onset_and_clip_length(self):
        # AM2 Lead condition 1 / S§11.3: the step window runs from the detected onset (here 9 ms before the log stamp, as measured in AM2)
        # to onset + clip length / pitch; the clip is found by the log's name under the surface folders (--clips-dir).
        clips = os.path.join(self.d, "clips")
        lib = {}
        for k in range(4):
            for surf, off in (("Wood", 0.0), ("Carpet", 1.0)):
                name = f"FtfStep_{surf}_{k:02d}"
                b = burst(0.20 + 0.05 * k, seed=60 + k, tau=0.04) * 10 ** (off / 20)
                write(os.path.join(clips, surf, name + ".wav"), b[:, None])
                lib[name] = b
        rng = np.random.default_rng(7)
        x = np.zeros((int(20 * FS), 2))
        rows_, expect = [], []
        for i in range(20):
            surf = "Carpet" if i % 4 == 3 else "Wood"
            name = f"FtfStep_{surf}_{i % 4:02d}"
            pitch, gdb = rng.uniform(0.97, 1.03), rng.uniform(-1, 1)
            c = lib[name]
            n = int(round(len(c) / pitch))
            y = np.interp(np.arange(n) * pitch, np.arange(len(c)), c) * 10 ** (gdb / 20)
            stamp = 1.0 + 0.725 * i
            a = int(round((stamp - 0.009) * FS))
            x[a:a + n, 0] += y
            x[a:a + n, 1] += y
            expect.append((surf, am.k_weighted_level(np.stack([y, y], 1), FS)))
            rows_.append(dict(t=f"{stamp:.4f}", cue="step", clip=name, gainDb=f"{gdb:.3f}", pitch=f"{pitch:.4f}", surface=surf, group="Footsteps"))
        scale = -35.5 - float(np.median([v for _, v in expect]))
        x *= 10 ** (scale / 20)
        w = write(self.p("feet_win.wav"), x)
        ev = write_events(self.p("feet_win.csv"), rows_)
        _, rows, out = run("render", w, "--target", "A-FEET-E", "--events", ev, "--clips-dir", clips)
        self.assertIn("onset_matched_20_of_20_clip_found_20_of_20_onset_minus_stamp_ms_mean_-8.9_min_-9.0_max_-8.9", out)  # burst sample 0 is 0
        self.assertEqual(status(rows, "A-FEET-E"), ["PASS", "PASS"], out)
        self.assertAlmostEqual(value(rows, "A-FEET-E.median"), -35.5, delta=0.02)
        car = np.median([v for s_, v in expect if s_ == "Carpet"]) - np.median([v for s_, v in expect if s_ == "Wood"])
        self.assertAlmostEqual(value(rows, "A-CARPET"), car, delta=0.02)
        # clip not found: the window falls back to --step-len (here 0.6 s, longer than every clip) and reads lower
        _, rows, out = run("render", w, "--target", "A-FEET-E", "--events", ev, "--clips-dir", self.p("no_clips"), "--step-len", "0.6")
        self.assertIn("clip_found_0_of_20", out)
        self.assertLess(value(rows, "A-FEET-E.median"), -36.5, out)
        # a step whose audio is missing: no onset within 50 ms -> FAIL
        x2 = x.copy()
        a = int(round((1.0 + 0.725 * 5 - 0.009) * FS))
        x2[a:a + int(0.5 * FS)] = 0
        w2 = write(self.p("feet_win_gap.wav"), x2)
        _, rows, out = run("render", w2, "--target", "A-FEET-E", "--events", ev, "--clips-dir", clips)
        self.assertEqual(status(rows, "A-FEET-E.onsets_matched"), ["FAIL"], out)

    # ---- stings ------------------------------------------------------------------------------------
    def big_scare(self, name, t_cut=60.0, t_sting=64.5, tod_bed=-39.6, total=100.0):
        bed = set_k_level(lp_noise(total, 9), tod_bed)
        n_cut = int(t_cut * FS)
        fade = np.linspace(1, 0, int(0.005 * FS))
        bed[n_cut:n_cut + len(fade)] *= fade[:, None]
        bed[n_cut + len(fade):] = 0
        s = band_sting(8.0, 3.9, 11)
        st = np.zeros((int(total * FS), 2))
        i = int(round(t_sting * FS))
        st[i:i + len(s), 0] = st[i:i + len(s), 1] = s
        # scale the sting to a momentary maximum of -8 LUFS
        for _ in range(3):
            tm, mo = am.momentary(st, FS)
            st *= 10 ** ((-8.0 - np.max(mo)) / 20)
        d = os.path.join(self.d, name + "_stems")
        write(os.path.join(d, "Beds.wav"), bed)
        write(os.path.join(d, "Stings2D.wav"), st)
        mix = write(self.p(name + ".wav"), bed + st)
        ev = write_events(self.p(name + ".csv"), [dict(t=t_cut, cue="PreScare"), dict(t=t_sting, cue="sting")])
        return mix, d, ev

    def test_pre_dip_and_big_sting(self):
        mix, d, ev = self.big_scare("k_ok")
        code, rows, out = run("render", mix, "--target", "A-PRE,A-K-N,A-TP", "--stem-dir", d, "--events", ev)
        self.assertEqual(status(rows, "A-PRE.sting_minus_cut_s"), ["PASS"], out)
        self.assertEqual(status(rows, "A-PRE.sting_minus_cut_min"), ["PASS"], out)
        self.assertEqual(status(rows, "A-PRE.pre_dip"), ["PASS"], out)
        self.assertEqual(status(rows, "A-K.ratio_lu"), ["PASS"], out)
        self.assertEqual(status(rows, "A-K.peak_lufs_m"), ["PASS"], out)
        self.assertEqual(status(rows, "A-RISE"), ["PASS"], out)
        self.assertAlmostEqual(value(rows, "A-PRE.sting_minus_cut_s"), 4.5, delta=0.05)
        self.assertAlmostEqual(value(rows, "A-K.ratio_lu"), 31.6, delta=1.0)
        # evening range does not accept a +31.6 LU ratio
        _, rows, _ = run("render", mix, "--target", "A-K-E", "--stem-dir", d, "--events", ev)
        self.assertEqual(status(rows, "A-K.ratio_lu"), ["FAIL"])

    def test_pre_dip_too_short(self):
        mix, d, ev = self.big_scare("k_short", t_sting=62.0)
        _, rows, _ = run("render", mix, "--target", "A-PRE", "--stem-dir", d, "--events", ev)
        self.assertEqual(status(rows, "A-PRE.sting_minus_cut_s"), ["FAIL"])
        self.assertEqual(status(rows, "A-PRE.sting_minus_cut_min"), ["FAIL"])

    def test_cut_swap_helper(self):
        x = np.ones(FS * 10) * 0.1
        x[5 * FS:] = 0
        te, e = am.rms_envelope(x, FS, 0.005, hop_s=0.001)
        t, d = ac.cut_swap_time(te, e, 4.9, "cut", 40, (-3.0, -0.1), (-1.0, 3.0))
        self.assertAlmostEqual(t, 5.0 + 0.0, delta=0.006)
        y = np.zeros(FS * 10)
        y[6 * FS:] = 0.2 * np.random.default_rng(0).standard_normal(FS * 4)
        te, e = am.rms_envelope(y, FS, 0.005, hop_s=0.001)
        t, d = ac.cut_swap_time(te, e, 5.5, "onset", 40, search=(0.0, 4.0))
        self.assertAlmostEqual(t, 6.0, delta=0.01)
        self.assertAlmostEqual(d, 0.5, delta=0.01)

    def test_step_stats_helper(self):
        t = [1 + 0.725 * k for k in range(10)]
        ss = ac.step_stats(ac.read_events(write_events(self.p("ss.csv"), feet_rows(t, repeat_at=3))))
        self.assertEqual(ss["n"], 10)
        self.assertAlmostEqual(ss["interval_mean"], 0.725, places=3)
        self.assertEqual(ss["repeats"], 1)
        self.assertLess(ss["interval_sd"], 1e-3)

    # ---- peaks, dynamics, distance, pan --------------------------------------------------------------
    def test_true_peak(self):
        t = np.arange(FS * 5) / FS
        ok = write(self.p("tp_ok.wav"), np.stack([0.5 * np.sin(2 * np.pi * 997 * t)] * 2, 1))
        hot = write(self.p("tp_hot.wav"), np.stack([0.99 * np.sin(2 * np.pi * 997 * t)] * 2, 1))
        self.assertEqual(status(run("render", ok, "--target", "A-TP")[1], "A-TP"), ["PASS"])
        self.assertEqual(status(run("render", hot, "--target", "A-TP")[1], "A-TP"), ["FAIL"])

    def test_lra(self):
        steady = write(self.p("lra_steady.wav"), set_k_level(lp_noise(60, 12), -31.0))
        self.assertEqual(status(run("render", steady, "--target", "A-LRA")[1], "A-LRA"), ["PASS"])
        self.assertEqual(status(run("render", steady, "--target", "A-LRA", "--mode", "tour")[1], "A-LRA"), ["FAIL"])
        seg = [set_k_level(lp_noise(30, 20 + k), lv) for k, lv in enumerate((-20, -42, -20, -42))]
        tour = write(self.p("lra_tour.wav"), np.concatenate(seg))
        self.assertEqual(status(run("render", tour, "--target", "A-LRA", "--mode", "tour")[1], "A-LRA"), ["PASS"])
        self.assertEqual(status(run("render", tour, "--target", "A-LRA")[1], "A-LRA"), ["FAIL"])

    @staticmethod
    def tone_steps(db_per_doubling):
        t = np.arange(FS * 3) / FS
        segs = []
        for i in range(4):
            a = 10 ** ((-20 + i * db_per_doubling) / 20)
            segs.append(a * np.sin(2 * np.pi * 1000 * t))
        m = np.concatenate(segs)
        return np.stack([m, m], 1)

    def test_roll(self):
        ok = write(self.p("roll_ok.wav"), self.tone_steps(-6.0))
        bad = write(self.p("roll_bad.wav"), self.tone_steps(-5.0))
        self.assertEqual(set(status(run("render", ok, "--target", "A-ROLL")[1], "A-ROLL")), {"PASS"})
        self.assertEqual(set(status(run("render", bad, "--target", "A-ROLL")[1], "A-ROLL")), {"FAIL"})

    def test_pan_law(self):
        t = np.arange(FS * 10) / FS
        s = 0.1 * np.sin(2 * np.pi * 1000 * t)  # peak -20 dBFS (S§11.1 step 0)
        dual = write(self.p("pan_dual.wav"), np.stack([s, s], 1))
        mono_ok = write(self.p("pan_mono.wav"), np.stack([s, s], 1) * 10 ** (-3.0 / 20))
        mono_bad = write(self.p("pan_mono_nopan.wav"), np.stack([s, s], 1))
        _, rows, _ = run("render", mono_ok, "--target", "A-PAN", "--ref", dual)
        self.assertEqual(set(status(rows, "A-PAN")), {"PASS"}, rows)
        _, rows, _ = run("render", mono_bad, "--target", "A-PAN", "--ref", dual)
        self.assertIn("FAIL", status(rows, "A-PAN"))
        self.assertEqual(status(rows, "A-PAN.lufs"), ["FAIL"])  # +3.0 LU over the 1-channel file

    # ---- menu, rig, notif -----------------------------------------------------------------------------
    def test_menu_swap(self):
        total = 40
        bed = set_k_level(lp_noise(total, 30), -31.0)
        bed[int(10 * FS):] = 0  # hard cut at the swap
        drone = set_k_level(lp_noise(total, 31), -23.9)
        drone[:int(10 * FS)] = 0
        d = os.path.join(self.d, "menu_stems")
        write(os.path.join(d, "Beds.wav"), bed)
        for n in ("Underscore", "Positional", "Footsteps"):
            write(os.path.join(d, n + ".wav"), np.zeros((total * FS, 2)))
        mix = write(self.p("menu.wav"), bed + drone)
        _, rows, out = run("render", mix, "--target", "A-MENU", "--stem-dir", d, "--t", "10")
        self.assertEqual(status(rows, "A-MENU.Beds"), ["PASS", "PASS"], out)          # AM4c RA-2: down >= 60 dB after 41.3 ms (A15) + the cut within +-41.3 ms of the swap
        self.assertEqual(status(rows, "A-MENU.Beds_cut_within_s"), ["PASS"], out)
        self.assertEqual(status(rows, "A-MENU.drone"), ["PASS"], out)
        # a bed that fades over 1 s is not down 60 dB within 20 ms
        slow = set_k_level(lp_noise(total, 30), -31.0)
        n = int(10 * FS)
        slow[n:n + FS] *= np.linspace(1, 0, FS)[:, None]
        slow[n + FS:] = 0
        write(os.path.join(d, "Beds.wav"), slow)
        _, rows, _ = run("render", mix, "--target", "A-MENU", "--stem-dir", d, "--t", "10")
        self.assertEqual(status(rows, "A-MENU.Beds"), ["FAIL", "FAIL"])
        # AM4c RA-2 (A91 reverted): the cut is judged two-sided. 30 ms after the swap is inside A15 (+-41.3 ms), 0.5 s BEFORE it (the A91 behaviour) and 0.2 s after it are not
        for name, cut_at, expect in (("late30", 10.030, "PASS"), ("early", 9.5, "FAIL"), ("late", 10.2, "FAIL"), ("early30", 9.970, "PASS")):
            b = set_k_level(lp_noise(total, 30), -31.0)
            b[int(round(cut_at * FS)):] = 0
            write(os.path.join(d, "Beds.wav"), b)
            _, rows, out = run("render", mix, "--target", "A-MENU", "--stem-dir", d, "--t", "10")
            self.assertEqual(status(rows, "A-MENU.Beds_cut_within_s"), [expect], name + "\n" + out)
        # AM4: hover / click M max on the UI stem (S§6.1: -22.3 / -16.4 +- 2), found by the `ui` rows "menu hover" / "menu click"
        ui = np.zeros((total * FS, 2))
        for at, target in ((20.0, -22.3), (25.0, -19.0)):     # the click 2.6 dB under its range: FAIL
            b = band_sting(0.15, 0.05, int(at))
            b = np.pad(np.stack([b, b], 1), ((0, FS), (0, 0)))  # 1 s of silence after it: the 400 ms window fits
            for _ in range(3):
                _, mo = am.momentary(b, FS)
                b *= 10 ** ((target - np.max(mo)) / 20)
            i = int(at * FS)
            ui[i:i + len(b)] += b
        write(os.path.join(d, "UI.wav"), ui)
        ev = write_events(self.p("menu_ui.csv"), [dict(t=10, cue="rig"), dict(t=20, cue="ui", note="menu hover"), dict(t=25, cue="ui", note="menu click"), dict(t=30, cue="rig")])
        _, rows, out = run("render", mix, "--target", "A-MENU", "--stem-dir", d, "--events", ev, "--cue-regex", "^rig$")
        self.assertEqual(status(rows, "A-MENU.hover_m_max"), ["PASS"], out)
        self.assertEqual(status(rows, "A-MENU.click_m_max"), ["FAIL"], out)
        self.assertAlmostEqual(value(rows, "A-MENU.hover_m_max"), -22.3, delta=0.3)

    def test_rig_hum_step_against_the_rolloff(self):
        """AM4c RA-9: on the Positional stem the hum step at each swap equals the roll-off prediction of the preset (Logarithmic, min 1.2 m) at the emitter-listener
        distances of the log, within 0.3 dB; a step that is 1 dB off fails; a car on the leaf in a window is not judged."""
        total = 40
        starts = [3.0, 13.5, 23.5, 33.5]
        dists = [3.0, 6.0, 12.0, 24.0]                      # the emitter at (1, 0, 0), the listener x = 1 + d
        def stems(err):
            d = os.path.join(self.d, "hum_stems" + str(err))
            os.makedirs(d, exist_ok=True)
            write(os.path.join(d, "Beds.wav"), set_k_level(lp_noise(total, 90), -31.1))
            pos = np.zeros((total * FS, 2))
            hum = lp_noise(total, 91, fc=200.0)
            base = set_k_level(hum, -30.0)
            for i, s0 in enumerate(starts):
                lo, hi = int(s0 * FS), int((s0 + 6) * FS)
                g = 20 * np.log10(dists[0] / dists[i]) + (err if i == 2 else 0.0)
                pos[lo:hi] = base[lo:hi] * 10 ** (g / 20)
            write(os.path.join(d, "Positional.wav"), pos)
            return d
        rows_ev = [dict(t=0.1, cue="hum", clip="FtfRoomHum", x=1, y=0, z=0, group="Positional", note="play loop")]
        names = ["Walking", "Sofa", "Desk", "Bed"]
        ev = []
        for i in range(1, 4):
            t = 10.0 * i
            ev.append(dict(t=t - 1.5, cue="rigswitch", note="to " + names[i] + " started", lx=1 + dists[i - 1], ly=0, lz=0))
            ev.append(dict(t=t, cue="rig", clip=names[i], x=1 + dists[i], y=0, z=0, note="swap"))
            ev.append(dict(t=t + 0.02, cue="listener", clip=names[i], x=1 + dists[i], y=0, z=0, note="after swap"))
        cols = ["t", "cue", "clip", "gainDb", "pitch", "x", "y", "z", "group", "surface", "lx", "ly", "lz", "note"]
        def events(extra=()):
            path = self.p("hum_events%d.csv" % len(extra))
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(",".join(cols) + "\n")
                for r in sorted(rows_ev + ev + list(extra), key=lambda r: r["t"]):
                    fh.write(",".join(str(r.get(c, "")) for c in cols) + "\n")
            return path
        mix = write(self.p("hum_mix.wav"), set_k_level(lp_noise(total, 92), -31.1))
        args = ["render", mix, "--target", "A-RIG", "--segments", "3,13.5,23.5", "--seg-len-rig", "6", "--cue-regex", "^rig$"]
        _, rows, out = run(*args, "--stem-dir", stems(0.0), "--events", events())
        self.assertEqual(status(rows, "A-RIG.hum_step_swap"), ["PASS"] * 3, out)
        self.assertAlmostEqual(value(rows, "A-RIG.hum_step_swap1_minus_rolloff_db"), 0.0, delta=0.05)
        _, rows, out = run(*args, "--stem-dir", stems(1.0), "--events", events())       # the Desk segment is 1 dB too loud: swaps 2 and 3 are 1 dB off
        self.assertEqual(status(rows, "A-RIG.hum_step_swap"), ["PASS", "FAIL", "FAIL"], out)
        car = dict(t=9.0, cue="car", clip="FtfCar_Drive", x=0, y=0, z=0, note="spawn +x speed 5.0 travel 30.0 s")
        _, rows, out = run(*args, "--stem-dir", stems(1.0), "--events", events([car]))
        self.assertEqual(status(rows, "A-RIG.hum_step_swap"), [], out)                     # a car is in every window: information only
        self.assertIn("not_judged", out.replace(" ", "_"))

    def test_rig_switch(self):
        w = write(self.p("rig_ok.wav"), set_k_level(lp_noise(40, 40), -31.1))
        _, rows, _ = run("render", w, "--target", "A-RIG")
        self.assertEqual(set(status(rows, "A-RIG.abs_dST")), {"PASS"})
        x = set_k_level(lp_noise(40, 40), -31.1)
        x[10 * FS:20 * FS] *= 10 ** (2.0 / 20)
        w = write(self.p("rig_bad.wav"), x)
        _, rows, _ = run("render", w, "--target", "A-RIG")
        self.assertIn("FAIL", status(rows, "A-RIG.abs_dST"))

    def test_start_timing_frame_rows(self):
        """AM4 (Lead AM3 condition 4, A80): clip start by cross-correlation vs the row stamp (<= 1 ms) and vs the `frame` row of the visual frame (<= 45 ms)."""
        clips = os.path.join(self.d, "timing_clips")
        os.makedirs(clips, exist_ok=True)
        rng = np.random.default_rng(77)
        n = int(0.5 * FS)
        c = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.08 * FS)) * 0.3
        write(os.path.join(clips, "TestBeat.wav"), c[:, None])
        bed = set_k_level(lp_noise(20, 78), -40.0)

        def case(name, at):
            x = bed.copy()
            i = int(round(at * FS))
            x[i:i + n, 0] += c
            x[i:i + n, 1] += c
            w = write(self.p(name + ".wav"), x)
            ev = self.p(name + ".csv")
            with open(ev, "w", encoding="utf-8") as fh:
                fh.write("t,frame,cue,clip,gainDb,pitch,x,y,z,group,surface,note\n")
                fh.write("10.0,7,frame,,,,,,,,,X visual frame 7\n")
                fh.write("10.04,7,death,,0,1,,,,,,on\n")
                fh.write("10.04,7,FtfCue_Heartbeat,TestBeat,0,1,,,,Stings2D,,death stack\n")
                fh.write("12.0,9,death,,0,1,,,,,,off\n")
            return run("render", w, "--target", "A-X", "--mode", "tour", "--events", ev, "--clips-dir", clips)

        _, rows, out = case("timing_ok", 10.04)
        # AM4c RA-3: 40 ms after the visual frame is the A80 case: the S§11.3 line (<= 20 ms) prints WAIVE A80 up to 45 ms
        self.assertEqual(status(rows, "A-X.1.TestBeat.start_minus_stamp_s"), ["PASS"], out)
        self.assertEqual(status(rows, "A-X.1.TestBeat.start_minus_visual_frame_s"), ["WAIVE"], out)
        self.assertIn("deviation A80", out)
        self.assertAlmostEqual(value(rows, "A-X.1.TestBeat.start_minus_visual_frame_s"), 0.040, delta=0.001)
        self.assertNotIn("A-X.2.", out)          # the `off` row has no frame row: not a pair
        _, rows, out = case("timing_late", 10.06)
        self.assertEqual(status(rows, "A-X.1.TestBeat.start_minus_stamp_s"), ["FAIL"], out)
        self.assertEqual(status(rows, "A-X.1.TestBeat.start_minus_visual_frame_s"), ["FAIL"], out)      # 60 ms: above the A80 bound
        self.assertEqual(status(rows, "A-X.1.TestBeat.start_minus_visual_frame_s", None), ["FAIL"])

    def test_start_timing_s11_3_line_and_f6_option(self):
        """AM4c RA-3: PASS <= 20 ms after the visual frame; the F6 option (T1) has its own `F6 visual frame` rows, measured like F4."""
        clips = os.path.join(self.d, "timing_f6_clips")
        os.makedirs(clips, exist_ok=True)
        rng = np.random.default_rng(81)
        n = int(0.5 * FS)
        c = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.08 * FS)) * 0.3
        write(os.path.join(clips, "TestBeat.wav"), c[:, None])
        bed = set_k_level(lp_noise(20, 82), -40.0)

        def case(name, what, at, frame_t=10.0):
            x = bed.copy()
            i = int(round(at * FS))
            x[i:i + n, 0] += c
            x[i:i + n, 1] += c
            w = write(self.p(name + ".wav"), x)
            ev = self.p(name + ".csv")
            with open(ev, "w", encoding="utf-8") as fh:
                fh.write("t,frame,cue,clip,gainDb,pitch,x,y,z,group,surface,note\n")
                fh.write(f"{frame_t},7,frame,,,,,,,,,{what} visual frame 7\n")
                fh.write(f"{at},7,ui,,0,1,,,,,,{what} scheduled\n")
                fh.write(f"{at},7,FtfUI_Notification,TestBeat,0,1,,,,UI,,message sound\n")
            return run("render", w, "--target", "A-NOTIF", "--mode", "tour", "--events", ev, "--clips-dir", clips)

        _, rows, out = case("f6_ok", "F6", 10.015)
        self.assertEqual(status(rows, "A-NOTIF.F6.1.TestBeat.start_minus_visual_frame_s"), ["PASS"], out)
        self.assertEqual(status(rows, "A-NOTIF.F6.1.TestBeat.start_minus_stamp_s"), ["PASS"], out)
        _, rows, out = case("f6_a80", "F6", 10.0343)
        self.assertEqual(status(rows, "A-NOTIF.F6.1.TestBeat.start_minus_visual_frame_s"), ["WAIVE"], out)
        _, rows, out = case("f4_a80", "F4", 10.0343)
        self.assertEqual(status(rows, "A-NOTIF.1.TestBeat.start_minus_visual_frame_s"), ["WAIVE"], out)
        _, rows, out = case("f4_before", "F4", 10.0, frame_t=10.01)
        self.assertEqual(status(rows, "A-NOTIF.1.TestBeat.start_minus_visual_frame_s"), ["FAIL"], out)      # before the visual frame

    def test_stem_render_is_timed_against_its_own_event_log(self):
        """AM4: a stem is a separate render; the press lands one DSP block later in it. The stem's audio must be timed against the stem's
        own <wav>.csv (start timing, A-X onset), not the mix's rows (that cross-check read 21.3 ms "late" starts)."""
        clips = os.path.join(self.d, "own_clips")
        os.makedirs(clips, exist_ok=True)
        rng = np.random.default_rng(79)
        n = int(0.5 * FS)
        c = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.08 * FS)) * 0.3
        write(os.path.join(clips, "TestBeat.wav"), c[:, None])
        bed = set_k_level(lp_noise(20, 80), -40.0)

        def render(name, frame_t, at):
            x = bed.copy()
            i = int(round(at * FS))
            x[i:i + n, 0] += c
            x[i:i + n, 1] += c
            w = write(self.p(name + ".wav"), x)
            with open(self.p(name + ".csv"), "w", encoding="utf-8") as fh:
                fh.write("t,frame,cue,clip,gainDb,pitch,x,y,z,group,surface,note\n")
                fh.write(f"{frame_t},7,frame,,,,,,,,,X visual frame 7\n")
                fh.write(f"{at},7,death,,0,1,,,,,,on\n")
                fh.write(f"{at},7,FtfCue_Heartbeat,TestBeat,0,1,,,,Stings2D,,death stack\n")
            return w

        mix = render("own_mix", 10.0, 10.04)
        stem = render("own_mix_Stings2D", 10.0, 10.0613)          # the stem render: the same press, one block later on its clock
        sd = os.path.join(self.d, "own_stems")
        os.makedirs(sd, exist_ok=True)
        os.symlink(stem, os.path.join(sd, "Stings2D.wav"))
        _, rows, out = run("render", mix, "--target", "A-X", "--stem-dir", sd, "--events", self.p("own_mix.csv"), "--clips-dir", clips)
        self.assertEqual(status(rows, "A-X.1.TestBeat.start_minus_stamp_s"), ["PASS"], out)
        self.assertAlmostEqual(value(rows, "A-X.1.TestBeat.start_minus_visual_frame_s"), 0.0613, delta=0.001)
        self.assertEqual(status(rows, "A-X.start_minus_stamp_s"), ["PASS"], out)

    def test_waive_turns_a_fail_into_a_written_deviation(self):
        t = np.arange(10 * FS) / FS
        w = write(self.p("hot.wav"), np.stack([np.sin(2 * np.pi * 440 * t)] * 2, 1) * 0.999)
        code, rows, _ = run("render", w, "--target", "A-TP")
        self.assertEqual(code, 1)
        self.assertEqual(status(rows, "A-TP.true_peak_dbtp"), ["FAIL"])
        code, rows, out = run("render", w, "--target", "A-TP", "--waive", "A-TP.true_peak_dbtp=A99")
        self.assertEqual(code, 0)
        self.assertEqual(status(rows, "A-TP.true_peak_dbtp"), ["WAIVE"])
        self.assertIn("deviation A99", out)

    def test_unknown_target_is_failure(self):
        w = write(self.p("any.wav"), np.zeros((FS, 2)))
        code, rows, _ = run("render", w, "--target", "A-NOPE")
        self.assertEqual(code, 1)
        self.assertEqual(status(rows, "A-NOPE"), ["FAIL"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
