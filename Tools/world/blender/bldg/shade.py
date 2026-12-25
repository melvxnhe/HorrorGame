"""shade.py - what the small parts of a house carry in their mesh for the shader Iwatsuki/House Part: how open every corner is, which sides of a face are free edges
and which touch something, metres along the piece, tone, wear, and the normals of round and bevelled pieces (owner: buildings, P0).

house(...)  once per building, in its own frame, before it is turned into the world (buildings.build_mesh): rays against the whole house. Result: MB.X, one entry per face.
dress(...)  when a mesh becomes an object (core.MB.to_object): everything else, from the faces alone. A mesh that never saw house() (far town, other callers) is simply open.

In the mesh, for faces of the paint atlas:
  colour  R open (1 = nothing near), G number of the piece (0..1, any), B wear (0 = new .. 1 = never cared for), A number of the paint / 255
  UV 0    metres from the left and the lower side of the face, UV 2 (third layer; the second is the lightmap's) from the right and the upper one. "Left to right" is the longest side of
          the face, "lower" is lower where the face stands. The sign and size say what the side is:  d = a free edge, -(d + 2 mm) = it touches something, d + 1 m = neither.
          Facets of something round: the second number runs on round the piece, the fourth is 900
Everything is a flat function of the place on the face, so big and small triangles carry it exactly.
"""
import ctypes
import hashlib
import math
import os
import subprocess

import numpy as np

# "--fast": no rays at all (open everywhere, sides from the faces alone). BLDG_SHADE=0 does the same for callers without a command line.
FAST = os.environ.get("BLDG_SHADE") == "0"
REACH = 0.45                # m: farther things are the light map's
SPOTS = ((0.12, 0.25, 0.25), (0.12, 0.25, 0.75), (0.60, 0.40, 0.25), (0.60, 0.40, 0.75))       # places that speak for a corner: along the face at most x m and at most this share, across this share of its half
ROUND = 0.30                # cosine: faces that meet flatter than 72 degrees are one round piece
WEAR = {"s40": 0.76, "s50": 0.64, "h1": 0.50, "h10": 0.34, "r1": 0.16}
STATS = {"corners": 0, "seconds": 0.0}

