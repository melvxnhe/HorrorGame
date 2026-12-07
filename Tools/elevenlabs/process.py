#!/usr/bin/env python3
"""process.py - offline, deterministic processing of an ElevenLabs delivery into a committed FtfAudio asset (no API call, free).

    PY=/home/user/ftf_audio_work/venv/bin/python
    $PY Tools/elevenlabs/process.py sting  RAW.wav Assets/FtfAudio/Audio/Stingers/FtfSting_Big_01.wav [--stereo] [--fade-out 1.0]
    $PY Tools/elevenlabs/process.py layer  RAW1.wav RAW2.wav Assets/FtfAudio/Audio/Stingers/FtfSting_Big_Layered.wav --fade-out 0.3 --drive 0.76
    $PY Tools/elevenlabs/process.py sting  RAW.wav Assets/FtfAudio/Audio/Stingers/FtfSting_Soft.wav --stereo --fade-out 1 --head-trim 0.25
    $PY Tools/elevenlabs/process.py event  RAW.wav Assets/FtfAudio/Audio/Stingers/FtfEvent_GlassBreak.wav
    $PY Tools/elevenlabs/process.py narr   RAW.wav Assets/FtfAudio/Audio/Voice/FtfNarr_01.wav
    $PY Tools/elevenlabs/process.py phone  RAW.wav Assets/FtfAudio/Audio/Voice/FtfPhone_01.wav
    $PY Tools/elevenlabs/process.py body   RAW.wav Assets/FtfAudio/Audio/Voice/FtfBody_Gasp.wav
    add --dry-run to measure and print without writing or logging.

Chains (recreation_spec S§6, S§7, S§9.2; all 48 kHz 24-bit WAV, resampled with soxr VHQ if the delivery is not 48 kHz):
  sting   one-shot stinger (S§6.2, S§6.1): keep the delivered dynamics (no compression, no EQ, no reverb); mono unless --stereo
          (stereo only if the delivery is not dual-mono, S§9.2); trim leading silence so the hit starts at once (2 ms pre-roll
          with a 2 ms raised-cosine fade-in, no click); optional --fade-out S (raised cosine to digital silence at the end, so the
          tail ends in silence, S§6.2 "or faded to silence"); end trimmed after the last sample above -90 dBFS; optional
          --head-trim S (AM4c RA-1): after that, the first S seconds of the trimmed sting are cut off and the new start gets a
          10 ms raised-cosine fade-in (--head-fade), so a swell whose first 0.25 s is the quiet lead-in rises in the S§11.3 window;
          one gain so that the true peak is -1.0 dBTP (S§11.3 A-ASSET; render level comes from the cue gain, S§6.1).
  layer   layered stinger (AM4, DECISIONS A58 correction / A85): every raw take through the `sting` chain above (mono,
          same trim / fade-out / gain to -1.0 dBTP, so each layer equals its single-take asset), the layers summed sample by sample
          from their trimmed starts, one gain to -1.0 dBTP, then optionally a static (memoryless) saturation
          y = tanh(drive * x / sample_peak(x)) and one gain to -1.0 dBTP again. The saturation raises the peak-to-loudness density by
          20*log10(drive / tanh(drive)) dB at the peak (1.48 dB at drive 0.76) and adds no time constant (no compressor / limiter,
          so the attack and decay of the sum are kept). Deterministic: same raw takes and options give the same samples.
  event   located 3D event (S§6.2 "mono, rise <= 10 ms, baked decay"), the dog bark (S§13 N11) and the notification (N12):
          as sting, always mono.
  narr    narration / NPC (S§7): mono; trim to 50 ms lead / 50 ms tail around the speech (frames 10 ms above peak - 45 dB)
          with 10 ms raised-cosine fades; high-pass 80 Hz, 12 dB/oct (2nd-order Butterworth, applied before the trim);
          nothing else (no reverb, compression, EQ); one gain to LUFS-I -23.0 (S§7 level asset); if that gain would put the true
          peak above -3 dBTP, the gain stops at -3 dBTP instead (one plain gain, no limiter; logged).
  phone   phone voice (S§7): mono; band limit baked: down-sample to 8 kHz (soxr VHQ, nothing above 4 kHz) and back to 48 kHz,
          band-pass 300-3400 Hz (4th-order Butterworth band-pass, zero phase); trim and fades as narr; LUFS-I -23.0.
  body    player vocalisation (S§7: "none (dry, close)"): mono; trim and fades as narr, no filter; one gain to an ungated
          K-weighted level of -20.0 LUFS (S§7 "K-weighted -20 +- 2"; audiometrics.k_weighted_level), same -3 dBTP ceiling.
Mono = mean of the delivered channels. Every written asset appends one line {"kind": "asset", ...} to generated_log.jsonl
that names the generation it came from (sha256 of the raw delivery = the "sha256" of its generation line) and the chain.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "docs", "fears-to-fathom-audio", "tools"))
import audiometrics as am  # noqa: E402
import el_common as el  # noqa: E402

FS = 48000
TP_STING = -1.0      # S§11.3 A-ASSET stings, dBTP
VOICE_LUFS = -23.0   # S§7 narration / phone asset LUFS-I
BODY_KW = -20.0      # S§7 vocalisations, K-weighted
TP_VOICE = -3.0      # S§7 / S§11.3 A-ASSET voice true-peak ceiling, dBTP
LEAD_S = 0.050       # S§7 trim to 50 ms lead / tail
FADE_S = 0.010       # S§7 10 ms fades


def load48(path):
    x, rate = sf.read(path, dtype="float64", always_2d=True)
    if rate != FS:
        import soxr
        x = soxr.resample(x, rate, FS, quality="VHQ")
    return x, rate


def to_mono(x):
    return x.mean(axis=1, keepdims=True)


def cos_fade(n, rising=True):
    if n <= 0:
        return np.ones(0)
    r = 0.5 - 0.5 * np.cos(np.pi * (np.arange(n) + 0.5) / n)
    return r if rising else r[::-1]


def env_db(x, win_s=0.010):
    """10 ms block RMS (max over channels, dBFS) and block length."""
    w = int(win_s * FS)
    k = len(x) // w
    if k == 0:
        return np.array([-200.0]), w
    b = x[:k * w].reshape(k, w, x.shape[1])
    p = (b ** 2).mean(axis=1).max(axis=1)
    return 10 * np.log10(np.maximum(p, 1e-20)), w


def trim_sting(x, fade_out_s=None, pre_s=0.002, start_db=-50.0, end_dbfs=-90.0):
    """Start = first sample whose |x| reaches peak + start_db (dB re sample peak), minus 2 ms pre-roll faded in."""
    a = np.abs(x).max(axis=1)
    pk = a.max()
    i0 = int(np.flatnonzero(a >= pk * 10 ** (start_db / 20))[0])
    pre = int(pre_s * FS)
    s = max(0, i0 - pre)
    y = x[s:].copy()
    nf = max(i0 - s, int(0.001 * FS))  # at least 1 ms of fade-in, so a delivery that starts on a non-zero sample does not click
    y[:nf] *= cos_fade(nf)[:, None]
    above = np.flatnonzero(np.abs(y).max(axis=1) >= 10 ** (end_dbfs / 20))
    y = y[:above[-1] + 1] if len(above) else y
    if fade_out_s:
        n = min(len(y), int(fade_out_s * FS))
        y[-n:] *= cos_fade(n, rising=False)[:, None]
    return y, s / FS


def head_trim(x, seconds, fade_s=0.010):
    """AM4c RA-1: cut the first `seconds` and raised-cosine fade the new start in over `fade_s` (deterministic; no level, EQ or dynamics change)."""
    n0 = int(round(seconds * FS))
    if n0 >= len(x):
        sys.exit(f"--head-trim {seconds:g} s is longer than the sting ({len(x) / FS:.3f} s)")
    y = x[n0:].copy()
    nf = min(len(y), max(int(round(fade_s * FS)), 1))
    y[:nf] *= cos_fade(nf)[:, None]
    return y


def trim_voice(x, gate_db=-45.0):
    """Speech = 10 ms frames above (frame peak - 45 dB); keep 50 ms before the first and after the last, 10 ms fades (S§7).
    A delivery with less than 50 ms before / after the speech (some ElevenLabs takes start on the first consonant or end inside a
    breath) is faded on its own edge and padded with digital silence up to the 50 ms, so every asset has the S§7 lead and tail
    (AM3e review: FtfNarr_03 had 10 ms, FtfNarr_04 30 ms, FtfPhone_02 0 ms lead, FtfBody_Breath 0 ms tail)."""
    e, w = env_db(x)
    on = np.flatnonzero(e >= e.max() + gate_db)
    lead = int(LEAD_S * FS)
    a0 = on[0] * w - lead
    b0 = (on[-1] + 1) * w + lead
    a, b = max(0, a0), min(len(x), b0)
    y = x[a:b].copy()
    n = int(FADE_S * FS)
    y[:n] *= cos_fade(n)[:, None]
    y[-n:] *= cos_fade(n, rising=False)[:, None]
    pre, post = a - a0, b0 - b
    if pre > 0 or post > 0:
        y = np.concatenate([np.zeros((pre, y.shape[1])), y, np.zeros((post, y.shape[1]))])
    return y, a / FS, b / FS, pre / FS, post / FS


def hpf80(x):
    from scipy import signal
    sos = signal.butter(2, 80.0, btype="highpass", fs=FS, output="sos")  # 12 dB/oct
    return signal.sosfilt(sos, x, axis=0)


def phone_band(x):
    import soxr
    from scipy import signal
    y = soxr.resample(x, FS, 8000, quality="VHQ")      # band limit baked: through 8 kHz (S§7)
    sos = signal.butter(4, [300.0, 3400.0], btype="bandpass", fs=8000, output="sos")
    y = signal.sosfiltfilt(sos, y, axis=0)
    return soxr.resample(y, 8000, FS, quality="VHQ")


def gain_to_tp(x, target=TP_STING, margin=0.02):
    tp = am.true_peak_dbtp(x, FS)
    g = 10 ** ((target - margin - tp) / 20)
    return x * g, 20 * math.log10(g)


def measure(y):
    r = {"length_s": round(len(y) / FS, 3), "channels": int(y.shape[1]),
         "true_peak_dbtp": round(am.true_peak_dbtp(y, FS), 2),
         "lufs_i": round(am.integrated_loudness(y, FS), 2), "k_level": round(am.k_weighted_level(y, FS), 2)}
    if y.shape[1] > 1:
        r["corr"] = round(am.stereo_metrics(y, FS)["corr"], 3)
    return r


def layer(raws, fade_out=None, start_db=-50.0, drive=None):
    """`layer` mode (see the module text): sting chain per take, sum, -1 dBTP, optional static tanh saturation, -1 dBTP."""
    parts, steps = [], []
    for i, r in enumerate(raws, 1):
        y, st = process("sting", r, False, fade_out, start_db)
        parts.append(y)
        steps.append(f"layer {i}: " + "; ".join(st[:-1]))
    n = max(len(y) for y in parts)
    x = sum(np.pad(y, ((0, n - len(y)), (0, 0))) for y in parts)
    steps.append(f"sum of the {len(parts)} layers from their trimmed starts (length {n / FS:.3f} s)")
    x, g = gain_to_tp(x)
    steps.append(f"gain {g:+.2f} dB to true peak -1.0 dBTP")
    if drive:
        pk = float(np.abs(x).max())
        x = np.tanh(x * drive / pk)
        steps.append(f"static saturation y = tanh({drive:g} * x / {pk:.6f}) (memoryless; peak density +{20 * math.log10(drive / math.tanh(drive)):.2f} dB)")
        x, g = gain_to_tp(x)
        steps.append(f"gain {g:+.2f} dB to true peak -1.0 dBTP (no compression / EQ / reverb)")
    if np.abs(x).max() >= 1.0:
        sys.exit("would clip after gain: refusing (no limiter in this chain)")
    steps.append("write 48 kHz 24-bit WAV")
    return x, steps


def process(mode, raw, stereo=False, fade_out=None, start_db=-50.0, head_trim_s=None, head_fade_s=0.010):
    x, rate = load48(raw)
    steps = [f"read {os.path.basename(raw)} ({rate} Hz, {x.shape[1]} ch)" + (" -> soxr VHQ 48 kHz" if rate != FS else "")]
    if mode in ("sting", "event"):
        if mode == "sting" and stereo and x.shape[1] == 2:
            corr = am.stereo_metrics(x, FS)["corr"]
            if corr > 0.98:
                sys.exit(f"delivery is dual-mono (corr {corr:.3f} > 0.98): write it mono (S§9.2)")
            steps.append("stereo kept")
        else:
            x = to_mono(x)
            steps.append("mono = mean of channels")
        x, t0 = trim_sting(x, fade_out, start_db=start_db)
        steps.append(f"leading {t0 * 1000:.1f} ms trimmed (start = first sample at sample peak {start_db:+g} dB, 2 ms raised-cosine pre-roll / fade-in, at least 1 ms), tail cut below -90 dBFS"
                     + (f", {fade_out:g} s raised-cosine fade-out to silence" if fade_out else ""))
        if head_trim_s:
            x = head_trim(x, head_trim_s, head_fade_s)
            steps.append(f"head trim: first {head_trim_s:g} s of the trimmed sting cut off, {head_fade_s * 1000:g} ms raised-cosine fade-in on the new start (AM4c RA-1)")
        x, g = gain_to_tp(x)
        steps.append(f"gain {g:+.2f} dB to true peak -1.0 dBTP (no compression / EQ / reverb)")
    elif mode in ("narr", "phone", "body"):
        x = to_mono(x)
        steps.append("mono = mean of channels")
        if mode == "narr":
            x = hpf80(x)
            steps.append("high-pass 80 Hz 12 dB/oct (Butterworth 2nd order)")
        elif mode == "phone":
            x = phone_band(x)
            steps.append("band limit: soxr VHQ 48 k -> 8 kHz -> 48 kHz; band-pass 300-3400 Hz (Butterworth 4th order, zero phase)")
        x, a, b, pre, post = trim_voice(x)
        steps.append(f"trimmed to {a:.3f}-{b:.3f} s of the delivery (50 ms lead / tail around speech, 10 ms raised-cosine fades)"
                     + (f"; padded with {pre * 1000:.0f} ms / {post * 1000:.0f} ms of digital silence (the delivery had less than 50 ms lead / tail)"
                        if pre > 0 or post > 0 else ""))
        if mode == "body":
            target, meter, what = BODY_KW, am.k_weighted_level, "K-weighted level -20.0 (ungated)"
        else:
            target, meter, what = VOICE_LUFS, am.integrated_loudness, "LUFS-I -23.0"
        g = target - meter(x, FS)
        g_tp = TP_VOICE - 0.02 - am.true_peak_dbtp(x, FS)
        if g_tp < g:  # one plain gain, never a limiter: the true-peak ceiling wins and the level lands below target
            steps.append(f"gain {g_tp:+.2f} dB (true-peak ceiling {TP_VOICE:g} dBTP; {what} would need {g:+.2f} dB)")
            g = g_tp
        else:
            steps.append(f"gain {g:+.2f} dB to {what}")
        x = x * 10 ** (g / 20)
    else:
        sys.exit(f"unknown mode {mode}")
    if np.abs(x).max() >= 1.0:
        sys.exit("would clip after gain: refusing (no limiter in this chain)")
    steps.append("write 48 kHz 24-bit WAV")
    return x, steps


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=["sting", "layer", "event", "narr", "phone", "body"])
    ap.add_argument("raw", nargs="+", help="the raw delivery (layer: two or more, in layer order), then the output path")
    ap.add_argument("--stereo", action="store_true", help="sting: keep stereo (refused if dual-mono)")
    ap.add_argument("--fade-out", type=float, help="seconds of raised-cosine fade to silence at the end")
    ap.add_argument("--start-db", type=float, default=-50.0,
                    help="sting/event: the hit starts at the first sample at sample peak + this (dB, default -50)")
    ap.add_argument("--head-trim", type=float, help="sting/event: cut this many seconds off the head of the trimmed sting, then fade in (AM4c RA-1)")
    ap.add_argument("--head-fade", type=float, default=0.010, help="seconds of raised-cosine fade-in after --head-trim (default 0.010)")
    ap.add_argument("--drive", type=float, help="layer: static saturation drive relative to the sample peak (none = plain sum)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    *raws, a.out = a.raw
    if a.mode == "layer":
        if len(raws) < 2:
            ap.error("layer needs at least two raw takes and the output path")
        y, steps = layer(raws, a.fade_out, a.start_db, a.drive)
    else:
        if len(raws) != 1:
            ap.error(f"{a.mode} takes one raw delivery and the output path")
        a.raw = raws[0]
        if a.head_trim and a.mode not in ("sting", "event"):
            ap.error("--head-trim is for sting / event")
        y, steps = process(a.mode, a.raw, a.stereo, a.fade_out, a.start_db, a.head_trim, a.head_fade)
    m = measure(y)
    print(json.dumps({"out": a.out, "steps": steps, "measured": m}, indent=1))
    if a.dry_run:
        return 0
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    sf.write(a.out, y, FS, subtype="PCM_24")
    rel = os.path.relpath(os.path.abspath(a.out), ROOT).replace(os.sep, "/")
    raw_arg = " ".join(f"<raw{i}>" for i in range(1, len(raws) + 1)) if a.mode == "layer" else "<raw>"
    proc = f"Tools/elevenlabs/process.py {a.mode} {raw_arg} {rel}" + (" --stereo" if a.stereo else "") + \
        (f" --fade-out {a.fade_out:g}" if a.fade_out else "") + (f" --start-db {a.start_db:g}" if a.start_db != -50.0 else "") + \
        (f" --drive {a.drive:g}" if a.mode == "layer" and a.drive else "") + \
        (f" --head-trim {a.head_trim:g}" + (f" --head-fade {a.head_fade:g}" if a.head_fade != 0.010 else "") if a.head_trim else "")
    if a.mode == "layer":  # several sources: lists, in layer order (prompts_md.py reads both forms)
        src = {"from_file": [r.replace(os.sep, "/") for r in raws], "from_sha256": [el.sha256_file(r) for r in raws]}
    else:
        src = {"from_file": a.raw.replace(os.sep, "/"), "from_sha256": el.sha256_file(a.raw)}
    entry = {"kind": "asset", "asset": rel, "date": el.utc_now(), **src, "processing": proc, "mode": a.mode, "steps": steps,
             "measured": m, "sha256": el.sha256_file(a.out)}
    with open(el.LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    print(f"wrote {rel}; logged")
    return 0


if __name__ == "__main__":
    sys.exit(main())
