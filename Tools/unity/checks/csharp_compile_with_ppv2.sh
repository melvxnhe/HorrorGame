#!/bin/bash
# Compile-checks Assets/FtfLook/Runtime against the Unity 6000.3.29f1 engine assemblies + PPv2 3.5.4 runtime.
set -u
# Env: UNITY_DATA (Editor Data dir), OUT_DIR (scratch, default ${TMPDIR:-/tmp}/ftf_cscheck).
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
E="${UNITY_DATA:-$HOME/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_cscheck}"; mkdir -p "$OUT"
DOTNET=$E/NetCoreRuntime/dotnet
CSC=$E/DotNetSdkRoslyn/csc.dll
REFS="-r:$E/NetStandard/ref/2.1.0/netstandard.dll"
for d in $E/Managed/UnityEngine/UnityEngine*.dll; do case $d in *UnityEditor*) ;; *) REFS="$REFS -r:$d";; esac; done
DEFS="UNITY_6000_0_OR_NEWER;UNITY_2023_1_OR_NEWER;UNITY_2022_1_OR_NEWER;UNITY_2021_1_OR_NEWER;UNITY_2020_1_OR_NEWER;UNITY_2019_4_OR_NEWER;UNITY_2019_3_OR_NEWER;UNITY_2019_2_OR_NEWER;UNITY_2019_1_OR_NEWER;UNITY_2018_4_OR_NEWER;UNITY_2018_3_OR_NEWER;UNITY_2018_2_OR_NEWER;UNITY_2018_1_OR_NEWER;UNITY_2017_3_OR_NEWER;UNITY_2017_2_OR_NEWER;UNITY_2017_1_OR_NEWER;UNITY_5_6_OR_NEWER;ENABLE_VR_MODULE;ENABLE_XR_MODULE;UNITY_STANDALONE_LINUX;UNITY_STANDALONE"
PP="$(ls -d "$ROOT"/Library/PackageCache/com.unity.postprocessing@*/PostProcessing/Runtime 2>/dev/null | head -1)"   # PPv2 source as Unity cached it
[ -d "$PP" ] || { echo "PPv2 source not found under $ROOT/Library/PackageCache (open the project once)"; exit 2; }
echo "== PPv2 3.5.4 Runtime"
$DOTNET $CSC -nologo -noconfig -nostdlib -target:library -langversion:9 -nowarn:0618,0649,0414 -define:"$DEFS" $REFS -out:$OUT/Unity.Postprocessing.Runtime.dll $(find $PP -name '*.cs') 2>&1 | tail -5; echo "exit ${PIPESTATUS[0]}"
FT="$ROOT/Assets/FtfLook/Runtime"   # FtfLook.UI is its own assembly (all assemblies: Tools/game/compile_check.sh)
echo "== FtfLook with PPv2 (FTF_HAS_PPV2)"
$DOTNET $CSC -nologo -noconfig -nostdlib -target:library -langversion:9 -warnaserror- -define:"$DEFS;FTF_HAS_PPV2" $REFS -r:$OUT/Unity.Postprocessing.Runtime.dll -out:$OUT/FtfLook.dll $(find "$FT" -name '*.cs' -not -path '*/Runtime/UI/*') 2>&1 | tail -20; echo "exit ${PIPESTATUS[0]}"
echo "== FtfLook without PPv2"
$DOTNET $CSC -nologo -noconfig -nostdlib -target:library -langversion:9 -define:"$DEFS" $REFS -out:$OUT/FtfLook_noppv2.dll $(find "$FT" -name '*.cs' -not -path '*/Runtime/UI/*') 2>&1 | tail -20; echo "exit ${PIPESTATUS[0]}"
