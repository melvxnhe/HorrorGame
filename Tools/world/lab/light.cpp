// light.cpp - the baked light of the house lab, computed per picture instead of per lightmap (used by ../blender/bldg_lab.py through ctypes; scene.py compiles it once).
// It follows Unity's Progressive lightmapper as the project uses it (Assets/Iwatsuki/Editor/IwWorldBuilder.Lighting.cs, .LightSources.cs, IwWorldConfig.cs):
// everything here is LINEAR light; a lamp of colour c and intensity I counts as (c * I)^2.2 with the legacy fall-off 1 / (1 + 25 (d / range)^2) that ends at the
// range, the ambient colour comes from every free direction, light that has bounced once counts x indirectIntensity. The caller turns the sum into Gamma values.
//   sampling: every pixel of a 4 x 4 tile takes other directions of one sequence, the filter afterwards mixes the tile. No random numbers: same scene, same picture.
// Axes as in Unity: x east, y up, z north.
#include <embree4/rtcore.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <thread>
#include <vector>

struct V3 { float x, y, z; };
static inline V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static inline V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static inline V3 operator*(V3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
static inline V3 mul(V3 a, V3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
static inline float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static inline V3 unit(V3 a) { float l = std::sqrt(std::max(dot(a, a), 1e-20f)); return a * (1 / l); }
static inline float lum(V3 c) { return 0.2126f * c.x + 0.7152f * c.y + 0.0722f * c.z; }
static inline void basis(V3 n, V3 &t, V3 &b) { t = unit(std::fabs(n.y) < 0.9f ? cross({0, 1, 0}, n) : cross({1, 0, 0}, n)); b = cross(n, t); }
static inline float fr(float x) { return x - std::floor(x); }

struct Vtx { float p[3]; int8_t n[4]; float t[2]; uint8_t c[4]; float w[2]; };      // scene.VTX
struct Mat { float albedo[3]; float cutoff; float tile[2]; int32_t alpha, aw, ah; float emit[3]; };      // alpha = offset of its coverage picture, -1 = solid, -2 = no obstacle (glass, marks on walls); emit = light it gives by itself (baked emission)
struct Light { float pos[3]; float range; float dir[3]; float cosO; float col[3]; float cosI; float size; int32_t kind; float right[3], hx; float up[3], hy; };      // kind 0 point, 1 spot, 2 rectangle
struct Sky { float dir[3]; float cosA; float col[3]; int32_t n; };                      // a wide directional light (dir = towards it)
struct Par { float ambient[3]; float indirect; int32_t nEnv, nSky, nThreads, filter; float texel, ao; float vp[16]; };      // ao = baked ambient occlusion on, texel = metres of a lightmap texel (0 = light as sharp as the picture), vp = the camera, row by row

struct Scene {
    RTCDevice dev; RTCScene sc; const Vtx *v; const uint16_t *tm; long n; std::vector<Mat> m; std::vector<uint8_t> a; std::vector<uint32_t> idx;
};

static inline bool passes(const Scene *s, unsigned prim, float u, float v)
{
    const Mat &m = s->m[s->tm[prim]];
    if (m.alpha < 0) return m.alpha == -2;
    const Vtx *q = s->v + 3L * prim; float w = 1 - u - v;
    float x = (q[0].t[0] * w + q[1].t[0] * u + q[2].t[0] * v) * m.tile[0], y = (q[0].t[1] * w + q[1].t[1] * u + q[2].t[1] * v) * m.tile[1];
    int ix = std::min((int)(fr(x) * m.aw), m.aw - 1), iy = std::min((int)(fr(y) * m.ah), m.ah - 1);
    return s->a[m.alpha + iy * m.aw + ix] < m.cutoff * 255;
}

static void holes(const RTCFilterFunctionNArguments *a)
{
    if (a->N != 1) { for (unsigned i = 0; i < a->N; i++) if (a->valid[i] == -1 && passes((const Scene *)a->geometryUserPtr, RTCHitN_primID(a->hit, a->N, i), RTCHitN_u(a->hit, a->N, i), RTCHitN_v(a->hit, a->N, i))) a->valid[i] = 0; return; }
    const RTCHit *h = (const RTCHit *)a->hit;
    if (a->valid[0] == -1 && passes((const Scene *)a->geometryUserPtr, h->primID, h->u, h->v)) a->valid[0] = 0;
}

static inline bool hidden(const Scene *s, V3 o, V3 d, float t0, float t1)
{
    RTCRay r; r.org_x = o.x; r.org_y = o.y; r.org_z = o.z; r.dir_x = d.x; r.dir_y = d.y; r.dir_z = d.z; r.tnear = t0; r.tfar = t1; r.mask = ~0u; r.flags = 0; r.time = 0;
    rtcOccluded1(s->sc, &r, nullptr); return r.tfar < 0;
}
static inline bool hit(const Scene *s, V3 o, V3 d, float t0, float t1, float &t, unsigned &prim, V3 &ng)
{
    RTCRayHit r; r.ray.org_x = o.x; r.ray.org_y = o.y; r.ray.org_z = o.z; r.ray.dir_x = d.x; r.ray.dir_y = d.y; r.ray.dir_z = d.z; r.ray.tnear = t0; r.ray.tfar = t1; r.ray.mask = ~0u; r.ray.flags = 0; r.ray.time = 0;
    r.hit.geomID = RTC_INVALID_GEOMETRY_ID; r.hit.instID[0] = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(s->sc, &r, nullptr); if (r.hit.geomID == RTC_INVALID_GEOMETRY_ID) return false;
    t = r.ray.tfar; prim = r.hit.primID; ng = unit({r.hit.Ng_x, r.hit.Ng_y, r.hit.Ng_z}); if (dot(ng, d) > 0) ng = ng * -1.f; return true;
}

// light of one lamp on a point, before the shadow; `to` = direction and `dist` = distance to the sampled place on the lamp
static inline V3 lamp(const Light &l, V3 p, V3 n, float s1, float s2, V3 &to, float &dist)
{
    V3 c = {l.pos[0], l.pos[1], l.pos[2]}, d = c - p;
    if (dot(d, d) > l.range * l.range) return {0, 0, 0};
    V3 q = c;
    if (l.kind == 2) q = c + V3{l.right[0], l.right[1], l.right[2]} * ((s1 * 2 - 1) * l.hx) + V3{l.up[0], l.up[1], l.up[2]} * ((s2 * 2 - 1) * l.hy);
    d = q - p; dist = std::sqrt(std::max(dot(d, d), 1e-8f)); to = d * (1 / dist);
    float nl = dot(n, to); if (nl <= 0) return {0, 0, 0};
    float x = dist / l.range, f;
    V3 ld = {l.dir[0], l.dir[1], l.dir[2]};
    if (l.kind == 2) {      // physical area light: cos / d^2 over its area (Unity bakes rectangles with inverse square), faded out at the range
        float cl = -dot(ld, to); if (cl <= 0) return {0, 0, 0};
        f = cl * 4 * l.hx * l.hy / (3.14159f * std::max(dist * dist, 0.02f)) * std::min(1.f, std::max(0.f, (1 - x) * 4));
    } else {
        f = 1 / (1 + 25 * x * x); f *= std::min(1.f, std::max(0.f, (1 - x * x) * 5));
        if (l.kind == 1) { float ca = -dot(ld, to); if (ca <= l.cosO) return {0, 0, 0}; float e = std::min(1.f, std::max(0.f, (ca - l.cosO) / std::max(1e-4f, l.cosI - l.cosO))); f *= e * e; }
        if (l.size > 0) { V3 t, b; basis(to, t, b); float r = l.size * std::sqrt(s1), a = 6.28318f * s2; V3 q2 = q + t * (r * std::cos(a)) + b * (r * std::sin(a)); d = q2 - p; dist = std::sqrt(dot(d, d)); to = d * (1 / dist); }
    }
    return V3{l.col[0], l.col[1], l.col[2]} * (f * nl);
}

static inline V3 coneDir(V3 axis, float cosA, float s1, float s2)
{
    V3 t, b; basis(axis, t, b); float z = 1 - s1 * (1 - cosA), r = std::sqrt(std::max(0.f, 1 - z * z)), a = 6.28318f * s2;
    return t * (r * std::cos(a)) + b * (r * std::sin(a)) + axis * z;
}

static inline void seq(unsigned i, float &a, float &b) { a = fr(0.5f + i * 0.7548776662f); b = fr(0.5f + i * 0.5698402910f); }      // R2
static const int TILE[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};

struct Out { V3 a, da, k, dk, e, de; float shut; };      // a lamps, k the wide lights of the sky, e ambient and bounce; d* = light-weighted directions; shut = share of the directions with something within 1.5 m (baked ambient occlusion)

static Out shade(const Scene *s, V3 p, V3 n, int kind, int x, int y, const Par &P, const Light *L, int nL, const Sky *S, int nS)
{
    Out o; std::memset(&o, 0, sizeof o); int r = TILE[(x & 3) + 4 * (y & 3)]; float eps = 0.004f + 0.0006f * std::sqrt(0.f);
    V3 q = p + n * eps; float skip = kind == 2 ? 0.9f : 0.0f;       // leaves take the light of the light probes in the engine: their own crown throws no shade on them
    // ---- lamps: those that count, with one shadow ray each
    float best = 0; float w[64]; int id[64], k = 0; float s1, s2; V3 to; float dist;
    for (int i = 0; i < nL && k < 64; i++) { V3 c = lamp(L[i], q, n, 0.5f, 0.5f, to, dist); float v = lum(c); if (v > 1e-7f) { w[k] = v; id[k++] = i; best += v; } }
    for (int j = 0; j < k; j++) {
        if (w[j] < 0.012f * best) continue;
        int m = L[id[j]].kind == 2 ? 4 : 1; float im = 1.f / m;
        for (int g = 0; g < m; g++) {
            seq(r + 16 * g + 5 * j, s1, s2); V3 c = lamp(L[id[j]], q, n, s1, s2, to, dist); float v = lum(c); if (v <= 0) continue;
            if (hidden(s, q, to, skip, dist - 0.02f)) continue;
            o.a = o.a + c * im; o.da = o.da + to * (v * im);
        }
    }
    // ---- the wide lights of the sky
    for (int j = 0; j < nS; j++) {
        V3 ax = {S[j].dir[0], S[j].dir[1], S[j].dir[2]}, c = {S[j].col[0], S[j].col[1], S[j].col[2]}; int m = S[j].n; if (m <= 0) continue;
        for (int g = 0; g < m; g++) {
            seq(r + 16 * g + 7, s1, s2); V3 d = coneDir(ax, S[j].cosA, s1, s2); float nl = dot(n, d); if (nl <= 0) continue;
            if (hidden(s, q, d, skip, 400)) continue;
            o.k = o.k + c * (nl / m); o.dk = o.dk + d * (lum(c) * nl / m);
        }
    }
    // ---- ambient colour from every free direction, and light that has bounced once
    V3 amb = {P.ambient[0], P.ambient[1], P.ambient[2]}, t, b; basis(n, t, b); int m = P.nEnv;
    for (int g = 0; g < m; g++) {
        seq(r + 16 * g + 3, s1, s2); float rr = std::sqrt(s1), a = 6.28318f * s2; V3 d = t * (rr * std::cos(a)) + b * (rr * std::sin(a)) + n * std::sqrt(std::max(0.f, 1 - s1));
        float th; unsigned pr; V3 ng, c;
        if (!hit(s, q, d, skip, 120, th, pr, ng)) c = amb;
        else {
            if (th < 1.5f) o.shut += 1.f / m;
            const Mat &mt = s->m[s->tm[pr]]; V3 al = {mt.albedo[0], mt.albedo[1], mt.albedo[2]}, hp = q + d * th + ng * 0.004f, E = amb * 0.55f;
            if (nS) {      // one of the wide lights
                int j = nS > 1 ? (r + g) % nS : 0; float u1, u2; seq(r + 16 * g + 11, u1, u2); V3 ld = coneDir({S[j].dir[0], S[j].dir[1], S[j].dir[2]}, S[j].cosA, u1, u2); float nl = dot(ng, ld);
                if (nl > 0 && !hidden(s, hp, ld, 0, 400)) E = E + V3{S[j].col[0], S[j].col[1], S[j].col[2]} * (nl * nS);
            }
            if (nL) {      // one of the lamps, picked by what it gives
                float cw[96]; int ci[96], ck = 0; float sum = 0; V3 l2; float ds;
                for (int i = 0; i < nL && ck < 96; i++) { float v = lum(lamp(L[i], hp, ng, 0.5f, 0.5f, l2, ds)); if (v > 1e-6f) { cw[ck] = v; ci[ck++] = i; sum += v; } }
                if (ck) {
                    float pick = fr(s1 * 7.13f + s2 * 3.7f) * sum; int j = 0; while (j < ck - 1 && pick > cw[j]) { pick -= cw[j]; j++; }
                    float u1, u2; seq(r + 16 * g + 13, u1, u2); V3 cc = lamp(L[ci[j]], hp, ng, u1, u2, l2, ds);
                    if (lum(cc) > 0 && !hidden(s, hp, l2, 0, ds - 0.02f)) E = E + cc * (sum / cw[j]);
                }
            }
            c = mul(al, E) + V3{mt.emit[0], mt.emit[1], mt.emit[2]};
        }
        c = c * (P.indirect / m); o.e = o.e + c; o.de = o.de + d * lum(c);
    }
    return o;
}

// edge-stopping filter over the tile: position on the same plane, like normal
static void smooth(int W, int H, const float *pos, const float *nrm, std::vector<float> &buf, int C, int step, int T)
{
    std::vector<float> out(buf.size()); std::atomic<int> row(0);
    static const float K[3] = {0.375f, 0.25f, 0.0625f};
    auto work = [&]() {
        for (int y; (y = row++) < H;) for (int x = 0; x < W; x++) {
            const float *p = pos + 4 * (y * W + x), *n = nrm + 4 * (y * W + x); float *o = &out[C * (y * W + x)];
            if (p[3] <= 0) { std::memcpy(o, &buf[C * (y * W + x)], C * 4); continue; }
            float ws = 0; float acc[8] = {0}; float zt = p[3] > 1.5f && p[3] < 2.5f ? 1.0f : 0.02f + 0.004f * step;
            for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
                int X = x + i * step, Y = y + j * step; if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                const float *q = pos + 4 * (Y * W + X), *m = nrm + 4 * (Y * W + X); if (q[3] <= 0 || q[3] != p[3]) continue;
                float dn = n[0] * m[0] + n[1] * m[1] + n[2] * m[2]; if (dn < 0.6f) continue;
                float dz = std::fabs((q[0] - p[0]) * n[0] + (q[1] - p[1]) * n[1] + (q[2] - p[2]) * n[2]); if (dz > zt * 3) continue;
                float w = K[std::abs(i)] * K[std::abs(j)] * dn * dn * std::max(0.f, 1 - dz / (zt * 3)); ws += w; const float *b = &buf[C * (Y * W + X)];
                for (int c = 0; c < C; c++) acc[c] += w * b[c];
            }
            for (int c = 0; c < C; c++) o[c] = ws > 0 ? acc[c] / ws : buf[C * (y * W + x) + c];
        }
    };
    std::vector<std::thread> th; for (int i = 1; i < T; i++) th.emplace_back(work); work(); for (auto &t : th) t.join();
    buf.swap(out);
}

// the lightmap of a house has 2.5 texels to the metre (IwWorldBuilder.LightmapScale.cs): what is finer than R metres on one face is not there in the game. Taps on the face itself, found again in the picture
static void lightmap(int W, int H, const float *pos, const float *nrm, std::vector<float> &buf, int C, const float *vp, float R, int T)
{
    std::vector<float> out(buf.size()); std::atomic<int> row(0);
    auto work = [&]() {
        for (int y; (y = row++) < H;) for (int x = 0; x < W; x++) {
            long i = (long)y * W + x; const float *p = pos + 4 * i, *n = nrm + 4 * i; float *o = &out[C * i]; std::memcpy(o, &buf[C * i], C * 4); if (p[3] != 1) continue;
            V3 N = {n[0], n[1], n[2]}, t, b; basis(N, t, b); float ws = 1; int r = TILE[(x & 3) + 4 * (y & 3)];
            for (int g = 0; g < 14; g++) {
                float s1, s2; seq(r + 16 * g, s1, s2); float q = std::sqrt(s1), a = 6.28318f * s2; V3 P = V3{p[0], p[1], p[2]} + t * (R * q * std::cos(a)) + b * (R * q * std::sin(a));
                float w = vp[12] * P.x + vp[13] * P.y + vp[14] * P.z + vp[15]; if (w < 0.05f) continue;
                int X = (int)(((vp[0] * P.x + vp[1] * P.y + vp[2] * P.z + vp[3]) / w * 0.5f + 0.5f) * W), Y = (int)(((vp[4] * P.x + vp[5] * P.y + vp[6] * P.z + vp[7]) / w * 0.5f + 0.5f) * H); if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
                long k = (long)Y * W + X; const float *Q = pos + 4 * k, *m = nrm + 4 * k; if (Q[3] != 1 || n[0] * m[0] + n[1] * m[1] + n[2] * m[2] < 0.9f) continue;
                V3 D = V3{Q[0], Q[1], Q[2]} - P; if (std::fabs(dot(D, N)) > 0.03f || dot(D, D) > R * R) continue;      // another face, or something stands before it
                float g2 = 1 - 0.7f * q; ws += g2; for (int c = 0; c < C; c++) o[c] += g2 * buf[C * k + c];
            }
            for (int c = 0; c < C; c++) o[c] /= ws;
        }
    };
    std::vector<std::thread> th; for (int i = 1; i < T; i++) th.emplace_back(work); work(); for (auto &t : th) t.join();
    buf.swap(out); smooth(W, H, pos, nrm, buf, C, 1, T);
}

extern "C" {
void *lab_scene(const Vtx *v, long ntri, const uint16_t *tm, const Mat *mats, int nmat, const uint8_t *alpha, long nalpha, int threads)
{
    Scene *s = new Scene; char cfg[64]; snprintf(cfg, sizeof cfg, "threads=%d,user_threads=0", threads); s->dev = rtcNewDevice(cfg); s->sc = rtcNewScene(s->dev); s->v = v; s->tm = tm; s->n = ntri; s->m.assign(mats, mats + nmat); s->a.assign(alpha, alpha + nalpha);
    rtcSetSceneBuildQuality(s->sc, RTC_BUILD_QUALITY_MEDIUM); rtcSetSceneFlags(s->sc, RTC_SCENE_FLAG_COMPACT);
    RTCGeometry g = rtcNewGeometry(s->dev, RTC_GEOMETRY_TYPE_TRIANGLE); s->idx.resize(3 * ntri); for (long i = 0; i < 3 * ntri; i++) s->idx[i] = (uint32_t)i;
    rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, v, 0, sizeof(Vtx), 3 * ntri); rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, s->idx.data(), 0, 12, ntri);
    rtcSetGeometryUserData(g, s); rtcSetGeometryIntersectFilterFunction(g, holes); rtcSetGeometryOccludedFilterFunction(g, holes);
    rtcCommitGeometry(g); rtcAttachGeometry(s->sc, g); rtcReleaseGeometry(g); rtcCommitScene(s->sc); return s;
}
void lab_free(void *p) { Scene *s = (Scene *)p; rtcReleaseScene(s->sc); rtcReleaseDevice(s->dev); delete s; }

