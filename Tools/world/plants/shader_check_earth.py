#!/usr/bin/env python3
"""Compiles IW/Earth without Unity, the way shader_check.py does it for IW/Foliage: the surface shader is written out by hand into the passes of Unity's generator (forward base with
the baked directional lightmap and shadowmask, or with probes; forward add; meta) and given to DXC in every keyword set. The shadow pass is Unity's own (FallBack "Diffuse").
  python3 Tools/world/plants/shader_check_earth.py [--shader PATH]"""
import itertools
import os
import re
import subprocess
import sys
import tempfile

import shader_check as S

FILL = """
  Input surfIN; UNITY_INITIALIZE_OUTPUT(Input, surfIN);
  surfIN.town = IN.custompack0; surfIN.sky = IN.custompack1; surfIN.worldPos = worldPos; surfIN.color = IN.color;
  SurfaceOutputEarth o = (SurfaceOutputEarth)0;
  o.Albedo = 0.0; o.Emission = 0.0; o.Alpha = 0.0; o.Occlusion = 1.0; o.Normal = IN.worldNormal;
  surf(surfIN, o);
"""
FORWARD = """
struct v2f { UNITY_POSITION(pos); float3 worldNormal : TEXCOORD0; float3 worldPos : TEXCOORD1; fixed4 color : COLOR0;
  float4 custompack0 : TEXCOORD4; half3 custompack1 : TEXCOORD5;
#ifdef LIGHTMAP_ON
  float4 lmap : TEXCOORD6;
#elif UNITY_SHOULD_SAMPLE_SH
  half3 sh : TEXCOORD6;
#endif
  UNITY_LIGHTING_COORDS(7,8) };
v2f vert_main (appdata_full v) {
  v2f o; UNITY_INITIALIZE_OUTPUT(v2f, o);
  Input customInputData; vert(v, customInputData); o.custompack0 = customInputData.town; o.custompack1 = customInputData.sky; o.color = v.color;
  o.pos = UnityObjectToClipPos(v.vertex); o.worldPos = mul(unity_ObjectToWorld, v.vertex).xyz; float3 n = UnityObjectToWorldNormal(v.normal); o.worldNormal = n;
#ifdef LIGHTMAP_ON
  o.lmap.xy = v.texcoord1.xy * unity_LightmapST.xy + unity_LightmapST.zw;
#elif UNITY_SHOULD_SAMPLE_SH && !UNITY_SAMPLE_FULL_SH_PER_PIXEL
  o.sh = ShadeSHPerVertex(n, 0);
#endif
  UNITY_TRANSFER_LIGHTING(o, v.texcoord1.xy);
  return o; }
fixed4 frag_main (v2f IN) : SV_Target {
  float3 worldPos = IN.worldPos;
#ifndef USING_DIRECTIONAL_LIGHT
  fixed3 lightDir = normalize(UnityWorldSpaceLightDir(worldPos));
#else
  fixed3 lightDir = _WorldSpaceLightPos0.xyz;
#endif
  float3 worldViewDir = normalize(UnityWorldSpaceViewDir(worldPos));
  FILL
  UNITY_LIGHT_ATTENUATION(atten, IN, worldPos)
  fixed4 c = 0;
  UnityGI gi; UNITY_INITIALIZE_OUTPUT(UnityGI, gi); gi.indirect.diffuse = 0; gi.indirect.specular = 0; gi.light.color = _LightColor0.rgb; gi.light.dir = lightDir;
#ifdef UNITY_PASS_FORWARDBASE
  UnityGIInput giInput; UNITY_INITIALIZE_OUTPUT(UnityGIInput, giInput); giInput.light = gi.light; giInput.worldPos = worldPos; giInput.worldViewDir = worldViewDir; giInput.atten = atten;
  #ifdef LIGHTMAP_ON
  giInput.lightmapUV = IN.lmap;
  #else
  giInput.lightmapUV = 0.0;
  #endif
  #if !defined(LIGHTMAP_ON) && UNITY_SHOULD_SAMPLE_SH && !UNITY_SAMPLE_FULL_SH_PER_PIXEL
  giInput.ambient = IN.sh;
  #else
  giInput.ambient.rgb = 0.0;
  #endif
  giInput.probeHDR[0] = unity_SpecCube0_HDR; giInput.probeHDR[1] = unity_SpecCube1_HDR;
  LightingEarth_GI(o, giInput, gi);
#else
  gi.light.color *= atten;
#endif
  c += LightingEarth(o, worldViewDir, gi); c.rgb += o.Emission; UNITY_OPAQUE_ALPHA(c.a);
  return c; }
"""
META = """
struct v2f { UNITY_POSITION(pos); float3 worldNormal : TEXCOORD0; float3 worldPos : TEXCOORD1; float4 custompack0 : TEXCOORD2; half3 custompack1 : TEXCOORD3; fixed4 color : COLOR0; };
v2f vert_main (appdata_full v) {
  v2f o; UNITY_INITIALIZE_OUTPUT(v2f, o);
  Input customInputData; vert(v, customInputData); o.custompack0 = customInputData.town; o.custompack1 = customInputData.sky; o.color = v.color;
  o.pos = UnityMetaVertexPosition(v.vertex, v.texcoord1.xy, v.texcoord2.xy, unity_LightmapST, unity_DynamicLightmapST); o.worldNormal = UnityObjectToWorldNormal(v.normal);
  o.worldPos = mul(unity_ObjectToWorld, v.vertex).xyz; return o; }
fixed4 frag_main (v2f IN) : SV_Target {
  float3 worldPos = IN.worldPos;
  FILL
  UnityMetaInput metaIN; UNITY_INITIALIZE_OUTPUT(UnityMetaInput, metaIN); metaIN.Albedo = o.Albedo; metaIN.Emission = o.Emission; metaIN.SpecularColor = 0;
  return UnityMetaFragment(metaIN); }
"""


