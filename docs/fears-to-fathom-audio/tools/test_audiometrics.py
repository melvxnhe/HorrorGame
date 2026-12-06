"""Self-tests of audiometrics.py on synthetic signals (research_plan.md section 4, task T7).

Run:  . /home/user/ftf_audio_work/venv/bin/activate && python test_audiometrics.py   (or: python -m pytest)
Signals are generated here; no game data. Cross-checks: pyloudnorm and ffmpeg's ebur128 filter (skipped if
ffmpeg is missing).

Validation record (2026-12-05, audiometrics 1.0.0, ffmpeg 6.1.1, numpy 2.5.5, scipy 1.18.1, Python 3.13):
  33 tests pass (about 15 s); the 30 tests of the first version were also stable over 5 further random seeds. ffmpeg ebur128=peak=true cross-check, see RECORD
  below (re-printed on every run by test_ffmpeg_crosscheck).
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import soundfile as sf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audiometrics as am  # noqa: E402

FS = 48000
RNG = np.random.default_rng(1770)

# Cross-check results of the recorded run (ffmpeg ebur128=peak=true vs audiometrics).
RECORD = """
file A (EBU Tech 3342 case-4 sine steps -50/-35/-20/-35/-50 dBFS, stereo, 100 s):
  I   am=-24.49 ffmpeg=-24.5 diff=0.01 LU | LRA am=15.00 ffmpeg=15.0 diff=0.00 LU | TP am=-19.99 ffmpeg=-20.0 dBTP
file B (pink noise, 0.1 Hz +-6 dB level modulation, partly correlated stereo, 60 s):
  I   am=-21.43 ffmpeg=-21.4 diff=0.03 LU | LRA am=9.31  ffmpeg=9.3  diff=0.01 LU | TP am=-6.77  ffmpeg=-6.7  dBTP
Tolerances: I 0.2 LU, LRA 1 LU, TP 0.5 dB. Over 5 other noise seeds file B stayed within 0.06 LU (I) and 0.06 LU (LRA) of ffmpeg.
"""


def sine(freq, dur, amp, fs=FS, phase=0.0):
    t = np.arange(int(round(dur * fs))) / fs
    return amp * np.sin(2 * np.pi * freq * t + phase)


def pink(n, rng=RNG, fmin=20.0):
    """Pink (1/f power) noise by FFT shaping of white noise, band-limited to >= fmin Hz, unit RMS."""
    w = rng.standard_normal(n)
    X = np.fft.rfft(w)
    f = np.fft.rfftfreq(n, 1 / FS)
    X[f < fmin] = 0
    f[f < fmin] = fmin
    y = np.fft.irfft(X / np.sqrt(f), n)
    return y / np.sqrt(np.mean(y * y))


def stereo(x):
    return np.stack([x, x], axis=1)


def db_to_amp(d):
    return 10 ** (d / 20)


def ffmpeg_ebur128(path):
    """Run ffmpeg's ebur128 filter, return dict I, LRA, Peak from the summary."""
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", path, "-af",
                        "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    s = p.stderr[p.stderr.rfind("Summary:"):]
    get = lambda key: float(re.search(rf"{key}:\s+(-?[\d.]+|-inf)", s).group(1))
    return {"I": get("I"), "LRA": get("LRA"), "Peak": get("Peak")}


