#!/usr/bin/env bash
# Unit tests of the pure UI maths outside Unity: compiles Assets/FtfLook/Runtime/UI/FtfUiMath.cs and Assets/FtfLook/Editor/UI/FtfUiSpriteDraw.cs
# (neither depends on UnityEngine) + Program.cs with the Editor's bundled Roslyn against its bundled .NET 6 runtime, then runs it. Exit 0 = all pass.
# Usage: run.sh [dump_dir]   (dump_dir receives raw RGBA dumps of the drawn sprites, see Tools/unity/tests/ui_timing/preview.py)
# Env: UNITY_DATA (Editor Data dir), OUT_DIR (scratch).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"
DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_ui_timing_test}"; mkdir -p "$OUT"
DOTNET="$DATA/NetCoreRuntime/dotnet"; CSC="$DATA/DotNetSdkRoslyn/csc.dll"
FW="$(ls -d "$DATA"/NetCoreRuntime/shared/Microsoft.NETCore.App/*/ | head -1)"
REFS=(); for d in "$FW"*.dll; do case "$(basename "$d")" in *Native*|mscordaccore*|mscordbi*|libcoreclr*|System.Private.CoreLib.dll|clrjit*|*hostpolicy*|*hostfxr*) ;; *) REFS+=(-r:"$d");; esac; done
"$DOTNET" "$CSC" -nologo -noconfig -nostdlib+ -target:exe -langversion:9.0 -warn:4 -out:"$OUT/ui_timing_test.dll" \
  -r:"$FW/System.Private.CoreLib.dll" "${REFS[@]}" "$ROOT/Assets/FtfLook/Runtime/UI/FtfUiMath.cs" "$ROOT/Assets/FtfLook/Editor/UI/FtfUiSpriteDraw.cs" "$HERE/Program.cs"
VER="$(basename "$FW")"
cat > "$OUT/ui_timing_test.runtimeconfig.json" <<JSON
{ "runtimeOptions": { "tfm": "net6.0", "framework": { "name": "Microsoft.NETCore.App", "version": "$VER" } } }
JSON
exec "$DOTNET" "$OUT/ui_timing_test.dll" "$@"
