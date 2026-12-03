#!/usr/bin/env bash
# HLSL front-end check (glslang, HLSL -> SPIR-V) of Assets/FtfLook/Runtime/UI/Shaders/FtfBackdropBlur.shader: every pass x API x keyword set.
# Not a Unity compile: it checks syntax, types, intrinsics and the Unity CGIncludes (UnityCG.cginc, UnityUI.cginc), not ShaderLab or GrabPass.
# Env: UNITY_DATA (Editor Data dir), OUT_DIR (scratch).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
DATA="${UNITY_DATA:-/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
C="$DATA/Resources/CGIncludes"
OUT="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_ui_shader_check}"; rm -rf "$OUT"; mkdir -p "$OUT/spv"
SH="$ROOT/Assets/FtfLook/Runtime/UI/Shaders/FtfBackdropBlur.shader"
python3 -I "$ROOT/Tools/unity/checks/split_passes.py" "$SH" "$OUT/passes" >/dev/null
ENTRY=(fragH fragV fragT)
fail=0; n=0
for cfg in "d3d11:-DSHADER_API_D3D11=1 -DUNITY_COLORSPACE_GAMMA=1" \
           "d3d11_clip:-DSHADER_API_D3D11=1 -DUNITY_COLORSPACE_GAMMA=1 -DUNITY_UI_CLIP_RECT=1 -DUNITY_UI_ALPHACLIP=1" \
           "glcore:-DSHADER_API_GLCORE=1 -DSHADER_API_DESKTOP=1 -DUNITY_COLORSPACE_GAMMA=1" \
           "vulkan:-Dsampler2D_float=sampler2D -Dsampler2D_half=sampler2D -DSHADER_API_VULKAN=1 -DSHADER_API_DESKTOP=1 -DUNITY_COLORSPACE_GAMMA=1"; do
  name=${cfg%%:*}; defs=${cfg#*:}
  for i in 0 1 2; do
    f="$OUT/passes/FtfBackdropBlur_pass$i.hlsl"
    for st in vert:vert frag:${ENTRY[$i]}; do
      n=$((n+1))
      out=$(glslangValidator -D --hlsl-dx9-compatible -V -S "${st%%:*}" -e "${st#*:}" -I"$C" -DSHADER_TARGET=35 $defs -o "$OUT/spv/${name}_p${i}_${st%%:*}.spv" "$f" 2>&1)
      if [ $? -ne 0 ]; then fail=$((fail+1)); echo "FAIL $name pass$i ${st%%:*}"; echo "$out" | head -8; fi
    done
  done
done
echo "compiled $((n-fail))/$n stage compilations OK"
[ $fail -eq 0 ]
