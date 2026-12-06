#!/usr/bin/env python3
"""sfx.py - ElevenLabs Sound Effects (POST /v1/sound-generation). COSTS CREDITS; try --dry-run first.

    ELEVENLABS_API_KEY=... python3 Tools/elevenlabs/sfx.py "distant wooden door creak, dry" --duration 3 --out Assets/FtfAudio/Generated/door.wav
    python3 Tools/elevenlabs/sfx.py "low room tone hum" --duration 30 --loop --dry-run

Body: text, duration_seconds (0.5-30; omit = inferred), prompt_influence (0-1, default 0.3), model_id
(eleven_text_to_sound_v2 default / _v3), loop (sent only with --loop). Output: 48 kHz 24-bit WAV. Requested format
wav_48000 (docs: only 44.1 kHz PCM/WAV needs Pro); if the API refuses the format (HTTP 400/403/422, nothing generated, so
nothing billed) the script retries ONCE with mp3_44100_128 and resamples offline to 48 kHz (soxr, else scipy resample_poly).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import el_common as el  # noqa: E402

PATH = "/v1/sound-generation"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text")
    ap.add_argument("--out", required=True, help="output .wav path")
    ap.add_argument("--duration", type=float, help="seconds, 0.5-30 (omit: inferred from the prompt)")
    ap.add_argument("--influence", type=float, default=0.3, help="prompt_influence 0-1 (default 0.3)")
    ap.add_argument("--model", default="eleven_text_to_sound_v2")
    ap.add_argument("--loop", action="store_true", help="ask for a smoothly looping sound (sent only when given)")
    ap.add_argument("--format", default="wav_48000", help="output_format first tried (default wav_48000)")
    ap.add_argument("--fallback-format", default="mp3_44100_128")
    ap.add_argument("--dry-run", action="store_true", help="print the request (key masked), send nothing, log nothing")
    a = ap.parse_args(argv)
    if a.duration is not None and not 0.5 <= a.duration <= 30:
        sys.exit("--duration must be 0.5-30")
    if not 0 <= a.influence <= 1:
        sys.exit("--influence must be 0-1")
    body = {"text": a.text, "prompt_influence": a.influence, "model_id": a.model}
    if a.duration is not None:
        body["duration_seconds"] = a.duration
    if a.loop:
        body["loop"] = True
    if a.dry_run:
        el.request("POST", PATH, body, {"output_format": a.format}, dry_run=True)
        print(f"  would write {a.out} (48 kHz 24-bit WAV) and append to {el.LOG_PATH}")
        return 0
    el.api_key()
    fmt = a.format
    try:
        _, _, raw = el.request("POST", PATH, body, {"output_format": fmt})
    except el.ApiError as e:
        if e.status in (400, 403, 422) and a.fallback_format and a.fallback_format != fmt:
            print(f"format {fmt} refused ({e}); retrying once with {a.fallback_format}", file=sys.stderr)
            fmt = a.fallback_format
            _, _, raw = el.request("POST", PATH, body, {"output_format": fmt})
        else:
            raise
    rate, _ = el.write_wav_48k(raw, fmt, a.out)
    settings = {k: v for k, v in body.items() if k not in ("text", "model_id")}
    entry = el.log_generation("Sound Effects", a.model, a.text, settings, a.out, None, fmt, rate, PATH)
    print(f"wrote {a.out} (source {fmt}, {rate} Hz -> 48000) sha256={entry['sha256'][:16]}...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