C_SOURCE = r"""
// rays against one house: a tree over its triangles, nearest hit within a short distance. Plain C, no flags that change the arithmetic: the same bytes on every machine.
#include <math.h>
#include <pthread.h>
#include <stdlib.h>
#include <string.h>
typedef struct { float lo[3], hi[3]; int a, n; } Node;                /* n > 0: triangles a .. a + n, else children a and a + 1 */
typedef struct { Node *node; float *t; int nn; } Tree;                /* t: corner, edge 1, edge 2 */
static void grow(Tree *T, const float *c, int *id, const float *v, int me)
{
    Node *N = &T->node[me]; int a = N->a, n = N->n, k, i, ax = 0; float lo[3] = {1e30f, 1e30f, 1e30f}, hi[3] = {-1e30f, -1e30f, -1e30f}, cl[3], ch[3];
    memcpy(cl, lo, 12); memcpy(ch, hi, 12);
    for (i = a; i < a + n; i++) for (k = 0; k < 3; k++) {
        const float *q = v + 9 * id[i]; float s = c[3 * id[i] + k]; int j; for (j = 0; j < 3; j++) { if (q[3 * j + k] < lo[k]) lo[k] = q[3 * j + k]; if (q[3 * j + k] > hi[k]) hi[k] = q[3 * j + k]; }
        if (s < cl[k]) cl[k] = s; if (s > ch[k]) ch[k] = s; }
    for (k = 0; k < 3; k++) { N->lo[k] = lo[k] - 1e-5f; N->hi[k] = hi[k] + 1e-5f; if (ch[k] - cl[k] > ch[ax] - cl[ax]) ax = k; }
    if (n <= 4 || ch[ax] - cl[ax] < 1e-6f) return;
    { float m = 0.5f * (cl[ax] + ch[ax]); int l = a, r = a + n - 1; while (l <= r) { if (c[3 * id[l] + ax] < m) l++; else { int t = id[l]; id[l] = id[r]; id[r--] = t; } }
      if (l == a || l == a + n) l = a + n / 2;
      { int q = T->nn; T->nn += 2; T->node[q].a = a; T->node[q].n = l - a; T->node[q + 1].a = l; T->node[q + 1].n = a + n - l; N->a = q; N->n = 0; grow(T, c, id, v, q); grow(T, c, id, v, q + 1); } }
}
void *shade_tree(const float *v, int n)
{
    Tree *T = malloc(sizeof *T); int *id = malloc(sizeof(int) * (n + 1)), i, k; float *c = malloc(sizeof(float) * 3 * (n + 1)); T->node = malloc(sizeof(Node) * (2 * n + 2)); T->t = malloc(sizeof(float) * 9 * (n + 1)); T->nn = 1;
    for (i = 0; i < n; i++) { id[i] = i; for (k = 0; k < 3; k++) c[3 * i + k] = (v[9 * i + k] + v[9 * i + 3 + k] + v[9 * i + 6 + k]) / 3; }
    T->node[0].a = 0; T->node[0].n = n; grow(T, c, id, v, 0);
    for (i = 0; i < n; i++) { const float *q = v + 9 * id[i]; for (k = 0; k < 3; k++) { T->t[9 * i + k] = q[k]; T->t[9 * i + 3 + k] = q[3 + k] - q[k]; T->t[9 * i + 6 + k] = q[6 + k] - q[k]; } }
    free(id); free(c); return T;
}
void shade_free(void *p) { Tree *T = p; free(T->node); free(T->t); free(T); }
static float nearest(const Tree *T, const float *o, const float *d, float tmax)
{
    float inv[3], best = tmax; int st[96], sp = 0, k; for (k = 0; k < 3; k++) inv[k] = 1.0f / (fabsf(d[k]) < 1e-9f ? (d[k] < 0 ? -1e-9f : 1e-9f) : d[k]); st[sp++] = 0;
    while (sp) {
        const Node *N = &T->node[st[--sp]]; float a = 0, b = best; for (k = 0; k < 3; k++) { float x = (N->lo[k] - o[k]) * inv[k], y = (N->hi[k] - o[k]) * inv[k]; if (x > y) { float z = x; x = y; y = z; } if (x > a) a = x; if (y < b) b = y; }
        if (a > b) continue; if (!N->n) { st[sp++] = N->a; st[sp++] = N->a + 1; continue; }
        for (k = N->a; k < N->a + N->n; k++) {
            const float *q = T->t + 9 * k, *e = q + 3, *f = q + 6; float px = d[1] * f[2] - d[2] * f[1], py = d[2] * f[0] - d[0] * f[2], pz = d[0] * f[1] - d[1] * f[0], det = e[0] * px + e[1] * py + e[2] * pz, i, sx, sy, sz, u, w, qx, qy, qz, t;
            if (fabsf(det) < 1e-12f) continue; i = 1.0f / det; sx = o[0] - q[0]; sy = o[1] - q[1]; sz = o[2] - q[2]; u = (sx * px + sy * py + sz * pz) * i; if (u < 0 || u > 1) continue;
            qx = sy * e[2] - sz * e[1]; qy = sz * e[0] - sx * e[2]; qz = sx * e[1] - sy * e[0]; w = (d[0] * qx + d[1] * qy + d[2] * qz) * i; if (w < 0 || u + w > 1) continue;
            t = (f[0] * qx + f[1] * qy + f[2] * qz) * i; if (t > 0 && t < best) best = t; }
    }
    return best;
}
typedef struct { const Tree *T; const float *o, *n, *d, *w; float reach; int rays, from, to; float *out; } Job;
static void *open_job(void *p)
{
    Job *j = p; int i, r; for (i = j->from; i < j->to; i++) {
        const float *n = j->n + 3 * i; float h[3] = {0, 0, 1}, t[3], b[3], l, s = 0, ws = 0; if (fabsf(n[2]) > 0.9f) { h[0] = 1; h[2] = 0; }
        t[0] = h[1] * n[2] - h[2] * n[1]; t[1] = h[2] * n[0] - h[0] * n[2]; t[2] = h[0] * n[1] - h[1] * n[0]; l = 1.0f / sqrtf(t[0] * t[0] + t[1] * t[1] + t[2] * t[2]); t[0] *= l; t[1] *= l; t[2] *= l;
        b[0] = n[1] * t[2] - n[2] * t[1]; b[1] = n[2] * t[0] - n[0] * t[2]; b[2] = n[0] * t[1] - n[1] * t[0];
        for (r = 0; r < j->rays; r++) { const float *q = j->d + 3 * r; float d[3], w, h2; int k; for (k = 0; k < 3; k++) d[k] = t[k] * q[0] + b[k] * q[1] + n[k] * q[2];
            w = 0.35f + 0.65f * (0.5f + 0.5f * d[2]); h2 = nearest(j->T, j->o + 3 * i, d, j->reach); ws += w; s += w * (h2 >= j->reach ? 1.0f : sqrtf(h2 / j->reach)); }      /* most light outdoors comes from above */
        j->out[i] = s / ws; }
    return 0;
}
static void *hit_job(void *p) { Job *j = p; int i; for (i = j->from; i < j->to; i++) j->out[i] = nearest(j->T, j->o + 3 * i, j->d + 3 * i, j->w[i]); return 0; }
static void run(void *(*f)(void *), Job j, int n, int threads)
{
    pthread_t th[16]; Job q[16]; int i; if (threads > 16) threads = 16; for (i = 0; i < threads; i++) { q[i] = j; q[i].from = (int)((long)n * i / threads); q[i].to = (int)((long)n * (i + 1) / threads); if (i) pthread_create(&th[i], 0, f, &q[i]); }
    f(&q[0]); for (i = 1; i < threads; i++) pthread_join(th[i], 0);
}
void shade_open(void *T, int n, const float *o, const float *nn, const float *dirs, int rays, float reach, float *out, int threads) { Job j = {T, o, nn, dirs, 0, reach, rays, 0, 0, out}; run(open_job, j, n, threads); }
void shade_hit(void *T, int n, const float *o, const float *d, const float *far_, float *out, int threads) { Job j = {T, o, 0, d, far_, 0, 0, 0, 0, out}; run(hit_job, j, n, threads); }
"""
_LIB = None


