/* ways_back.c - walk simulation of check_ways_back.py (compiled by it; R4F-1).
   ways_back <triangles.f32> <x0> <z0> <columns> <rows> <cell m> <body radius m> <out.f32> <start x> <start z> <start y> [more starts ...]
   Every triangle gives the heights of the cells it covers (a surface: walkable up to 45 degrees) and fills 10 cm layers of the cells it touches (body space).
   One step = to a cell at most 3 cells away: onto the highest surface not more than 0.30 m above, with nothing between that and 1.7 m, and the body (0.36 to 1.75 m
   above the feet) free at the new place, and also at the old height when the step goes down (falling any depth is allowed). Two floods: forward from the starts,
   then backward along the same steps. Output: x z height back(0 / 1) as four floats for every place that can be reached. */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#define LOW -0.4f
#define LAYER 0.1f
#define UP 0.30f                    /* step offset of the player's CharacterController */
#define SAFETY -0.10f               /* the world's safety floor */
typedef struct { float h; int next, cell; unsigned char walk, to, back; } Surface;
static uint64_t (*body)[2]; static int *head; static Surface *s; static long ns, cap;
static float X0, Z0, RES; static int W, H, RAD, RAD2;
static const int DJ[8] = {1, -1, 0, 0, 1, 1, -1, -1}, DI[8] = {0, 0, 1, -1, 1, -1, 1, -1};

