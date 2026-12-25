#!/usr/bin/env bash
# offline_compile.sh  -  compiles all C# of the project against the real Unity 6000.3.29f1 DLLs without a licence and without an imported project.
#   bash Tools/world/plants/offline_compile.sh [all|runtime|editor]        first run 1 minute (builds the package DLLs), then 30 seconds; exit 0 = no errors
# It makes what Tools/game/compile_check.sh wants from an imported project, the package DLLs (uGUI, TextMesh Pro, Post Processing, Input System), from the sources that ship
# with the Editor, into ${IW_PACKAGES:-~/.cache/iw_packages}, and calls that script with --main. The Editor's own compile has the last word.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"; ED="${UNITY_EDITOR_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
C="${IW_PACKAGES:-$HOME/.cache/iw_packages}"; SA="$C/Library/ScriptAssemblies"; PM="$ED/Resources/PackageManager"; UG="$PM/BuiltInPackages/com.unity.ugui"
[ -x "$ED/NetCoreRuntime/dotnet" ] || { echo "no Unity Editor at $ED" >&2; exit 2; }
V="$(python3 - <<'P'
o = ["UNITY_6000", "UNITY_6000_3"]
for y, ms in ((5, (3, 4, 5, 6)), (2017, (1, 2, 3, 4)), (2018, (1, 2, 3, 4)), (2019, (1, 2, 3, 4)), (2020, (1, 2, 3)), (2021, (1, 2, 3)), (2022, (1, 2, 3)), (2023, (1, 2, 3)), (6000, (0, 1, 2, 3))):
    o += ["UNITY_%d_%d_OR_NEWER" % (y, m) for m in ms]
print(";".join(o))
P
);UNITY_STANDALONE;UNITY_STANDALONE_LINUX;ENABLE_INPUT_SYSTEM;UNITY_EDITOR;UNITY_EDITOR_64;UNITY_EDITOR_LINUX;DEVELOPMENT_BUILD;DEBUG;TRACE;UNITY_ASSERTIONS"
mk() {  # name, defines, folder[, pattern of files to leave out]
  [ -f "$SA/$1.dll" ] && return 0
  { echo "-target:library -nologo -nostdlib+ -langversion:9.0 -unsafe+ -nowarn:0649,0169,0414,1591,0618,0612,8632,1701,1702,0067,0108,0109,0436 -deterministic -out:\"$SA/$1.dll\" -define:$V;$2"
    for f in "$ED"/UnityReferenceAssemblies/unity-4.8-api/{mscorlib,System,System.Core,System.Xml,System.Runtime.Serialization,System.Numerics,System.Net.Http,System.Xml.Linq}.dll "$ED"/UnityReferenceAssemblies/unity-4.8-api/Facades/*.dll "$ED"/Managed/UnityEngine/*.dll "$SA"/*.dll; do
      [ -f "$f" ] && echo "-r:\"$f\""; done
    find "$3" -name '*.cs' | grep -v '~/' | grep -Ev "${4:-^$}" | sed 's/.*/"&"/'; } > "$C/$1.rsp"
  if "$ED/NetCoreRuntime/dotnet" "$ED/DotNetSdkRoslyn/csc.dll" @"$C/$1.rsp" > "$C/$1.log" 2>&1; then echo "package $1 ok"
  else rm -f "$SA/$1.dll"; echo "package $1: ERRORS"; grep error "$C/$1.log" | sort -u | head -5; exit 1; fi
}
mkdir -p "$SA" "$C/pp" "$C/is"
[ -d "$C/pp/package" ] || tar xzf "$PM/Editor/com.unity.postprocessing-3.5.4.tgz" -C "$C/pp" || exit 2
[ -d "$C/is/package" ] || tar xzf "$PM/Editor/com.unity.inputsystem-1.20.1.tgz" -C "$C/is" || exit 2
M="PACKAGE_PHYSICS;PACKAGE_ANIMATION;PACKAGE_UITOOLKIT"
mk Unity.InternalAPIEngineBridge.004 "" "$UG/Runtime/InternalBridge"
mk UnityEngine.UI "$M" "$UG/Runtime/UGUI"
mk UnityEditor.UI "$M" "$UG/Editor/UGUI"
mk Unity.TextMeshPro "TEXTCORE_FONT_ENGINE_1_5_OR_NEWER;TEXTCORE_1_0_OR_NEWER;$M" "$UG/Runtime/TMP"
mk Unity.TextMeshPro.Editor "TEXTCORE_FONT_ENGINE_1_5_OR_NEWER;$M" "$UG/Editor/TMP"
mk Unity.Postprocessing.Runtime "" "$C/pp/package/PostProcessing/Runtime"
mk Unity.Postprocessing.Editor "" "$C/pp/package/PostProcessing/Editor"
mk Unity.InputSystem "UNITY_INPUT_SYSTEM_ENABLE_UI;UNITY_INPUT_SYSTEM_ENABLE_PHYSICS;UNITY_INPUT_SYSTEM_PLATFORM_SCROLL_DELTA" "$C/is/package/InputSystem" "/Tests/|/Samples|/Plugins/InputForUI"
exec bash "$ROOT/Tools/game/compile_check.sh" "${1:-all}" --main "$C"
