#!/usr/bin/env python3
"""Compiles IW/Foliage and the depth-normals shader without Unity: expands the surface shader by hand into the passes that Unity's generator writes and gives them to DXC.

  python3 Tools/world/plants/shader_check.py [--dxc PATH] [--cg PATH] [--shader PATH] [--keep DIR]

What it proves: every name, type and macro resolves against Unity's own CGIncludes, in each keyword set the pass can run with (instancing with the SH and
LOD-fade arrays, light probe proxy volume, cross-fade, screen shadows, shadowmask, meta), and the own shadow pass as it stands. It refuses AlphaToMask in a shadow pass (no shadows on
Direct3D 11, Unity issue 848959). What it does not prove: the work of Unity's own generator
and of FXC / HLSLcc (that is the first import in Unity). The pass bodies below follow the generated code of Unity 2018+ (forward base, forward add,
shadow caster where the shader has none of its own, meta); if the generator differs, only these templates are wrong, not the shader.
IwDepthNormals.shader (contact shadows) is a copy of Unity's own shader: its passes are compiled as they stand, and all but the one with our leaves are compared
word for word with the source inside the Editor (Data/Resources/unity_builtin_extra).
DXC: https://github.com/microsoft/DirectXShaderCompiler/releases (linux_dxc_*.tar.gz)."""
import argparse, itertools, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CG = "/root/Unity/Hub/Editor/6000.3.29f1/Editor/Data/Resources/CGIncludes"
DXC = "/home/user/pw/work/unity/dl/dxc/bin/dxc"

HEAD = """
#define UNITY_COMPILER_DXC 1
#include "HLSLSupport.cginc"
#undef VFACE
#define VFACE BLENDINDICES7
#include "UnityShaderVariables.cginc"
#include "UnityShaderUtilities.cginc"
#include "UnityCG.cginc"
#include "Lighting.cginc"
#include "UnityPBSLighting.cginc"
#include "AutoLight.cginc"
#include "UnityMetaPass.cginc"
#define INTERNAL_DATA
#define WorldReflectionVector(data,normal) data.worldRefl
#define WorldNormalVector(data,normal) normal
"""

FILL = """
  Input surfIN; UNITY_INITIALIZE_OUTPUT(Input, surfIN);
  surfIN.uv_MainTex = IN.pack0.xy; surfIN.leaf = IN.custompack0; surfIN.worldPos = worldPos; surfIN.worldNormal = IN.worldNormal; surfIN.facing = facing ? 1 : -1;
  %s o = (%s)0;
  o.Albedo = 0.0; o.Emission = 0.0; o.Alpha = 0.0; o.Normal = IN.worldNormal;
  surf(surfIN, o);
"""

