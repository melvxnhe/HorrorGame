#!/usr/bin/env bash
# Audio pre-filter for the decompiled C# of Fears to Fathom Episode 1 (task T10).
# Usage: prefilter.sh <path-to-decompiled-dir> [output-file]
#   <path-to-decompiled-dir> contains Assembly-CSharp/ and Assembly-CSharp-firstpass/.
#   Output: one line per hit, "path:line:text", vendor code excluded.
# The decompiled code is local only. Do not commit its output with code text.
set -euo pipefail
ROOT="${1:?usage: prefilter.sh <decompiled-dir> [output-file]}"
OUT="${2:-/dev/stdout}"
PATTERN='AudioSource|AudioClip|AudioMixer|AudioListener|PlayOneShot|PlayClipAtPoint|\.Play\(|\.Stop\(|\.Pause\(|[Vv]olume|pitch|spatialBlend|minDistance|maxDistance|rolloff|Microphone|GetData|GetOutputData|GetSpectrumData|[Ff]ootstep|[Ss]tep|[Aa]mbien|[Vv]oice|[Dd]ialogue|[Ss]ubtitle|[Ss]care|[Ss]tinger|[Ss]napshot|[Ff]ade|[Mm]ute|Random\.Range|PlayerPrefs|Resources\.Load|[Mm]usic|[Pp]hone|[Ss]ound|[Aa]udio|ShowSub'
# Vendor and third-party packages are excluded by path or line content.
grep -rnE "$PATTERN" "$ROOT/Assembly-CSharp" "$ROOT/Assembly-CSharp-firstpass" --include=*.cs \
  | grep -vE 'CameraFilterPack|TMPro|SoftMasking|ES3|Benchmark|Shadow|Glitch' \
  | sed "s#^$ROOT/##" > "$OUT"
