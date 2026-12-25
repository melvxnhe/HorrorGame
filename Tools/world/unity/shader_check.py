#!/usr/bin/env python3
"""shader_check.py - compile check of a surface shader without Unity (cloud container, nobody signed in).

    python3 Tools/world/unity/shader_check.py Assets/Iwatsuki/Shaders/IwAsset.shader [--all] [--keep x.hlsl]

Writes the fragment function that Unity's surface compiler would write (short form: surf, _GI function, light function) round the shader's own code and compiles it with the HLSL
compiler that lies in the installed Editor (libdxcompiler.so, used as a plain library: no Editor is started, no license needed) against the Editor's own CGIncludes. Every keyword of the
shader alone, all pairs and all together (--all: every combination), each in ForwardBase with probes, ForwardBase with lightmap + direction + shadowmask, and ForwardAdd.
Finds syntax errors, unknown names, wrong types and argument counts, and prints the texture reads and instructions of the plain variant and of each keyword.
It does NOT prove everything: the game's Direct3D 11 variants go through FXC, not DXC; no vertex function, no Meta pass, no shadow pass. Exit 0 = all variants compile."""
import argparse
import ctypes as C
import glob
import itertools
import os
import re
import sys
import uuid

DATA = sorted(glob.glob(os.path.expanduser("~/Unity/Hub/Editor/*/Editor/Data")))
HEAD = """#define SHADER_API_D3D11 1
#define UNITY_COMPILER_DXC 1

#define SHADER_TARGET 50
#define UNITY_VERSION 60000329
#define UNITY_LIGHTMAP_FULL_HDR 1
#define UNITY_NO_DXT5nm 0
#define SHADER_STAGE_FRAGMENT 1
#define UNITY_PBS_USE_BRDF1 1
#define UNITY_SPECCUBE_BLENDING 1
#define UNITY_SPECCUBE_BOX_PROJECTION 1
"""
MAIN = """
struct IwV { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; float3 wp : TEXCOORD1; float3 n : TEXCOORD2; float3 t : TEXCOORD3; float4 lm : TEXCOORD4; float4 col : COLOR; };
float4 iwMain(IwV i, bool front : SV_IsFrontFace) : SV_Target
{
    Input IN = (Input)0; %(input)s
    %(out)s o = (%(out)s)0; o.Normal = float3(0, 0, 1); o.Occlusion = 1;
    surf(IN, o);
    float3 n = normalize(i.n), t = normalize(i.t); o.Normal = normalize(o.Normal.x * t + o.Normal.y * cross(n, t) + o.Normal.z * n);
    float3 v = normalize(_WorldSpaceCameraPos - i.wp);
    UnityGI gi = (UnityGI)0; gi.light.color = _LightColor0.rgb; gi.light.dir = normalize(_WorldSpaceLightPos0.xyz);
    UnityGIInput d = (UnityGIInput)0; d.light = gi.light; d.worldPos = i.wp; d.worldViewDir = v; d.atten = 1; d.lightmapUV = i.lm; d.ambient = 0.1;
    d.probeHDR[0] = unity_SpecCube0_HDR; d.probeHDR[1] = unity_SpecCube1_HDR; d.boxMin[0] = unity_SpecCube0_BoxMin; d.boxMax[0] = unity_SpecCube0_BoxMax; d.probePosition[0] = unity_SpecCube0_ProbePosition;
    #ifdef UNITY_PASS_FORWARDBASE
    %(light)s_GI(o, d, gi);
    #endif
    float4 c = %(light)s(o, v, gi); c.rgb += o.Emission; return c;
}
"""
FIELDS = {"worldPos": "i.wp", "facing": "front ? 1 : -1", "viewDir": "normalize(_WorldSpaceCameraPos - i.wp)", "color": "i.col", "worldNormal": "i.n", "screenPos": "i.pos"}


def blocks(src):
    return [src[a.end():src.index("ENDCG", a.end())] for a in re.finditer(r"CGPROGRAM", src)]


def flat(path, inc, done):
    """The shader's own .cginc files in place (sampler2D is rewritten in them, too); Unity's stay includes."""
    out = []
    for line in open(path, encoding="utf-8") if isinstance(path, str) else path:
        m = re.match(r'\s*#include\s+"([^"]+)"', line)
        own = m and os.path.join(inc, m[1])
        if own and os.path.exists(own):
            if own not in done:                                                  # include guards do the rest
                out += flat(own, os.path.dirname(own), done)
        else:
            out.append(line.rstrip("\n"))
    return out


class Dxc:
    """IDxcCompiler3 by hand (COM interfaces are tables of functions)."""

    def __init__(self, so):
        self.lib = C.CDLL(so)
        self.lib.DxcCreateInstance.argtypes = [C.c_void_p, C.c_void_p, C.POINTER(C.c_void_p)]
        utils = self.make("6245d6af-66e0-48fd-80b4-4d271796748c", "4605c4cb-2019-492a-ada4-65f20bb7d67f")
        self.c = self.make("73e22d93-e6ce-47f3-b5bf-f0664f39c1b0", "228b4687-5a6a-4730-900c-9702b2203f54")
        self.inc = C.c_void_p()
        self.call(utils, 9, C.POINTER(C.c_void_p))(utils, C.byref(self.inc))

    @staticmethod
    def id(s):
        return (C.c_ubyte * 16).from_buffer_copy(uuid.UUID(s).bytes_le)

    def make(self, cls, iid):
        o = C.c_void_p()
        if self.lib.DxcCreateInstance(self.id(cls), self.id(iid), C.byref(o)):
            sys.exit("shader_check: libdxcompiler gives no compiler")
        return o

    @staticmethod
    def call(o, i, *types, back=C.c_int32):
        t = C.cast(C.cast(o, C.POINTER(C.c_void_p))[0], C.POINTER(C.c_void_p))
        return C.CFUNCTYPE(back, C.c_void_p, *types)(t[i])

    def blob(self, o):
        return C.string_at(self.call(o, 3, back=C.c_void_p)(o), self.call(o, 4, back=C.c_size_t)(o))

    def run(self, code, folder):
        """(ok, messages, DXIL bytes)"""
        class Buf(C.Structure):
            _fields_ = [("p", C.c_void_p), ("n", C.c_size_t), ("enc", C.c_uint32)]
        raw = code.encode()
        b = Buf(C.cast(C.c_char_p(raw), C.c_void_p), len(raw), 65001)
        args = ["-HV", "2018", "-T", "ps_6_0", "-E", "iwMain", "-I", folder, "-Vd", "-Wno-conversion", "-Wno-ignored-attributes", "-O3"]
        arr = (C.c_wchar_p * len(args))(*args)
        r, e, o, st = C.c_void_p(), C.c_void_p(), C.c_void_p(), C.c_int32()
        self.call(self.c, 3, C.c_void_p, C.c_void_p, C.c_uint32, C.c_void_p, C.c_void_p, C.POINTER(C.c_void_p))(self.c, C.byref(b), arr, len(args), self.inc, self.id("58346cda-dde7-4497-9461-6f87af5e0659"), C.byref(r))
        self.call(r, 3, C.POINTER(C.c_int32))(r, C.byref(st)); self.call(r, 5, C.POINTER(C.c_void_p))(r, C.byref(e))
        text = self.blob(e).decode(errors="replace") if e else ""
        if st.value:
            return False, text, ""
        self.call(r, 4, C.POINTER(C.c_void_p))(r, C.byref(o))
        d, dt = C.c_void_p(), C.c_void_p()                                             # as text, for the counts
        blob = self.blob(o)
        b = Buf(C.cast(C.c_char_p(blob), C.c_void_p), len(blob), 0)
        if self.call(self.c, 4, C.c_void_p, C.c_void_p, C.POINTER(C.c_void_p))(self.c, C.byref(b), self.id("58346cda-dde7-4497-9461-6f87af5e0659"), C.byref(d)) == 0 and d:
            self.call(d, 4, C.POINTER(C.c_void_p))(d, C.byref(dt))
            return True, text, self.blob(dt).decode(errors="replace")
        return True, text, ""


