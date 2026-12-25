// Assets/Iwatsuki/Shaders/IwHousePart.shader. The lines from "the body" on are those of its surf() with the words of GLSL; the paint is looked up per pixel instead of per corner (it is the same all over a face).
//@ shader Iwatsuki/House Part
//@ textures full
uniform sampler2D _PartsTable; uniform sampler2DArray _FinishRelief, _FinishTone; uniform vec4 _DustColor, _GrimeColor; uniform float _Dirt, _Relief, _Edge, _Ao, _LampStreak;
float PartLobe(vec3 n, vec3 l, vec3 v, float r)
{
    vec3 h = normalize(l + v); float nh = saturate(dot(n, h));
    return min(r / (max(0.32, saturate(dot(l, h))) * (1.5 + r) * (nh * nh * (r * r - 1.0) + 1.00001)), 4.0);
}
void main()
{
    float num = floor(vc.a * 255.0 + 0.5), row = floor(num / 16.0); ivec2 cell = ivec2(num - row * 16.0, row) * 8 + 4; ivec2 lo = ivec2(cell.x, 127 - cell.y);
    vec4 i_paint = texelFetch(_MainTex, lo, 0), i_look = texelFetch(_PartsTable, lo + ivec2(0, 128), 0), i_form = texelFetch(_PartsTable, lo + ivec2(128, 128), 0), i_under = texelFetch(_PartsTable, lo, 0), z = texelFetch(_PartsTable, lo + ivec2(128, 0), 0), i_dirt = vec4(vc.g, z.g, z.b, vc.b);
    i_under.a *= vc.b; i_paint = vec4(i_paint.rgb * _Color.rgb * (1.0 + 0.25 * z.r * (vc.g * 2.0 - 1.0)), vc.r); vec3 Bent, Albedo; float Metallic, Smoothness, Occlusion, Mirror;
    // the body
    vec4 s = vec4(uv, uv1), d = abs(s); float size = i_form.r * 2.0, bevel = max(i_form.g * 0.016, 0.0001), sharp = i_form.a, open = saturate(1.0 - _Ao * (1.0 - i_paint.a)), age = i_dirt.a, piece = i_dirt.r;
    vec3 n = normalize(vn);
    vec2 ax = dFdx(s.xy), ay = dFdy(s.xy); vec3 px = dFdx(rel), py = dFdy(rel); float det = ax.x * ay.y - ax.y * ay.x; det = abs(det) < 1e-12 ? 0.0 : 1.0 / det;
    vec3 T = (px * ay.y - py * ax.y) * det, B = (py * ax.x - px * ay.x) * det; T -= n * dot(n, T); B -= n * dot(n, B); T /= max(length(T), 1e-6); B /= max(length(B), 1e-6);
    vec2 foot = min(abs(ax) + abs(ay), vec2(0.5)); float far_ = saturate(max(foot.x, foot.y) * 128.0 / size - 0.25);
    vec3 at = vec3(s.xy / size + piece * vec2(7.31, 3.77), floor(i_look.g * 16.0));
    vec4 relief = texture(_FinishRelief, at), tone = texture(_FinishTone, at);
    float up = n.y, level = saturate(up * 1.6 - 0.5), side = saturate(1.2 - 1.6 * abs(up));
    vec2 q = level > 0.0 ? wp.xz : vec2(abs(n.x) > abs(n.z) ? wp.z : wp.x, wp.y);
    if (s.w > 500.0) q = vec2(d.x * saturate(1.1 - 1.2 * T.y * T.y), wp.y);
    q.x += piece * 13.7;
    vec4 a = texture(_TownNoise, q * 0.83), b = texture(_TownNoise, vec2(q.x * 0.41 + 0.37, q.y * 0.17));
    vec4 wide = vec4(foot, foot) * 0.75, r = max(vec4(bevel), wide), free_ = step(vec4(0.0), s), k = saturate(1.0 - d / r) * free_ * saturate(bevel / r) * _Edge;
    vec4 rub = saturate(1.0 - d / max(vec4(0.012), wide * 2.0)) * free_, seam = max(vec4(0.006), wide * 2.0), corner = saturate(1.0 - (d - 0.002) / seam) * (0.006 / seam) * (1.0 - free_), damp = saturate(1.0 - d / 0.05) * (1.0 - free_);
    float edge = max(max(rub.x, rub.z), max(rub.y, rub.w)), joint = max(max(corner.x, corner.z), max(corner.y, corner.w)), wet = max(max(damp.x, damp.z), max(damp.y, damp.w));
    float v = i_under.a, much = 0.2 + mix(1.6, 3.2 * a.r, sharp) * b.r, worn = saturate(v * v * mix(0.55, 0.12, sharp) * much + v * v * level * (0.35 - 0.25 * sharp) + v * edge * edge * (0.10 + 0.40 * a.g) * mix(0.5 + 0.5 * much, min(much * much, 1.6), sharp) + v * wet * 0.22 * (0.2 + a.r) + v * rub.y * side * 0.18);
    float soft_ = mix(0.60, 0.045, sharp) + 0.25 * far_, gone = mix(saturate((worn * (1.0 + soft_) - tone.a) / soft_), worn, far_);
    vec3 c = i_paint.rgb * mix(tone.rgb * 2.0, vec3(1.0), far_ * 0.5); float gloss = i_look.a, metal = i_look.r;
    float halo = saturate((worn * (1.0 + soft_) + 0.10 - tone.a) * 10.0) * sharp * i_dirt.b * saturate(v * 2.0) * (1.0 - far_);
    c = mix(c, c * 0.45 + i_under.rgb * 0.55, halo * 0.6);
    c = mix(c, i_under.rgb * (tone.rgb * (2.0 - 2.0 * sharp) + (0.6 + 0.8 * a.g) * (0.55 + 0.9 * relief.b) * sharp), gone);
    gloss = mix(gloss * min(relief.a * 2.0, 1.5), i_look.b, gone); metal *= 1.0 - gone;
    c *= 1.0 + edge * (1.0 - gone) * 0.10 * _Edge;
    float run = side * saturate(b.b * 1.8 - 0.35), drip = side * saturate(1.0 - d.y / max(0.010, wide.y * 2.0)) * free_.y * saturate(0.010 / max(wide.y * 2.0, 0.010));
    c = mix(c, i_under.rgb * 1.15, saturate(i_dirt.b * v * run * (0.25 + 0.5 * a.g)));
    float grime = saturate((run * age * 0.30 + drip * (0.15 + 0.55 * age) + joint * (0.35 + 0.45 * age) + wet * wet * 0.35 * age * (0.4 + a.r) + (1.0 - open) * (0.12 + 0.40 * age) * (0.5 + 0.9 * a.g)) * _Dirt);
    float dust = saturate(level * i_dirt.g * (0.10 + 0.75 * age) * saturate(0.25 + 0.9 * a.r + 0.5 * (0.5 - relief.b) + 0.4 * wet) * _Dirt);
    c *= mix(vec3(1.0, 1.0, 1.0), _GrimeColor.rgb, grime); c = mix(c, _DustColor.rgb * (0.75 + 0.5 * a.g), dust);
    float dull = saturate(grime * 0.8 + dust); gloss *= 1.0 - 0.65 * dull; metal *= 1.0 - 0.8 * dull;
    vec2 bend = (relief.rg * 2.0 - 1.0) * (i_form.b * 2.0 * _Relief * (1.0 - 0.6 * dust)) + vec2(sign(s.x) * (k.z - k.x), sign(s.y) * (k.w - k.y)) * 0.8;
    Bent = normalize(n + T * bend.x + B * bend.y);
    Albedo = saturate(c * mix(1.0, open, 0.25)); Metallic = metal * _Metallic; Smoothness = saturate(gloss * _Glossiness * (1.0 - 0.12 * far_)); Occlusion = open; Mirror = open * open * (1.0 - 0.6 * dull);
    // LightingPart_GI and Standard
    vec3 ng = normalize(vn), view = normalize(-rel); Light li = fetchLight(ng); vec3 gd = baked(li, Bent, ng) * Occlusion; float rough = 1.0 - Smoothness, omr = DIEL.a * (1 - Metallic);
    vec3 mirror = (reflProbe > 0 ? Metallic : 0.07 + 0.65 * Metallic) * refl(reflect(-view, Bent), rough * (1.7 - 0.7 * rough) * _IwSkyMirror.z) * (_IwSkyMirror.x * saturate(dot(gd, LUMA) / max(_IwSkyMirror.y, 1e-3)) * Mirror) + probe(Bent, view, Smoothness) * Mirror;
    float directed = saturate(dot(Bent, li.dir) * 0.5 / max(0.5 + 0.5 * dot(ng, li.dir), 1e-2)); mirror += gd * (_LampStreak * (0.35 + 0.65 * Metallic) * directed * PartLobe(Bent, normalize(li.dir + 1e-4), view, rough * rough));
    frag = vec4(brdf1(Albedo * omr, mix(DIEL.rgb, Albedo, Metallic), omr, Smoothness, Bent, view, sunDir, sunCol * li.sun, gd, mirror), 1);
}