def main():
    path = sys.argv[sys.argv.index("--shader") + 1] if "--shader" in sys.argv else os.path.join(S.REPO, "Assets/Iwatsuki/Shaders/IwEarth.shader")
    text = open(path, encoding="utf-8").read()
    body = re.search(r"CGPROGRAM(.*?)ENDCG", text, re.S).group(1)
    names = set(re.findall(r"\b(_[A-Z]\w+)\s*\(", text[:text.index("SubShader")]))
    code = re.sub(r"//.*", "", body)
    used = {n for d in re.findall(r"^\s*(?:sampler2D|fixed4|half4|float4|half|float)\s+(_[^;]+);", code, re.M) for n in re.findall(r"_\w+", d)}
    problems = ["%s is read but no property" % n for n in sorted(used - names - {"_IwSkyMirror", "_IwSkyTurn", "_MainTex_ST"})]
    body = re.sub(r"#pragma (surface|target|multi_compile\w*).*", "", body)
    work = tempfile.mkdtemp(prefix="iwearth_")
    keep = [[a for a in s if a] for s in itertools.product(("", "_EARTH_SECOND"), ("", "_ALPHATEST_ON"), ("", "_GLOSSYREFLECTIONS_OFF"))]
    jobs = []
    for k in keep:
        for light in (["LIGHTMAP_ON", "DIRLIGHTMAP_COMBINED", "SHADOWS_SHADOWMASK", "LIGHTMAP_SHADOW_MIXING"], ["LIGHTMAP_ON", "DIRLIGHTMAP_COMBINED", "SHADOWS_SCREEN"], ["LIGHTPROBE_SH"], ["LIGHTPROBE_SH", "SHADOWS_SCREEN"], []):
            jobs.append(("base", FORWARD, ["UNITY_PASS_FORWARDBASE", "DIRECTIONAL"] + light + k))
        for light in (["DIRECTIONAL"], ["POINT"], ["POINT", "SHADOWS_CUBE", "SHADOWS_SOFT"], ["SPOT", "SHADOWS_DEPTH", "SHADOWS_SOFT"], ["POINT", "SHADOWS_CUBE", "SHADOWS_SHADOWMASK"]):
            jobs.append(("add", FORWARD, ["UNITY_PASS_FORWARDADD"] + light + k))
        jobs.append(("meta", META, ["UNITY_PASS_META"] + k))
    count = bad = 0
    for i, (label, tmpl, keys) in enumerate(jobs):
        f = os.path.join(work, "%s_%03d.hlsl" % (label, i))
        with open(f, "w", encoding="utf-8") as h:
            h.write(S.HEAD + body + tmpl.replace("FILL", FILL))
        for stage, entry in (("vs_6_0", "vert_main"), ("ps_6_0", "frag_main")):
            cmd = [os.environ.get("DXC", S.DXC), "-T", stage, "-E", entry, "-I", S.CG, "-I", os.path.dirname(os.path.abspath(path)), "-Zpc", "-HV", "2018", "-Wno-ignored-attributes", "-Wno-conversion", "-Wno-parentheses-equality"]
            for k in ["SHADER_API_D3D11=1", "SHADER_TARGET=30", "UNITY_COLORSPACE_GAMMA=1", "UNITY_VERSION=60003029", "UNITY_PBS_USE_BRDF1=1", "UNITY_SPECCUBE_BOX_PROJECTION=1", "UNITY_SPECCUBE_BLENDING=1",
                      "SHADER_STAGE_%s=1" % ("VERTEX" if stage[0] == "v" else "FRAGMENT")] + keys:
                cmd += ["-D", k if "=" in k else k + "=1"]
            r = subprocess.run(cmd + ["-Fo", os.devnull, f], capture_output=True, text=True)
            count += 1
            notes = [q for q in (r.stderr + r.stdout).splitlines() if "error" in q or ("warning" in q and os.path.basename(f) in q)]
            if r.returncode or notes:
                bad += r.returncode != 0
                print("%s %s %s %s\n%s" % ("FAIL" if r.returncode else "note", label, stage, " ".join(keys), "\n".join("    " + n for n in notes[:5])))
            if bad >= 3:
                break
        if bad >= 3:
            break
    for q in problems:
        print("PROBLEM " + q)
    print("SHADER-CHECK-EARTH %s: %d compiles, %d failed, %d problem(s); sources in %s" % ("FAIL" if bad or problems else "PASS", count, bad, len(problems), work))
    return int(bool(bad or problems))


if __name__ == "__main__":
    sys.exit(main())
