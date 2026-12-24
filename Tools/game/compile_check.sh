#!/usr/bin/env bash
# compile_check.sh  -  THE offline C# compile check of the repo (FR 15-15): every assembly of ours with the Editor's own Roslyn and the
# package DLLs of an imported project. No Unity process, no licence, about 1 minute. The Editor's compile has the last word.
# Usage: Tools/game/compile_check.sh [all|runtime|editor] [--main <imported project>]     exit 0 = no errors
#   editor    the 12 assemblies as the Editor compiles them
#   runtime   the 6 runtime assemblies as a release player compiles them (no UNITY_EDITOR, no UnityEditor DLLs, no GAME_DEV)
#   all       both (default)
#   --main    project with Library/ScriptAssemblies (one Unity import); default this tree, for a git worktree the main tree
# Output: $TMPDIR/compile_check_<tree name>/<mode>/<assembly>.{rsp,log,dll}. In a container without a Unity Editor use
# Tools/world/unity/compile_check.sh (stubs instead of the real DLLs).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ED="${UNITY_EDITOR_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
WHAT=all; MAIN=""
while [ $# -gt 0 ]; do
  case "$1" in
    all|runtime|editor) WHAT="$1" ;;
    --main) shift; MAIN="${1:-}" ;;
    *) echo "usage: $0 [all|runtime|editor] [--main <imported project>]" >&2; exit 2 ;;
  esac
  shift
done
if [ -z "$MAIN" ]; then
  MAIN="$ROOT"
  # a worktree has no Library of its own: use the one of the main tree
  [ -d "$MAIN/Library/ScriptAssemblies" ] || MAIN="$(dirname "$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || echo "$ROOT/x")")"
fi
SA="$MAIN/Library/ScriptAssemblies"
[ -d "$SA" ] || { echo "missing $SA (run one Unity batch import first, or pass --main)" >&2; exit 2; }
[ -x "$ED/NetCoreRuntime/dotnet" ] || { echo "no Unity Editor at $ED (Tools/world/unity/compile_check.sh works without one)" >&2; exit 2; }
WORK="${TMPDIR:-/tmp}/compile_check_$(basename "$ROOT")"
RUNTIME="FtfLook FtfLook.UI FtfAudio Iwatsuki Game LookLab"
OWN="$RUNTIME FtfLook.Editor FtfLook.UI.Editor FtfAudio.Editor Iwatsuki.Editor Game.Editor LookLab.Editor"
VERSION="UNITY_6000;UNITY_6000_3;UNITY_6000_3_OR_NEWER;UNITY_6000_0_OR_NEWER;UNITY_2023_1_OR_NEWER;UNITY_2022_1_OR_NEWER;UNITY_2021_3_OR_NEWER;UNITY_2021_1_OR_NEWER;UNITY_2020_1_OR_NEWER;UNITY_2019_1_OR_NEWER"
DEFINES="$VERSION;UNITY_STANDALONE;UNITY_STANDALONE_LINUX;ENABLE_INPUT_SYSTEM;UNITY_POST_PROCESSING_STACK_V2"
declare -A DIR
while IFS= read -r a; do
  DIR[$(python3 -c "import json,sys;print(json.load(open(sys.argv[1],encoding='utf-8-sig'))['name'])" "$a")]="$(dirname "$a")"
done < <(find "$ROOT/Assets" -name '*.asmdef' -not -path '*/TextMesh Pro/*')

sources() {  # $1 = assembly folder: its .cs files without those of nested assemblies
  find "$1" -name '*.cs' | while read -r s; do
    local k e; for k in "${!DIR[@]}"; do e="${DIR[$k]}"; [ "$e" != "$1" ] && [[ "$e" == "$1"/* ]] && [[ "$s" == "$e"/* ]] && continue 2; done
    echo "\"$s\""
  done
}

compile() {  # $1 = editor|runtime, $2 = assemblies
  local mode="$1" out="$WORK/$1" n d f b p rc=0; rm -rf "$out"; mkdir -p "$out"
  for n in $2; do
    d="${DIR[$n]:-}"; [ -n "$d" ] || { echo "$mode $n: no asmdef"; rc=1; continue; }
    {
      echo "-target:library -nologo -nostdlib+ -langversion:9.0 -unsafe+ -nowarn:0649,0169,0414,1591,0618,8632,1701,1702 -deterministic -out:\"$out/$n.dll\""
      if [ "$mode" = editor ]; then echo "-define:$DEFINES;DEVELOPMENT_BUILD;UNITY_EDITOR;UNITY_EDITOR_LINUX;UNITY_INCLUDE_TESTS"; else echo "-define:$DEFINES"; fi
      for f in "$ED"/UnityReferenceAssemblies/unity-4.8-api/{mscorlib,System,System.Core,System.Xml,System.Runtime.Serialization,System.Numerics,System.IO.Compression,System.IO.Compression.FileSystem}.dll "$ED"/UnityReferenceAssemblies/unity-4.8-api/Facades/*.dll "$ED"/Managed/UnityEngine/*.dll "$SA"/*.dll; do
        b="$(basename "$f" .dll)"
        [[ " $OWN " == *" $b "* ]] && continue
        [ "$mode" = runtime ] && [[ "$b" == UnityEditor* || "$b" == *.Editor ]] && continue
        [ -f "$f" ] && echo "-r:\"$f\""
      done
      for p in $2; do [ -f "$out/$p.dll" ] && echo "-r:\"$out/$p.dll\""; done
      sources "$d"
    } > "$out/$n.rsp"
    if "$ED/NetCoreRuntime/dotnet" "$ED/DotNetSdkRoslyn/csc.dll" @"$out/$n.rsp" > "$out/$n.log" 2>&1; then echo "ok $mode $n"
    else
      echo "== $mode $n: ERRORS"; grep error "$out/$n.log" | sed "s#$ROOT/##" | sort -u | head -$([ $rc = 0 ] && echo 40 || echo 3)      # later assemblies mostly repeat the first failure
      rc=1
    fi
  done
  return $rc
}

rc=0
if [ "$WHAT" != runtime ]; then compile editor "$OWN" || rc=1; fi
if [ "$WHAT" != editor ]; then compile runtime "$RUNTIME" || rc=1; fi
[ $rc = 0 ] && echo "compile_check: PASS ($WHAT)" || echo "compile_check: FAIL ($WHAT)"
exit $rc
