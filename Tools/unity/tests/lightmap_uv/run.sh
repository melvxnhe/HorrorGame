#!/usr/bin/env bash
# Distance between the lightmap charts of houses, walls and poles, outside Unity: compiles Assets/Iwatsuki/Editor/IwLightmapUv.cs + Program.cs with the
# Editor's bundled Roslyn against its bundled .NET 6 runtime and UnityEngine.CoreModule, then runs it. Exit 0 = all pass.
# Env: UNITY_DATA (Editor Data dir), OUT_DIR (scratch), UV_SOURCE and TABLE_SOURCE (another IwLightmapUv.cs / IwWorldBuilder.LightmapScale.cs, to see the test fail on
# an old state).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"
DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/iw_lightmap_uv_test}"; mkdir -p "$OUT"
DOTNET="$DATA/NetCoreRuntime/dotnet"; CSC="$DATA/DotNetSdkRoslyn/csc.dll"
FW="$(ls -d "$DATA"/NetCoreRuntime/shared/Microsoft.NETCore.App/*/ | head -1)"
REFS=(); for d in "$FW"*.dll; do case "$(basename "$d")" in *Native*|mscordaccore*|mscordbi*|libcoreclr*|System.Private.CoreLib.dll|clrjit*|*hostpolicy*|*hostfxr*) ;; *) REFS+=(-r:"$d");; esac; done
cp "$DATA"/Managed/UnityEngine/UnityEngine.CoreModule.dll "$DATA"/Managed/UnityEngine/UnityEngine.SharedInternalsModule.dll "$OUT/"
"$DOTNET" "$CSC" -nologo -noconfig -nostdlib+ -target:exe -langversion:9.0 -nowarn:0649,1701,1702 -optimize+ -out:"$OUT/lightmap_uv_test.dll" \
  -r:"$FW/System.Private.CoreLib.dll" "${REFS[@]}" -r:"$OUT/UnityEngine.CoreModule.dll" "${UV_SOURCE:-$ROOT/Assets/Iwatsuki/Editor/IwLightmapUv.cs}" "$HERE/Program.cs"
VER="$(basename "$FW")"
cat > "$OUT/lightmap_uv_test.runtimeconfig.json" <<JSON
{ "runtimeOptions": { "tfm": "net6.0", "framework": { "name": "Microsoft.NETCore.App", "version": "$VER" } } }
JSON
exec "$DOTNET" "$OUT/lightmap_uv_test.dll" "${TABLE_SOURCE:-$ROOT/Assets/Iwatsuki/Editor/IwWorldBuilder.LightmapScale.cs}" "${UV_SOURCE:-$ROOT/Assets/Iwatsuki/Editor/IwLightmapUv.cs}"
