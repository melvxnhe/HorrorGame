#!/usr/bin/env python3
"""tts.py - ElevenLabs Text to Speech (POST /v1/text-to-speech/{voice_id}). COSTS CREDITS; try --dry-run first.

    python3 Tools/elevenlabs/tts.py VOICE_ID "Line of narration." --out Assets/FtfAudio/Generated/line01.wav
    python3 Tools/elevenlabs/tts.py VOICE_ID --text-file line.txt --stability 0.6 --seed 7 --dry-run

Body: text, model_id (default eleven_multilingual_v2), voice_settings {stability, similarity_boost, style, use_speaker_boost,
speed} (only the ones you pass; the voice's stored settings fill the rest), seed (optional). Output: 48 kHz 24-bit WAV from
output_format pcm_48000 (raw 16-bit mono; if refused with 400/403/422 the script retries once with mp3_44100_128 and resamples
offline). Processing of S§7 (trim, 80 Hz high-pass, loudness) is NOT done here.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import el_common as el  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("voice_id")
    ap.add_argument("text", nargs="?")
    ap.add_argument("--text-file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="eleven_multilingual_v2")
    ap.add_argument("--stability", type=float)
    ap.add_argument("--similarity", type=float, help="similarity_boost")
    ap.add_argument("--style", type=float)
    ap.add_argument("--speed", type=float)
    ap.add_argument("--speaker-boost", choices=["on", "off"])
    ap.add_argument("--seed", type=int)
    ap.add_argument("--format", default="pcm_48000")
    ap.add_argument("--fallback-format", default="mp3_44100_128")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    text = a.text
    if a.text_file:
        with open(a.text_file, encoding="utf-8") as fh:
            text = fh.read().strip()
    if not text:
        sys.exit("give the text as an argument or --text-file")
    vs = {}
    for k, v in (("stability", a.stability), ("similarity_boost", a.similarity), ("style", a.style), ("speed", a.speed)):
        if v is not None:
            vs[k] = v
    if a.speaker_boost:
        vs["use_speaker_boost"] = a.speaker_boost == "on"
    body = {"text": text, "model_id": a.model}
    if vs:
        body["voice_settings"] = vs
    if a.seed is not None:
        body["seed"] = a.seed
    path = f"/v1/text-to-speech/{a.voice_id}"
    if a.dry_run:
        el.request("POST", path, body, {"output_format": a.format}, dry_run=True)
        print(f"  would write {a.out} (48 kHz 24-bit WAV) and append to {el.LOG_PATH}")
        return 0
    el.api_key()
    fmt = a.format
    try:
        _, _, raw = el.request("POST", path, body, {"output_format": fmt})
    except el.ApiError as e:
        if e.status in (400, 403, 422) and a.fallback_format and a.fallback_format != fmt:
            print(f"format {fmt} refused ({e}); retrying once with {a.fallback_format}", file=sys.stderr)
            fmt = a.fallback_format
            _, _, raw = el.request("POST", path, body, {"output_format": fmt})
        else:
            raise
    rate, _ = el.write_wav_48k(raw, fmt, a.out)
    settings = {"voice_settings": vs, "seed": a.seed}
    entry = el.log_generation("TTS", a.model, text, settings, a.out, a.voice_id, fmt, rate, "/v1/text-to-speech/{voice_id}")
    print(f"wrote {a.out} (source {fmt}, {rate} Hz -> 48000) sha256={entry['sha256'][:16]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