// first hit of rays: o, d (3 floats each), tmax; t = -1 when free; prim = triangle
void lab_hits(void *p, long n, const float *o, const float *d, const float *tmax, float *t, int32_t *prim, float *ng)
{
    Scene *s = (Scene *)p;
    for (long i = 0; i < n; i++) { V3 g; unsigned pr; float th; if (hit(s, {o[3 * i], o[3 * i + 1], o[3 * i + 2]}, {d[3 * i], d[3 * i + 1], d[3 * i + 2]}, 0, tmax[i], th, pr, g)) { t[i] = th; prim[i] = (int)pr; ng[3 * i] = g.x; ng[3 * i + 1] = g.y; ng[3 * i + 2] = g.z; } else { t[i] = -1; prim[i] = -1; } }
}

// the sun at run time (day): 1 = free, blurred like Unity's soft shadows in the four cascades of the project (High, 150 m): the farther, the coarser the shadow map. pos and nrm as in lab_light
void lab_sun(void *p, int W, int H, const float *pos, const float *nrm, const float *dir, const float *eye, float *out, int threads)
{
    Scene *s = (Scene *)p; std::atomic<int> row(0); V3 d = {dir[0], dir[1], dir[2]}, t, b; basis(d, t, b); std::vector<float> A((size_t)W * H, 0.f);
    auto work = [&]() { for (int y; (y = row++) < H;) for (int x = 0; x < W; x++) { long i = (long)y * W + x; const float *q = pos + 4 * i, *n = nrm + 4 * i; if (q[3] <= 0) continue; V3 N = {n[0], n[1], n[2]};
        if (q[3] == 2) N = d;                                      // leaves are lit from both sides
        if (dot(N, d) <= 0) continue; V3 P = V3{q[0], q[1], q[2]}, e = P - V3{eye[0], eye[1], eye[2]}; float l = std::sqrt(dot(e, e)), R = l < 10 ? 0.03f : l < 30 ? 0.08f : l < 70 ? 0.18f : 0.35f, f = 0;
        for (int g = 0; g < 2; g++) { float s1, s2; seq(TILE[(x & 3) + 4 * (y & 3)] + 16 * g, s1, s2); float r = R * std::sqrt(s1), a = 6.28318f * s2; V3 o = t * (r * std::cos(a)) + b * (r * std::sin(a)); o = o + d * std::min(0.5f, std::max(0.f, -dot(o, N) / dot(N, d)));      // slid along the sun's ray until it is before the wall
            f += hidden(s, P + N * 0.006f + o, d, 0.004f, 400) ? 0.f : 0.5f; }
        A[i] = f; } };
    std::vector<std::thread> th; for (int i = 1; i < threads; i++) th.emplace_back(work); work(); for (auto &t : th) t.join();
    smooth(W, H, pos, nrm, A, 1, 1, threads); std::memcpy(out, A.data(), A.size() * 4);
}

