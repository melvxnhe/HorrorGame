#!/usr/bin/env bash
# compile_check.sh  -  offline C# compile check of the Phase C game assemblies (no Unity process; PLAN.md C0).
# Compiles Assets/Game/Runtime (assembly Game) and, with "editor", Assets/Game/Editor (Game.Editor) against the installed
# Editor's managed DLLs and the project's Library/ScriptAssemblies (FtfLook, FtfLook.UI, FtfAudio, Iwatsuki, Input System, TMP, uGUI).
# Library/ScriptAssemblies must exist (one Unity import of the project). Trust the real Editor compile over this one.
# Usage: Tools/game/compile_check.sh [runtime|editor|all]   (default all). Exit 0 = no errors.
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ED="${UNITY_EDITOR_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
SA="$ROOT/Library/ScriptAssemblies"
WHAT="${1:-all}"
WORK="${TMPDIR:-/tmp}/game_compile_check"; mkdir -p "$WORK"
[ -d "$SA" ] || { echo "missing $SA (run one Unity batch import first)"; exit 2; }
refs() {  # $1 = include editor dlls (1/0)
  for f in "$ED"/Managed/UnityEngine/*.dll; do
    b=$(basename "$f"); if [ "$1" = 0 ] && [[ "$b" == UnityEditor* ]]; then continue; fi
    echo "    <Reference Include=\"${b%.dll}\"><HintPath>$f</HintPath><Private>false</Private></Reference>"; done
  for n in FtfLook FtfLook.UI FtfAudio Iwatsuki Unity.InputSystem Unity.TextMeshPro UnityEngine.UI Unity.Postprocessing.Runtime; do
    [ -f "$SA/$n.dll" ] && echo "    <Reference Include=\"$n\"><HintPath>$SA/$n.dll</HintPath><Private>false</Private></Reference>"; done
  if [ "$1" = 1 ]; then
    for n in FtfLook.Editor FtfLook.UI.Editor FtfAudio.Editor Iwatsuki.Editor Unity.InputSystem.Editor Unity.TextMeshPro.Editor UnityEditor.UI; do
      [ -f "$SA/$n.dll" ] && echo "    <Reference Include=\"$n\"><HintPath>$SA/$n.dll</HintPath><Private>false</Private></Reference>"; done
    [ -f "$WORK/runtime/bin/Game.dll" ] && echo "    <Reference Include=\"Game\"><HintPath>$WORK/runtime/bin/Game.dll</HintPath><Private>false</Private></Reference>"
  fi
}
build() {  # $1 name, $2 source dir, $3 editor(1/0), $4 assembly name, $5 defines
  local d="$WORK/$1"; mkdir -p "$d"
  cat > "$d/$1.csproj" <<XML
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>netstandard2.1</TargetFramework><LangVersion>9.0</LangVersion><AssemblyName>$4</AssemblyName>
    <EnableDefaultCompileItems>false</EnableDefaultCompileItems><Nullable>disable</Nullable><NoWarn>CS0649;CS0169;CS0414;CS1591</NoWarn>
    <DefineConstants>$5</DefineConstants><OutputPath>$d/bin</OutputPath><AppendTargetFrameworkToOutputPath>false</AppendTargetFrameworkToOutputPath>
    <GenerateAssemblyInfo>false</GenerateAssemblyInfo><TreatWarningsAsErrors>false</TreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup><Compile Include="$2/**/*.cs" /></ItemGroup>
  <ItemGroup>
$(refs "$3")
  </ItemGroup>
</Project>
XML
  echo "== $4 =="
  dotnet build "$d/$1.csproj" -nologo -v q -clp:NoSummary 2>&1 | grep -E 'error|warning CS0(1|4)|Build succeeded' | sed "s#$ROOT/##" | sort -u | head -80
  dotnet build "$d/$1.csproj" -nologo -v q > "$d/last.log" 2>&1
}
rc=0
if [ "$WHAT" = runtime ] || [ "$WHAT" = all ]; then build runtime "$ROOT/Assets/Game/Runtime" 0 Game "UNITY_2021_3_OR_NEWER;UNITY_6000_0_OR_NEWER;UNITY_STANDALONE" || rc=1; fi
if [ "$WHAT" = editor ] || [ "$WHAT" = all ]; then
  [ -f "$WORK/runtime/bin/Game.dll" ] || build runtime "$ROOT/Assets/Game/Runtime" 0 Game "UNITY_6000_0_OR_NEWER" || rc=1
  build editor "$ROOT/Assets/Game/Editor" 1 Game.Editor "UNITY_EDITOR;UNITY_6000_0_OR_NEWER" || rc=1
fi
exit $rc
