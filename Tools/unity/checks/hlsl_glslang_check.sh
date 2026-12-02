#!/bin/bash
# HLSL front-end check of every pass of the FtfLook shaders with glslang (HLSL -> SPIR-V), per API define set.
S=/tmp/claude-0/-home-user/efcb25f0-2c83-5bae-bbce-8fc3c726185f/scratchpad/hlslcheck
C=$HOME/Unity/Hub/Editor/6000.3.29f1/Editor/Data/Resources/CGIncludes
SH=/home/user/melvxnhe/horrorgame/Assets/FtfLook/Runtime/Shaders/Look
cd $S; rm -rf passes spv; mkdir -p spv
python3 -I split_passes.py $SH/FtfRecipeLook.shader passes >/dev/null
python3 -I split_passes.py $SH/FtfRecipeExtras.shader passes >/dev/null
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
