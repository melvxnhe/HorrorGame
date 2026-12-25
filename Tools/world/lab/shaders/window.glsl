// Assets/Iwatsuki/Shaders/IwWindow.shader (IW_ROOM, IW_SHOP, IW_HALL) and LightingIwMirror
//@ shader Iwatsuki/Window
//@ keyword IW_ROOM ROOM
//@ keyword IW_SHOP SHOP
//@ keyword IW_HALL HALL
//@ textures full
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
