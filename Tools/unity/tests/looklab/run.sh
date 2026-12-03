#!/usr/bin/env bash
# Unit tests of the pure Look Lab helpers (key map, names, args, stats, sidecar) outside Unity: compiles Assets/LookLab/Scripts/LookLabPure.cs (no UnityEngine
# dependency) + Program.cs with the Editor's bundled Roslyn against its bundled .NET 6 runtime, then runs it. Exit 0 = all pass.
# Env: UNITY_DATA (Editor Data dir), OUT_DIR (scratch).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"
DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_looklab_test}"; mkdir -p "$OUT"
DOTNET="$DATA/NetCoreRuntime/dotnet"; CSC="$DATA/DotNetSdkRoslyn/csc.dll"
FW="$(ls -d "$DATA"/NetCoreRuntime/shared/Microsoft.NETCore.App/*/ | head -1)"
REFS=(); for d in "$FW"*.dll; do case "$(basename "$d")" in *Native*|mscordaccore*|mscordbi*|libcoreclr*|System.Private.CoreLib.dll|clrjit*|*hostpolicy*|*hostfxr*) ;; *) REFS+=(-r:"$d");; esac; done
"$DOTNET" "$CSC" -nologo -noconfig -nostdlib+ -target:exe -langversion:9.0 -warn:4 -out:"$OUT/looklab_test.dll" \
  -r:"$FW/System.Private.CoreLib.dll" "${REFS[@]}" "$ROOT/Assets/LookLab/Scripts/LookLabPure.cs" "$HERE/Program.cs"
VER="$(basename "$FW")"
cat > "$OUT/looklab_test.runtimeconfig.json" <<JSON
{ "runtimeOptions": { "tfm": "net6.0", "framework": { "name": "Microsoft.NETCore.App", "version": "$VER" } } }
JSON
export FTF_ROOT="$ROOT"
exec "$DOTNET" "$OUT/looklab_test.dll"