BASE = """
struct v2f { UNITY_POSITION(pos); float2 pack0 : TEXCOORD0; float3 worldNormal : TEXCOORD1; float3 worldPos : TEXCOORD2; half4 custompack0 : TEXCOORD3;
#if UNITY_SHOULD_SAMPLE_SH
  half3 sh : TEXCOORD4;
#endif
  UNITY_LIGHTING_COORDS(5,6)
  UNITY_VERTEX_INPUT_INSTANCE_ID UNITY_VERTEX_OUTPUT_STEREO };
float4 _MainTex_ST;
v2f vert_main (appdata_full v) {
  UNITY_SETUP_INSTANCE_ID(v); v2f o; UNITY_INITIALIZE_OUTPUT(v2f, o); UNITY_TRANSFER_INSTANCE_ID(v, o); UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
  Input customInputData; vert(v, customInputData); o.custompack0 = customInputData.leaf;
  o.pos = UnityObjectToClipPos(v.vertex); o.pack0.xy = TRANSFORM_TEX(v.texcoord, _MainTex);
  float3 worldPos = mul(unity_ObjectToWorld, v.vertex).xyz; float3 worldNormal = UnityObjectToWorldNormal(v.normal);
  o.worldPos = worldPos; o.worldNormal = worldNormal;
#if UNITY_SHOULD_SAMPLE_SH && !UNITY_SAMPLE_FULL_SH_PER_PIXEL
  o.sh = 0;
  #ifdef VERTEXLIGHT_ON
  o.sh += Shade4PointLights(unity_4LightPosX0, unity_4LightPosY0, unity_4LightPosZ0, unity_LightColor[0].rgb, unity_LightColor[1].rgb, unity_LightColor[2].rgb, unity_LightColor[3].rgb, unity_4LightAtten0, worldPos, worldNormal);
  #endif
  o.sh = ShadeSHPerVertex(worldNormal, o.sh);
#endif
  UNITY_TRANSFER_LIGHTING(o, v.texcoord1.xy);
  return o; }
fixed4 frag_main (v2f IN, bool facing : SV_IsFrontFace) : SV_Target {
  UNITY_SETUP_INSTANCE_ID(IN); UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX(IN);
  float3 worldPos = IN.worldPos.xyz;
#ifndef USING_DIRECTIONAL_LIGHT
  fixed3 lightDir = normalize(UnityWorldSpaceLightDir(worldPos));
#else
  fixed3 lightDir = _WorldSpaceLightPos0.xyz;
#endif
  float3 worldViewDir = normalize(UnityWorldSpaceViewDir(worldPos));
  FILL
  UNITY_LIGHT_ATTENUATION(atten, IN, worldPos)
  UNITY_APPLY_DITHER_CROSSFADE(IN.pos.xy);
  fixed4 c = 0;
  UnityGI gi; UNITY_INITIALIZE_OUTPUT(UnityGI, gi); gi.indirect.diffuse = 0; gi.indirect.specular = 0; gi.light.color = _LightColor0.rgb; gi.light.dir = lightDir;
#ifdef UNITY_PASS_FORWARDBASE
  UnityGIInput giInput; UNITY_INITIALIZE_OUTPUT(UnityGIInput, giInput); giInput.light = gi.light; giInput.worldPos = worldPos; giInput.atten = atten; giInput.lightmapUV = 0.0;
  #if UNITY_SHOULD_SAMPLE_SH && !UNITY_SAMPLE_FULL_SH_PER_PIXEL
  giInput.ambient = IN.sh;
  #else
  giInput.ambient.rgb = 0.0;
  #endif
  giInput.probeHDR[0] = unity_SpecCube0_HDR; giInput.probeHDR[1] = unity_SpecCube1_HDR;
  LightingNAME_GI(o, giInput, gi);
#else
  gi.light.color *= atten;
#endif
  c += LightingNAME(o, worldViewDir, gi);
  return c; }
"""

SHADOW = """
struct v2f { V2F_SHADOW_CASTER; float2 pack0 : TEXCOORD1; float3 worldPos : TEXCOORD2; half4 custompack0 : TEXCOORD3; float3 worldNormal : TEXCOORD4; UNITY_VERTEX_INPUT_INSTANCE_ID };
float4 _MainTex_ST;
v2f vert_main (appdata_full v) {
  UNITY_SETUP_INSTANCE_ID(v); v2f o; UNITY_INITIALIZE_OUTPUT(v2f, o); UNITY_TRANSFER_INSTANCE_ID(v, o);
  Input customInputData; vert(v, customInputData); o.custompack0 = customInputData.leaf; o.pack0.xy = TRANSFORM_TEX(v.texcoord, _MainTex);
  o.worldPos = mul(unity_ObjectToWorld, v.vertex).xyz; o.worldNormal = UnityObjectToWorldNormal(v.normal);
  TRANSFER_SHADOW_CASTER_NORMALOFFSET(o)
  return o; }
fixed4 frag_main (v2f IN, bool facing : SV_IsFrontFace) : SV_Target {
  UNITY_SETUP_INSTANCE_ID(IN); float3 worldPos = IN.worldPos.xyz;
  FILL
  UNITY_APPLY_DITHER_CROSSFADE(IN.pos.xy);
  SHADOW_CASTER_FRAGMENT(IN) }
"""

META = """
struct v2f { UNITY_POSITION(pos); float2 pack0 : TEXCOORD0; float3 worldPos : TEXCOORD1; half4 custompack0 : TEXCOORD2; float3 worldNormal : TEXCOORD3; };
float4 _MainTex_ST;
v2f vert_main (appdata_full v) {
  v2f o; UNITY_INITIALIZE_OUTPUT(v2f, o);
  Input customInputData; vert(v, customInputData); o.custompack0 = customInputData.leaf;
  o.pos = UnityMetaVertexPosition(v.vertex, v.texcoord1.xy, v.texcoord2.xy, unity_LightmapST, unity_DynamicLightmapST); o.pack0.xy = TRANSFORM_TEX(v.texcoord, _MainTex);
  o.worldPos = mul(unity_ObjectToWorld, v.vertex).xyz; o.worldNormal = UnityObjectToWorldNormal(v.normal);
  return o; }
fixed4 frag_main (v2f IN, bool facing : SV_IsFrontFace) : SV_Target {
  float3 worldPos = IN.worldPos.xyz;
  FILL
  UNITY_APPLY_DITHER_CROSSFADE(IN.pos.xy);
  UnityMetaInput metaIN; UNITY_INITIALIZE_OUTPUT(UnityMetaInput, metaIN); metaIN.Albedo = o.Albedo; metaIN.Emission = o.Emission; metaIN.SpecularColor = 0;
  return UnityMetaFragment(metaIN); }
"""

