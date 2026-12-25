// Assets/Iwatsuki/Shaders/IwHouseWall.shader
//@ shader Iwatsuki/House Wall
//@ keyword _NORMALMAP RELIEF
//@ textures full
uniform sampler2D _Relief, _Grain, _Wave, _Wear, _Tones; uniform vec4 _Color2, _Joint, _SoilColor, _AlgaeColor, _Size, _Cell, _Line;
uniform float _CellTone, _CellTilt, _GrainScale, _GrainTone, _WaveScale, _Cloud, _ToneGain, _Pit, _PitShade, _Soil, _Runs, _Algae, _Cracks, _SplashHeight, _Rake;
vec4 tone(float number, float row) { return textureLod(_Tones, vec2((number + 0.5) / 128.0, 1.0 - (row + 0.5) / 8.0), 0); }
vec2 hash(vec2 p) { vec3 q = fract(p.xyx * vec3(0.1031, 0.1030, 0.0973)); q += dot(q, q.yzx + 33.33); return fract((q.xx + q.yz) * q.zy); }
// tex2Dgrad of the relief: the software renderer takes the slopes of an anisotropic read from the place itself, which jumps between two boards, so the taps along the longer side are set here
vec4 relief(vec2 p, vec2 a, vec2 b)
{
    vec2 s = vec2(textureSize(_Relief, 0)); float la = length(a * s), lb = length(b * s), hi = max(max(la, lb), 1e-3), lo = max(min(la, lb), hi / 8.0); vec2 d = la > lb ? a : b; int n = int(clamp(ceil(hi / max(lo, 1.0)), 1.0, 8.0)); vec4 o = vec4(0);
    for (int i = 0; i < n; i++) o += textureLod(_Relief, p + d * ((float(i) + 0.5) / float(n) - 0.5), log2(max(max(lo, hi / float(n)), 1.0)));
    return o / float(n);
}
void main()
{
    vec3 ng = normalize(vn), v = normalize(-rel); Light l = fetchLight(ng); vec2 m = uv, high = vec2(m.x, wp.y); float number = floor(vc.a * 255.0 + 0.5), strip = 0, piece = 1, gloss = _Glossiness, sun = 0, upright = saturate(1.6 - 2.0 * abs(ng.y));
    vec4 c0, c1, c2;
    if (number > 254.5) { c0 = vec4(_Color.rgb, 0.35); c1 = vec4(_Color2.rgb, 0.12); c2 = vec4(_Joint.rgb, 0.35); }
    else
    {
        strip = step(124.5, number); float column = number - 125.0 * strip; vec4 par = tone(column, 4);
        c0 = vec4(mix(tone(column, 0).rgb, tone(column, 3).rgb, strip), vc.r); c1 = vec4(mix(tone(column, 1).rgb, tone(column, 3).rgb, strip), vc.g); c2 = vec4(tone(column, 2).rgb, vc.b);
        gloss = saturate(mix(_Glossiness * par.r * 2.0, 0.22, strip)); sun = par.g * saturate(-0.8 * ng.z - 0.45 * ng.x + 0.25 * ng.y + 0.1); piece = par.b * 2.0;
    }
    float rain = c0.a, damp = c1.a, age = c2.a;

    vec2 at = m / _Cell.xy, wide = fwidth(at); float close = saturate(1.7 - 1.7 * max(wide.x, wide.y)), row = floor(at.y); at.x += row * _Cell.z;
    vec2 chance = hash(vec2(floor(at.x), row) + 17.0), pm = m; pm.x += floor(chance.y * 12.0) * _Cell.w;
    vec4 r = relief(pm / _Size.xy, dFdx(m) / _Size.xy, dFdy(m) / _Size.xy), g = texture(_Grain, m * 3.125), w = texture(_Wave, high * 0.1887), e = texture(_Wear, high * 0.2381); r = mix(r, vec4(0.5, 0.5, 0, 0.5), strip);
    vec2 per = max(_Line.xy, 1e-3), d = abs(fract(m / per + 0.5) - 0.5) * per, px = fwidth(m) * 0.5 + 1e-4, hw = max(_Line.zz, px), l2 = saturate((hw + px - d) / (2.0 * px)) * (_Line.zz / hw) * step(1e-3, _Line.xy); float joint = max(r.b, max(l2.x, l2.y) * _Line.w * (1 - strip));

    vec3 c = mix(c1.rgb, c0.rgb, saturate(0.5 + (r.a - 0.5) * _ToneGain + (w.a - 0.5) * _Cloud));
    c *= 1 + ((chance.x - 0.5) - step(0.94, chance.y) * 0.35) * _CellTone * piece * close * (1 - strip); c = mix(c, c2.rgb, joint * _Pit * (1 - strip)); c *= 1 + (g.a - 0.5) * _GrainTone;
    float load = rain * saturate(0.35 + 0.9 * e.r) * age * _Soil, runs = e.b * rain * saturate(age * 2.6 - 1.05) * _Runs, soil = saturate(load * 0.62 + runs * 0.75) * upright;
    float chalk = sun * age * (0.5 + 0.7 * e.r), lum = dot(c, vec3(0.3, 0.59, 0.11)); c = mix(c, mix(vec3(lum), c, 0.45) * 1.06 + 0.035, saturate(chalk * 0.75));
    c *= mix(vec3(1), _SoilColor.rgb, soil * (0.75 + 0.5 * joint));
    float splash = saturate(1 - wp.y / (_SplashHeight * (0.55 + 1.1 * e.r))); splash *= splash * (0.45 + 0.9 * e.g) * upright * (0.45 + 0.55 * age); c *= mix(vec3(1), _SoilColor.rgb * 0.92, saturate(splash));
    float wet = saturate(damp * 2.1 + (e.r - 0.5) * 1.0 + joint * 0.12 - 0.95); wet *= 1.7 - 0.7 * wet; float green = saturate(wet * (0.35 + 1.3 * e.g) * (0.8 + 0.4 * joint)) * _Algae * (0.4 + 0.6 * age);
    c = mix(c, _AlgaeColor.rgb * (0.55 + 0.45 * lum + 0.35 * (g.a - 0.5)), saturate(green) * 0.66);
    c *= 1 - 0.55 * e.a * _Cracks * saturate(age * 2.2 - 0.75) * (1 - strip);

    float smoo = saturate(gloss * (1 - 0.55 * joint) * (1 - 0.6 * saturate(chalk + soil + splash + green)) * (1 + 0.3 * (g.a - 0.5))), metal = _Metallic * (1 - soil) * (1 - strip); vec3 n = ng;
#ifdef RELIEF
    vec2 k = (r.rg * 2 - 1) * _BumpScale + (g.rg * 2 - 1) * _GrainScale + (w.rg * 2 - 1) * _WaveScale + (chance.yx - 0.5) * (_CellTilt * close);
    vec3 T, B; frame(T, B); T -= ng * dot(ng, T); B -= ng * dot(ng, B); float a = length(T), b = length(B); if (a > 1e-6 && b > 1e-6) n = normalize(T / a * k.x + B / b * k.y + ng * (sqrt(saturate(1 - dot(k, k))) + 1e-3));
#endif
    // LightingWall_GI
    vec3 gd = baked(l, n, ng) * (1 - _PitShade * joint); float share = length(l.dir); vec3 to = l.dir / max(share, 1e-3); float bare = max(dot(ng, to), 0), nl = saturate(dot(n, to)), full = 0.5 + 0.5 * dot(ng, l.dir), half0 = 0.5 + 0.5 * share * dot(n, to);
    gd *= mix(1.0, sqrt(min(nl / max(bare, 0.18), 3.0)) * max(full, 1e-2) / max(half0, 1e-2), saturate(share * 1.35 - 0.15) * _Rake * smoothstep(0.0, 0.18, bare));
    vec3 h = normalize(to + v); float rough = 1 - smoo, q = rough * rough, nh = saturate(dot(n, h)), lobe = q / (max(0.32, saturate(dot(to, h))) * (1.5 + q) * (nh * nh * (q * q - 1) + 1.00001));
    vec3 gs = probe(n, v, smoo) + gd * (0.75 * share * nl * min(lobe, 12.0)), alb = min(c, 0.92); float omr = DIEL.a * (1 - metal);
    frag = vec4(brdf1(alb * omr, mix(DIEL.rgb, alb, metal), omr, smoo, n, v, sunDir, sunCol * l.sun, gd, gs), 1);
}
