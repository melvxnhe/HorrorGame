#!/usr/bin/env bash
# compile_check.sh - offline C# compile check of the project's Unity assemblies, without a Unity Editor (cloud container).
#
# What it does: compiles, in dependency order, with Roslyn (dotnet 8 SDK, C# 9, netstandard 2.1 references):
#   PPv2 / uGUI / TMP / TMP.Editor / InputSystem stubs  (Tools/world/unity/stubs/: signatures only, bodies throw)
#   FtfLook (-define:FTF_HAS_PPV2), FtfLook.Editor, FtfLook.UI, FtfLook.UI.Editor, FtfAudio, FtfAudio.Editor,
#   Iwatsuki, Iwatsuki.Editor, LookLab, LookLab.Editor (without FtfShaderCheck.cs, see below), Game, Game.Editor (Phase C; added
#   2026-12-13 for the town-audio work: the Input System action API, uGUI selectables / scroll rects / event interfaces were stubbed)
# against UnityEngine.dll / UnityEditor.dll of the NuGet package unity3d.sdk 2021.1.14.1 (reference assemblies only), patched by
# refpatch/RefPatch.cs (Mono.Cecil 0.11.6) with the Unity 6 APIs the code uses. Editor assemblies get -define:UNITY_EDITOR.
# Exit 0 when every assembly compiles with 0 errors, 1 otherwise, 2 when the toolchain cannot be set up.
#
# OBSOLETE APIs: CS0618 / CS0612 fail the Iwatsuki and Iwatsuki.Editor assemblies (listed as errors); other assemblies hide them.
#   Detected: what 2021.1 already marks obsolete, plus the Unity 6 obsoletions RefPatch.cs adds by hand (Object.FindObjectOfType /
#   FindObjectsOfType, Rigidbody.velocity / drag / angularDrag, QualitySettings.masterTextureLimit, Lightmapping.giWorkflowMode,
#   LightmapEditorSettings, LightingSettings.autoGenerate / compressLightmaps). Anything else obsolete only in Unity 6 is NOT detected here.
# WHAT IT DOES NOT PROVE: that the code compiles in Unity 6000.3.29f1. It catches syntax, type and name errors against the 2021.1 API
# plus the shims below. It does NOT catch: APIs removed or made [Obsolete(error)] between 2021.1 and 6000.3, wrong signatures in
# the shims or stubs, asmdef reference mistakes beyond the order used here, Unity's own analyzers / source generators.
#
# SHIMMED (UNVERIFIED) APIs, grafted onto the 2021.1 reference by RefPatch.cs:
#   UnityEngine.PhysicsMaterial, PhysicsMaterialCombine          (renamed from PhysicMaterial*, also in UnityEditor.dll references)
#   UnityEngine.FindObjectsInactive {Exclude, Include}, FindObjectsSortMode {None, InstanceID}
#   Object.FindObjectsByType<T>(sort), (inactive, sort), FindFirstObjectByType<T>(), (inactive), FindAnyObjectByType<T>(), (inactive),
#     and the non-generic System.Type overloads of the three
#   Rigidbody.linearVelocity, angularDamping, linearDamping
#   QualitySettings.globalTextureMipmapLimit (static int)
#   UnityEngine.DisplayInfo (struct) + Screen.mainWindowDisplayInfo
#   UnityEventBase.GetPersistentListenerState(int)
#   Component.GetComponentInParent<T>(bool), GameObject.GetComponentInParent<T>(bool)
#   AudioClip.GetData(Span<float>, int), AudioClip.SetData(ReadOnlySpan<float>, int)
#   UnityEditor.Build.NamedBuildTarget (Standalone, ..., TargetName, ToBuildTargetGroup, FromBuildTargetGroup)
#   PlayerSettings.Get/SetScriptingBackend(NamedBuildTarget, ...), Get/SetScriptingDefineSymbols(NamedBuildTarget, ...)
#   ShaderData.GetSerializedSubshader(int), AssetDatabase.SaveAssetIfDirty(Object), AudioImporterSampleSettings.preloadAudioData
#   UnityEngine.LightmapCompression {None, LowQuality, NormalQuality, HighQuality} + LightingSettings.lightmapCompression (verified in Unity 6000.3)
# STUBBED packages (signatures written from the package APIs the code calls, not from the packages): com.unity.postprocessing 3.5.4,
#   com.unity.ugui, TextMesh Pro (incl. TMP_PackageResourceImporter), com.unity.inputsystem (Keyboard, Mouse, Gamepad, Key, controls,
#   InputSystem; actions, maps, bindings, rebinding and InputSystemUIInputModule in stubs/InputSystem.Actions.Stubs.cs).
# EXCLUDED: Assets/LookLab/Editor/FtfShaderCheck.cs (ShaderData.Pass.CompileVariant / VariantCompileInfo: too large to shim; it is a
#   phase-1 tool, untouched by the Iwatsuki work).
#
# Cache (outside the repo): ${IW_REF_CACHE:-$HOME/.cache/iw_unityref}. Unity refs: $IW_UNITY_REF (default /home/user/unityref/sdk/lib,
# else downloaded from api.nuget.org into the cache). Usage: bash Tools/world/unity/compile_check.sh [-v]
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/../../.." && pwd)"
A="$REPO/Assets"; S="$HERE/stubs"
CACHE="${IW_REF_CACHE:-$HOME/.cache/iw_unityref}"
VERBOSE=0; [ "${1:-}" = "-v" ] && VERBOSE=1
mkdir -p "$CACHE"
die() { echo "compile_check: SETUP ERROR: $*" >&2; exit 2; }