DEPTH_HEAD = """
#define UNITY_COMPILER_DXC 1
#include "HLSLSupport.cginc"
#define UNITY_INSTANCED_LOD_FADE
#define UNITY_INSTANCED_SH
#define UNITY_INSTANCED_LIGHTMAPSTS
#define UNITY_INSTANCED_RENDERER_BOUNDS
#include "UnityShaderVariables.cginc"
#include "UnityShaderUtilities.cginc"
"""

INST = ["INSTANCING_ON", "UNITY_INSTANCED_SH", "UNITY_INSTANCED_LOD_FADE", "UNITY_INSTANCED_RENDERER_BOUNDS", "UNITY_INSTANCED_LIGHTMAPSTS"]

def passes(own_shadow):
    for light, inst, fade, vol, shadow, vertex in itertools.product(([], ["LIGHTPROBE_SH"]), ([], INST), ([], ["LOD_FADE_CROSSFADE"]), ([], ["UNITY_LIGHT_PROBE_PROXY_VOLUME=1"]),
                                                                    ([], ["SHADOWS_SCREEN"], ["SHADOWS_SCREEN", "SHADOWS_SHADOWMASK"], ["SHADOWS_SHADOWMASK"]), ([], ["VERTEXLIGHT_ON"])):
        yield "base", BASE, ["UNITY_PASS_FORWARDBASE", "DIRECTIONAL"] + light + inst + fade + vol + shadow + vertex
    yield "base-lightmap", BASE, ["UNITY_PASS_FORWARDBASE", "DIRECTIONAL", "LIGHTMAP_ON", "DIRLIGHTMAP_COMBINED", "SHADOWS_SHADOWMASK", "LIGHTMAP_SHADOW_MIXING"]
    for light, shadow, fade in itertools.product((["DIRECTIONAL"], ["POINT"], ["SPOT"], ["POINT_COOKIE"]), ([], ["S"], ["S", "SHADOWS_SOFT"], ["S", "SHADOWS_SHADOWMASK"]), ([], ["LOD_FADE_CROSSFADE"])):
        kind = {"DIRECTIONAL": "SHADOWS_SCREEN", "SPOT": "SHADOWS_DEPTH"}.get(light[0], "SHADOWS_CUBE")
        yield "add", BASE, ["UNITY_PASS_FORWARDADD"] + light + [kind if s == "S" else s for s in shadow] + fade
    for kind, inst, fade in itertools.product((["SHADOWS_DEPTH"], ["SHADOWS_CUBE"], ["SHADOWS_CUBE", "SHADOWS_CUBE_IN_DEPTH_TEX"]), ([], INST), ([], ["LOD_FADE_CROSSFADE"])):
        if own_shadow: break
        yield "shadow", SHADOW, ["UNITY_PASS_SHADOWCASTER"] + kind + inst + fade
    yield "meta", META, ["UNITY_PASS_META"]