def lib():
    """The C part, compiled once per version into ~/.cache. None without a compiler: then everything is open, and a line says so."""
    global _LIB
    if _LIB is None:
        d = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "iw_bldg"); so = os.path.join(d, "shade_%s.so" % hashlib.sha1(C_SOURCE.encode()).hexdigest()[:12]); _LIB = False
        try:
            if not os.path.exists(so):
                os.makedirs(d, exist_ok=True); tmp = "%s.%d" % (so, os.getpid())
                subprocess.run(["cc", "-O2", "-fPIC", "-shared", "-ffp-contract=off", "-x", "c", "-", "-o", tmp, "-lm", "-lpthread"], input=C_SOURCE.encode(), check=True, capture_output=True); os.replace(tmp, so)
            _LIB = ctypes.CDLL(so); _LIB.shade_tree.restype = ctypes.c_void_p
        except (OSError, subprocess.CalledProcessError) as e:
            print("[world] shade.py: no C compiler (%s): the small parts get no corner shade" % str(e)[:120])
    return _LIB or None


def _p(a):
    return a.ctypes.data_as(ctypes.c_void_p)


def _dirs(n):
    """Directions round +Z, more towards the middle as a matt surface sees them; always the same."""
    i = np.arange(n); r = np.sqrt((i + 0.5) / n); a = i * 2.399963; return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1).astype(np.float32)


class Rays:
    def __init__(self, tris, threads=2):
        self.t = np.ascontiguousarray(tris, np.float32).reshape(-1, 9); self.threads = threads; self.h = ctypes.c_void_p(lib().shade_tree(_p(self.t), len(self.t)))

    def close(self):
        lib().shade_free(self.h)

    def open(self, o, n, rays=16, reach=REACH):
        o, n = (np.ascontiguousarray(x, np.float32) for x in (o, n)); out = np.empty(len(o), np.float32); d = _dirs(rays); lib().shade_open(self.h, len(o), _p(o), _p(n), _p(d), rays, ctypes.c_float(reach), _p(out), self.threads); return out

    def hit(self, o, d, far):
        """Distance to the first thing, or `far`."""
        o, d = (np.ascontiguousarray(x, np.float32) for x in (o, d)); far = np.ascontiguousarray(np.broadcast_to(np.float32(far), len(o)).copy()); out = np.empty(len(o), np.float32); lib().shade_hit(self.h, len(o), _p(o), _p(d), _p(far), _p(out), self.threads); return out


