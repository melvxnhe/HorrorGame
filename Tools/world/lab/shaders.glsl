// shaders.glsl - the game's shaders for the house lab, ported line by line from Assets/Iwatsuki/Shaders (names and numbers as there) and from Unity's Standard
// (UnityStandardBRDF.cginc, BRDF1, Gamma colour space). Parts between "//== name" lines are put together by gl.py. When a shader changes, change its port here.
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
vec3 emission() { return texture(_EmissionMap, uv).rgb * _EmissionColor; }
//== standard
void main()
{
    vec4 c = texture(_MainTex, uv) * _Color;
#ifdef CUTOUT
    if (c.a < _Cutoff) discard;
#endif
    vec3 ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng); float metal = _Metallic, smoo = _Glossiness;
#ifdef METALMAP
    vec4 g = texture(_MetallicGlossMap, uv); metal = g.r; smoo = g.a * _Glossiness;
#endif
#ifdef PREMUL       // Standard, Transparent
    float omr = DIEL.a * (1 - metal), a = c.a; vec3 gd = baked(l, n, ng);
    vec3 o = brdf1(c.rgb * omr * a, mix(DIEL.rgb, c.rgb, metal), omr, smoo, n, v, sunDir, sunCol * l.sun, gd, probe(n, v, smoo)); frag = vec4(o + emission(), 1 - omr + a * omr);
#else
    frag = vec4(standard(c.rgb, metal, smoo, n, v, l, baked(l, n, ng)) + emission(), c.a);
#endif
}
//== town
// IwTown.shader
uniform vec4 _DustColor, _MossColor, _FadeColor, _TownRect; uniform float _Tone, _Mottle, _Dust, _Moss, _Crack, _Fade, _Gloss, _SkySheen, _Streak, _SplashHeight;
float lobe(vec3 n, vec3 l, vec3 v, float r) { vec3 h = normalize(l + v); float nh = saturate(dot(n, h)); return r / (max(0.32, saturate(dot(l, h))) * (1.5 + r) * (nh * nh * (r * r - 1) + 1.00001)); }
void main()
{
    vec4 c = texture(_MainTex, uv) * _Color;
#ifdef CUTOUT
    if (c.a < _Cutoff) discard;
#endif
    vec3 ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng); float gloss = _Glossiness;
#ifdef WALL
    vec2 flat2 = ng.xz / max(length(ng.xz), 0.001); float along = dot(wp.xz, vec2(-flat2.y, flat2.x)), upright = saturate(1.6 - 2.0 * abs(ng.y)); vec2 pm = (wp.xz - flat2 * 0.35 - _TownRect.xy) / _TownRect.zw;
    vec2 q = vec2(along, wp.y); vec4 plot = texture(_TownMap, clamp(pm, 0.0, 1.0)), a = texture(_TownNoise, q * 0.31); float cloud = texture(_TownNoise, q * 0.071 + plot.ga).r, run = texture(_TownNoise, q * vec2(0.16, 0.115) + vec2(plot.r * 7.0, plot.a)).b;
    c.rgb *= (1 + _Tone * (plot.r * 2 - 1)) * (1 + _Mottle * (0.6 * a.r + 0.8 * cloud - 0.7)) * (1 - _Streak * plot.a * upright * (run - 0.14));
    float high = wp.y / _SplashHeight, splash = saturate(1 - high / (0.35 + 1.1 * a.r)); splash = splash * splash * (0.55 + 0.9 * a.g) * upright * (0.35 + 0.65 * plot.g);
    c.rgb *= mix(vec3(1), _DustColor.rgb * 0.95, saturate(splash * _Dust * 1.05));
    float damp = saturate(dot(vec4(plot.b, a.rg, cloud), vec4(1.7, 0.68, 0.85, 2.89)) - 3.145 - min(high * 1.889, 2.295)) * upright; c.rgb = mix(c.rgb, _MossColor.rgb * (0.75 + 0.5 * a.g), damp * _Moss);
    frag = vec4(standard(min(c.rgb, 0.92), _Metallic, gloss, n, v, l, baked(l, n, ng)) + emission(), 1);
#else
    vec2 zw = wp.xz * 0.37; vec4 w = texture(_TownMap, clamp((wp.xz - _TownRect.xy) / _TownRect.zw, 0.0, 1.0)); vec3 m = texture(_TownNoise, zw.yx * (0.059 / 0.37) + 0.37).rgb; vec4 a = texture(_TownNoise, zw); m.gb = a.rg; float tone = w.r * 2 - 1;
    c.rgb *= max(1 + _Tone * tone, 0.3) * (1 + _Mottle * (dot(m, vec3(0.8, 0.7, 0.3)) - 0.9));