def shadow_pass(text):
    """(source, problems) of the pass for shadows written in the shader itself; text without comments. None = the generator makes it or the fallback has it."""
    outside, own = text, None
    for m in re.finditer(r"(?m)^        Pass\s*\{.*?^        \}", text, re.S):
        outside = outside.replace(m.group(0), "")
        if re.search(r'"LightMode"\s*=\s*"ShadowCaster"', m.group(0)): own = m.group(0)
    masked = re.search(r"AlphaToMask\s+On", re.sub(r"CGPROGRAM.*?ENDCG", "", outside, flags=re.S)) is not None
    added = re.search(r"#pragma surface.*\baddshadow\b", text) is not None
    problems = []
    if masked and added: problems.append("AlphaToMask On and addshadow: the shadow pass returns alpha 0, Direct3D 11 throws all of it away (no shadows, no leaves in the depth picture)")
    if own and masked and not re.search(r"AlphaToMask\s+Off", own): problems.append("the shadow pass inherits AlphaToMask On: no shadows on Direct3D 11")
    if own and added: problems.append("addshadow beside an own shadow pass: two passes for one job")
    if not own: return None, problems
    src = re.search(r"CGPROGRAM(.*?)ENDCG", own, re.S).group(1)
    for need in ("multi_compile_shadowcaster", "multi_compile_instancing", "LOD_FADE_CROSSFADE"):
        if need not in src: problems.append("the shadow pass has no %s" % need)
    return DEPTH_HEAD + re.sub(r"#pragma.*", "", src), problems


def depth_passes(shader):
    """Yields (label, source, keywords) of IwDepthNormals.shader: every pass as it stands, the cutouts in each keyword set."""
    text = open(shader, encoding="utf-8").read()
    for sub in re.split(r"(?m)^\s*SubShader\s*$", text)[1:]:
        tag = re.search(r'"RenderType"="(\w+)"', sub).group(1)
        for body in re.findall(r"CGPROGRAM(.*?)ENDCG", sub, re.S):
            src = DEPTH_HEAD + re.sub(r"#pragma.*", "", body)
            for keys in (itertools.chain(*k) for k in itertools.product(([], ["INSTANCING_ON"]), ([], ["LOD_FADE_CROSSFADE"]))) if "multi_compile" in body else ([],):
                yield "depthnormals-" + tag, src, list(keys)