class Loudness(unittest.TestCase):
    def test_kweight_derivation_matches_bs1770_table(self):
        a = am.k_weighting_sos(48000, use_table=True)
        b = am.k_weighting_sos(48000, use_table=False)
        np.testing.assert_allclose(a, b, atol=1e-9)

    def test_sine_1k_mono_minus23(self):
        # mono 1 kHz: mean square A^2/2 -> -23 LUFS at A = 10^((-23+3.0103)/20)
        x = sine(1000, 20, db_to_amp(-23 + 3.0103))
        self.assertAlmostEqual(am.integrated_loudness(x, FS), -23.0, delta=0.1)

    def test_sine_1k_stereo_tech3341_case1(self):
        # EBU Tech 3341 case 1: stereo 1 kHz at -23 dBFS per channel -> -23.0 LUFS (M, S, I)
        x = stereo(sine(1000, 20, db_to_amp(-23)))
        self.assertAlmostEqual(am.integrated_loudness(x, FS), -23.0, delta=0.1)
        _, m = am.momentary(x, FS)
        _, s = am.short_term(x, FS)
        self.assertLess(np.max(np.abs(m - (-23))), 0.1)
        self.assertLess(np.max(np.abs(s - (-23))), 0.1)
        self.assertLess(am.loudness_range(x, FS), 0.1)

    def test_gating_tech3341_case3(self):
        # -36 dBFS 10 s, -23 dBFS 60 s, -36 dBFS 10 s -> -23.0 LUFS (relative gate removes the -36 parts)
        x = np.concatenate([sine(1000, 10, db_to_amp(-36)), sine(1000, 60, db_to_amp(-23)),
                            sine(1000, 10, db_to_amp(-36))])
        self.assertAlmostEqual(am.integrated_loudness(stereo(x), FS), -23.0, delta=0.1)

    def test_lra_tech3342_cases(self):
        cases = [([(-20, 20), (-30, 20)], 10), ([(-20, 20), (-15, 20)], 5), ([(-40, 20), (-20, 20)], 20),
                 ([(-50, 20), (-35, 20), (-20, 20), (-35, 20), (-50, 20)], 15)]
        for parts, exp in cases:
            x = np.concatenate([sine(1000, d, db_to_amp(l)) for l, d in parts])
            self.assertAlmostEqual(am.loudness_range(stereo(x), FS), exp, delta=1.0, msg=str(parts))

    def test_other_rate_44k1(self):
        x = stereo(sine(1000, 10, db_to_amp(-23), fs=44100))
        self.assertAlmostEqual(am.integrated_loudness(x, 44100), -23.0, delta=0.1)

    def test_pink_noise_vs_pyloudnorm(self):
        import pyloudnorm as pyln
        x = stereo(0.05 * pink(30 * FS))
        a = am.integrated_loudness(x, FS)
        b = pyln.Meter(FS).integrated_loudness(x)
        self.assertAlmostEqual(a, b, delta=0.1)
        self.assertLess(am.loudness_range(x, FS), 1.0)

    def test_short_clip_rules(self):
        r = am.measure(sine(1000, 1.0, 0.5), FS, decay=False)
        self.assertNotIn("lufs_i", r)
        self.assertIn("lufs_m_max", r)
        self.assertAlmostEqual(r["k_weighted_ungated_lufs"], -3.0103 + 20 * math.log10(0.5), delta=0.1)
        r = am.measure(sine(1000, 0.2, 0.5), FS, decay=False)
        self.assertNotIn("lufs_m_max", r)

    @unittest.skipIf(shutil.which("ffmpeg") is None, "ffmpeg missing")
    def test_ffmpeg_crosscheck(self):
        """Integrated loudness within 0.2 LU and LRA within 1 LU of ffmpeg ebur128, on two synthetic files."""
        a = np.concatenate([sine(1000, 20, db_to_amp(l)) for l in (-50, -35, -20, -35, -50)])
        n = 60 * FS
        t = np.arange(n) / FS
        b = pink(n) * 0.05 * db_to_amp(6 * np.sin(2 * np.pi * 0.1 * t))
        rng = np.random.default_rng(7)
        b2 = np.stack([b, 0.7 * b + 0.3 * 0.05 * pink(n, rng)], axis=1)
        lines = []
        with tempfile.TemporaryDirectory() as td:
            for name, x in (("A", stereo(a)), ("B", b2)):
                p = os.path.join(td, f"{name}.wav")
                sf.write(p, x, FS, subtype="FLOAT")
                ff = ffmpeg_ebur128(p)
                i, lra, tp = am.integrated_loudness(x, FS), am.loudness_range(x, FS), am.true_peak_dbtp(x, FS)
                lines.append(f"file {name}: I am={i:.2f} ffmpeg={ff['I']:.1f} diff={abs(i - ff['I']):.2f} LU | "
                             f"LRA am={lra:.2f} ffmpeg={ff['LRA']:.1f} diff={abs(lra - ff['LRA']):.2f} LU | "
                             f"TP am={tp:.2f} ffmpeg={ff['Peak']:.1f} dBTP")
                self.assertLessEqual(abs(i - ff["I"]), 0.2)
                self.assertLessEqual(abs(lra - ff["LRA"]), 1.0)
                self.assertLessEqual(abs(tp - ff["Peak"]), 0.5)
        print("\n[ffmpeg cross-check] " + "\n[ffmpeg cross-check] ".join(lines), file=sys.stderr)


    def test_stream_equals_in_memory(self):
        n = 25 * FS
        t = np.arange(n) / FS
        x = np.stack([pink(n), pink(n)], 1) * 0.05 * db_to_amp(8 * np.sin(2 * np.pi * 0.07 * t))[:, None]
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "l.wav")
            sf.write(p, x, FS, subtype="FLOAT")
            x2, _ = am.load(p)
            r = am.loudness_stream(p, block_s=3.7)
        self.assertAlmostEqual(r["lufs_i"], am.integrated_loudness(x2, FS), delta=0.01)
        self.assertAlmostEqual(r["lra_lu"], am.loudness_range(x2, FS), delta=0.01)
        self.assertAlmostEqual(r["true_peak_dbtp"], am.true_peak_dbtp(x2, FS), delta=0.01)
        self.assertAlmostEqual(r["short_term"]["p50"], am.series_stats(am.short_term(x2, FS)[1])["p50"], delta=0.01)


