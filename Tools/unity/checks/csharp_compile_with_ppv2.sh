#!/bin/bash
# Compile-checks Assets/FtfLook/Runtime against the Unity 6000.3.29f1 engine assemblies + PPv2 3.5.4 runtime.
set -u
E=$HOME/Unity/Hub/Editor/6000.3.29f1/Editor/Data
S=/tmp/claude-0/-home-user/efcb25f0-2c83-5bae-bbce-8fc3c726185f/scratchpad
OUT=$S/cscheck/out; mkdir -p $OUT
DOTNET=$E/NetCoreRuntime/dotnet
CSC=$E/DotNetSdkRoslyn/csc.dll
REFS="-r:$E/NetStandard/ref/2.1.0/netstandard.dll"
for d in $E/Managed/UnityEngine/UnityEngine*.dll; do case $d in *UnityEditor*) ;; *) REFS="$REFS -r:$d";; esac; done
DEFS="UNITY_6000_0_OR_NEWER;UNITY_2023_1_OR_NEWER;UNITY_2022_1_OR_NEWER;UNITY_2021_1_OR_NEWER;UNITY_2020_1_OR_NEWER;UNITY_2019_4_OR_NEWER;UNITY_2019_3_OR_NEWER;UNITY_2019_2_OR_NEWER;UNITY_2019_1_OR_NEWER;UNITY_2018_4_OR_NEWER;UNITY_2018_3_OR_NEWER;UNITY_2018_2_OR_NEWER;UNITY_2018_1_OR_NEWER;UNITY_2017_3_OR_NEWER;UNITY_2017_2_OR_NEWER;UNITY_2017_1_OR_NEWER;UNITY_5_6_OR_NEWER;ENABLE_VR_MODULE;ENABLE_XR_MODULE;UNITY_STANDALONE_LINUX;UNITY_STANDALONE"
PP=$S/ppv2_pkg/package/PostProcessing/Runtime
echo "== PPv2 3.5.4 Runtime"
$DOTNET $CSC -nologo -noconfig -nostdlib -target:library -langversion:9 -nowarn:0618,0649,0414 -define:"$DEFS" $REFS -out:$OUT/Unity.Postprocessing.Runtime.dll $(find $PP -name '*.cs') 2>&1 | tail -5; echo "exit ${PIPESTATUS[0]}"
FT=/home/user/melvxnhe/horrorgame/Assets/FtfLook/Runtime
echo "== FtfLook with PPv2 (FTF_HAS_PPV2)"
$DOTNET $CSC -nologo -noconfig -nostdlib -target:library -langversion:9 -warnaserror- -define:"$DEFS;FTF_HAS_PPV2" $REFS -r:$OUT/Unity.Postprocessing.Runtime.dll -out:$OUT/FtfLook.dll $(find $FT -name '*.cs') 2>&1 | tail -20; echo "exit ${PIPESTATUS[0]}"
echo "== FtfLook without PPv2"
$DOTNET $CSC -nologo -noconfig -nostdlib -target:library -langversion:9 -define:"$DEFS" $REFS -out:$OUT/FtfLook_noppv2.dll $(find $FT -name '*.cs') 2>&1 | tail -20; echo "exit ${PIPESTATUS[0]}"