# ---- toolchain
command -v dotnet >/dev/null || die "dotnet not found (needs the .NET 8 SDK)"
SDKDIR="$(dirname "$(command -v dotnet)")"; SDKDIR="$(readlink -f "$SDKDIR/dotnet" | xargs dirname)"
CSC="$(ls -d "$SDKDIR"/sdk/8.*/Roslyn/bincore/csc.dll 2>/dev/null | sort -V | tail -1)"
[ -f "$CSC" ] || die "Roslyn csc.dll not found under $SDKDIR/sdk/8.*"
NETSTD="$(ls -d "$SDKDIR"/packs/NETStandard.Library.Ref/2.1.*/ref/netstandard2.1 2>/dev/null | sort -V | tail -1)"
[ -d "$NETSTD" ] || die "NETStandard.Library.Ref 2.1 not found under $SDKDIR/packs"
NETCORE="$(ls -d "$SDKDIR"/packs/Microsoft.NETCore.App.Ref/8.*/ref/net8.0 2>/dev/null | sort -V | tail -1)"
[ -d "$NETCORE" ] || die "Microsoft.NETCore.App.Ref 8 not found under $SDKDIR/packs"

fetch() {   # fetch <url> <file>
  [ -s "$2" ] && return 0
  echo "compile_check: downloading $1"
  curl -fsSL --retry 3 -o "$2.part" "$1" && mv "$2.part" "$2" || die "download failed: $1"
}

# ---- Unity reference assemblies (unity3d.sdk 2021.1.14.1)
UREF="${IW_UNITY_REF:-/home/user/unityref/sdk/lib}"
if [ ! -f "$UREF/UnityEngine.dll" ] || [ ! -f "$UREF/UnityEditor.dll" ]; then
  fetch "https://api.nuget.org/v3-flatcontainer/unity3d.sdk/2021.1.14.1/unity3d.sdk.2021.1.14.1.nupkg" "$CACHE/unity3d.sdk.nupkg"
  mkdir -p "$CACHE/sdk"; (cd "$CACHE/sdk" && unzip -qo ../unity3d.sdk.nupkg) || die "unzip of unity3d.sdk failed"
  UREF="$CACHE/sdk/lib"
  [ -f "$UREF/UnityEngine.dll" ] || UREF="$(dirname "$(find "$CACHE/sdk" -name UnityEngine.dll | head -1)")"
fi
[ -f "$UREF/UnityEngine.dll" ] || die "UnityEngine.dll not found in the unity3d.sdk package"

# ---- Mono.Cecil + the patcher, cached by the hash of RefPatch.cs
CEC="$CACHE/cecil/pkg/lib/netstandard2.0/Mono.Cecil.dll"
if [ ! -f "$CEC" ]; then
  mkdir -p "$CACHE/cecil"
  fetch "https://api.nuget.org/v3-flatcontainer/mono.cecil/0.11.6/mono.cecil.0.11.6.nupkg" "$CACHE/cecil/cecil.nupkg"
  mkdir -p "$CACHE/cecil/pkg"; (cd "$CACHE/cecil/pkg" && unzip -qo ../cecil.nupkg) || die "unzip of Mono.Cecil failed"