#ifdef ASPHALT
    c.rgb *= 1 - _Crack * saturate(a.a * 1.6 * saturate(w.r * 6.0 - 2.95 + m.r * 0.6));
#endif
#ifdef PAINT
    float gone = saturate(dot(vec3(m.rg, w.a), vec3(0.35, 0.35, 0.9)) + _Fade - 1.0);
#ifdef CUTOUT
    float hold = c.a * 2 - 1;
#else
    float hold = c.a;
#endif
    gone = saturate(gone + (4 - 8 * hold) * gone * (1 - gone)); c.rgb = mix(c.rgb, _FadeColor.rgb * max(1 + 1.6 * tone, 0.3), gone);
#endif
    float moss = saturate(dot(vec3(w.b, m.gb), vec3(3.25, 1.04, 1.56)) - 2.236) * _Moss; c.rgb = mix(c.rgb, _MossColor.rgb * (0.65 + 0.7 * m.b), moss);
    float dust = saturate(dot(vec3(w.g, m.gb), vec3(3.78, 0.98, 1.82)) - 2.66) * _Dust; c.rgb = mix(c.rgb, _DustColor.rgb * (dot(m.rb, vec2(0.14, 0.42)) + 0.72), dust);
#ifdef ASPHALT
    gloss += _Gloss * w.a * (0.6 + 0.9 * c.a);
#else
    gloss += _Gloss * w.a;
#endif
    gloss = saturate(gloss - 0.08 * dust);
    vec3 d = rel; d.y = abs(d.y) + 0.06 * length(d.xz); vec3 Sky = refl(d, 0.62 * _IwSkyMirror.z) * (_IwSkyMirror.x * _SkySheen / max(_IwSkyMirror.y, 1e-3));
#if defined(ASPHALT) || defined(PAINT)
    Sky *= 0.06 + 0.50 * gloss;
#else
    Sky *= 0.03 + 0.24 * gloss;
#endif
    vec3 alb = min(c.rgb, 0.92), diff = alb * DIEL.a, gd = baked(l, n, ng); float nv = 1 - saturate(dot(n, v)), rough = 1 - gloss, graze = nv * nv; graze *= graze;
    vec3 gs = Sky * (graze * min(gd.g, _IwSkyMirror.y)); float dl = length(l.dir); vec3 to = l.dir / max(dl, 1e-3); float directed = saturate(dot(n, l.dir) / max(0.5 + 0.5 * dot(ng, l.dir), 1e-2));
    gs += gd * (0.166 * directed * lobe(n, to, v, rough * rough)); gd *= 1 - 0.24 * directed;
    if (reflProbe > 0) gs += probe(n, v, gloss) * ((1 - 0.28 * rough * rough * rough) * mix(DIEL.r, saturate(gloss + 0.22), graze));
    float r = rough; vec3 s = (diff + DIEL.r * lobe(n, sunDir, v, r * r)) * sunCol * l.sun * saturate(dot(n, sunDir)); frag = vec4(s + gd * diff + gs + emission(), 1);