// pos: xyz + kind (0 nothing, 1 solid, 2 leaves), nrm: xyz; out: rgb light (linear) + closeness of corners; dir: light-weighted mean direction, length 0..1
void lab_light(void *p, int W, int H, const float *pos, const float *nrm, const Par *P, const Light *L, int nL, const Sky *S, int nS, float *out, float *dir)
{
    Scene *s = (Scene *)p; std::vector<float> A((size_t)W * H * 6, 0.f), K((size_t)W * H * 6, 0.f), B((size_t)W * H * 7, 0.f); std::atomic<int> row(0); int T = P->nThreads;
    auto work = [&]() { for (int y; (y = row++) < H;) for (int x = 0; x < W; x++) {
        long i = (long)y * W + x; const float *q = pos + 4 * i, *n = nrm + 4 * i; if (q[3] <= 0) continue;
        Out o = shade(s, {q[0], q[1], q[2]}, {n[0], n[1], n[2]}, (int)q[3], x, y, *P, L, nL, S, nS); std::memcpy(&A[6 * i], &o.a, 24); std::memcpy(&K[6 * i], &o.k, 24); std::memcpy(&B[7 * i], &o.e, 28); } };
    std::vector<std::thread> th; for (int i = 1; i < T; i++) th.emplace_back(work); work(); for (auto &t : th) t.join();
    if (P->filter) { smooth(W, H, pos, nrm, A, 6, 1, T); for (int k = 1; k < 3; k++) { smooth(W, H, pos, nrm, K, 6, k, T); smooth(W, H, pos, nrm, B, 7, k, T); } }
    if (P->texel > 0) { lightmap(W, H, pos, nrm, A, 6, P->vp, P->texel, T); lightmap(W, H, pos, nrm, K, 6, P->vp, P->texel, T); lightmap(W, H, pos, nrm, B, 7, P->vp, P->texel * 1.5f, T); }
    for (long i = 0; i < (long)W * H; i++) {      // IwWorldBuilder.LightmapScale.cs SetBakedOcclusion: exponents 0.4 for direct light, 1.2 for the rest
        const float *a = &A[6 * i], *k = &K[6 * i], *b = &B[7 * i]; float open = std::max(0.f, 1 - b[6]), fd = P->ao > 0 && pos[4 * i + 3] != 2 ? std::pow(open, 0.4f) : 1, fi = P->ao > 0 && pos[4 * i + 3] != 2 ? std::pow(open, 1.2f) : 1; float c[6];
        for (int j = 0; j < 6; j++) c[j] = (a[j] + k[j]) * fd + b[j] * fi;
        float l = std::max(lum({c[0], c[1], c[2]}), 1e-9f); out[4 * i] = c[0]; out[4 * i + 1] = c[1]; out[4 * i + 2] = c[2]; out[4 * i + 3] = b[6]; dir[4 * i] = c[3] / l; dir[4 * i + 1] = c[4] / l; dir[4 * i + 2] = c[5] / l; dir[4 * i + 3] = 0;
    }
}
}
