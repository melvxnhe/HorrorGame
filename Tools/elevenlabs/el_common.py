"""el_common.py - shared helpers of the ElevenLabs generation scripts (stdlib urllib only, plus numpy/scipy/soundfile
from the audio venv for the offline conversion to 48 kHz WAV).

* The API key comes ONLY from the environment variable ELEVENLABS_API_KEY; the scripts refuse to run if it is unset
  or empty. It is sent as header `xi-api-key`. It is never printed (dry runs show `xi-api-key: ***`).
  In the cloud container the real key is injected by the network proxy; set ELEVENLABS_API_KEY=proxy-injected there.
* Base URL https://api.elevenlabs.io (override with ELEVENLABS_BASE_URL, e.g. a regional server).
* Endpoints (docs checked 2026-12-06): POST /v1/sound-generation, POST /v1/text-to-speech/{voice_id},
  GET /v1/voices, GET /v1/user/subscription. output_format values: pcm_48000, wav_48000, mp3_44100_128, opus_48000_*, ...
* Every generation appends a line to Tools/elevenlabs/generated_log.jsonl (see log_generation).
"""
from __future__ import annotations

import datetime
import hashlib
import io
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(HERE, "generated_log.jsonl")
BASE = os.environ.get("ELEVENLABS_BASE_URL", "https://api.elevenlabs.io").rstrip("/")
FS = 48000


class ApiError(RuntimeError):
    def __init__(self, status, body):
        super().__init__(f"HTTP {status}: {body[:300]}")
        self.status, self.body = status, body


def api_key():
    k = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not k:
        sys.exit("ELEVENLABS_API_KEY is not set (cloud container: export ELEVENLABS_API_KEY=proxy-injected). Refusing to run.")
    return k


def request(method, path, body=None, query=None, dry_run=False, timeout=180):
    """Send one request; returns (status, headers dict, bytes). With dry_run only prints it (key masked) and returns None.
    Raises ApiError for HTTP errors."""
    url = BASE + path + ("?" + urllib.parse.urlencode(query) if query else "")
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if dry_run:
        print(f"DRY-RUN {method} {url}")
        print("  xi-api-key: ***" + ("\n  Content-Type: application/json" if data else ""))
        if body is not None:
            print("  " + json.dumps(body, ensure_ascii=False))
        return None
    headers = {"xi-api-key": api_key(), "Accept": "*/*", "User-Agent": "ftf-audio-tools/1.0"}
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode("utf-8", "replace")) from None


def get_json(path, query=None):
    return json.loads(request("GET", path, query=query)[2].decode("utf-8"))


def subscription():
    """Only the fields we need: tier, character_count, character_limit."""
    d = get_json("/v1/user/subscription")
    return {k: d.get(k) for k in ("tier", "character_count", "character_limit")}


def plan_name():
    try:
        return subscription().get("tier") or "unknown"
    except Exception as e:  # logging must not stop a paid generation that already succeeded
        return f"unknown({type(e).__name__})"


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def decode_audio(raw, output_format):
    """Bytes of an API response -> (float32 mono-or-stereo array (n, ch), sample rate)."""
    import numpy as np
    import soundfile as sf
    if output_format.startswith("pcm_"):
        rate = int(output_format.split("_")[1])
        return np.frombuffer(raw, dtype="<i2").astype(np.float32)[:, None] / 32768.0, rate
    try:
        x, rate = sf.read(io.BytesIO(raw), dtype="float32", always_2d=True)
        return x, rate
    except Exception:  # mp3/opus without libsndfile support: ffmpeg
        p = subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-i", "pipe:0", "-f", "wav", "-acodec", "pcm_f32le", "pipe:1"],
                           input=raw, stdout=subprocess.PIPE, check=True)
        x, rate = sf.read(io.BytesIO(p.stdout), dtype="float32", always_2d=True)
        return x, rate


def write_wav_48k(raw, output_format, out_path):
    """Write the API audio as 48 kHz 24-bit WAV; resamples offline (soxr if installed, else scipy resample_poly Kaiser).
    Returns (source_rate, channels)."""
    import math
    import numpy as np
    import soundfile as sf
    x, rate = decode_audio(raw, output_format)
    if rate != FS:
        try:
            import soxr
            x = soxr.resample(x, rate, FS, quality="VHQ")
        except ImportError:
            from scipy import signal
            g = math.gcd(rate, FS)
            x = signal.resample_poly(x, FS // g, rate // g, axis=0, window=("kaiser", 12.0))
    x = np.clip(x, -1.0, 1.0)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    sf.write(out_path, x, FS, subtype="PCM_24")
    return rate, x.shape[1]


def log_generation(product, model_id, text, settings, out_path, voice_id=None, output_format=None, source_rate=None,
                   endpoint=None):
    """Append one JSON line: file, product (Sound Effects / TTS), model_id, date (UTC), plan, exact prompt/text, all settings,
    voice id, output sha256 (of the file as written)."""
    entry = {"file": out_path.replace(os.sep, "/"), "product": product, "model_id": model_id, "date": utc_now(),
             "plan": plan_name(), "text": text, "settings": settings, "voice_id": voice_id,
             "output_format": output_format, "source_sample_rate": source_rate, "endpoint": endpoint,
             "sha256": sha256_file(out_path)}
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry
