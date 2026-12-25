// Unity's Standard (UnityStandardBRDF.cginc, BRDF1, Gamma): every material without a port of its own shader lands here.
//@ shader Standard
//@ shader Iwatsuki/WallMark
//@ draw fade
//@ shader Iwatsuki/Cloth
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