def cost(asm):
    body = asm[asm.find("define void @iwMain"):]
    return len(re.findall(r"@dx\.op\.sample", body)), len([q for q in body.split("\n") if q.startswith("  ") and " = " in q])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("shader", nargs="+"); ap.add_argument("--all", action="store_true"); ap.add_argument("--keep")
    a = ap.parse_args()
    if not DATA or not os.path.exists(DATA[-1] + "/Tools/libdxcompiler.so"):
        sys.exit("shader_check: no Editor with CGIncludes and libdxcompiler.so under ~/Unity/Hub/Editor")
    dxc, folder = Dxc(DATA[-1] + "/Tools/libdxcompiler.so"), DATA[-1] + "/Resources/CGIncludes"
    bad = 0
    for path in a.shader:
        src = open(path, encoding="utf-8").read()
        if "#pragma surface" not in src:
            print("shader_check %s: no surface shader, nothing checked" % path)
        for body in blocks(src):
            m = re.search(r"#pragma\s+surface\s+(\w+)\s+(\w+)", body)
            if not m:
                continue
            keys = []
            for k in re.finditer(r"#pragma\s+shader_feature(?:_local)?(?:_fragment)?\s+([^\n/]+)", body):
                keys += [x for x in k[1].split() if x != "_"]
            text = re.sub(r":\s*VFACE", "", "\n".join(flat(body.split("\n"), os.path.dirname(path), set())))
            text = re.sub(r"#pragma[^\n]*", "", text)
            text = re.sub(r"\bsurf\b(?=\s*\()", "surf", text) if m[1] == "surf" else re.sub(r"\b%s\b(?=\s*\()" % m[1], "surf", text)
            fields = re.findall(r"(\w+)\s*(?::\s*\w+)?\s*;", re.search(r"struct\s+Input\s*\{(.*?)\}", re.sub(r"//[^\n]*", "", text), re.S)[1])
            inp = " ".join("IN.%s = %s;" % (f, "i.uv" if f.startswith("uv") else FIELDS.get(f, "0")) for f in fields)
            out = re.search(r"void\s+surf\s*\(\s*Input\s+\w+\s*,\s*inout\s+(\w+)", text)[1]
            light = "Lighting" + m[2]
            sets = [c for r in (range(len(keys) + 1) if a.all else (0, 1, 2, len(keys))) for c in itertools.combinations(keys, r)]
            n, fail, costs = 0, 0, {}
            for c in sets:
                for what, defs in (("base, probes", ["UNITY_PASS_FORWARDBASE", "LIGHTPROBE_SH", "DIRECTIONAL"]),
                                   ("base, lightmap", ["UNITY_PASS_FORWARDBASE", "LIGHTMAP_ON", "DIRLIGHTMAP_COMBINED", "SHADOWS_SHADOWMASK", "DIRECTIONAL"]), ("add", ["UNITY_PASS_FORWARDADD", "POINT"])):
                    code = HEAD + "".join("#define %s 1\n" % k for k in list(c) + defs) + '#include "HLSLSupport.cginc"\n#include "UnityShaderVariables.cginc"\n#include "UnityCG.cginc"\n#include "Lighting.cginc"\n' + \
                        text + MAIN % {"input": inp, "out": out, "light": light}
                    if a.keep:
                        open(a.keep, "w").write(code)
                    ok, say, asm = dxc.run(code, folder)
                    n += 1
                    if len(c) < 2 and ok:
                        costs[c, what] = cost(asm)
                    if not ok:
                        fail += 1
                        print("%s: FAIL with %s (%s)\n%s" % (path, " ".join(c) or "no keyword", what, say[:1500]))
                        break
                if fail:
                    break
            bad += fail
            for what in ("base, probes", "base, lightmap", "add"):
                if ((), what) in costs:
                    print("  %-15s texture reads / instructions: plain %d / %d; %s" % (what, *costs[(), what], ", ".join("%s %d / %d" % (k, *costs[(k,), what]) for k in keys if ((k,), what) in costs)))
            print("shader_check %s: %d variants, %s" % (path, n, "FAIL" if fail else "PASS"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