class Peaks(unittest.TestCase):
    def test_true_peak_quarter_fs(self):
        # fs/4 sine at 45 deg phase: samples at 0.707 A (-3.01 dB under the true peak)
        x = sine(12000, 1, 0.5, phase=np.pi / 4)
        self.assertAlmostEqual(am.sample_peak_dbfs(x), 20 * math.log10(0.5) - 3.01, delta=0.02)
        tp = am.true_peak_dbtp(x, FS)
        self.assertTrue(-0.4 <= tp - 20 * math.log10(0.5) <= 0.2, tp)  # Tech 3341 true-peak tolerance

    def test_true_peak_low_freq_equals_sample_peak(self):
        x = sine(100, 1, 0.8)
        self.assertAlmostEqual(am.true_peak_dbtp(x, FS), am.sample_peak_dbfs(x), delta=0.05)

    def test_rms_crest(self):
        x = sine(1000, 1, 1.0)
        self.assertAlmostEqual(am.rms_dbfs(x), -3.0103, delta=0.01)
        self.assertAlmostEqual(am.crest_factor_db(x), 3.0103, delta=0.02)

    def test_clipping(self):
        x = np.clip(sine(100, 1, 2.0), -1, 1)  # 100 Hz, 1 s: 200 clipped half-cycles
        c = am.clipping(x)
        self.assertEqual(c["clip_runs"], 200)
        self.assertEqual(am.clipping(sine(100, 1, 0.9))["clip_runs"], 0)
        c2 = am.clipping(0.5 * x)  # clipped then turned down: flat tops remain
        self.assertEqual(c2["clip_runs"], 0)
        self.assertEqual(c2["flat_top_runs"], 200)


