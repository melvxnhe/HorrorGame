// shaders.glsl - what all ports of the house lab share: the frame of the vertices, the light of a place, Unity's Standard light model, the sky mirror, and the lab's own passes (clay, texel, occlusion).
// The game's shaders themselves are in shaders/<name>.glsl, one file each: LAB.md, "A new or changed shader". Parts between "//== name" lines are put together by gl.py.
//== vertex
layout(location = 0) in vec3 aPos; layout(location = 1) in vec4 aNrm; layout(location = 2) in vec2 aUv; layout(location = 3) in vec4 aCol; layout(location = 4) in vec2 aUv1; layout(location = 5) in vec4 aLight; layout(location = 6) in vec4 aDir;
uniform mat4 VP; uniform vec4 tiling; uniform vec3 eye;
invariant gl_Position;
// rel: the place from the camera, as in the game's own shaders: small numbers, so the differences between neighbouring pixels (tangents, rooms behind windows) stay exact 400 m from the origin
centroid out vec3 rel; centroid out vec3 vn; centroid out vec2 uv; centroid out vec4 vc; centroid out vec2 uv1; centroid out vec4 vl; centroid out vec4 vd;
void main() { rel = aPos - eye; vn = aNrm.xyz; uv = aUv * tiling.xy; vc = aCol; uv1 = aUv1; vl = aLight; vd = aDir; gl_Position = VP * vec4(rel, 1); }
//== gbuffer
centroid in vec3 rel; centroid in vec3 vn; centroid in vec2 uv; layout(location = 0) out vec4 oPos; layout(location = 1) out vec4 oNrm;
uniform vec3 eye; uniform sampler2D _MainTex; uniform float cutoff, kind;
void main() { if (cutoff > 0 && texture(_MainTex, uv).a < cutoff) discard; oPos = vec4(rel + eye, kind); oNrm = vec4(normalize(vn), 0); }
//== common
centroid in vec3 rel; centroid in vec3 vn; centroid in vec2 uv; centroid in vec4 vc; centroid in vec2 uv1; centroid in vec4 vl; centroid in vec4 vd;
layout(location = 0) out vec4 frag;
uniform vec3 eye; uniform vec4 _Color; uniform vec3 _EmissionColor; uniform float _BumpScale, _Glossiness, _Metallic, _Cutoff, isDay, reflProbe;
uniform sampler2D _MainTex, _BumpMap, _EmissionMap, _MetallicGlossMap, _TownMap, _TownNoise, skyRefl;
uniform sampler2D loL, loD, loP, loN, hiP, hiN, hiS;
uniform vec3 sunDir, sunCol; uniform vec4 _IwSkyMirror; uniform float loScale;
#define saturate(x) clamp(x, 0.0, 1.0)
#define wp (rel + eye)
const vec3 LUMA = vec3(0.299, 0.587, 0.114);
vec3 toGamma(vec3 c) { c = max(c, 0); return mix(c * 12.92, 1.055 * pow(c, vec3(1 / 2.4)) - 0.055, step(0.0031308, c)); }
vec3 toLinear(vec3 c) { return mix(c / 12.92, pow((max(c, 0) + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }

// ---- the light on this place: rgb of the "lightmap" in linear light, its mean direction, closeness of corners (baked per pixel by light.cpp at half size), and the sun of the day
struct Light { vec3 lin; vec3 dir; float near_; float sun; };
Light fetchLight(vec3 ng)
{
    Light o; o.sun = 0; o.lin = vec3(0); o.dir = vec3(0); o.near_ = 0;
#ifdef OWN_LIGHT
    o.lin = vl.rgb; o.near_ = 0; o.dir = vd.xyz; o.sun = vd.w; return o;
#else
    vec2 q = gl_FragCoord.xy * loScale - 0.5 * loScale; ivec2 b = ivec2(floor(q)), S = textureSize(loP, 0) - 1; vec2 f = q - vec2(b); float ws = 0, far = 0.02 + 0.0015 * length(rel), best = 1e9; vec4 L0 = vec4(0), D0 = vec4(0); vec4 A = vec4(0), D = vec4(0);
    for (int ring = 0; ring < 2 && ws < 0.02; ring++)
        for (int j = -ring; j <= 1 + ring; j++) for (int i = -ring; i <= 1 + ring; i++)
        {
            ivec2 c = clamp(b + ivec2(i, j), ivec2(0), S); vec4 P = texelFetch(loP, c, 0); if (P.w <= 0) continue;
            vec3 N = texelFetch(loN, c, 0).xyz; float dz = abs(dot(P.xyz - wp, ng)), dn = dot(N, ng);
            vec2 t = max(vec2(0.02), 1.0 - abs(vec2(i, j) - f) / (1.0 + ring)); float w = t.x * t.y * exp(-dz * dz / (far * far)) * smoothstep(0.7, 0.98, dn);
            vec4 l = texelFetch(loL, c, 0), d = texelFetch(loD, c, 0); ws += w; A += w * l; D += w * d;
            float far3 = distance(P.xyz, wp) + (1 - dn) * 0.4; if (far3 < best) { best = far3; L0 = l; D0 = d; }
        }
    if (ws < 0.02) { A = L0; D = D0; ws = 1; }
    A /= ws; D /= ws; o.lin = A.rgb; o.near_ = A.a; o.dir = D.xyz;
    if (isDay > 0.5)
    {
        ivec2 c = ivec2(gl_FragCoord.xy), H = textureSize(hiP, 0) - 1; float bd = 1e9;
        for (int k = 0; k < 9; k++)
        {
            ivec2 e = clamp(c + ivec2(k == 0 ? 0 : (k == 4 ? -1 : k % 3 - 1), k == 0 ? 0 : (k == 4 ? -1 : k / 3 - 1)), ivec2(0), H); vec4 P = texelFetch(hiP, e, 0); if (P.w <= 0) continue;
            float d = distance(P.xyz, wp) + (1 - dot(texelFetch(hiN, e, 0).xyz, ng)); if (d < bd) { bd = d; o.sun = texelFetch(hiS, e, 0).r; } if (k == 0 && d < far) break;
        }
    }
    return o;
#endif
}
// the lightmap as the forward pass reads it in a Gamma project: encoded, times the half-Lambert of the directional map
vec3 baked(Light l, vec3 n, vec3 ng) { return toGamma(l.lin) * ((0.5 + 0.5 * dot(n, l.dir)) / max(0.5 + 0.5 * dot(ng, l.dir), 1e-2)); }

void frame(out vec3 T, out vec3 B)       // metres per unit of the texture, along u and v
{
    vec2 ax = dFdx(uv), ay = dFdy(uv); vec3 px = dFdx(rel), py = dFdy(rel); float det = ax.x * ay.y - ax.y * ay.x; det = abs(det) < 1e-12 ? 1e-12 : det;
    T = (px * ay.y - py * ax.y) / det; B = (py * ax.x - px * ay.x) / det;
}
vec3 bump(vec3 n)
{
#ifdef NORMALMAP
    vec3 T, B; frame(T, B); vec2 m = (texture(_BumpMap, uv).xy * 2 - 1) * _BumpScale; float z = sqrt(1 - saturate(dot(m, m)));
    T = T - n * dot(n, T); B = B - n * dot(n, B); float a = length(T), b = length(B); if (a < 1e-6 || b < 1e-6) return n; return normalize(T / a * m.x + B / b * m.y + n * z);
#else
    return n;
#endif
}

vec2 equirect(vec3 d) { return vec2(atan(d.x, d.z) / 6.2831853 + 0.5, asin(clamp(normalize(d).y, -1, 1)) / 3.14159265 + 0.5); }
vec3 refl(vec3 d, float lod) { return textureLod(skyRefl, equirect(d), lod).rgb; }
const vec4 DIEL = vec4(0.220916301, 0.220916301, 0.220916301, 0.779083699);      // unity_ColorSpaceDielectricSpec, Gamma

float pow5(float x) { float y = x * x; return y * y * x; }
// BRDF1_Unity_PBS, Gamma. c = colour of the light x shadow, gd / gs = baked light, reflection
vec3 brdf1(vec3 diff, vec3 spec, float omr, float smoo, vec3 n, vec3 v, vec3 l, vec3 c, vec3 gd, vec3 gs)
{
    float pr = 1 - smoo; vec3 h = normalize(l + v); float nv = abs(dot(n, v)), nl = saturate(dot(n, l)), nh = saturate(dot(n, h)), lh = saturate(dot(l, h));
    float fd90 = 0.5 + 2 * lh * lh * pr, dt = (1 + (fd90 - 1) * pow5(1 - nl)) * (1 + (fd90 - 1) * pow5(1 - nv)) * nl, r = max(pr * pr, 0.002);
    float V = 0.5 / (nl * (nv * (1 - r) + r) + nv * (nl * (1 - r) + r) + 1e-5), a2 = r * r, d = (nh * a2 - nh) * nh + 1, D = 0.31830988 * a2 / (d * d + 1e-7);
    float st = V * D * 3.14159265; st = sqrt(max(1e-4, st)); st = max(0, st * nl); st *= any(greaterThan(spec, vec3(0))) ? 1.0 : 0.0;
    float sr = 1 - 0.28 * r * pr, g = saturate(smoo + (1 - omr));
    return diff * (gd + c * dt) + st * c * (spec + (1 - spec) * pow5(1 - lh)) + sr * gs * mix(spec, vec3(g), pow5(1 - nv));
}
vec3 probe(vec3 n, vec3 v, float smoo) { if (reflProbe <= 0) return vec3(0); float r = 1 - smoo; return refl(reflect(-v, n), r * (1.7 - 0.7 * r) * 6) * reflProbe; }
vec3 standard(vec3 alb, float metal, float smoo, vec3 n, vec3 v, Light l, vec3 gd)
{
    float omr = DIEL.a * (1 - metal); return brdf1(alb * omr, mix(DIEL.rgb, alb, metal), omr, smoo, n, v, sunDir, sunCol * l.sun, gd, probe(n, v, smoo));
}
// IwSkyMirror.cginc
uniform float _MirrorFront, _MirrorEdge, _MirrorPower;
float mirrorShare(float nv) { return _MirrorFront + (_MirrorEdge - _MirrorFront) * pow(1 - nv, _MirrorPower); }
vec4 mirrored(vec3 lit, float alpha, vec3 n, vec3 v, float smoo, float mirror, vec3 gd, vec3 tint)
{
    float share = mirrorShare(saturate(dot(n, v))) * mirror, r = 1 - smoo; vec3 m = refl(reflect(-v, n), r * (1.7 - 0.7 * r) * _IwSkyMirror.z) * (_IwSkyMirror.x * saturate(dot(gd, LUMA) / max(_IwSkyMirror.y, 1e-3))) * tint;
    return vec4(lit * (1 - share * 0.5) + m * share, 1 - (1 - alpha) * (1 - share));
}
// IwRoomLamps.cginc: the lamps of the café in polished things
uniform float _IwLampCount; uniform vec4 _IwLampFrame, _IwLampPos[40], _IwLampAxis[40], _IwLampColor[40], _IwLampBox[40];
vec3 RoomLamps(vec3 p, vec3 n, vec3 v, float smoo)
{
    vec2 q = p.xz - _IwLampFrame.xy; q = vec2(q.x * _IwLampFrame.z + q.y * _IwLampFrame.w, q.x * _IwLampFrame.w - q.y * _IwLampFrame.z); float rough = max(1 - smoo, 0.05); rough *= rough; vec3 nx = dFdx(n), ny = dFdy(n);
    float a2 = min(rough * rough + min(0.5 * (dot(nx, nx) + dot(ny, ny)), 0.12), 1); vec3 r = reflect(-v, n), sum = vec3(0);
    for (int i = 0; i < int(_IwLampCount); i++)
    {
        vec4 box = _IwLampBox[i]; if (q.x < box.x || q.y < box.y || q.x > box.z || q.y > box.w) continue; vec3 l = _IwLampPos[i].xyz - p, tube = _IwLampAxis[i].xyz; float radius = _IwLampPos[i].w, tt = dot(tube, tube), up = dot(r, tube);
        l += tube * clamp((dot(r, l) * up - dot(l, tube)) / max(tt - up * up, 1e-4), -1, 1); vec3 off = dot(l, r) * r - l, c = l + off * saturate(radius * inversesqrt(max(dot(off, off), 1e-8))); float d2 = max(dot(c, c), 1e-4); c *= inversesqrt(d2); float nl = dot(n, c); if (nl <= 0) continue;
        float nh = saturate(dot(n, normalize(c + v))), lobe = a2 / (nh * nh * (a2 - 1) + 1), size = radius * inversesqrt(radius * radius + 4 * a2 * d2); size = tt > 0 ? sqrt(size) : size; float can = _IwLampAxis[i].w; can = can < -0.5 ? 1 : saturate((c.y - can) / (1.02 - can) * 4);
        vec3 one = _IwLampColor[i].rgb * (lobe * size * can * saturate(nl * 12)); sum += one * one;
    }
    return min(sqrt(sum), 6) * saturate((smoo - 0.3) * 3.5);
}
vec3 emission() { return texture(_EmissionMap, uv).rgb * _EmissionColor; }
//== clay
void main()
{
#ifdef CUTOUT
    if (texture(_MainTex, uv).a < _Cutoff) discard;
#endif
    vec3 n = normalize(vn), v = normalize(-rel); if (dot(n, v) < 0) n = -n; Light l = fetchLight(n); vec3 gd = baked(l, n, n);
    frag = vec4(vec3(0.62) * 0.779 * (gd + sunCol * l.sun * saturate(dot(n, sunDir))), 1);
}
//== texel
// texels per metre of the albedo picture as Unity imports it (red under 100, yellow 200, green 400, blue 800 and more), a line every metre of the world
uniform vec2 texSize; uniform float mode;
vec3 heat(float d) { float x = clamp(log2(d / 50) / 5, 0, 1); return clamp(vec3(1.9 - 3.6 * x, x < 0.35 ? x * 3.2 : 2.4 - 2.6 * x, 3.4 * x - 1.9), 0.05, 1); }
void main()
{
#ifdef CUTOUT
    if (texture(_MainTex, uv).a < _Cutoff) discard;
#endif
    vec3 ng = normalize(vn), T, B; frame(T, B); Light l = fetchLight(ng); float du = texSize.x / max(length(T), 1e-5), dv = texSize.y / max(length(B), 1e-5), d = sqrt(du * dv); vec3 c = texSize.x < 9 ? vec3(0.35) : heat(d);
    if (mode > 0.5 && texSize.x > 9) { vec2 k = floor(uv * texSize / 64); c *= mod(k.x + k.y, 2) < 0.5 ? 1.0 : 0.6; }
    vec3 g = abs(fract(wp + 0.5) - 0.5) / fwidth(rel + 1e-4); g += 9 * step(0.7, abs(ng)); c = mix(vec3(0.05), c, smoothstep(0.0, 1.2, min(g.x, min(g.y, g.z)))); frag = vec4(c * (0.55 + 0.45 * saturate(dot(ng, normalize(-rel)))), 1);
}
//== wire
out vec4 frag; void main() { frag = vec4(0.05, 0.07, 0.10, 1); }
//== skyvertex
out vec2 ndc; void main() { vec2 p = vec2(gl_VertexID == 1 ? 3 : -1, gl_VertexID == 2 ? 3 : -1); ndc = p; gl_Position = vec4(p, 0.9999999, 1); }
//== sky
in vec2 ndc; out vec4 frag; uniform vec3 F, R, U; uniform vec2 ext; uniform sampler2D skyTex; uniform float exposure;
void main() { vec3 d = normalize(F + R * (ndc.x * ext.x) + U * (ndc.y * ext.y)); frag = vec4(textureLod(skyTex, vec2(atan(d.x, d.z) / 6.2831853 + 0.5, asin(clamp(d.y, -1, 1)) / 3.14159265 + 0.5), 0).rgb * exposure, 1); }
//== quad
void main() { vec2 p = vec2(gl_VertexID == 1 ? 3 : -1, gl_VertexID == 2 ? 3 : -1); gl_Position = vec4(p, 0, 1); }
//== ao
// Scalable Ambient Obscurance of PPv2 (ScalableAO.hlsl): intensity 0.47, radius 0.25, 10 samples (Medium)
out vec4 frag; uniform sampler2D hiP, hiN; uniform mat4 VP; uniform vec3 eye;
float ign(vec2 p) { return fract(52.9829189 * fract(0.06711056 * p.x + 0.00583715 * p.y)); }
void main()
{
    ivec2 c = ivec2(gl_FragCoord.xy), S = textureSize(hiP, 0); vec4 P = texelFetch(hiP, c, 0); if (P.w <= 0) { frag = vec4(0); return; } vec3 n = texelFetch(hiN, c, 0).xyz; if (dot(n, eye - P.xyz) < 0) n = -n; float depth = distance(P.xyz, eye), g = ign(vec2(c & 3) * 7 + 1), a = 0;
    for (int s = 0; s < 10; s++)
    {
        float u = fract(g + s * 0.618034) * 2 - 1, th = 6.2831853 * fract(g * 7.13 + s * 0.754878); vec3 v = vec3(cos(th) * sqrt(1 - u * u), sin(th) * sqrt(1 - u * u), u) * (0.25 * sqrt((s + 1) / 10.0)); if (dot(v, n) < 0) v = -v;
        vec4 q = VP * vec4(P.xyz + v, 1); ivec2 k = ivec2((q.xy / q.w * 0.5 + 0.5) * vec2(S)); if (q.w <= 0 || any(lessThan(k, ivec2(0))) || any(greaterThanEqual(k, S))) continue; vec4 Q = texelFetch(hiP, k, 0); if (Q.w <= 0) continue;
        vec3 w = Q.xyz - P.xyz; a += max(dot(w, n) - 0.002 * depth, 0) / (dot(w, w) + 1e-4);
    }
    frag = vec4(pow(clamp(a * 0.25 * 0.47 / 10, 0, 1), 0.6));
}
//== aomix
// + 0.12: the stack works at half size (quality Medium) and is stretched to the picture, so a face one pixel wide takes most of its value from its neighbours
out vec4 frag; uniform sampler2D aoT, hiP, hiN;
void main()
{
    ivec2 c = ivec2(gl_FragCoord.xy), S = textureSize(hiP, 0) - 1; vec4 P = texelFetch(hiP, c, 0); if (P.w <= 0) { frag = vec4(1); return; } vec3 n = texelFetch(hiN, c, 0).xyz; float a = 0, ws = 0;
    for (int j = -2; j < 2; j++) for (int i = -2; i < 2; i++) { ivec2 k = clamp(c + ivec2(i, j), ivec2(0), S); vec4 Q = texelFetch(hiP, k, 0); if (Q.w <= 0) continue; float w = max(0.0, 1 - abs(dot(Q.xyz - P.xyz, n)) / 0.06) * step(0.8, dot(texelFetch(hiN, k, 0).xyz, n)) + 0.12; a += w * texelFetch(aoT, k, 0).r; ws += w; }
    frag = vec4(vec3(1 - a / ws), 1);
}
