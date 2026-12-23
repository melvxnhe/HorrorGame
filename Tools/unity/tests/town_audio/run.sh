#!/usr/bin/env bash
# Town sound layer tests outside Unity (phase T, Design/TownAudio/PLAN.md): compiles the real Assets/Iwatsuki/Scripts/IwTownClock.cs,
# IwTownSoundProfile.cs, IwTownSoundscape.cs, IwTownHums.cs, IwTownHush.cs, IwIndoorZone.cs + Assets/FtfAudio/Runtime/FtfAudioMath.cs + UnityStub.cs + Program.cs and runs them.
# Toolchain: the .NET 8 SDK on PATH (apt-get install -y dotnet-sdk-8.0), else the Editor's bundled Roslyn / .NET runtime (UNITY_DATA).
# Exit 0 = all pass. Env: OUT_DIR (scratch).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../../.." && pwd)"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_town_audio_test}"; mkdir -p "$OUT"
SRC=("$ROOT/Assets/FtfAudio/Runtime/FtfAudioMath.cs" "$ROOT/Assets/Iwatsuki/Scripts/IwTownClock.cs" "$ROOT/Assets/Iwatsuki/Scripts/IwTownSoundProfile.cs"
     "$ROOT/Assets/Iwatsuki/Scripts/IwTownSoundscape.cs" "$ROOT/Assets/Iwatsuki/Scripts/IwIndoorZone.cs" "$ROOT/Assets/Iwatsuki/Scripts/IwTownHums.cs"
     "$ROOT/Assets/Iwatsuki/Scripts/IwTownHush.cs" "$HERE/UnityStub.cs" "$HERE/Program.cs")
if command -v dotnet >/dev/null && dotnet --list-sdks 2>/dev/null | grep -q '^8\.'; then
  SDKDIR="$(readlink -f "$(command -v dotnet)" | xargs dirname)"
  CSC="$(ls -d "$SDKDIR"/sdk/8.*/Roslyn/bincore/csc.dll | sort -V | tail -1)"
  FW="$(ls -d "$SDKDIR"/packs/Microsoft.NETCore.App.Ref/8.*/ref/net8.0 | sort -V | tail -1)"
  VER="$(ls "$SDKDIR"/shared/Microsoft.NETCore.App/ | sort -V | tail -1)"; TFM=net8.0; DOTNET=dotnet
  REFS=(); for d in "$FW"/*.dll; do REFS+=(-r:"$d"); done
else
  DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
  DOTNET="$DATA/NetCoreRuntime/dotnet"; CSC="$DATA/DotNetSdkRoslyn/csc.dll"
  FWD="$(ls -d "$DATA"/NetCoreRuntime/shared/Microsoft.NETCore.App/*/ | head -1)"; VER="$(basename "$FWD")"; TFM=net6.0
  REFS=(-r:"$FWD/System.Private.CoreLib.dll"); for d in "$FWD"*.dll; do case "$(basename "$d")" in *Native*|mscordaccore*|mscordbi*|libcoreclr*|System.Private.CoreLib.dll|clrjit*|*hostpolicy*|*hostfxr*) ;; *) REFS+=(-r:"$d");; esac; done
fi
"$DOTNET" "$CSC" -nologo -noconfig -nostdlib+ -target:exe -langversion:9.0 -warn:4 -nowarn:0649,0414 -out:"$OUT/town_audio_test.dll" "${REFS[@]}" "${SRC[@]}"
cat > "$OUT/town_audio_test.runtimeconfig.json" <<JSON
{ "runtimeOptions": { "tfm": "$TFM", "framework": { "name": "Microsoft.NETCore.App", "version": "$VER" } } }
JSON
TOWN_JSON="$ROOT/Assets/Iwatsuki/Audio/Town/town_sound.json" exec "$DOTNET" "$OUT/town_audio_test.dll"