# ------------------------------------------------------------------------------------------------ the faces of a mesh as arrays
class Faces:
    """Corners of all faces of an MB, one after another: v[corner], first[face], count[face], face[corner], after[corner] = the next corner of the same face."""

    def __init__(self, mb):
        V = np.array(mb.V, np.float64).reshape(-1, 3); self.count = np.fromiter((len(f) for f in mb.F), np.int64, len(mb.F)); self.idx = np.fromiter((i for f in mb.F for i in f), np.int64, int(self.count.sum()))
        self.v = V[self.idx]; self.first = np.concatenate([[0], np.cumsum(self.count)[:-1]]).astype(np.int64) if len(self.count) else np.zeros(0, np.int64); self.face = np.repeat(np.arange(len(mb.F)), self.count); n = len(self.idx)
        self.after = np.arange(1, n + 1); self.after[self.first + self.count - 1] = self.first; a, b = self.v, self.v[self.after]
        c = np.stack([(a[:, 1] - b[:, 1]) * (a[:, 2] + b[:, 2]), (a[:, 2] - b[:, 2]) * (a[:, 0] + b[:, 0]), (a[:, 0] - b[:, 0]) * (a[:, 1] + b[:, 1])], 1); s = np.add.reduceat(c, self.first) if n else np.zeros((0, 3)); l = np.linalg.norm(s, axis=1)
        self.area = l / 2; self.n = np.where(l[:, None] > 1e-12, s / np.maximum(l, 1e-12)[:, None], (0.0, 0.0, 1.0)); self.mid = np.add.reduceat(self.v, self.first) / self.count[:, None] if n else np.zeros((0, 3)); self.mi = np.array(mb.MI, np.int64)

    def weld(self):
        """One number per place, for corners less than half a millimetre apart. The odd shift keeps round measures away from the borders of the raster."""
        q = np.floor(self.v / 0.0005 + 0.3719).astype(np.int64); q -= q.min(0) if len(q) else 0; k = (q[:, 0] << 42) ^ (q[:, 1] << 21) ^ q[:, 2]; return np.unique(k, return_inverse=True)[1].reshape(-1)


def _pairs(key, most=8):
    """All ordered pairs of rows with the same key (up to `most` in a group): two index arrays."""
    o = np.argsort(key, kind="stable"); k = key[o]; A, B = [], []
    for s in range(1, most):
        m = np.nonzero(k[s:] == k[:-s])[0]
        if not len(m):
            break
        A += [o[m], o[m + s]]; B += [o[m + s], o[m]]
    return (np.concatenate(A), np.concatenate(B)) if A else (np.zeros(0, np.int64),) * 2


NONE, EDGE, TOUCH = 0, 1, 2


def sides(q, at):
    """What every side (from corner i to the next) of every face is, from the faces alone: a free edge, the inner corner to another face, or nothing worth drawing (it goes on, or nobody knows)."""
    a, b = at, at[q.after]; N = int(at.max()) + 1 if len(at) else 1; i, j = _pairs(np.minimum(a, b) * N + np.maximum(a, b)); kind = np.zeros(len(at), np.int8)
    m = (q.face[i] != q.face[j]) & (a[i] == b[j]); i, j = i[m], j[m]; f, g = q.face[i], q.face[j]; d = np.einsum("ij,ij->i", q.n[f], q.n[g]); out = np.einsum("ij,ij->i", q.mid[g] - q.mid[f], q.n[f])
    kind[i[(d <= ROUND) & (out > 1e-6)]] = TOUCH; kind[i[(d <= ROUND) & (out < -1e-6)]] = EDGE; kind[i[d > ROUND]] = NONE; return kind


