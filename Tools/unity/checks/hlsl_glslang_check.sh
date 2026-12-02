#!/bin/bash
# HLSL front-end check of every pass of the FtfLook shaders with glslang (HLSL -> SPIR-V), per API define set.
# Env: UNITY_DATA (Editor Data dir), OUT_DIR (scratch, default ${TMPDIR:-/tmp}/ftf_hlsl_check).
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; ROOT="$(cd "$HERE/../../.." && pwd)"
DATA="${UNITY_DATA:-$HOME/Unity/Hub/Editor/6000.3.29f1/Editor/Data}"
S="${OUT_DIR:-${TMPDIR:-/tmp}/ftf_hlsl_check}"
C="$DATA/Resources/CGIncludes"
SH="$ROOT/Assets/FtfLook/Runtime/Shaders/Look"
command -v glslangValidator >/dev/null || { echo "glslangValidator not installed"; exit 2; }
mkdir -p "$S"; cd "$S"; rm -rf passes spv; mkdir -p spv
python3 -I "$HERE/split_passes.py" $SH/FtfRecipeLook.shader passes >/dev/null
python3 -I "$HERE/split_passes.py" $SH/FtfRecipeExtras.shader passes >/dev/null
fail=0; n=0
for cfg in "d3d11_gamma:-DSHADER_API_D3D11=1 -DUNITY_COLORSPACE_GAMMA=1" \
           "d3d11_linear:-DSHADER_API_D3D11=1" \
           "d3d11_unified:-DSHADER_API_D3D11=1 -DUNITY_COLORSPACE_GAMMA=1 -DUNITY_UNIFIED_SHADER_PRECISION_MODEL=1" \
           "vulkan_gamma:-Dsampler2D_float=sampler2D -Dsampler2D_half=sampler2D -DSHADER_API_VULKAN=1 -DSHADER_API_DESKTOP=1 -DUNITY_COLORSPACE_GAMMA=1" \
           "glcore_gamma:-DSHADER_API_GLCORE=1 -DSHADER_API_DESKTOP=1 -DUNITY_COLORSPACE_GAMMA=1"; do
  name=${cfg%%:*}; defs=${cfg#*:}
  for f in passes/*.hlsl; do
    b=$(basename $f .hlsl)
    for st in vert:vert_ftf frag:frag; do
      n=$((n+1))
      out=$(glslangValidator -D --hlsl-dx9-compatible -V -S ${st%%:*} -e ${st#*:} -I$C -I$SH/.. -I$SH -DSHADER_TARGET=35 $defs -o spv/${name}_${b}_${st%%:*}.spv $f 2>&1)
      if [ $? -ne 0 ]; then fail=$((fail+1)); echo "FAIL $name $b ${st%%:*}"; echo "$out" | grep -v '^passes' | head -8; fi
    done
  done
done
echo "compiled $((n-fail))/$n stage compilations OK"
[ $fail -eq 0 ]