class Spectrum(unittest.TestCase):
    def test_pink_noise_bands(self):
        x = pink(60 * FS)
        b = am.band_energies(x, FS)
        total_oct = math.log2((FS / 2) / 20)
        for name, lo, hi in am.BANDS:
            exp = 10 * math.log10(math.log2(hi / lo) / total_oct)
            self.assertAlmostEqual(b[name], exp, delta=1.0, msg=name)

    def test_white_noise_centroid_rolloff(self):
        x = RNG.standard_normal(30 * FS)
        self.assertAlmostEqual(am.spectral_centroid(x, FS), (FS / 2 + 20) / 2, delta=300)
        self.assertAlmostEqual(am.spectral_rolloff(x, FS), 20 + 0.85 * (FS / 2 - 20), delta=300)
        self.assertGreater(am.hf_cutoff_hz(x, FS), 23000)

    def test_hf_cutoff_lowpassed(self):
        from scipy import signal
        sos = signal.butter(16, 8000, fs=FS, output="sos")
        x = signal.sosfilt(sos, RNG.standard_normal(30 * FS))
        c = am.hf_cutoff_hz(x, FS)
        self.assertTrue(8000 <= c <= 10500, c)

    def test_ltas_shape(self):
        f, d = am.ltas(pink(30 * FS), FS)
        # pink: -3 dB per octave in PSD
        i1, i2 = np.argmin(abs(f - 500)), np.argmin(abs(f - 4000))
        self.assertAlmostEqual(d[i1] - d[i2], 9.03, delta=1.0)


class Stereo(unittest.TestCase):
    def test_correlation(self):
        a = RNG.standard_normal(10 * FS)
        b = RNG.standard_normal(10 * FS)
        s = am.stereo_metrics(np.stack([a, a], 1), FS)
        self.assertAlmostEqual(s["corr"], 1.0, places=6)
        self.assertTrue(s["mono_source"])
        self.assertEqual(s["side_mid_db"], float("-inf"))
        s = am.stereo_metrics(np.stack([a, b], 1), FS)
        self.assertLess(abs(s["corr"]), 0.05)
        self.assertAlmostEqual(s["side_mid_db"], 0.0, delta=0.3)
        s = am.stereo_metrics(np.stack([a, -a], 1), FS)
        self.assertAlmostEqual(s["corr"], -1.0, places=6)

    def test_silence_share(self):
        x = np.concatenate([0.1 * RNG.standard_normal(10 * FS), np.zeros(10 * FS)])
        self.assertAlmostEqual(am.silence_share(x, FS), 0.5, delta=0.03)


class Decay(unittest.TestCase):
    @staticmethod
    def decaying_noise(t60, dur=3.0, floor_db=-70.0, pre=0.2, rng=RNG):
        n = int(dur * FS)
        t = np.arange(n) / FS
        env = np.where(t >= pre, 10 ** (-3 * (t - pre) / t60), 0.0)
        x = rng.standard_normal(n) * env + rng.standard_normal(n) * 10 ** (floor_db / 20)
        return x

    def test_schroeder_t60(self):
        for t60 in (0.4, 0.8, 1.5):
            x = self.decaying_noise(t60, dur=max(3.0, 2.5 * t60))
            r = am.schroeder_decay(x, FS)
            for key in ("t20_s", "t30_s", "edt_s"):
                self.assertTrue(abs(r[key] / t60 - 1) <= 0.10, f"{key} {r[key]} vs {t60}")
            self.assertTrue(r["t20_valid"] and r["t30_valid"])

    def test_schroeder_bands(self):
        x = self.decaying_noise(0.8, dur=3.0)
        for fc in (500, 1000, 2000):
            r = am.schroeder_decay(x, FS, band_hz=fc)
            self.assertTrue(abs(r["t20_s"] / 0.8 - 1) <= 0.10, f"{fc}: {r['t20_s']}")

    def test_not_measurable_on_high_floor(self):
        x = self.decaying_noise(0.8, floor_db=-25.0)
        r = am.schroeder_decay(x, FS)
        self.assertFalse(r["t20_valid"])
        self.assertTrue(math.isnan(r["t20_s"]))

    def test_start_near_end_not_measurable(self):
        # a long signal whose last onset is close to its end: no floor to see -> not measurable
        x = 0.02 * RNG.standard_normal(20 * FS)
        x[int(19.6 * FS):int(19.6 * FS) + 2400] += 0.5 * RNG.standard_normal(2400)
        r = am.schroeder_decay(x, FS)
        self.assertFalse(r["t20_valid"])

    def test_decay_on_bed(self):
        # transient with T60 0.6 s on a bed 50 dB down: -30 dB reached after 0.3 s
        n = 4 * FS
        t = np.arange(n) / FS
        ev = np.where(t >= 2.0, 10 ** (-3 * (t - 2.0) / 0.6), 0.0) * RNG.standard_normal(n)
        bed = 10 ** (-50 / 20) * RNG.standard_normal(n)
        r = am.decay_on_bed(ev + bed, FS, 2.0)
        self.assertEqual(r["stop"], "depth")
        self.assertTrue(abs(r["decay_s"] / 0.3 - 1) <= 0.10, r)
        self.assertTrue(abs(r["t60_extrapolated_s"] / 0.6 - 1) <= 0.10, r)
        # bed only 20 dB down: stops at bed + 3 dB (17 dB depth, ~0.17 s)
        r = am.decay_on_bed(ev + db_to_amp(30) * bed, FS, 2.0)
        self.assertEqual(r["stop"], "bed")
        self.assertAlmostEqual(r["reached_db"], 17.0, delta=1.5)