#endif
}
//== window
// IwWindow.shader (IW_ROOM, IW_SHOP, IW_HALL) and LightingIwMirror
uniform vec4 _Panes, _ShopPic; uniform float _Tilt, _RoomGain, _Within, _Across;
float Wave(vec3 c, vec3 k, float ph) { return 0.5 + 0.5 * sin(dot(c, k) + ph); }
vec3 Curtain(float x, float y, float hue, float folds)
{
    float f = 0.72 + 0.28 * sin(x * folds + 0.5 * sin(y * 3.1)); f *= f; vec3 cloth = mix(vec3(1.0, 0.82, 0.60), vec3(0.80, 0.92, 0.66), smoothstep(0.62, 0.8, hue)); cloth = mix(cloth, vec3(1.0, 0.68, 0.58), smoothstep(0.86, 0.95, hue));
    return cloth * f * (0.62 + 0.30 * saturate(y));
}
vec3 sgn(vec3 d) { return vec3(d.x < 0 ? -1 : 1, d.y < 0 ? -1 : 1, d.z < 0 ? -1 : 1); }
vec3 Room(vec3 o, vec3 d, vec3 R, vec3 L, float h1, float h2)
{
    vec3 inv = 1 / (abs(d) + 1e-4) * sgn(d), t3 = (vec3(d.x > 0 ? R.x : 0, d.y > 0 ? R.y : 0, d.z > 0 ? R.z : 0) - o) * inv; float t = min(t3.x, min(t3.y, t3.z)); vec3 p = o + d * t, alb = vec3(0.78, 0.74, 0.66), n; float amb = 0.24;
    if (t == t3.z)
    {
        n = vec3(0, 0, -1); float dx = p.x - R.x * (0.12 + 0.5 * h1), door = step(abs(dx - 0.4), 0.4) * step(p.y, 1.95); alb = mix(alb, vec3(0.42, 0.29, 0.18) * (abs(dx - 0.4) > 0.36 ? 1.35 : 1.0), door * step(0.35, h2));
        float cx = p.x - R.x * (0.95 - 0.45 * h1), cup = step(abs(cx), 0.62) * step(p.y, 0.85 + 0.9 * step(0.6, h1)); alb = mix(alb, vec3(0.30, 0.23, 0.17) * (fract(p.y * 2.2) < 0.06 ? 0.5 : 1.0), cup);
    }
    else if (t == t3.y)
    {
        if (d.y > 0) { float r = length(p.xz - L.xz); return vec3(0.60, 0.57, 0.52) * (0.45 + 0.9 * exp(-r * 2.2)) + vec3(1.5, 1.42, 1.25) * (1 - smoothstep(0.24, 0.29, r)); }
        n = vec3(0, 1, 0); alb = vec3(0.44, 0.33, 0.21) * (0.85 + 0.15 * step(0.05, fract(p.x * 1.1)));
    }
    else { n = vec3(d.x > 0 ? -1 : 1, 0, 0); alb *= 0.92; }
    vec3 v = L - p; float q = dot(v, v); return alb * (amb + 2.1 * saturate(dot(n, v) / sqrt(q)) / (0.8 + q));
}
vec3 Goods(vec2 cell, float x, float y, vec2 gx, vec2 gy)
{
    vec2 k = vec2(_ShopPic.y / 1.15, _ShopPic.w) / _Panes.zw, u = (cell + vec2(_ShopPic.x + _ShopPic.y * fract(x / 1.15), _ShopPic.z + _ShopPic.w * saturate(y))) / _Panes.zw; vec3 g = textureGrad(_EmissionMap, u, gx * k, gy * k).rgb; return g * (0.3 + 0.8 * g);
}
#ifdef HALL
float Hall01(float n) { return fract(sin(n * 12.9898 + 4.1) * 437.585); }
float HallLamp(float bay, float row) { return step(0.58 * _IwSkyMirror.w, Hall01(bay * 1.7 + row * 5.3 + 2)); }
vec3 HallFar(vec3 h, float ax, float y, float amb)
{
    float bay = floor(ax / 3), x = ax - bay * 3 - 1.5, q = Hall01(bay + 71), e = abs(x), lum = amb * (0.7 + 0.3 * HallLamp(bay, 1));
    if (q < 0.16 && e < 1.42 && y < 2.5) h = (y < 1.0 ? vec3(0.30, 0.21, 0.14) * (fract(x * 2.2) < 0.06 ? 0.75 : 1.0) : y < 1.06 ? vec3(0.62, 0.56, 0.47) : vec3(0.36, 0.36, 0.34) * (0.72 + 0.28 * fract(y * 9))) * (0.62 * lum);
    else if (q >= 0.16 && q < 0.40 && e < 0.52 && y < 1.62 && y > 0.12)
    {
        vec2 k = floor(vec2(x * 4.8, y * 2.6)), r = vec2(x * 4.8, y * 2.6) - k; float c = Hall01(k.x * 5 + k.y * 3 + bay); bool leaf = abs(r.x - 0.5) < 0.42 && r.y < 0.74 && c > 0.15;
        h = (leaf ? vec3(0.35 + 0.45 * c, 0.42 + 0.3 * fract(c * 5), 0.30 + 0.45 * fract(c * 9)) : vec3(0.16, 0.15, 0.14)) * (0.5 * lum);
    }
    else if (q >= 0.40 && q < 0.52 && e < 0.46 && y < 1.72)
    {
        float v = y - 0.90, w = v < 0.10 ? 0.34 - v * 0.5 : v < 0.30 ? 0.27 - 0.35 * v : 0.36 - 0.68 * v; bool lord = Hall01(bay + 90) > 0.5; h = vec3(0.44, 0.33, 0.17) * (0.45 + 0.55 * saturate(v * 1.5));
        if (v < 0.46 && e < w) { bool gold = (e < 0.10 - v * 0.16 && v < 0.36) || (v > 0.24 && abs(e - (0.44 - v) * 0.30) < 0.012); h = gold ? vec3(0.46, 0.36, 0.20) : (lord ? vec3(0.06, 0.07, 0.10) : vec3(0.34, 0.05, 0.06)) * (fract(e * 9 + v * 4) < 0.22 ? 0.55 : 1.0); }
        vec2 hd = vec2(x * x, v - 0.505); if (hd.x * 1.15 + (v - 0.53) * (v - 0.53) < 0.0085 || (lord && e < 0.018 && v > 0.55 && v < 0.72)) h = vec3(0.03);
        if (hd.x * 1.3 + hd.y * hd.y < 0.0046 && v < 0.55 - hd.x * 3) h = vec3(0.74, 0.68, 0.60); if (e > 0.43 || v < 0 || abs(v - 0.79) < 0.03) h = vec3(0.10, 0.07, 0.05);
    }
    float d = abs(ax - floor(ax / 6 + 0.5) * 6); if (d < 0.26) h = vec3(0.60, 0.56, 0.50) * ((0.16 + 0.42 * sqrt(saturate(1 - d * d / 0.068))) * lum * (0.75 + 0.06 * y) * (y < 0.14 ? 0.35 : 1.0)); return h;
}
vec3 HallNear(vec3 h, float ax, float y, float amb)
{
    float bay = floor(ax / 3), x = ax - bay * 3 - 1.5, q = Hall01(bay + 11), w = Hall01(bay + 53), e = abs(x + 0.3), lum = amb * (0.65 + 0.35 * HallLamp(bay, 0));
    if (q < 0.62 && e < 1.05 && ((y > 0.36 && y < 0.47) || (y > 0.52 && y < 0.86 && abs(fract((x + 0.3) / 0.7 + 0.5) - 0.5) < 0.475) || (abs(e - 0.82) < 0.03 && y < 0.40))) h = (w > 0.5 ? vec3(0.16, 0.27, 0.26) : vec3(0.30, 0.17, 0.11)) * ((y > 0.83 || (y > 0.435 && y < 0.47) ? 1.28 : 0.56) * lum);
    if (q > 0.93 && y < 0.62 && abs(x + 0.5) < 0.03 + 0.17 * (1 - y / 0.62)) h = vec3(0.72, 0.56, 0.06) * (0.8 * lum);
    if (w > 0.78) { float p = abs(x - 1.1), t = (y - 1.02) / 0.66; if (y < 0.40 && p < 0.15 + 0.05 * y) h = vec3(0.24, 0.22, 0.20) * (0.6 * lum); if (y > 0.36 && p < 0.40 * sqrt(saturate(1 - t * t)) * (0.72 + 0.28 * sin(y * 41 + x * 23))) h = vec3(0.07, 0.15, 0.06) * ((0.55 + 0.9 * saturate(y - 0.6)) * lum); }
    return h;
}
#endif
void main()
{
    vec3 alb = texture(_MainTex, uv).rgb * _Color.rgb, flatEm = texture(_EmissionMap, uv).rgb, within = vec3(0), ng = normalize(vn), V = normalize(-rel); Light l = fetchLight(ng);
    vec2 ax = dFdx(uv), ay = dFdy(uv); vec3 T, B; frame(T, B); vec2 pane = floor(uv * _Panes.xy), pc = (pane + 0.5) / _Panes.xy; vec3 c = wp + T * (pc.x - uv.x) + B * (pc.y - uv.y);
    float near_ = saturate(2 - 40 * length(max(abs(ax), abs(ay)) * _Panes.xy)); vec2 hang = tan(radians(_Tilt)) * near_ * sin(vec2(dot(c, vec3(2.1, 5.3, 1.7)), dot(c, vec3(1.3, -3.7, 2.9))));
    float lt = length(T), lb = length(B); vec3 t1 = T / max(lt, 1e-5), b1 = B / max(lb, 1e-5), n1 = normalize(cross(t1, b1)), v = normalize(rel); if (dot(v, n1) < 0) n1 = -n1; vec3 d = vec3(dot(v, t1), dot(v, b1), max(dot(v, n1), 0.02));
    vec3 n2 = normalize(-n1 + t1 * hang.x + b1 * hang.y), r = reflect(v, n2), opp = wp + r * (_Across / max(-dot(r, n1), 0.08)); vec2 hs = opp.xz / 8.7, hk = floor(hs); float h = fract(sin(dot(hk, vec2(12.9898, 78.233))) * 437.585);
    float roof = 4.6 + 4.4 * h + (fract(h * 7.3) > 0.45 ? 1.7 * (1 - abs(2 * (hs.x - hk.x) - 1)) : 0.0), open = smoothstep(-0.03 * _Across, 0.03 * _Across, opp.y - roof), share = mix(0.55, 1.15, Wave(c, vec3(2.3, 4.1, 1.9), 1.3)) + 0.9 * smoothstep(0.93, 0.97, Wave(c, vec3(-1.1, 2.9, 3.3), 0.4));
    float Mirror = min(share * mix(0.4, 1.0, open), 1 / max(mirrorShare(saturate(-dot(v, n2))), 0.01));
#if !defined(ROOM) && !defined(SHOP) && !defined(HALL)
    if (_Within > 0)
    {
        alb = min(alb * mix(0.8, 1.9, smoothstep(0.16, 0.42, dot(alb, vec3(0.333)))), vec3(0.7)); vec2 wc = (floor(uv * _Panes.zw) + 0.5) / _Panes.zw - uv; vec3 cw = wp + T * wc.x + B * wc.y;
        float some = smoothstep(0.90, 0.96, Wave(cw, vec3(1.7, 0.9, -1.3), 2.2)) * saturate(3 - 20 * _IwSkyMirror.y); vec2 q = fract(uv * _Panes.zw) - vec2(0.5 + 0.35 * sin(dot(cw, vec3(0.7, 1.9, 1.1))), 0.55); within = alb * vec3(1.0, 0.74, 0.44) * (_Within * some * (0.35 + 0.9 * exp(-5 * dot(q, q))));
    }
#endif
#ifdef ROOM
    vec2 cell = floor(uv * 4), q = uv * 4 - cell, S = vec2(lt, lb) * 0.25;
    if (cell.y - 4 * floor(cell.y / 4) > 1.5)
    {
        cell.y -= 4 * floor(cell.y / 4); cell.x -= 4 * floor(cell.x / 4);
        vec2 wc = (floor(uv * 4) + 0.5) * 0.25 - uv; c = wp + T * wc.x + B * wc.y; float h1 = Wave(c, vec3(0.61, 0.83, 0.47), cell.x * 2.1), h2 = Wave(c, vec3(-0.37, 1.31, 0.71), cell.x + cell.y * 3.0), h3 = Wave(c, vec3(0.53, -0.67, 0.29), cell.y);
        vec4 mc = vec4(cell * 0.25 + 0.0625, cell * 0.25 + 0.1875); float ml = log2(max(float(textureSize(_EmissionMap, 0).x), 16)) - 4;
        vec3 mean = 0.25 * (textureLod(_EmissionMap, mc.xy, ml).rgb + textureLod(_EmissionMap, mc.zy, ml).rgb + textureLod(_EmissionMap, mc.xw, ml).rgb + textureLod(_EmissionMap, mc.zw, ml).rgb);
        float sill = S.y > 1.55 ? 0.05 : 0.95; vec3 R = vec3(S.x + 0.7 + 1.1 * h1, max(2.45, sill + S.y + 0.2), 2.4 + 1.3 * h2), org = vec3(q.x * S.x + (R.x - S.x) * (0.2 + 0.6 * h2), q.y * S.y + sill, 0), room = Room(org, d, R, vec3(R.x * 0.5, R.y - 0.09, R.z * 0.52), h1, h2);
        vec2 k = q + d.xy / d.z * 0.09 / max(S, vec2(0.05)); bool drawn = cell.y > 2.5 && cell.x < 0.5; float wl = drawn ? 0.42 + 0.1 * h1 : 0.10 + 0.16 * h1, wr = drawn ? 0.40 + 0.1 * h3 : 0.08 + 0.18 * h3;
        float cover = saturate(max(1 - smoothstep(wl - 0.012, wl + 0.012, k.x), smoothstep(1 - wr - 0.012, 1 - wr + 0.012, k.x))), lace = cell.y > 2.5 ? 0.0 : (0.42 + 0.25 * h2) * (0.86 + 0.14 * sin(k.x * S.x * 90)); vec3 cur = Curtain(k.x * S.x, k.y, fract(h1 * 1.7 + h3), 42);
        room = mix(room, vec3(0.60, 0.56, 0.50) * (0.7 + 0.3 * k.y), lace * (1 - cover)); room = mix(room, cur, cover * 0.94); float far = saturate((max(length(dFdx(q * S)), length(dFdy(q * S))) - 0.07) * 12);
        vec2 g = q + d.xy / d.z * 0.06 / max(S, vec2(0.05)); g.x *= S.x / (sill < 0.5 ? 1.7 : 1.6); float ph = fract(dot(c, vec3(0.91, 0.37, 0.83)) + cell.x * 0.37) * (sill < 0.5 ? 4 : 12), pk = floor(ph) + (sill < 0.5 ? 12 : 0);
        float fl = fract(dot(c, vec3(0.67, 0.23, 0.49))), pf = min(min(fract(ph), 1 - fract(ph)), 4 * min(abs(fl - 0.5), min(fl, 1 - fl))); vec2 fc = (c.xz + vec2(0, 2)) / 11; vec3 cf = vec3((fract(fc.x) - 0.5) * 11, (fract(fc.y) - 0.5) * 11, c.y - (fract(dot(floor(fc), vec2(0.38, 0.62))) < 0.5 ? 2.0 : 4.7)); float cd = 1.6 - length(cf);
        if (sill > 0.5) { pk = cd > 0 ? 3 : pk == 3 ? 0 : pk; pf = cd > 0 ? cd : min(pf, -cd); }
        float inside = step(g.x, 0.99) * step(0.01, g.x); g.x = fl < 0.5 ? g.x : 1 - g.x; vec2 tc = vec2(mod(pk, 4), 3 - floor(pk * 0.25)); float thing = 1 - textureGrad(_MainTex, (tc + clamp(g, 0.012, 0.988)) * 0.25, dFdx(uv), dFdy(uv)).a;
        thing *= step(0.8, S.y) * inside * saturate(pf * 20); room *= 1 - 0.86 * thing; float pane01 = saturate(max(flatEm.r, flatEm.g) * 30); alb *= mix(1.0, 0.12, pane01 * (1 - far)); flatEm = mix(room * mean * (1.75 * _RoomGain * pane01), flatEm, far);
    }
#endif
#ifdef SHOP
    vec2 cell = floor(uv * _Panes.zw), q = uv * _Panes.zw - cell, S = vec2(lt, lb) / _Panes.zw;
    if (S.y > 1.2)
    {
        vec3 org = vec3(q.x * S.x, q.y * S.y + 0.25, 0); float H = max(2.6, S.y + 0.35), D = 3.4, tz = D / d.z, ty = ((d.y > 0 ? H : 0.0) - org.y) / (abs(d.y) < 1e-3 ? 1e-3 : d.y), t = min(tz, ty); vec3 p = org + d * t, g = org + d * (1.5 / d.z), h; vec2 dx = dFdx(q * S), dy = dFdy(q * S); dx.y /= 2; dy.y /= 2;
        float ux = abs(fract(p.x / S.x) - 0.5) * S.x; if (t == tz) h = p.y < 2.05 ? Goods(cell, p.x, p.y / 2.05, dx, dy) * (0.74 + 0.18 * p.y) : vec3(0.62, 0.61, 0.58);
        else if (d.y > 0) h = vec3(0.56, 0.56, 0.54) * (0.8 + 0.7 * exp(-ux * 3)) + vec3(1.1, 1.1, 1.05) * step(ux, 0.075) * step(fract(p.z / 1.35), 0.88); else h = vec3(0.40, 0.38, 0.35) * (0.75 + 0.5 * exp(-ux * 2.5));
        bool shelf = abs(fract(g.x / S.x) - 0.5) < 0.36 && g.y < 1.28 && g.y > 0 && t > 1.5 / d.z; if (shelf) h = g.y > 1.22 ? vec3(0.5, 0.5, 0.48) : Goods(cell, g.x + 0.6, g.y / 1.9, dx, dy) * (0.50 + 0.22 * g.y);
        float pane01 = saturate(max(flatEm.r, flatEm.g) * 30), far = saturate((max(length(dFdx(q * S)), length(dFdy(q * S))) - 0.08) * 12); alb *= mix(1.0, 0.12, pane01 * (1 - far)); flatEm = mix(h * (_RoomGain * pane01), flatEm, far);
    }
#endif
#ifdef HALL
    {
        vec2 m = uv * (round(vec2(lt, lb) * 2) * 0.5); vec3 R = vec3(1e4, 4.3, 6.5); float y = m.y - floor(m.y / R.y) * R.y; vec3 inv = 1 / (abs(d) + 1e-4) * sgn(d); float ty = ((d.y > 0 ? R.y : 0.0) - y) * inv.y, tz = R.z * inv.z, t = min(ty, tz); vec3 p = vec3(m.x, y, 0) + d * t, h;
        vec2 g = vec2(fract(p.x / 3) * 3 - 1.5, fract(p.z / 2.1) * 2.1 - 1.05); float amb = 1 - 0.42 * _IwSkyMirror.w, on = HallLamp(floor(p.x / 3), floor(min(p.z, 6.2) / 2.1));
        if (t == tz)
        {
            float k = floor(p.x / 6), r = Hall01(k), s = Hall01(k + 37), bx = p.x - k * 6, dx = bx - 0.7 - 1.2 * s, wx = bx - 3.6 - 1.3 * r; vec3 a = p.y < 0.92 ? vec3(0.50, 0.43, 0.35) : p.y < 0.98 ? vec3(0.30, 0.25, 0.20) : vec3(0.72, 0.67, 0.58);
            if (r > 0.42 && abs(dx) < 0.92 && p.y < 2.12) a = abs(abs(dx) - 0.46) < 0.44 ? vec3(0.30, 0.22, 0.16) : vec3(0.12, 0.10, 0.09);
            if (s > 0.3 && abs(wx) < 0.45 + 0.5 * s && abs(p.y - 1.62) < 0.34 + 0.2 * r) { vec2 c1 = floor(vec2(wx * 3.1, p.y * 2.4)), c2 = vec2(wx * 3.1, p.y * 2.4) - c1 - 0.5; float n = Hall01(c1.x + 7 * c1.y + k * 3); a = n > 0.45 && abs(c2.x) < 0.36 && abs(c2.y) < 0.38 ? vec3(0.80, 0.77, 0.68) * (0.6 + 0.5 * n) : vec3(0.26, 0.33, 0.29); }
            h = a * (amb * (0.34 + 0.16 * p.y / R.y) + 0.16 * on * exp(-g.x * g.x * 1.5) * saturate(p.y / R.y * 2 - 1)); if (r > 0.7 && abs(dx) < 0.24 && abs(p.y - 2.42) < 0.095) h = abs(dx + 0.1) < 0.05 && abs(p.y - 2.42) < 0.06 ? vec3(0.75, 0.95, 0.80) : vec3(0.05, 0.62, 0.30);
        }
        else if (d.y > 0) h = vec3(0.42, 0.40, 0.36) * (0.55 * amb + 0.5 * on * exp(-dot(g, g) * 2.5)) + mix(vec3(0.10, 0.10, 0.09), vec3(1.7, 1.55, 1.3), on) * (1 - smoothstep(0.12, 0.17, length(g)));
        else { float k = floor(p.x / 3); h = vec3(0.34, 0.30, 0.25) * (0.30 * amb + 0.55 * on * exp(-dot(g, g) * 1.6)) * (1 - 0.55 * step(Hall01(k + 11), 0.62) * saturate(1.25 - abs(p.x - k * 3 - 1.2)) * saturate(1.5 - abs(p.z - 1.9) * 3)); }
        h *= exp(-t * 0.02); vec3 q2 = vec3(m.x, y, 0) + d * (3.5 / d.z), q1 = vec3(m.x, y, 0) + d * (1.9 / d.z); if (q2.y > 0 && q2.y < R.y) h = HallFar(h, q2.x, q2.y, amb); if (q1.y > 0 && q1.y < 1.72) h = HallNear(h, q1.x, q1.y, amb);
        float far = saturate((max(length(dFdx(m)), length(dFdy(m))) - 0.10) * 8), frame_ = step(min(fract(uv.x * 2), 1 - fract(uv.x * 2)), 0.012); alb *= mix(0.25, 1.0, frame_); flatEm = mix(h * _RoomGain, vec3(0.32, 0.30, 0.26) * (_RoomGain * amb), far) * (1 - frame_);
    }
#endif
    vec3 gd = baked(l, n2, ng); frag = mirrored(standard(alb, _Metallic, _Glossiness, n2, V, l, gd), 1, n2, V, _Glossiness, Mirror, gd, vec3(1)); frag.rgb += flatEm * _EmissionColor + within;
}
//== rim
// IwWindowRim.shader
uniform float _Strength, _Night; uniform vec2 wallTiling;
void main()
{
    float on = _Night > 0.5 ? step(vc.a, 0.75) : step(0.25, vc.a); vec3 light = vc.rgb * _EmissionColor * (_Strength * saturate((70 - length(rel)) / 25)) * on;
    float r = saturate(length(uv)), k = 1 - r, m = 0.55 * k * k * exp(-1.2 * r) + 0.45 * (1 - r * r) * (1 - r * r); frag = vec4(texture(_MainTex, uv1 * wallTiling).rgb * light * m, 1);
}
//== shoproom
// IwShopRoom.shader: its own light, plus the sun at run time
uniform float _Light; uniform vec4 _LampLeft;
void main() { vec4 a = texture(_MainTex, uv) * _Color; vec3 n = normalize(vn), v = normalize(-rel); Light l = fetchLight(n); frag = vec4(standard(a.rgb, _Metallic, _Glossiness, n, v, l, vec3(0)) + a.rgb * (vc.rgb * _Light + vc.a * _LampLeft.rgb), 1); }
//== shoppane
// IwShopPane.shader (premultiplied)
void main()
{
    vec3 ng = normalize(vn), v = normalize(-rel); if (dot(ng, v) < 0) discard; Light l = fetchLight(ng); vec3 gd = baked(l, ng, ng); float omr = DIEL.a * (1 - _Metallic), a = _Color.a;
    vec3 c = brdf1(_Color.rgb * omr * a, mix(DIEL.rgb, _Color.rgb, _Metallic), omr, _Glossiness, ng, v, sunDir, sunCol * l.sun, gd, probe(ng, v, _Glossiness)); frag = mirrored(c, 1 - omr + a * omr, ng, v, _Glossiness, 1, gd, vec3(1));
}
//== paint
// IwPaint.shader and IwProp.shader (_Wear > 0), without the lines of the street lamps
uniform float _DirtHeight, _Dirt, _Wear, _Foot, _Dust, _Chip, _Rust, _Ao; uniform vec4 _DustColor, _ChipColor;
void main()
{
    vec3 c = texture(_MainTex, uv).rgb * _Color.rgb, ng = normalize(vn), n = bump(ng), v = normalize(-rel); Light l = fetchLight(ng); float metal = _Metallic, smoo = _Glossiness, mirror = 1, open = 1;
#ifdef PROP
    vec2 q = vec2(wp.x + wp.z * 0.83, wp.y); vec4 a = texture(_TownNoise, q * 0.83), b = texture(_TownNoise, vec2(q.x * 0.61 + 0.37, q.y * 0.27)); open = mix(1.0, vc.r, _Ao); float edge = 1 - vc.g, up = ng.y, level = saturate(up * 1.6 - 0.5), side = saturate(1.2 - 1.6 * abs(up));
    c *= 1 + _Wear * (0.7 * a.g + 0.5 * b.r - 0.62); c *= 1 - _Wear * 0.75 * side * saturate(b.b * 1.5 - 0.35);
    float rust = saturate((a.r * 0.6 + b.g * 0.6 + (1 - open) * 0.35 + edge * 0.35 - 1.15 + _Rust * 0.6) * 5) * step(0.001, _Rust), chip = saturate((edge + a.g * 0.9 - 1.7 + _Chip * 0.45) * 5) * saturate(edge * 3) * step(0.001, _Chip); c = mix(c, _ChipColor.rgb * (0.6 + 0.9 * a.r), max(rust, chip));
    float foot = saturate(1 - max(wp.y, 0) / (_Foot * (0.45 + 1.1 * a.r))); foot *= foot; float dirt = saturate(max(foot * 0.85, level * (0.18 + 0.6 * b.r)) + (1 - open) * 0.35) * _Dust; c = mix(c, _DustColor.rgb * (0.55 + 0.6 * a.g), dirt * 0.8);
    c = max(c * mix(1.0, open, 0.3), 0); float dull = saturate(max(max(rust, chip), dirt)); metal *= 1 - dull; smoo *= (1 - 0.7 * dull) * (0.8 + 0.3 * a.g); mirror = open * (1 - 0.85 * dull);
#else
    if (_Dirt > 0) { vec2 p = uv * vec2(4, 2) + dot(_Color.rgb, vec3(13, 7, 29)); float m = 0.5 + 0.25 * sin(p.x * 6.1 + 2 * sin(p.y * 5.3)) + 0.25 * sin(p.x * 15.7 + 1.7 * sin(p.x * 2.9 + p.y * 4)), t = 1 - max(wp.y, 0) / max(_DirtHeight, 0.01), d = _Dirt * saturate(1.6 * t - 0.6 * m * (1 - t)); c = mix(c, vec3(0.235, 0.21, 0.175), d); metal *= 1 - d; smoo = mix(smoo, 0.25, d); mirror = 1 - 0.85 * d; }
#endif
    vec3 gd = baked(l, n, ng) * open; frag = mirrored(standard(c, metal, saturate(smoo), n, v, l, gd), 1, n, v, saturate(smoo), mirror, gd,
#ifdef METAL
        c); 
#else
        vec3(1));
