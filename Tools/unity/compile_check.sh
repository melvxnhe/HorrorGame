#!/usr/bin/env bash
# Compile-check C# against the Unity 6000.3.29f1 Editor assemblies using the Editor's bundled Roslyn.
# No Editor start, no license needed. Output goes to a scratch dir, never into the repo.
# Usage: Tools/unity/compile_check.sh [file.cs ...]
#   no args: every .cs under Assets/ that has no package dependency (skips files that reference
#   Unity.Postprocessing / UnityEngine.Rendering.PostProcessing / UnityEngine.InputSystem / TMPro / UnityEngine.UI).
# Env: UNITY_DATA (default /root/Unity/Hub/Editor/6000.3.29f1/Editor/Data), OUT_DIR, KEEP_PKG=1 to include package files.
# Exit code: csc's (0 = no errors). Warnings are printed.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
OUT_DIR="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_compile_check}"
mkdir -p "$OUT_DIR"
DOTNET="$DATA/NetCoreRuntime/dotnet"
CSC="$DATA/DotNetSdkRoslyn/csc.dll"

if [ "$#" -gt 0 ]; then
  FILES=("$@")
else
  mapfile -t ALL < <(find "$ROOT/Assets" -name '*.cs' | sort)
  FILES=()
  for f in "${ALL[@]}"; do
    if [ "${KEEP_PKG:-0}" = 1 ] || ! grep -qE 'Rendering\.PostProcessing|UnityEngine\.InputSystem|TMPro|UnityEngine\.UI|Unity\.Postprocessing' "$f"; then
      FILES+=("$f")
    else
      echo "skip (needs package): ${f#$ROOT/}" >&2
    fi
  done
fi
[ "${#FILES[@]}" -gt 0 ] || { echo "no files"; exit 0; }

REFS=(-r:"$DATA/NetStandard/ref/2.1.0/netstandard.dll" -r:"$DATA/Managed/UnityEngine.dll" -r:"$DATA/Managed/UnityEditor.dll")
for d in "$DATA"/Managed/UnityEngine/*.dll; do REFS+=(-r:"$d"); done

"$DOTNET" "$CSC" -nologo -noconfig -nostdlib+ -target:library -langversion:9.0 -nullable:disable \
  -warn:4 -define:UNITY_EDITOR -define:UNITY_6000_3_OR_NEWER \
  -out:"$OUT_DIR/ftf_check.dll" "${REFS[@]}" "${FILES[@]}"
echo "compile_check OK (${#FILES[@]} files)"
