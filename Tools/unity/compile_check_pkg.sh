#!/usr/bin/env bash
# Compile-check the WHOLE project per assembly, in dependency order, with the Editor's bundled Roslyn, against the real
# assemblies (engine modules + the package DLLs Unity compiled in an existing project's Library/ScriptAssemblies).
# Respects the asmdef boundaries (hard rule 8): FtfLook compiles without LookLab.
#   1 FtfLook          Assets/FtfLook/Runtime/** except UI/ refs: PPv2 runtime            defines: FTF_HAS_PPV2 (versionDefines)
#   2 FtfLook.Editor   Assets/FtfLook/Editor/*.cs (not UI/) refs: FtfLook, PPv2 runtime, UnityEditor
#   3 FtfLook.UI       Assets/FtfLook/Runtime/UI/**         refs: TMP, UGUI (no FtfLook, no LookLab)
#   4 FtfLook.UI.Editor Assets/FtfLook/Editor/UI/*.cs       refs: FtfLook.UI, TMP, TMP.Editor, UGUI
#   5 LookLab          Assets/LookLab/Scripts/**            refs: FtfLook, FtfLook.UI, InputSystem, PPv2, TMP, UGUI
#   6 LookLab.Editor   Assets/LookLab/Editor/*.cs           refs: all of the above + TMP.Editor, UnityEditor
# Env: UNITY_DATA (Editor Data dir), PKG_DLLS (dir with Unity.InputSystem.dll, Unity.Postprocessing.Runtime.dll, Unity.TextMeshPro.dll,
#      UnityEngine.UI.dll; default: /home/user/melvxnhe/horrorgame/Library/ScriptAssemblies, read only), OUT_DIR (scratch output).
# Exit code: non-zero when any assembly has errors. Warnings are printed.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
PKG="${PKG_DLLS:-/home/user/melvxnhe/horrorgame/Library/ScriptAssemblies}"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_compile_check_pkg}"
mkdir -p "$OUT"
DOTNET="$DATA/NetCoreRuntime/dotnet"; CSC="$DATA/DotNetSdkRoslyn/csc.dll"
for d in Unity.InputSystem Unity.Postprocessing.Runtime Unity.TextMeshPro UnityEngine.UI; do
  [ -f "$PKG/$d.dll" ] || { echo "missing $PKG/$d.dll (set PKG_DLLS)"; exit 2; }
done
BASE=(-r:"$DATA/NetStandard/ref/2.1.0/netstandard.dll" -r:"$DATA/Managed/UnityEngine.dll")
for d in "$DATA"/Managed/UnityEngine/*.dll; do BASE+=(-r:"$d"); done
# UnityEditor.*Module.dll sit next to the engine modules in Managed/UnityEngine (already in BASE); the UnityEditor.dll facade would duplicate their types.
EDITOR_REF=()
COMMON=(-nologo -noconfig -nostdlib+ -target:library -langversion:9.0 -nullable:disable -warn:4 -define:UNITY_6000_3_OR_NEWER)

status=0
build() {   # name defines refs... -- files...
  local name="$1" defs="$2"; shift 2
  local refs=() files=()
  while [ "$1" != "--" ]; do refs+=("$1"); shift; done; shift
  files=("$@")
  echo "== $name (${#files[@]} files)"
  "$DOTNET" "$CSC" "${COMMON[@]}" -define:"$defs" -out:"$OUT/$name.dll" "${BASE[@]}" "${refs[@]}" "${files[@]}"
  local rc=$?; [ $rc -eq 0 ] && echo "   $name: 0 errors" || { echo "   $name: FAILED ($rc)"; status=1; }
}
mapfile -t F1 < <(find "$ROOT/Assets/FtfLook/Runtime" -name '*.cs' -not -path '*/Runtime/UI/*' | sort)
mapfile -t F2 < <(find "$ROOT/Assets/FtfLook/Editor" -name '*.cs' -not -path '*/Editor/UI/*' | sort)
mapfile -t FU < <(find "$ROOT/Assets/FtfLook/Runtime/UI" -name '*.cs' | sort)
mapfile -t FUE < <(find "$ROOT/Assets/FtfLook/Editor/UI" -name '*.cs' | sort)
mapfile -t F3 < <(find "$ROOT/Assets/LookLab/Scripts" -name '*.cs' | sort)
mapfile -t F4 < <(find "$ROOT/Assets/LookLab/Editor" -name '*.cs' | sort)
PPV2=(-r:"$PKG/Unity.Postprocessing.Runtime.dll")
build FtfLook          "FTF_HAS_PPV2"             "${PPV2[@]}" -- "${F1[@]}"
[ -f "$OUT/FtfLook.dll" ] && [ $status -eq 0 ] || { echo "FtfLook failed; later assemblies skipped"; exit 1; }
build FtfLook.Editor   "UNITY_EDITOR"             "${EDITOR_REF[@]}" "${PPV2[@]}" -r:"$OUT/FtfLook.dll" -- "${F2[@]}"
TMP=(-r:"$PKG/Unity.TextMeshPro.dll" -r:"$PKG/UnityEngine.UI.dll")
build FtfLook.UI       "UNITY_6000_3_OR_NEWER"    "${TMP[@]}" -- "${FU[@]}"
build FtfLook.UI.Editor "UNITY_EDITOR"            "${TMP[@]}" -r:"$PKG/Unity.TextMeshPro.Editor.dll" -r:"$OUT/FtfLook.UI.dll" -- "${FUE[@]}"
PK=(-r:"$PKG/Unity.InputSystem.dll" -r:"$PKG/Unity.TextMeshPro.dll" -r:"$PKG/UnityEngine.UI.dll")
build LookLab          "UNITY_6000_3_OR_NEWER"                      "${PPV2[@]}" "${PK[@]}" -r:"$OUT/FtfLook.dll" -r:"$OUT/FtfLook.UI.dll" -- "${F3[@]}"
build LookLab.Editor   "UNITY_EDITOR"             "${EDITOR_REF[@]}" "${PPV2[@]}" "${PK[@]}" -r:"$PKG/Unity.TextMeshPro.Editor.dll" \
                       -r:"$OUT/FtfLook.dll" -r:"$OUT/FtfLook.Editor.dll" -r:"$OUT/FtfLook.UI.dll" -r:"$OUT/LookLab.dll" -- "${F4[@]}"
[ $status -eq 0 ] && echo "compile_check_pkg OK" || echo "compile_check_pkg FAILED"
exit $status