def unity_copy(shader, extra):
    """The passes of Unity's Internal-DepthNormalsTexture.shader, out of the Editor's resources, against ours. Returns (equal, ours differs, problems)."""
    if not os.path.isfile(extra): return 0, 0, ["%s not found: the copy was not compared with Unity's source" % extra]
    data = open(extra, "rb").read()
    at = [m.start() for m in re.finditer(rb"Internal-DepthNormalsTexture\.shader", data)]
    if not at: return 0, 0, ["Unity's depth-normals shader is not in %s" % extra]
    text = re.sub(rb"[^\t\n\x20-\x7e]+", b"\0", data[at[0] - 8000:at[-1]]).decode()
    text = text[text.index("Hidden/Internal-DepthNormalsTexture"):] if "Hidden/Internal-DepthNormalsTexture" in text else text
    squeeze = lambda s: re.sub(r"\s+", "", s)
    unity = [squeeze(s) for s in re.findall(r"/\* UNITY: Original start of shader \*/\n(.*?)\n\0", text, re.S)]
    ours = [squeeze(s) for s in re.findall(r"CGPROGRAM(.*?)ENDCG", open(shader, encoding="utf-8").read(), re.S)]
    if len(unity) != len(ours): return 0, 0, ["Unity's depth-normals shader has %d passes, ours %d" % (len(unity), len(ours))]
    different = [k for k, (u, o) in enumerate(zip(unity, ours)) if u != o]
    return len(ours) - len(different), len(different), [] if different == [1] else ["passes %s of the depth-normals shader differ from Unity's (only the cutouts, number 1, may)" % different]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dxc", default=os.environ.get("DXC", DXC)); ap.add_argument("--cg", default=CG); ap.add_argument("--keep")
    ap.add_argument("--shader", default=os.path.join(REPO, "Assets/Iwatsuki/Shaders/IwFoliage.shader"))
    ap.add_argument("--depth", default=os.path.join(REPO, "Assets/Iwatsuki/Shaders/IwDepthNormals.shader"))
    a = ap.parse_args()
    text = open(a.shader, encoding="utf-8").read()
    body = next(b for b in re.findall(r"CGPROGRAM(.*?)ENDCG", text, re.S) if "#pragma surface" in b)
    pragma = re.search(r"#pragma surface (\w+) (\w+)(.*)", body)
    name = pragma.group(2)
    struct = re.search(r"void %s \(Input IN, inout (\w+) o\)" % pragma.group(1), body).group(1)
    target = re.search(r"#pragma target (\d)\.(\d)", body)
    own, problems = shadow_pass(re.sub(r"//.*", "", text))
    members = re.search(r"struct %s\s*\{(.*?)\};" % struct, body, re.S).group(1)
    for need in ("Albedo", "Normal", "Emission", "Alpha"):
        if not re.search(r"\b%s\b" % need, members): problems.append("the output structure has no %s (the generator writes it)" % need)
    if re.search(r"^\s*\w+\s+\w+\s*,", members, re.M): problems.append("two members in one declaration: the generator's own parser may drop one, write one per line")
    code = re.sub(r"//.*", "", body)
    if "dithercrossfade" not in pragma.group(3) and "LOD_FADE_CROSSFADE" not in code: problems.append("neither dithercrossfade nor code for LOD_FADE_CROSSFADE: LOD groups would pop")
    if int(target.group(1) + target.group(2)) < 35: problems.append("target below 3.5: UNITY_SUPPORT_INSTANCING is off unless Unity raises it by itself")
    if re.search(r"o\.Normal\s*=", code): problems.append("surf writes o.Normal: then worldNormal needs INTERNAL_DATA and the mesh needs tangents")
    body = re.sub(r"#pragma (surface|target|instancing_options|multi_compile\w*).*", "", body)
    keep = a.keep or tempfile.mkdtemp(prefix="iwfoliage_")
    os.makedirs(keep, exist_ok=True)
    count = bad = 0
    jobs = [(label, HEAD + body + tmpl.replace("FILL", FILL % (struct, struct)).replace("LightingNAME", "Lighting" + name), keys, ("vert_main", "frag_main")) for label, tmpl, keys in passes(own is not None)]
    if own:
        jobs += [("shadow", own, ["UNITY_PASS_SHADOWCASTER", *kind, *inst, *fade], ("vert", "frag")) for kind, inst, fade in
                 itertools.product((["SHADOWS_DEPTH"], ["SHADOWS_CUBE"], ["SHADOWS_CUBE", "SHADOWS_CUBE_IN_DEPTH_TEX"]), ([], ["INSTANCING_ON"]), ([], ["LOD_FADE_CROSSFADE"]))]
    jobs += [(label, src, keys, ("vert", "frag")) for label, src, keys in depth_passes(a.depth)]
    for i, (label, src, keys, entries) in enumerate(jobs):
        path = os.path.join(keep, "%s_%03d.hlsl" % (label, i)); open(path, "w", encoding="utf-8").write(src)
        common = ["SHADER_API_D3D11=1", "SHADER_TARGET=" + "".join(target.groups()), "UNITY_COLORSPACE_GAMMA=1", "UNITY_VERSION=60003029", "UNITY_PBS_USE_BRDF1=1", "UNITY_SPECCUBE_BOX_PROJECTION=1", "UNITY_SPECCUBE_BLENDING=1"]
        for stage, entry in zip(("vs_6_0", "ps_6_0"), entries):
            extra = ["SHADER_STAGE_VERTEX=1" if stage[0] == "v" else "SHADER_STAGE_FRAGMENT=1"]
            cmd = [a.dxc, "-T", stage, "-E", entry, "-I", a.cg, "-I", os.path.dirname(os.path.abspath(a.shader)), "-Zpc", "-HV", "2018", "-Wno-ignored-attributes", "-Wno-conversion", "-Wno-parentheses-equality"]
            for k in common + keys + extra: cmd += ["-D", k if "=" in k else k + "=1"]
            r = subprocess.run(cmd + ["-Fo", os.devnull, path], capture_output=True, text=True)
            count += 1
            out = r.stderr + r.stdout
            notes = [l for l in out.splitlines() if ("error" in l or ("warning" in l and os.path.basename(path) in l))]
            if r.returncode or notes:
                bad += r.returncode != 0
                print("%s %s %s: %s" % ("FAIL" if r.returncode else "note", label, stage, " ".join(keys))); print("\n".join("    " + l for l in notes[:6]))
                if r.returncode and bad >= 4: print("stopped after four failures; sources in " + keep); return 1
    same, other, found = unity_copy(a.depth, os.path.join(os.path.dirname(a.cg.rstrip("/")), "unity_builtin_extra"))
    problems += found
    for p in problems: print("PROBLEM " + p)
    print("depth-normals shader: %d of %d passes are Unity's own, word for word" % (same, same + other))
    print("SHADER-CHECK %s: %d compiles, %d failed, %d problem(s); sources in %s" % ("FAIL" if bad or problems else "PASS", count, bad, len(problems), keep))
    return 1 if bad or problems else 0


if __name__ == "__main__":
    sys.exit(main())
