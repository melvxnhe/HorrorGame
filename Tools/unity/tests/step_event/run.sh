#!/usr/bin/env bash
# FtfHeadBob golden test + step-event tests outside Unity (recreation_spec S§5.1, S§11.3 A-INT / A-2PC / A-STILL).
# Compiles Assets/FtfLook/Runtime/Camera/FtfHeadBob.cs + FtfCameraMath.cs + UnityStub.cs + Program.cs with the Editor's bundled
# Roslyn against its bundled .NET 6 runtime (same pattern as ../camera_feel/run.sh), then runs it. Exit 0 = all pass.
# Usage: run.sh                  golden test (bit-identical bob samples) + step tests on the working-tree code
#        run.sh --original REV   golden test only, on FtfHeadBob.cs / FtfCameraMath.cs as they are in git revision REV
#                                (e.g. main: proves golden_bob.txt matches the code from before the step event)
#        run.sh --write-golden   rewrite golden_bob.txt from the working-tree code (only ever from pre-change code)
# Env: UNITY_DATA (Editor Data dir), OUT_DIR (scratch).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"
DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_step_event_test}"; mkdir -p "$OUT"
DOTNET="$DATA/NetCoreRuntime/dotnet"; CSC="$DATA/DotNetSdkRoslyn/csc.dll"
FW="$(ls -d "$DATA"/NetCoreRuntime/shared/Microsoft.NETCore.App/*/ | head -1)"
GOLDEN="$HERE/golden_bob.txt"
CAM="$ROOT/Assets/FtfLook/Runtime/Camera"
BOB_SRC="$CAM/FtfHeadBob.cs"; MATH_SRC="$CAM/FtfCameraMath.cs"; MODE=--compare
case "${1:-}" in
  --original)
    REV="${2:?usage: run.sh --original REV}"; mkdir -p "$OUT/orig"
    git -C "$ROOT" show "$REV:Assets/FtfLook/Runtime/Camera/FtfHeadBob.cs" > "$OUT/orig/FtfHeadBob.cs"
    git -C "$ROOT" show "$REV:Assets/FtfLook/Runtime/Camera/FtfCameraMath.cs" > "$OUT/orig/FtfCameraMath.cs"
    BOB_SRC="$OUT/orig/FtfHeadBob.cs"; MATH_SRC="$OUT/orig/FtfCameraMath.cs"; echo "code from $REV" ;;
  --write-golden) MODE=--write ;;
  "") ;;
  *) echo "unknown option $1" >&2; exit 2 ;;
esac
DEFS=""; if grep -q "event Action<FtfStepEvent> Stepped" "$BOB_SRC"; then DEFS="-define:STEP_EVENT"; fi
REFS=(); for d in "$FW"*.dll; do case "$(basename "$d")" in *Native*|mscordaccore*|mscordbi*|libcoreclr*|System.Private.CoreLib.dll|clrjit*|*hostpolicy*|*hostfxr*) ;; *) REFS+=(-r:"$d");; esac; done
"$DOTNET" "$CSC" -nologo -noconfig -nostdlib+ -target:exe -langversion:9.0 -warn:4 $DEFS -out:"$OUT/step_event_test.dll" \
  -r:"$FW/System.Private.CoreLib.dll" "${REFS[@]}" "$MATH_SRC" "$BOB_SRC" "$HERE/UnityStub.cs" "$HERE/Program.cs"
VER="$(basename "$FW")"
cat > "$OUT/step_event_test.runtimeconfig.json" <<JSON
{ "runtimeOptions": { "tfm": "net6.0", "framework": { "name": "Microsoft.NETCore.App", "version": "$VER" } } }
JSON
exec "$DOTNET" "$OUT/step_event_test.dll" "$MODE" "$GOLDEN"