static void fill(float x, float y, float z)
{
    int j = (int)floorf((x - X0) / RES), i = (int)floorf((z - Z0) / RES), k = (int)floorf((y - LOW) / LAYER);
    if (j >= 0 && i >= 0 && j < W && i < H && k >= 0 && k < 128) body[(long)i * W + j][k >> 6] |= 1ULL << (k & 63);
}
static void surface(long c, float h, int walk)
{
    for (int k = head[c]; k >= 0; k = s[k].next) if (fabsf(s[k].h - h) < 0.004f) { s[k].walk |= walk; return; }
    if (ns == cap) { cap += cap / 2; s = realloc(s, cap * sizeof *s); if (!s) exit(2); }
    s[ns] = (Surface){h, head[c], (int)c, walk, 0, 0}; head[c] = (int)ns++;
}
static int fits(int j, int i, float h)
{
    int k0 = (int)ceilf((h + 0.36f - LOW) / LAYER), k1 = (int)floorf((h + 1.75f - LOW) / LAYER);
    uint64_t m0 = 0, m1 = 0;
    if (k0 < 0) k0 = 0;
    if (k1 > 127) k1 = 127;
    for (int k = k0; k <= k1; k++) if (k < 64) m0 |= 1ULL << k; else m1 |= 1ULL << (k - 64);
    for (int a = -RAD; a <= RAD; a++) for (int b = -RAD; b <= RAD; b++) {
        if (a * a + b * b > RAD2) continue;
        if (i + a < 0 || j + b < 0 || i + a >= H || j + b >= W) return 0;
        long c = (long)(i + a) * W + j + b;
        if ((body[c][0] & m0) || (body[c][1] & m1)) return 0;
    }
    return 1;
}
static int step(int from, int c)
{
    float h = s[from].h; int best = -1;
    for (int k = head[c]; k >= 0; k = s[k].next) if (s[k].h <= h + UP && (best < 0 || s[k].h > s[best].h)) best = k;
    if (best < 0 || (s[best].h > h + 0.005f && !s[best].walk)) return -1;
    for (int k = head[c]; k >= 0; k = s[k].next) if (s[k].h > h + UP && s[k].h < h + 1.7f) return -1;
    if (!fits(c % W, c / W, s[best].h) || (s[best].h < h - 0.05f && !fits(c % W, c / W, h))) return -1;
    return best;
}
static int near_cell(int c, int d)                /* the d-th of 24 neighbours, -1 outside */
{
    int i = c / W + DI[d & 7] * (1 + d / 8), j = c % W + DJ[d & 7] * (1 + d / 8), e = RAD + 3;
    return i < e || j < e || i >= H - e || j >= W - e ? -1 : i * W + j;
}
int main(int n, char **v)
{
    if (n < 12) return 1;
    X0 = atof(v[2]); Z0 = atof(v[3]); W = atoi(v[4]); H = atoi(v[5]); RES = atof(v[6]);
    RAD = (int)lroundf(atof(v[7]) / RES); RAD2 = RAD * RAD;
    FILE *f = fopen(v[1], "rb"); if (!f) return 1;
    long N = (long)W * H; body = calloc(N, 16); head = malloc(N * 4); cap = 2 * N; s = malloc(cap * sizeof *s);
    for (long c = 0; c < N; c++) head[c] = -1;
    float t[9], fine = RES * 0.6f;
    while (fread(t, 36, 1, f) == 1) {
        float *a = t, *b = t + 3, *c = t + 6;
        float x0 = fminf(a[0], fminf(b[0], c[0])), x1 = fmaxf(a[0], fmaxf(b[0], c[0])), z0 = fminf(a[2], fminf(b[2], c[2])), z1 = fmaxf(a[2], fmaxf(b[2], c[2]));
        if (x1 < X0 || x0 > X0 + W * RES || z1 < Z0 || z0 > Z0 + H * RES || fminf(a[1], fminf(b[1], c[1])) > 12) continue;
        float u[3], w[3]; for (int k = 0; k < 3; k++) { u[k] = b[k] - a[k]; w[k] = c[k] - a[k]; }
        float nx = u[1] * w[2] - u[2] * w[1], ny = u[2] * w[0] - u[0] * w[2], nz = u[0] * w[1] - u[1] * w[0], nl = sqrtf(nx * nx + ny * ny + nz * nz);
        if (nl < 1e-9f) continue;
        float lu = sqrtf(u[0] * u[0] + u[1] * u[1] + u[2] * u[2]), lw = sqrtf(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]);
        if (lu * lw < 4e4f) {                                        /* bigger ones are the ground far below the body */
            int nu = (int)ceilf(lu / fine) + 1, nw = (int)ceilf(lw / fine) + 1;
            for (int p = 0; p <= nu; p++) for (int q = 0; q <= nw; q++) {
                float e = (float)p / nu, g = (float)q / nw; if (e + g > 1.0001f) break;
                fill(a[0] + e * u[0] + g * w[0], a[1] + e * u[1] + g * w[1], a[2] + e * u[2] + g * w[2]);
            }
        }
        if (fabsf(ny) < 1e-9f) continue;
        int j0 = (int)fmaxf(0, floorf((x0 - X0) / RES)), j1 = (int)fminf(W - 1, floorf((x1 - X0) / RES)), i0 = (int)fmaxf(0, floorf((z0 - Z0) / RES)), i1 = (int)fminf(H - 1, floorf((z1 - Z0) / RES));
        float d = u[0] * w[2] - u[2] * w[0];
        for (int i = i0; i <= i1; i++) for (int j = j0; j <= j1; j++) {
            float x = X0 + (j + .5f) * RES, z = Z0 + (i + .5f) * RES, e = ((x - a[0]) * w[2] - (z - a[2]) * w[0]) / d, g = (u[0] * (z - a[2]) - u[2] * (x - a[0])) / d;
            if (e < -1e-4f || g < -1e-4f || e + g > 1.0002f) continue;
            float y = a[1] + e * u[1] + g * w[1];
            if (y <= 12 && y >= -0.5f) surface((long)i * W + j, y, fabsf(ny) / nl >= 0.7071f);
        }
    }
    fclose(f);
    for (long c = 0; c < N; c++) surface(c, SAFETY, 1);
    int *q = malloc(ns * 4); long a = 0, b = 0, reached;
    int st[20000], nst = 0;
    for (int k = 9; k + 2 < n && nst < 20000; k += 3) {
        int j = (int)((atof(v[k]) - X0) / RES), i = (int)((atof(v[k + 1]) - Z0) / RES), best = -1; float y = atof(v[k + 2]);
        if (i < 0 || j < 0 || i >= H || j >= W) continue;
        for (int m = head[(long)i * W + j]; m >= 0; m = s[m].next) if (s[m].h < y + .3f && (best < 0 || s[m].h > s[best].h)) best = m;
        if (best >= 0 && !s[best].to && fits(j, i, s[best].h)) { st[nst++] = best; s[best].to = 1; q[b++] = best; }
    }
    if (!nst) { fprintf(stderr, "no start stands free\n"); return 3; }
    while (a < b) { int k = q[a++]; for (int d = 0; d < 24; d++) { int c = near_cell(s[k].cell, d); if (c < 0) continue; int m = step(k, c); if (m >= 0 && !s[m].to) { s[m].to = 1; q[b++] = m; } } }
    reached = b; a = b = 0;
    for (int k = 0; k < nst; k++) { s[st[k]].back = 1; q[b++] = st[k]; }
    while (a < b) { int k = q[a++]; for (int d = 0; d < 24; d++) { int c = near_cell(s[k].cell, d); if (c < 0) continue;
        for (int m = head[c]; m >= 0; m = s[m].next) if (s[m].to && !s[m].back && step(m, s[k].cell) == k) { s[m].back = 1; q[b++] = m; } } }
    f = fopen(v[8], "wb"); if (!f) return 1;
    for (long k = 0; k < ns; k++) if (s[k].to) {
        float o[4] = {X0 + (s[k].cell % W + .5f) * RES, Z0 + (s[k].cell / W + .5f) * RES, s[k].h, s[k].back};
        fwrite(o, 16, 1, f);
    }
    fclose(f);
    printf("%d starts, %ld surfaces, %ld reached, %ld without a way back\n", nst, ns, reached, reached - b);
    return 0;
}