def burst(dur=0.08, f0=900.0, tau=0.015, fs=FS):
    """Analytic test 'step': a decaying two-partial tone burst; burst(r) at pitch r is evaluated at r*t."""
    def at(r):
        t = np.arange(int(round(dur / r * fs))) / fs * r
        return (np.sin(2 * np.pi * f0 * t) + 0.5 * np.sin(2 * np.pi * 2.37 * f0 * t)) * np.exp(-t / tau)
    return at


class ClickTrain(unittest.TestCase):
    def setUp(self):
        self.b = burst()
        self.intervals = [0.70, 0.74, 0.66, 0.72, 0.69, 0.75, 0.68, 0.71]
        self.gains = [0, -3, 2, -6, 0, 3, -2, 1, -4]
        self.ratios = [1.00, 0.92, 1.07, 0.85, 1.15, 0.97, 1.03, 0.90, 1.10]
        self.on = np.concatenate([[0.5], 0.5 + np.cumsum(self.intervals)])
        n = int((self.on[-1] + 1.0) * FS)
        x = 10 ** (-60 / 20) * RNG.standard_normal(n)
        for t0, g, r in zip(self.on, self.gains, self.ratios):
            y = 0.3 * db_to_amp(g) * self.b(r)
            a = int(round(t0 * FS))
            x[a:a + len(y)] += y
        self.x = x

    def test_onsets_and_intervals(self):
        st = am.footstep_stats(self.x, FS)
        self.assertEqual(st["n_steps"], len(self.on))
        self.assertLess(np.max(np.abs(np.array(st["onsets_s"]) - self.on)), 0.010)
        self.assertAlmostEqual(st["interval_mean_s"], np.mean(self.intervals), delta=0.005)
        self.assertAlmostEqual(st["interval_sd_s"], np.std(self.intervals, ddof=1), delta=0.005)

    def test_gain_and_brightness_steps(self):
        st = am.footstep_stats(self.x, FS, onsets=self.on)
        # level differences: compare with the gain plus the change of burst energy with pitch (duration / r)
        lv = np.array([e["rms_dbfs"] for e in st["events"]])
        rel = (lv - lv[0])
        # energy of burst(r) over the fixed window scales ~1/r in duration but window rms; use the measured
        # unscaled reference levels to isolate the gain:
        ref = np.array([am.rms_dbfs(np.concatenate([np.zeros(240), self.b(r), np.zeros(int(0.15 * FS))])
                                    [:int(0.155 * FS)]) for r in self.ratios])
        np.testing.assert_allclose(rel - (ref - ref[0]), np.array(self.gains) - self.gains[0], atol=0.5)
        ce = np.array([e["centroid_hz"] for e in st["events"]])
        np.testing.assert_allclose(ce / ce[0], np.array(self.ratios) / self.ratios[0], rtol=0.03)

    def test_merge_250ms(self):
        x = self.x.copy()
        a = int(round((self.on[2] + 0.10) * FS))
        y = 0.3 * self.b(1.0)
        x[a:a + len(y)] += y
        st = am.footstep_stats(x, FS)
        self.assertEqual(st["n_steps"], len(self.on))

    def test_match_pitch(self):
        ref = self.b(1.0)
        for t0, g, r in zip(self.on, self.gains, self.ratios):
            seg = am.segment(self.x, FS, t0 - 0.02, t0 + 0.15)[:, 0]
            m = am.match_pitch(seg, ref, FS)
            self.assertAlmostEqual(m["ratio"], r, delta=0.0101)
            self.assertGreater(m["score"], 0.9)
            self.assertAlmostEqual(m["gain_db"], 20 * math.log10(0.3) + g, delta=0.5)


