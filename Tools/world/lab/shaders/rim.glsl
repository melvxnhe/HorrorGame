// Assets/Iwatsuki/Shaders/IwWindowRim.shader
//@ shader Iwatsuki/Window Rim
//@ draw add
//@ uv own
uniform float _Strength, _Night; uniform vec2 wallTiling;
void main()
{
    float on = _Night > 0.5 ? step(vc.a, 0.75) : step(0.25, vc.a); vec3 light = vc.rgb * _EmissionColor * (_Strength * saturate((70 - length(rel)) / 25)) * on;
    float r = saturate(length(uv)), k = 1 - r, m = 0.55 * k * k * exp(-1.2 * r) + 0.45 * (1 - r * r) * (1 - r * r); frag = vec4(texture(_MainTex, uv1 * wallTiling).rgb * light * m, 1);
}