#endif
    frag.rgb += emission(); frag.a = 1;
}
//== foliage
// IwFoliage.shader; the light probes are the lamps' light on this side and, weaker, from behind
uniform vec4 _TransTint; uniform float _Trans, _Wrap, _Inside, _Variation;
void main()
{
    vec4 c = texture(_MainTex, uv) * _Color; if (c.a < _Cutoff) discard; float n1 = sin(wp.x * 0.23 + sin(wp.z * 0.11) * 2) + sin(wp.z * 0.29 + sin(wp.x * 0.13) * 2); vec3 tint = 1 + _Variation * vec3(0.11, 0.05, -0.10) * n1; tint *= mix(vec3(1.22, 1.02, 0.55), vec3(1), vc.b);
    vec3 alb = c.rgb * tint, n = normalize(vn), v = normalize(-rel); float open = vc.r, ao = mix(_Inside, 1.0, open); Light l = fetchLight(n);
    float nl = saturate((dot(n, sunDir) + _Wrap) / (1 + _Wrap)), th = saturate(dot(v, -normalize(sunDir + n * 0.3))); th *= th * _Trans * open;
    vec3 s = alb * sunCol * l.sun * (nl * ao + th * _TransTint.rgb) * 1.3; frag = vec4(s + alb * toGamma(l.lin * ao + l.lin * 0.5 * _TransTint.rgb * (_Trans * 0.5 * open)), 1);
}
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
