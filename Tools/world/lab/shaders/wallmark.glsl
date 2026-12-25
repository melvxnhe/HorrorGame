// Assets/Iwatsuki/Shaders/IwWallMark.shader
//@ shader Iwatsuki/WallMark
//@ draw fade
void main()
{
    vec3 ng = normalize(vn), v = normalize(-rel); Light l = fetchLight(ng); vec4 c = texture(_MainTex, uv) * _Color * vc;
    frag = vec4(standard(c.rgb, _Metallic, _Glossiness, ng, v, l, baked(l, ng, ng)), c.a);
}