class UniqueSamples(unittest.TestCase):
    def test_three_sources(self):
        from scipy import signal
        rng = np.random.default_rng(11)
        srcs = []
        for fc in (400, 1500, 5000):
            sos = signal.butter(2, [fc / 1.6, fc * 1.6], btype="bandpass", fs=FS, output="sos")
            srcs.append(signal.sosfilt(sos, rng.standard_normal(int(0.12 * FS))) * np.exp(-np.arange(int(0.12 * FS)) / (0.03 * FS)))
        order = [i % 3 for i in range(24)]
        x = 1e-4 * rng.standard_normal(int(24 * 0.6 * FS + FS))
        on = []
        for k, i in enumerate(order):
            r = rng.uniform(0.95, 1.05)
            y = signal.resample(srcs[i], int(len(srcs[i]) / r)) * db_to_amp(rng.uniform(-3, 3))
            a = int((0.5 + 0.6 * k) * FS)
            x[a:a + len(y)] += y / np.max(np.abs(y)) * 0.3
            on.append(a / FS)
        res = am.estimate_unique_samples(x, FS, on)
        self.assertEqual(res["n_clusters"], 3, res)


class Loop(unittest.TestCase):
    def test_seamless_vs_broken(self):
        n = 4 * FS
        # periodic content: sines with integer cycles + periodic noise (random phases on the FFT grid)
        t = np.arange(n) / FS
        X = np.zeros(n // 2 + 1, complex)
        k = np.arange(1, len(X))
        X[1:] = RNG.standard_normal(len(k)) * np.exp(2j * np.pi * RNG.random(len(k))) / np.sqrt(k)
        noise = np.fft.irfft(X, n)
        noise *= 0.05 / np.sqrt(np.mean(noise ** 2))
        x = 0.2 * np.sin(2 * np.pi * 220 * t) + 0.1 * np.sin(2 * np.pi * 55.25 * t) + noise
        good = am.loop_seam(np.stack([x, np.roll(x, 100)], 1), FS)
        self.assertTrue(good["seamless"], good)
        self.assertLess(abs(good["level_step_db"]), 1.0)
        self.assertLess(good["jump_z"], 3.0)
        # broken 1 (level): same material faded down 6 dB over the last second
        y = x.copy()
        y[-FS:] *= np.linspace(1, 0.5, FS)
        bad = am.loop_seam(y, FS)
        self.assertFalse(bad["seamless"], bad)
        self.assertGreater(bad["level_step_db"], 4.0)
        # broken 2 (waveform): tonal loop cut a quarter cycle late -> step from peak to zero at the wrap
        tt = np.arange(FS + FS // 880) / FS
        s = 0.3 * np.sin(2 * np.pi * 220 * tt) + 0.001 * RNG.standard_normal(len(tt))
        bad2 = am.loop_seam(s, FS)
        self.assertFalse(bad2["seamless"], bad2)
        self.assertGreater(bad2["jump_z"], 10.0)
        ok2 = am.loop_seam(0.3 * np.sin(2 * np.pi * 220 * np.arange(FS) / FS), FS)
        self.assertTrue(ok2["seamless"], ok2)


class Scare(unittest.TestCase):
    def test_scare_to_bed(self):
        n = 70 * FS
        bed = 0.01 * pink(n)                      # bed
        t0 = 40.0
        x = bed.copy()
        a, b = int((t0 - 3) * FS), int(t0 * FS)
        x[a:b] *= 0.5                              # -6 dB dip before the scare
        L = int(1.0 * FS)
        env = np.ones(L)
        r = int(0.05 * FS)
        env[:r] = np.linspace(0, 1, r)             # 50 ms linear attack
        sc = db_to_amp(30) * 0.01 * pink(L, np.random.default_rng(3)) * env
        x[b:b + L] += sc
        decay = np.exp(-np.arange(2 * FS) / FS * 6.9 / 1.0) * db_to_amp(30) * 0.01 * pink(2 * FS)
        x[b + L:b + L + 2 * FS] += decay
        # another logged event in the bed window must be excluded
        e = int((t0 - 15) * FS)
        x[e:e + FS // 2] += 0.5 * pink(FS // 2)
        bed_ref = am.integrated_loudness(bed, FS)
        res = am.scare_to_bed(x, FS, t0, other_events=[t0 - 15 + 0.25])
        self.assertAlmostEqual(res["bed_lufs_s"], bed_ref, delta=0.5)
        self.assertAlmostEqual(res["ratio_lu"], 30.0, delta=1.0)
        self.assertAlmostEqual(res["pre_dip_lu"], -6.0, delta=1.0)
        self.assertAlmostEqual(res["rise_ms"], 40.0, delta=8.0)
        self.assertTrue(3.0 < res["tail_s"] < 8.0, res)
        self.assertAlmostEqual(am.events_per_10min(3, 300), 6.0)


class CLI(unittest.TestCase):
    def test_cli_measure_and_segment(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "s.wav")
            sf.write(p, stereo(sine(1000, 10, db_to_amp(-23))), FS, subtype="FLOAT")
            out = subprocess.run([sys.executable, os.path.join(here, "audiometrics.py"), "measure", p, "--json"],
                                 capture_output=True, text=True, check=True).stdout
            r = json.loads(out)
            self.assertAlmostEqual(r["lufs_i"], -23.0, delta=0.1)
            cut = os.path.join(td, "c.wav")
            out = subprocess.run([sys.executable, os.path.join(here, "audiometrics.py"), "segment", p, "--start",
                                  "2", "--end", "6", "--json", "--out", cut],
                                 capture_output=True, text=True, check=True).stdout
            r = json.loads(out)
            self.assertAlmostEqual(r["duration_s"], 4.0, places=3)
            self.assertTrue(os.path.exists(cut))
            txt = subprocess.run([sys.executable, os.path.join(here, "audiometrics.py"), "measure", p],
                                 capture_output=True, text=True, check=True).stdout
            self.assertIn("lufs_i:", txt)
            # a 44.1 kHz file is converted to 48 kHz on load
            p2 = os.path.join(td, "s441.wav")
            sf.write(p2, stereo(sine(1000, 5, db_to_amp(-23), fs=44100)), 44100, subtype="PCM_24")
            x, fs = am.load(p2)
            self.assertEqual(fs, 48000)
            self.assertAlmostEqual(am.integrated_loudness(x, fs), -23.0, delta=0.1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
