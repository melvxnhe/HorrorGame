// Assets/Iwatsuki/Shaders/IwFoliage.shader; the light probes are the lamps' light on this side and, weaker, from behind
//@ shader IW/Foliage
//@ cutout always
//@ cull off
//@ leaves
uniform vec4 _TransTint; uniform float _Trans, _Wrap, _Inside, _Variation;
void main()
{
    vec4 c = texture(_MainTex, uv) * _Color; if (c.a < _Cutoff) discard; float n1 = sin(wp.x * 0.23 + sin(wp.z * 0.11) * 2) + sin(wp.z * 0.29 + sin(wp.x * 0.13) * 2); vec3 tint = 1 + _Variation * vec3(0.11, 0.05, -0.10) * n1; tint *= mix(vec3(1.22, 1.02, 0.55), vec3(1), vc.b);
    vec3 alb = c.rgb * tint, n = normalize(vn), v = normalize(-rel); float open = vc.r, ao = mix(_Inside, 1.0, open); Light l = fetchLight(n);
    float nl = saturate((dot(n, sunDir) + _Wrap) / (1 + _Wrap)), th = saturate(dot(v, -normalize(sunDir + n * 0.3))); th *= th * _Trans * open;
    vec3 s = alb * sunCol * l.sun * (nl * ao + th * _TransTint.rgb) * 1.3; frag = vec4(s + alb * toGamma(l.lin * ao + l.lin * 0.5 * _TransTint.rgb * (_Trans * 0.5 * open)), 1);
}