def pieces(q, at):
    """Number of the connected piece of every face."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n = int(at.max()) + 1 if len(at) else 0; m = len(q.first); return connected_components(coo_matrix((np.ones(len(at), np.int8), (q.face, m + at)), (m + n, m + n)), directed=False)[1][:m]


def _hash01(p):
    """0..1 from a place, the same for the same millimetres."""
    r = np.round(p * 200).astype(np.int64); h = (r[:, 0] * 73856093) ^ (r[:, 1] * 19349663) ^ (r[:, 2] * 83492791); h = (h ^ (h >> 13)) * 1274126177; return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def axes(q):
    """For every face: U along its longest side, V = across, so that U x V = outwards; turned so that V (or U, when that stands) goes up."""
    a, b = q.v, q.v[q.after]; l = np.linalg.norm(b - a, axis=1); o = np.lexsort((-l, q.face)); k = o[q.first]; U = (b - a)[k] / np.maximum(l[k], 1e-9)[:, None]; V = np.cross(q.n, U); stand = np.abs(U[:, 2]) > 0.5; turn = np.where(stand, U[:, 2] < 0, V[:, 2] < -0.05); s = np.where(turn, -1.0, 1.0)[:, None]
    return U * s, V * s


# ------------------------------------------------------------------------------------------------ rays, once per house
def _solid(m):
    return not (m["cutout"] or "transparent" in m or m.get("shader") in ("Iwatsuki/Shop Pane", "Iwatsuki/Window Rim", "Iwatsuki/WallMark"))


def house(b, meshes, paints, materials, era):
    """Corner shade, touching sides, wear and piece of every painted face of `meshes` (MBs of one building in its own frame). Fills MB.X."""
    import time
    t0 = time.time(); meshes = [m for m in meshes if m is not None and m.F]
    if FAST or not meshes or lib() is None:
        return
    qs = [Faces(m) for m in meshes]; tris = [np.array([[(-60, -60, -0.004), (60, -60, -0.004), (60, 60, -0.004)], [(-60, -60, -0.004), (60, 60, -0.004), (-60, 60, -0.004)]])]
    for m, q in zip(meshes, qs):
        solid = np.array([_solid(materials[n]) for n in m.mats], bool)[q.mi]
        for k in range(1, int(q.count.max()) - 1):
            f = q.first[solid & (q.count > k + 1)]; tris.append(np.stack([q.v[f], q.v[f + k], q.v[f + k + 1]], 1))
    R = Rays(np.concatenate(tris)); base = WEAR[era] + 0.20 * (int(hashlib.md5((b["id"] + ":wear").encode()).hexdigest()[:4], 16) / 65535 - 0.5)
    for m, q in zip(meshes, qs):
        paint = np.array([n in paints for n in m.mats], bool)[q.mi]; at = q.weld(); U, V = axes(q); c = np.nonzero(paint[q.face])[0]; X = [None] * len(m.F)
        if len(c):
            f = q.face[c]; rel = q.v[c] - q.mid[f]; u, w = (np.einsum("ij,ij->i", rel, A[f]) for A in (U, V)); o = np.concatenate([q.mid[f] + U[f] * (u - np.sign(u) * np.minimum(x, 2 * share * np.abs(u)))[:, None] + V[f] * (w * (1 - y))[:, None] for x, share, y in SPOTS]) + np.tile(q.n[f] * 0.002, (len(SPOTS), 1))
            op = R.open(o, np.tile(q.n[f], (len(SPOTS), 1))).reshape(len(SPOTS), -1).mean(0); n8 = np.round(q.n[f] * 4).astype(np.int64)          # corners of one place that look the same way share their value: no seams along pipes
            key = at[c] * 729 + (n8[:, 0] + 4) * 81 + (n8[:, 1] + 4) * 9 + n8[:, 2] + 4; _, inv = np.unique(key, return_inverse=True); inv = inv.reshape(-1); ar = np.maximum(q.area[f], 1e-9); op = (np.bincount(inv, op * ar) / np.bincount(inv, ar))[inv]; STATS["corners"] += len(c)
            # sides that touch something: from just inside the side, outwards over it
            d = q.v[q.after[c]] - q.v[c]; l = np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]; out = np.cross(d / l, q.n[f]); far = np.ones(len(c), bool)
            for s in (0.3, 0.7):
                far &= R.hit(q.v[c] + d * s - out * 0.004 + q.n[f] * 0.0025, out, 0.019) < 0.0189
            touch = far & (l[:, 0] > 0.01)
            fs = np.nonzero(paint)[0]; pc = pieces(q, at)[fs]; mid = np.stack([np.bincount(pc, q.mid[fs][:, k]) / np.maximum(np.bincount(pc), 1) for k in range(3)], 1)[pc]; piece = _hash01(mid)
            dry = R.hit(q.mid[fs] + q.n[fs] * 0.03 + np.array([0, 0, 0.004]), np.tile([0.0, 0.0, 1.0], (len(fs), 1)), 2.6) < 2.59
            wear = np.clip(base + 0.26 * (_hash01(mid[:, [1, 2, 0]] + 3.7) - 0.5) + np.where(dry, -0.12, 0.05) + 0.16 * np.clip(1 - q.mid[fs][:, 2] / 0.5, 0, 1), 0.02, 1.0)
            o8 = np.round(op * 255).astype(int).tolist(); tl = touch.tolist(); i = 0
            for k, p_, w_ in zip(fs.tolist(), piece.tolist(), wear.tolist()):
                n = int(q.count[k]); X[k] = (o8[i:i + n], tl[i:i + n], p_, w_); i += n
        m.X = X
    R.close(); STATS["seconds"] += time.time() - t0


# ------------------------------------------------------------------------------------------------ what the mesh carries
SINK = 0.0015               # m: a joint of two pieces in one plane becomes a step of this depth


def joints(q, paint):
    """How far every face goes back along its normal, in steps of SINK. Pieces of one frame often cross at a corner in one plane (stile over rail). In one flat colour nobody saw that; with
    relief both fight for the same pixels. So of two painted faces that overlap in one plane the smaller one lies a little deeper, as in a real joint. Its neighbours stay: no gap opens."""
    out = np.zeros(len(q.first)); f = np.nonzero(paint & (q.area > 1e-5))[0]; far = np.einsum("ij,ij->i", q.mid[f], q.n[f])
    k = np.concatenate([np.floor(q.n[f] * 200 + 0.1373), np.floor(far / 0.0008 + 0.3719)[:, None]], 1).astype(np.int64); _, g = np.unique(k, axis=0, return_inverse=True); g = g.reshape(-1); o = np.argsort(g, kind="stable"); cut = np.nonzero(np.diff(g[o]))[0] + 1
    for part in np.split(f[o], cut):
        if len(part) < 2:
            continue
        part = part[np.lexsort((part, -np.round(q.area[part], 7)))]; n = q.n[part[0]]; e = q.v[q.after[q.first[part[0]]]] - q.v[q.first[part[0]]]; e /= max(np.linalg.norm(e), 1e-9); h = np.cross(n, e); c = np.concatenate([np.arange(q.first[i], q.first[i] + q.count[i]) for i in part]); at = np.cumsum(q.count[part]) - q.count[part]
        x, y = q.v[c] @ e, q.v[c] @ h; a, b, u, w = np.minimum.reduceat(x, at), np.maximum.reduceat(x, at), np.minimum.reduceat(y, at), np.maximum.reduceat(y, at); lev = np.zeros(len(part), int)
        for i in range(1, len(part)):
            hit = (np.minimum(b[:i], b[i]) - np.maximum(a[:i], a[i]) > 0.001) & (np.minimum(w[:i], w[i]) - np.maximum(u[:i], u[i]) > 0.001)
            if hit.any():
                used = set(lev[:i][hit].tolist()); lev[i] = next(z for z in range(len(part)) if z not in used)
        out[part] = np.minimum(lev, 4)
    return out


def dress(mb, paints, soft=()):
    """(UV 0, UV 2, colours, normals, places), one row per corner in the order of the faces. paints: {material: number}. Faces of other materials keep their UV and flat normal, get (1, 1, 1, 1) and
    no sides; the names in `soft` are pictures whose neighbouring faces shall look round too."""
    q = Faces(mb); n = len(q.idx); uv = np.fromiter((x for f in mb.UV for p in f for x in p), np.float64, 2 * n).reshape(-1, 2); uv2 = np.full((n, 2), 8.0); col = np.ones((n, 4)); nor = q.n[q.face].copy()
    num = np.array([paints.get(m, -1) for m in mb.mats], np.int64)[q.mi]; paint = num >= 0; rnd = paint | np.array([m in soft for m in mb.mats], bool)[q.mi]
    if not rnd.any():
        return uv, uv2, col, nor, q.v
    at = q.weld(); X = mb.X if len(mb.X) == len(mb.F) else [None] * len(mb.F)
    # ---- normals: a corner takes the mean of all faces of its paint that meet there flatter than ROUND, the large ones count more. So pipes are round, and a bevel carries the whole turn from one large face to the next
    i, j = _pairs(np.where(rnd[q.face], at, -1 - np.arange(n)), 14); f, g = q.face[i], q.face[j]; ok = (q.mi[f] == q.mi[g]) & (np.einsum("ij,ij->i", q.n[f], q.n[g]) > ROUND); i, g = i[ok], g[ok]; s = nor * q.area[q.face][:, None]
    for k in range(3):
        s[:, k] += np.bincount(i, q.n[g][:, k] * q.area[g], n)
    l = np.linalg.norm(s, axis=1); m = rnd[q.face] & (l > 1e-12); nor[m] = s[m] / l[m][:, None]
    if not paint.any():
        return uv, uv2, col, nor, q.v
    # ---- sides
    kind = sides(q, at); touch = np.fromiter((t for k, x in enumerate(X) for t in (x[1] if x else (False,) * int(q.count[k]))), bool, n); kind[touch] = TOUCH
    U, V = axes(q); c = np.nonzero(paint[q.face])[0]; f = q.face[c]; u, v = (np.einsum("ij,ij->i", q.v[c], A[f]) for A in (U, V)); F = len(q.first)

    def lim(x, fn, start):
        r = np.full(F, start); fn.at(r, f, x); return r
    u0, u1, v0, v1 = lim(u, np.minimum, 1e9), lim(u, np.maximum, -1e9), lim(v, np.minimum, 1e9), lim(v, np.maximum, -1e9); mu, mv = (np.einsum("ij,ij->i", q.v[q.after[c]] - q.v[c], A[f]) for A in (U, V)); L = np.maximum(np.hypot(mu, mv), 1e-9); quad = q.count[f] == 4
    side = np.zeros((F, 4), np.int8)                             # left, lower, right, upper: which corner of the face begins it does not matter, its direction tells
    for k, m in enumerate((mv / L < -0.96, mu / L > 0.96, mv / L > 0.96, mu / L < -0.96)):
        m &= quad; side[f[m], k] = kind[c][m]
    d = np.stack([u - u0[f], v - v0[f], u1[f] - u, v1[f] - v], 1); K = side[f]; e = np.where(K == EDGE, d, np.where(K == TOUCH, -d - 0.002, d + 1.0))
    # ---- round pieces: metres round the pipe instead of from the side of each facet, so that nothing breaks at the facets
    a = np.cross(U, (0.0, 0.0, 1.0)); la = np.linalg.norm(a, axis=1); a = np.where(la[:, None] > 0.3, a / np.maximum(la, 1e-9)[:, None], np.cross(U, (1.0, 0.0, 0.0))); a /= np.maximum(np.linalg.norm(a, axis=1), 1e-9)[:, None]; bb = np.cross(U, a); th = np.arctan2(np.einsum("ij,ij->i", nor[c], bb[f]), np.einsum("ij,ij->i", nor[c], a[f]))
    lo = v < (v0[f] + v1[f]) / 2; cnt = np.maximum(np.bincount(f[lo], minlength=F), 1); t0 = np.bincount(f[lo], th[lo], F) / cnt; cnt = np.maximum(np.bincount(f[~lo], minlength=F), 1); t1 = np.bincount(f[~lo], th[~lo], F) / cnt; dt = (t1 - t0 + math.pi) % (2 * math.pi) - math.pi; w = v1 - v0; r = w / np.maximum(np.abs(dt), 1e-3)
    turn = (np.abs(dt) > 0.05) & (r < 0.6) & (side[:, 1] == NONE) & (side[:, 3] == NONE); m = turn[f]; way = r[f] * (t0[f] + math.pi) * np.sign(dt[f]); e[m, 1] = (1.0 + (way % 2.0) + d[:, 1])[m]; e[m, 3] = 900.0
    uv[c] = e[:, :2]; uv2[c] = e[:, 2:]
    # ---- colours
    open_ = np.fromiter((t for k, x in enumerate(X) for t in (x[0] if x else (255,) * int(q.count[k]))), np.float64, n) / 255; mid = _hash01(q.mid)
    piece = np.fromiter((x[2] if x else -1.0 for x in X), np.float64, F); wear = np.fromiter((x[3] if x else -1.0 for x in X), np.float64, F); piece = np.where(piece < 0, mid, piece); wear = np.where(wear < 0, 0.5, wear); col[c] = np.stack([open_[c], piece[f], wear[f], num[f] / 255.0], 1)
    return uv, uv2, col, nor, q.v - q.n[q.face] * (joints(q, paint)[q.face] * SINK)[:, None]