fi
HASH="$(cat "$HERE/refpatch/RefPatch.cs" "$UREF/UnityEngine.dll" "$UREF/UnityEditor.dll" | sha1sum | cut -c1-12)"
RP="$CACHE/refpatch-$HASH"; REF="$CACHE/ref-$HASH"
if [ ! -f "$REF/UnityEngine.dll" ] || [ ! -f "$REF/UnityEditor.dll" ]; then
  mkdir -p "$RP"
  R=""; for f in "$NETCORE"/*.dll; do R="$R -r:$f"; done
  dotnet "$CSC" -nologo -noconfig -nostdlib+ -target:exe -langversion:latest $R -r:"$CEC" -out:"$RP/RefPatch.dll" "$HERE/refpatch/RefPatch.cs" > "$RP/build.log" 2>&1 \
    || { cat "$RP/build.log"; die "RefPatch build failed"; }
  cp "$CEC" "$RP/"
  echo '{"runtimeOptions":{"tfm":"net8.0","framework":{"name":"Microsoft.NETCore.App","version":"8.0.0"}}}' > "$RP/RefPatch.runtimeconfig.json"
  dotnet "$RP/RefPatch.dll" "$UREF/UnityEngine.dll" "$UREF/UnityEditor.dll" "$REF" || die "RefPatch failed"
fi

# ---- compile chain
OUT="$(mktemp -d "${TMPDIR:-/tmp}/iw_compile.XXXXXX")"; trap 'rm -rf "$OUT"' EXIT
NS=""; for f in "$NETSTD"/*.dll; do NS="$NS -r:$f"; done
BASE="dotnet $CSC -nologo -noconfig -nostdlib+ -target:library -langversion:9.0 -nowarn:1591,0414,0649,0169,0067 $NS -r:$REF/UnityEngine.dll"
# Obsolete APIs (CS0618 / CS0612): an ERROR for the Iwatsuki assemblies (new code must not use them), hidden for the phase-1 / phase-B
# assemblies (their warnings were reviewed in Unity). OBSOLETE = 2021.1 [Obsolete] marks + the Unity 6 ones RefPatch.cs adds (section 5b / 8).
OBS_FAIL="-warnaserror+:CS0618,CS0612"; OBS_HIDE="-nowarn:0618,0612"
ED="-r:$REF/UnityEditor.dll -define:UNITY_EDITOR"
TOTAL=0; FAILED=""
asm() {     # asm <name> <extra csc args...> -- <files...>
  local name="$1"; shift; local args=(); while [ "$1" != "--" ]; do args+=("$1"); shift; done; shift
  if [ $# -eq 0 ]; then echo "  $name: no sources, skipped"; return; fi
  local log="$OUT/$name.log"
  local obs="$OBS_HIDE"; case "$name" in Iwatsuki*) obs="$OBS_FAIL";; esac
  $BASE $obs -out:"$OUT/$name.dll" "${args[@]}" "$@" > "$log" 2>&1
  local rc=$? n; n=$(grep -c "error CS" "$log")
  if [ $rc -ne 0 ] || [ "$n" -gt 0 ]; then
    [ "$n" -eq 0 ] && n=1
    TOTAL=$((TOTAL + n)); FAILED="$FAILED $name"
    echo "  $name: FAIL $n error(s) ($# files)"; grep "error CS" "$log" | sed "s#$REPO/##" | head -40
  else
    echo "  $name: OK ($# files)"; [ $VERBOSE -eq 1 ] && grep "warning CS" "$log" | sed "s#$REPO/##" | head -20
    grep "warning CS06\(18\|12\)" "$log" | sed "s#$REPO/##" | head -10
  fi
}
src() { find "$@" -name '*.cs' | sort; }
O="$OUT"
echo "compile_check: Unity refs $UREF (patched: $REF), csc $(basename "$(dirname "$(dirname "$(dirname "$CSC")")")")"
asm PPv2        -- "$S/PostProcessingV2.Stubs.cs"
asm UGui        -- "$S/UGui.Stubs.cs"
asm TMP         -r:$O/UGui.dll -- "$S/TextMeshPro.Stubs.cs"
asm TMP.Editor  $ED -- "$S/TextMeshPro.Editor.Stubs.cs"
asm InputSystem -r:$O/UGui.dll -- "$S/InputSystem.Stubs.cs" "$S/InputSystem.Actions.Stubs.cs"
asm FtfLook           -define:FTF_HAS_PPV2 -r:$O/PPv2.dll -- $(find "$A/FtfLook/Runtime" -name '*.cs' -not -path '*/UI/*' | sort)
asm FtfLook.Editor    $ED -r:$O/FtfLook.dll -r:$O/PPv2.dll -- $(find "$A/FtfLook/Editor" -maxdepth 1 -name '*.cs' | sort)
asm FtfLook.UI        -r:$O/UGui.dll -r:$O/TMP.dll -- $(src "$A/FtfLook/Runtime/UI")
asm FtfLook.UI.Editor $ED -r:$O/FtfLook.UI.dll -r:$O/TMP.dll -r:$O/UGui.dll -r:$O/TMP.Editor.dll -- $(src "$A/FtfLook/Editor/UI")
asm FtfAudio          -r:$O/FtfLook.dll -r:$O/FtfLook.UI.dll -r:$O/PPv2.dll -r:$O/TMP.dll -r:$O/UGui.dll -- $(src "$A/FtfAudio/Runtime")
asm FtfAudio.Editor   $ED -r:$O/FtfLook.dll -r:$O/FtfAudio.dll -r:$O/FtfLook.UI.dll -r:$O/TMP.dll -r:$O/UGui.dll -- $(src "$A/FtfAudio/Editor")
asm Iwatsuki          -r:$O/FtfLook.dll -r:$O/FtfLook.UI.dll -r:$O/FtfAudio.dll -r:$O/InputSystem.dll -- $(src "$A/Iwatsuki/Scripts")
mkdir -p "$O/ed"; asm Iwatsuki+UNITY_EDITOR $ED -r:$O/FtfLook.dll -r:$O/FtfLook.UI.dll -r:$O/FtfAudio.dll -r:$O/InputSystem.dll -out:"$O/ed/Iwatsuki.dll" -- $(src "$A/Iwatsuki/Scripts")   # as the Editor compiles it
asm Iwatsuki.Editor   $ED -r:$O/ed/Iwatsuki.dll -r:$O/FtfLook.dll -r:$O/FtfLook.Editor.dll -r:$O/FtfLook.UI.dll -r:$O/FtfAudio.dll -r:$O/FtfAudio.Editor.dll -- $(src "$A/Iwatsuki/Editor") "$S/UnityEditor6.Stubs.cs"
asm LookLab           -r:$O/FtfLook.dll -r:$O/FtfLook.UI.dll -r:$O/FtfAudio.dll -r:$O/PPv2.dll -r:$O/TMP.dll -r:$O/UGui.dll -r:$O/InputSystem.dll -- $(src "$A/LookLab/Scripts")
asm LookLab.Editor    $ED -r:$O/LookLab.dll -r:$O/FtfLook.dll -r:$O/FtfLook.Editor.dll -r:$O/FtfLook.UI.dll -r:$O/FtfAudio.dll -r:$O/FtfAudio.Editor.dll \
                      -r:$O/PPv2.dll -r:$O/TMP.dll -r:$O/TMP.Editor.dll -r:$O/UGui.dll -r:$O/InputSystem.dll -- $(find "$A/LookLab/Editor" -name '*.cs' -not -name FtfShaderCheck.cs | sort)
# Game runtime (Phase C; added 2026-12-13 with the town-audio clock hook in GameRoot): Assets/Game/Runtime against the same stubs
asm Game              -r:$O/FtfLook.dll -r:$O/FtfLook.UI.dll -r:$O/FtfAudio.dll -r:$O/Iwatsuki.dll -r:$O/PPv2.dll -r:$O/TMP.dll -r:$O/UGui.dll -r:$O/InputSystem.dll -- $(src "$A/Game/Runtime")
asm Game+UNITY_EDITOR $ED -r:$O/FtfLook.dll -r:$O/FtfLook.UI.dll -r:$O/FtfAudio.dll -r:$O/ed/Iwatsuki.dll -r:$O/PPv2.dll -r:$O/TMP.dll -r:$O/UGui.dll -r:$O/InputSystem.dll -out:"$O/ed/Game.dll" -- $(src "$A/Game/Runtime")
asm Game.Editor       $ED -r:$O/ed/Game.dll -r:$O/FtfLook.dll -r:$O/FtfLook.Editor.dll -r:$O/FtfLook.UI.dll -r:$O/FtfLook.UI.Editor.dll -r:$O/FtfAudio.dll -r:$O/FtfAudio.Editor.dll \
                      -r:$O/ed/Iwatsuki.dll -r:$O/Iwatsuki.Editor.dll -r:$O/PPv2.dll -r:$O/TMP.dll -r:$O/TMP.Editor.dll -r:$O/UGui.dll -r:$O/InputSystem.dll -- $(src "$A/Game/Editor")

# ---- asmdef boundary (rule 8 analogue): Iwatsuki never references LookLab
if grep -q "LookLab" "$A/Iwatsuki/Scripts/Iwatsuki.asmdef" "$A/Iwatsuki/Editor/Iwatsuki.Editor.asmdef" 2>/dev/null; then
  echo "  asmdef: FAIL an Iwatsuki asmdef references LookLab"; TOTAL=$((TOTAL + 1)); FAILED="$FAILED asmdef"
fi
# Game -> Iwatsuki only (the town clock is pushed in by Game.GameRoot through IwTownClock.Source, never pulled by Iwatsuki)
if grep -q '"Game' "$A/Iwatsuki/Scripts/Iwatsuki.asmdef" "$A/Iwatsuki/Editor/Iwatsuki.Editor.asmdef" 2>/dev/null; then
  echo "  asmdef: FAIL an Iwatsuki asmdef references Game"; TOTAL=$((TOTAL + 1)); FAILED="$FAILED asmdef-game"
fi
if [ $TOTAL -eq 0 ]; then echo "compile_check: PASS (all assemblies compile; shimmed APIs listed in this script's header are unverified)"; exit 0; fi
echo "compile_check: FAIL $TOTAL error(s) in:$FAILED"; exit 1
