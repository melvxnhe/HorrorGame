// Assets/Iwatsuki/Shaders/IwShopPane.shader (premultiplied) and IwPaintGlass.shader
//@ shader Iwatsuki/Shop Pane
//@ draw clear
//@ shader Iwatsuki/Clear Glass
//@ draw clear
void main()
{
    vec3 ng = normalize(vn), v = normalize(-rel); if (dot(ng, v) < 0) discard; Light l = fetchLight(ng); vec3 gd = baked(l, ng, ng); float omr = DIEL.a * (1 - _Metallic), a = _Color.a;
    vec3 c = brdf1(_Color.rgb * omr * a, mix(DIEL.rgb, _Color.rgb, _Metallic), omr, _Glossiness, ng, v, sunDir, sunCol * l.sun, gd, probe(ng, v, _Glossiness)); frag = mirrored(c, 1 - omr + a * omr, ng, v, _Glossiness, 1, gd, vec3(1));
}
