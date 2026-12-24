// StationBuilder.Detail.cs  -  the parts of both stations that are seen from one metre (graphics round 2, P8; DECISIONS FR-360..): track bed,
// platform edge, canopy structure, columns, seats, gate cabinets, machine fronts, and the kit for them (boxes with rounded edges, shells).
// Rounded edges cost no lightmap: IwLightmapUv lets narrow faces read the light of the face they sit on.
// The triangles are paid by the sleepers: beyond the platforms they are part of the picture of the track (they were 40 000 of the station's
// triangles, most of them hundreds of metres away).
using System.Collections.Generic;
using UnityEngine;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== kit

        /// <summary>Clipped hedge: soft edges, its top in pieces of about 2 m that are not quite level.</summary>
        static void Hedge(MB mb, Vector3 a, Vector3 b)
        {
            bool z = b.z - a.z > b.x - a.x; float len = z ? b.z - a.z : b.x - a.x; int n = Mathf.Max(1, Mathf.RoundToInt(len / 2.2f)); var r = new Rng((uint)(Mathf.RoundToInt(a.x * 10f) * 73856093 ^ Mathf.RoundToInt(a.z * 10f) * 19349663));
            for (int i = 0; i < n; i++)
            {
                float t0 = i * len / n, t1 = (i + 1) * len / n, top = b.y + r.Range(-0.07f, 0.05f), o = r.Range(-0.04f, 0.04f); var lo = z ? V3(a.x + o, a.y, a.z + t0) : V3(a.x + t0, a.y, a.z + o); var hi = z ? V3(b.x + o, top, a.z + t1) : V3(a.x + t1, top, b.z + o);
                RBox(mb, (lo + hi) * 0.5f, Quaternion.identity, Vector3.zero, hi - lo, 0.13f, "Shrub", FNoBottom);
            }
        }

        /// <summary>A lumpy leaf mass: dome from `foot` up (whole = true: a closed crown round its middle), 7 x 3 faces, soft normals.</summary>
        static void Bush(MB mb, Vector3 foot, Vector3 size, float yaw, int seed, bool whole = false)
        {
            const int seg = 7, ring = 3; var r = new Rng((uint)(seed * 2654435761u + 5u)); var q = Yaw(yaw); var p = new Vector3[ring + 1, seg]; var n = new Vector3[ring + 1, seg]; Vector3 h = V3(size.x * 0.5f, whole ? size.y * 0.5f : size.y, size.z * 0.5f), c = whole ? foot + V3(0f, h.y, 0f) : foot;
            for (int i = 0; i <= ring; i++) for (int k = 0; k < seg; k++)
                {
                    float el = Mathf.Lerp(whole ? -78f : 0f, 90f, i / (float)ring) * Mathf.Deg2Rad, az = (k + 0.5f * (i & 1)) * Mathf.PI * 2f / seg, b = i == ring ? 1f : r.Range(0.80f, 1.10f), cx = Mathf.Pow(Mathf.Max(0f, Mathf.Cos(el)), 0.7f);
                    var d = V3(Mathf.Cos(az) * cx, Mathf.Sin(el), Mathf.Sin(az) * cx); p[i, k] = c + q * Vector3.Scale(d * b, h); n[i, k] = (q * V3(d.x / h.x, d.y / h.y, d.z / h.z)).normalized;
                }
            for (int i = 0; i < ring; i++) for (int k = 0; k < seg; k++) { int m = (k + 1) % seg; if (i == ring - 1) mb.QuadS(p[i, k], p[i, m], p[ring, 0], p[ring, 0], n[i, k], n[i, m], n[ring, 0], n[ring, 0], "Shrub"); else mb.QuadS(p[i, k], p[i, m], p[i + 1, m], p[i + 1, k], n[i, k], n[i, m], n[i + 1, m], n[i + 1, k], "Shrub"); }
        }

        /// <summary>Box with rounded edges in the frame (p, r) of its object, centre lc: one strip per edge with the normals of both faces, so
        /// light runs round it. An edge is round where both its faces are drawn.</summary>
        static void RBox(MB mb, Vector3 p, Quaternion r, Vector3 lc, Vector3 size, float rad, string mat, int faces = FAll)
        {
            var h = size * 0.5f; rad = Mathf.Min(rad, Mathf.Min(h.x, Mathf.Min(h.y, h.z)) * 0.95f);
            System.Func<int, int, bool> has = (axis, s) => (faces & (1 << (axis * 2 + (s > 0 ? 1 : 0)))) != 0;
            System.Func<int, int, Vector3> dir = (axis, s) => { var d = Vector3.zero; d[axis] = s; return r * d; };
            // corner (sx, sy, sz) of the face on `axis`: drawn in by rad along the other two axes where the neighbour face exists
            System.Func<int, int, int, int, Vector3> pt = (axis, sx, sy, sz) =>
            {
                var s = new[] { sx, sy, sz }; var q = Vector3.zero;
                for (int i = 0; i < 3; i++) q[i] = s[i] * (i == axis || !has(i, s[i]) || !has(axis, s[axis]) ? h[i] : h[i] - rad);
                return p + r * (lc + q);
            };
            for (int a = 0; a < 3; a++) for (int s = -1; s <= 1; s += 2)
            {
                if (!has(a, s)) continue; int b = (a + 1) % 3, c = (a + 2) % 3; var k = new int[4][];
                for (int i = 0; i < 4; i++) { k[i] = new int[3]; k[i][a] = s; k[i][b] = i == 0 || i == 1 ? -1 : 1; k[i][c] = i == 0 || i == 3 ? -1 : 1; }
                mb.QuadN(pt(a, k[0][0], k[0][1], k[0][2]), pt(a, k[1][0], k[1][1], k[1][2]), pt(a, k[2][0], k[2][1], k[2][2]), pt(a, k[3][0], k[3][1], k[3][2]), dir(a, s), mat);
            }
            for (int a = 0; a < 3; a++) for (int sb = -1; sb <= 1; sb += 2) for (int sc = -1; sc <= 1; sc += 2)      // edges along axis a
            {
                int b = (a + 1) % 3, c = (a + 2) % 3; if (!has(b, sb) || !has(c, sc)) continue;
                var lo = new int[3]; var hi = new int[3]; lo[a] = -1; hi[a] = 1; lo[b] = hi[b] = sb; lo[c] = hi[c] = sc; Vector3 nb = dir(b, sb), nc = dir(c, sc);
                mb.QuadS(pt(b, lo[0], lo[1], lo[2]), pt(b, hi[0], hi[1], hi[2]), pt(c, hi[0], hi[1], hi[2]), pt(c, lo[0], lo[1], lo[2]), nb, nb, nc, nc, mat);
            }
            for (int sx = -1; sx <= 1; sx += 2) for (int sy = -1; sy <= 1; sy += 2) for (int sz = -1; sz <= 1; sz += 2)
                if (has(0, sx) && has(1, sy) && has(2, sz)) { Vector3 a = pt(0, sx, sy, sz), b = pt(1, sx, sy, sz), c = pt(2, sx, sy, sz); mb.QuadS(a, b, c, c, dir(0, sx), dir(1, sy), dir(2, sz), dir(2, sz), mat); }
        }

        /// <summary>Round post between two heights with smooth sides; no caps.</summary>
        static void Post(MB mb, float x, float z, float rad, float y0, float y1, int sides, string mat)
        {
            for (int i = 0; i < sides; i++)
            {
                float a0 = (i + 0.5f) * Mathf.PI * 2f / sides, a1 = (i + 1.5f) * Mathf.PI * 2f / sides; Vector3 d0 = V3(Mathf.Cos(a0), 0f, Mathf.Sin(a0)), d1 = V3(Mathf.Cos(a1), 0f, Mathf.Sin(a1)), c = V3(x, 0f, z);
                mb.QuadS(c + d0 * rad + Vector3.up * y0, c + d0 * rad + Vector3.up * y1, c + d1 * rad + Vector3.up * y1, c + d1 * rad + Vector3.up * y0, d0, d0, d1, d1, mat);
            }
        }

        // ================================================================== houses round the station

        /// <summary>A house of the surroundings with the facade picture of the town (Bldg_Facade: 8 cells of 4 m by 4 floors of 2.9 m, its lit windows in the
        /// emission picture). Walls in whole cells, so no window is cut; only the walls that somebody in `seen` (x, z) can see are built.
        /// Beyond 105 m a wall is one quad and the roof edge is left out.</summary>
        static void TownHouse(MB mb, float px, float pz, float w, float d, float gy, float h, bool gable, int id, Rect seen)
        {
            const float floor = 2.9f; int n = Mathf.Clamp(Mathf.RoundToInt((h - 0.3f) / floor), 2, 6); float top = gy + n * floor, hx = w * 0.5f, hz = d * 0.5f; bool far = px * px + pz * pz > 105f * 105f; string mat = "SilWall" + (Hash(id, 3, 71) < 0.5f ? "A" : "B");
            for (int s = 0; s < 4; s++)
            {
                bool ax = s < 2; float o = s % 2 == 0 ? -1f : 1f, face = ax ? px + o * hx : pz + o * hz;                 // 0, 1: faces at x; 2, 3: faces at z
                if (o > 0f ? (ax ? seen.xMax : seen.yMax) <= face : (ax ? seen.xMin : seen.yMin) >= face) continue;
                float len = ax ? d : w, u0 = Mathf.Floor(Hash(id, s, 72) * 8f) / 8f, u1 = u0 + Mathf.Max(1, Mathf.RoundToInt(len / 4f)) / 8f; var want = ax ? V3(o, 0f, 0f) : V3(0f, 0f, o);
                System.Func<float, float, Vector3> P = (t, y) => ax ? V3(face, y, pz + t * hz) : V3(px + t * hx, y, face);
                for (int k = 0; k < n; k += far ? n : k == 0 ? 2 : 1)
                {
                    int rows = far ? n : k == 0 ? 2 : 1, row = k == 0 ? (Hash(id, 0, 73) < 0.5f ? 0 : 2) : Hash(id, k, 74) < 0.5f ? 1 : 3; float y0 = gy + k * floor, y1 = y0 + rows * floor, v0 = row / 4f + 0.002f, v1 = (row + rows) / 4f - 0.002f, sh = k == 0 ? 0f : Mathf.Floor(Hash(id, k, 75) * 8f) / 8f;
                    mb.QuadW(P(-1f, y0), P(-1f, y1), P(1f, y1), P(1f, y0), new Vector2(u0 + sh, v0), new Vector2(u0 + sh, v1), new Vector2(u1 + sh, v1), new Vector2(u1 + sh, v0), want, mat);
                }
            }
            if (!gable && far) { mb.BoxMM(V3(px - hx, top - 0.1f, pz - hz), V3(px + hx, top, pz + hz), "SilRoof", FYP); return; }
            if (!gable) { mb.BoxMM(V3(px - hx - 0.12f, top, pz - hz - 0.12f), V3(px + hx + 0.12f, top + 0.35f, pz + hz + 0.12f), "SilRoof", FNoBottom); return; }
            float e = hz + 0.45f, x0 = px - hx - 0.4f, x1 = px + hx + 0.4f, rise = d * 0.25f; Vector3 r0 = V3(x0, top + rise, pz), r1 = V3(x1, top + rise, pz);
            foreach (float s in new[] { -1f, 1f }) { mb.QuadN(V3(x0, top - 0.05f, pz + s * e), r0, r1, V3(x1, top - 0.05f, pz + s * e), V3(0f, e, s * rise), "SilRoof"); Vector3 g0 = V3(s < 0f ? x0 : x1, top - 0.05f, pz - e), g1 = V3(s < 0f ? x0 : x1, top - 0.05f, pz + e), g2 = s < 0f ? r0 : r1; mb.QuadS(g0, g1, g2, g2, V3(s, 0f, 0f), V3(s, 0f, 0f), V3(s, 0f, 0f), V3(s, 0f, 0f), "SilRoof"); }
        }

        /// <summary>Window in a wall facing +z: steel frame with a sill, two sashes, a lit room behind about every second one.</summary>
        static void FacadeWindow(MB mb, float x0, float x1, float y0, float y1, float z)
        {
            int hx = Mathf.RoundToInt(x0 * 10f), hy = Mathf.RoundToInt(y0 * 10f); bool lit = Hash(hx, hy, 77) < (mb.Night ? 0.25f : 0.55f); float xm = (x0 + x1) * 0.5f;
            mb.BoxMM(V3(x0 - 0.06f, y0 - 0.06f, z), V3(x1 + 0.06f, y1 + 0.06f, z + 0.05f), "WinFrame", FXN | FXP | FYN | FYP | FZP); mb.BoxMM(V3(x0 - 0.10f, y0 - 0.11f, z), V3(x1 + 0.10f, y0 - 0.06f, z + 0.12f), "WinFrame", FNoBottom);
            if (lit) { LitWindow(mb, true, z + 0.055f, 1f, x0, x1, y0, y1, OfficeCells[Mathf.FloorToInt(Hash(hx, hy, 78) * OfficeCells.Length)], "Hi_WinCool"); return; }      // blinds, frosted glass (FR-689)
            mb.BoxMM(V3(x0, y0, z), V3(xm - 0.025f, y1, z + 0.055f), "GlassDark", FZP); mb.BoxMM(V3(xm + 0.025f, y0, z), V3(x1, y1, z + 0.055f), "GlassDark", FZP);
        }

        // ================================================================== track

        const float TrackU = 3.6f, TrackV = 4.0f;                                    // metres of the picture T_Track along and across the rails

        static Vector2 TrackUV(float x, float dz) { return new Vector2((x - RailLayout.LineX0) / TrackU, 0.5f + dz / TrackV); }

        /// <summary>One track between x0 and x1: stones with the sleepers in the picture; near the platforms (|x| up to `real`) sleepers of their
        /// own stand 7 cm proud of them, with the same picture on top. Rails with a polished running face.</summary>
        static int TrackBed(MB mb, float x0, float x1, float z, float real)
        {
            var prof = new[] { new Vector2(-1.95f, Cfg.FormationY), new Vector2(-1.40f, -0.22f), new Vector2(1.40f, -0.22f), new Vector2(1.95f, Cfg.FormationY) };
            for (int i = 0; i < 3; i++)
            {
                Vector2 a = prof[i], b = prof[i + 1];
                mb.QuadW(V3(x0, a.y, z + a.x), V3(x0, b.y, z + b.x), V3(x1, b.y, z + b.x), V3(x1, a.y, z + a.x), TrackUV(x0, a.x), TrackUV(x0, b.x), TrackUV(x1, b.x), TrackUV(x1, a.x), Vector3.up, "Track");
            }
            int n = 0, k0 = Mathf.CeilToInt((x0 - RailLayout.LineX0) / Cfg.SleeperPitch - 0.5f), k1 = Mathf.CeilToInt((x1 - RailLayout.LineX0) / Cfg.SleeperPitch - 0.5f);
            const float hw = 0.12f, len = 1.0f, y0 = -0.23f, y1 = -0.153f;
            for (int k = k0; k < k1; k++)
            {
                float x = RailLayout.LineX0 + (k + 0.5f) * Cfg.SleeperPitch; if (Mathf.Abs(x) > real) continue; n++;
                mb.QuadW(V3(x - hw, y1, z - len), V3(x - hw, y1, z + len), V3(x + hw, y1, z + len), V3(x + hw, y1, z - len), TrackUV(x - hw, -len), TrackUV(x - hw, len), TrackUV(x + hw, len), TrackUV(x + hw, -len), Vector3.up, "Track");
                foreach (float s in new[] { -1f, 1f })                              // no end faces: the picture below shows the end of the sleeper
                {
                    mb.QuadW(V3(x + s * hw, y0, z - len), V3(x + s * hw, y1, z - len), V3(x + s * hw, y1, z + len), V3(x + s * hw, y0, z + len), TrackUV(x + s * 0.085f, -len), TrackUV(x + s * 0.115f, -len), TrackUV(x + s * 0.115f, len), TrackUV(x + s * 0.085f, len), V3(s, 0f, 0f), "Track");
                }
            }
            float off = Cfg.Gauge * 0.5f + 0.0325f;
            foreach (float s in new[] { -1f, 1f })
            {
                float c = z + s * off;
                mb.BoxMM(V3(x0, -0.153f, c - 0.065f), V3(x1, -0.123f, c + 0.065f), "Rail", FYP | FZN | FZP);           // foot
                mb.BoxMM(V3(x0, -0.123f, c - 0.008f), V3(x1, -0.040f, c + 0.008f), "Rail", FZN | FZP);                 // web
                mb.BoxMM(V3(x0, -0.040f, c - 0.0325f), V3(x1, 0f, c + 0.0325f), "Rail", FZN | FZP);                   // sides of the head
                mb.BoxMM(V3(x0, -0.040f, c - 0.0325f), V3(x1, 0f, c + 0.0325f), "RailHead", FYP);
            }
            return n;
        }

        /// <summary>Stones between the tracks and beside them (z0..z1): lanes from the part of the picture without sleepers, every second one mirrored.</summary>
        static void Stones(MB mb, float x0, float x1, float z0, float z1)
        {
            int n = Mathf.Max(1, Mathf.CeilToInt((z1 - z0) / 1.8f - 1e-3f)); float w = (z1 - z0) / n; float shift = z0 * 0.37f;
            for (int i = 0; i < n; i++)
            {
                float a = z0 + i * w, b = a + w, va = i % 2 == 0 ? 1.10f : 1.10f + w, vb = i % 2 == 0 ? 1.10f + w : 1.10f;
                mb.QuadW(V3(x0, Cfg.FormationY, a), V3(x0, Cfg.FormationY, b), V3(x1, Cfg.FormationY, b), V3(x1, Cfg.FormationY, a), TrackUV(x0 + shift, va), TrackUV(x0 + shift, vb), TrackUV(x1 + shift, vb), TrackUV(x1 + shift, va), Vector3.up, "Track");
            }
        }

        /// <summary>Concrete trough for the cables with its lids, beacons between the rails (white boxes that tell the train where it is).</summary>
        static void TrackSide(MB mb, float x0, float x1, float troughZ, IEnumerable<float> tracks)
        {
            mb.BoxMM(V3(x0, Cfg.FormationY, troughZ - 0.19f), V3(x1, Cfg.FormationY + 0.13f, troughZ + 0.19f), "Trough", FYP | FZN | FZP);
            foreach (float z in tracks) foreach (float bx in new[] { -66f, -61.5f, 61.5f, 66f })
            {
                if (bx < x0 || bx >= x1) continue;
                mb.BoxMM(V3(bx - 0.26f, -0.153f, z - 0.17f), V3(bx + 0.26f, -0.085f, z + 0.17f), "SteelWhite", FNoBottom);
            }
        }

        // ================================================================== platform edge

        /// <summary>Coping stones with the white line (0 .. 0.45 m from the edge) and the yellow blocks (0.80 .. 1.20 m) along x.</summary>
        static void EdgeStrips(MB mb, float x0, float x1, float edgeZ, float inward)
        {
            const float m = 1.2f;
            foreach (var s in new[] { new Vector3(0f, 0.452f, 0.003f), new Vector3(Cfg.TactileFrom, Cfg.TactileTo, 0.005f) })
            {
                float za = edgeZ + inward * s.x, zb = edgeZ + inward * s.y, y = PTop + s.z;
                mb.QuadW(V3(x0, y, za), V3(x0, y, zb), V3(x1, y, zb), V3(x1, y, za), new Vector2(x0 / m, s.x / m), new Vector2(x0 / m, s.y / m), new Vector2(x1 / m, s.y / m), new Vector2(x1 / m, s.x / m), Vector3.up, "Edge");
            }
        }

        /// <summary>Upright face of a platform along `along` (x or z) at the other coordinate, seen from `want`: the hollow between its piers.</summary>
        static void PlatformSide(MB mb, Vector3 a, Vector3 b, float y0, float y1, Vector3 want)
        {
            const float w = 2.5f, h = 1.5f; bool x = Mathf.Abs(want.z) > 0.5f; float ua = (x ? a.x : a.z) / w, ub = (x ? b.x : b.z) / w, v0 = 1f - (PTop - y0) / h, v1 = 1f - (PTop - y1) / h;
            mb.QuadW(V3(a.x, y0, a.z), V3(a.x, y1, a.z), V3(b.x, y1, b.z), V3(b.x, y0, b.z), new Vector2(ua, v0), new Vector2(ua, v1), new Vector2(ub, v1), new Vector2(ub, v0), want, "PlatformFace");
        }

        /// <summary>Edge of the line: the wall from the track bed up to the ground outside and the concrete kerb on it that carries the fence at z. The kerb
        /// reaches over the ground, which begins 0.3 m behind the wall: without it one sees the sky through the slot (R4R-1, FR-480).
        /// s = the side of the track (+1 / -1 along z).</summary>
        static void FenceFoot(MB mb, float x0, float x1, float z, float s)
        {
            PlatformSide(mb, V3(x0, 0f, z), V3(x1, 0f, z), Cfg.FormationY, Cfg.GroundY, V3(0f, 0f, s));
            float a = z - s * 0.32f, b = z + s * 0.06f;
            mb.BoxMM(V3(x0, Cfg.GroundY - 0.10f, Mathf.Min(a, b)), V3(x1, Cfg.GroundY + 0.05f, Mathf.Max(a, b)), "Trough", FYP | FZN | FZP);
        }

        /// <summary>The four sides of a platform with the coping stone 5 cm proud of the hollow below it.</summary>
        static void PlatformSides(MB mb, float x0, float x1, float z0, float z1)
        {
            const float lip = 0.05f, th = 0.20f;
            foreach (float s in new[] { -1f, 1f })
            {
                float z = s < 0f ? z0 : z1; var w = V3(0f, 0f, s);
                PlatformSide(mb, V3(x0, 0f, z - s * lip), V3(x1, 0f, z - s * lip), Cfg.FormationY, PTop - th, w); PlatformSide(mb, V3(x0, 0f, z), V3(x1, 0f, z), PTop - th, PTop, w);
                mb.QuadN(V3(x0, PTop - th, z - s * lip), V3(x0, PTop - th, z), V3(x1, PTop - th, z), V3(x1, PTop - th, z - s * lip), Vector3.down, "PlatformFace");
                float x = s < 0f ? x0 : x1; PlatformSide(mb, V3(x, 0f, z0), V3(x, 0f, z1), Cfg.FormationY, PTop, V3(s, 0f, 0f));
            }
        }

        // ================================================================== canopy

        /// <summary>Which tubes burn: the light of group k (5 m of canopy). They are not all of one age (LI-9); at night the station keeps every second
        /// group, so the platform is pools of light with the dark between them.</summary>
        static float CanopyGroup(int k, bool night)
        {
            float age = new[] { 1.10f, 0.80f, 1.0f, 0.65f, 1.05f, 0.9f, 0.75f }[((k % 7) + 7) % 7];
            return night ? ((k & 1) == 1 ? 0f : age) : (k == 5 ? 0f : age);
        }
        static int CanopyGroupAt(float x, float x0) { return Mathf.FloorToInt((x - x0) / 5f + 1e-3f); }

        /// <summary>Tube fitting under the canopy: a white reflector with sloping sides and the tube cover between them; dark when its group is off.</summary>
        static void TubeFitting(MB mb, float x, float z, float y, bool on)
        {
            const float hl = 0.62f, w0 = 0.05f, w1 = 0.12f, h = 0.085f;
            foreach (float s in new[] { -1f, 1f })
            {
                mb.QuadN(V3(x - hl, y, z + s * w0), V3(x + hl, y, z + s * w0), V3(x + hl, y - h, z + s * w1), V3(x - hl, y - h, z + s * w1), V3(0f, 0.3f, s), "SteelWhite");
                mb.QuadN(V3(x - hl, y - h, z + s * w1), V3(x + hl, y - h, z + s * w1), V3(x + hl, y - h + 0.012f, z + s * 0.045f), V3(x - hl, y - h + 0.012f, z + s * 0.045f), Vector3.down, "SteelWhite");
                mb.QuadN(V3(x + s * hl, y, z - w0), V3(x + s * hl, y, z + w0), V3(x + s * hl, y - h, z + w1), V3(x + s * hl, y - h, z - w1), V3(s, 0f, 0f), "SteelWhite");
            }
            mb.BoxMM(V3(x - hl + 0.02f, y - h - 0.012f, z - 0.045f), V3(x + hl - 0.02f, y - h + 0.012f, z + 0.045f), on ? "LedPanel" : "LedOff", FYN | FZN | FZP);
        }

        /// <summary>Cross beams every 5 m, two purlins and a cable tray under a canopy; loudspeakers and cameras on the tray.</summary>
        static void CanopySteel(MB mb, float x0, float x1, float z0, float z1, float y, float mid, System.Func<float, float, bool> blocked)
        {
            for (float x = x0 + 2.5f; x < x1; x += 5f)
            {
                if (blocked(x, 0.4f)) continue;
                mb.BoxMM(V3(x - 0.06f, y - 0.20f, z0), V3(x + 0.06f, y, z1), "SteelWhite", FXN | FXP); mb.BoxMM(V3(x - 0.09f, y - 0.215f, z0), V3(x + 0.09f, y - 0.20f, z1), "SteelWhite", FAll & ~(FZN | FZP));
            }
            int n = 0;
            for (float x = x0 + 5f; x < x1 - 2f; x += 12.5f)
            {
                if (blocked(x, 1.5f)) continue; float s = n % 2 == 0 ? 1f : -1f; n++;
                var p = V3(x, y - 0.33f, mid + s * 0.62f); LBox(mb, p, Quaternion.Euler(22f * s, 0f, 0f), Vector3.zero, V3(0.26f, 0.17f, 0.15f), "SteelWhite"); mb.BoxMM(p + V3(-0.015f, 0.05f, -0.015f), p + V3(0.015f, 0.34f, 0.015f), "SteelWhite", FXN | FXP | FZN | FZP);
                if (n % 2 == 1) { var c = V3(x + 1.6f, y - 0.30f, mid + 0.55f); mb.Cyl(c, 0.07f, 0.09f, 8, "BoardBox", false); mb.BoxMM(c + V3(-0.02f, 0.09f, -0.02f), c + V3(0.02f, 0.32f, 0.02f), "SteelWhite", FXN | FXP | FZN | FZP); mb.BoxMM(c + V3(-0.06f, -0.02f, -0.06f), c + V3(0.06f, 0f, 0.06f), "BoardBox"); }
            }
        }

        /// <summary>Column of a canopy: round, painted in three colours (foot, band, shaft), with a flange, bolts' plate and a conduit up one side.</summary>
        static void CanopyColumn(MB mb, float x, float z, float yBand0, float yBand1, float yTop, string foot, string band)
        {
            const float rad = 0.165f; const int n = 10;
            Post(mb, x, z, rad, PTop, yBand0, n, foot); Post(mb, x, z, rad + 0.002f, yBand0, yBand1, n, band); Post(mb, x, z, rad, yBand1, yTop, n, "SteelWhite");
            mb.BoxMM(V3(x - 0.23f, PTop, z - 0.23f), V3(x + 0.23f, PTop + 0.025f, z + 0.23f), "Steel", FNoBottom);
            mb.BoxMM(V3(x + rad - 0.005f, PTop + 1.35f, z - 0.02f), V3(x + rad + 0.03f, yTop, z + 0.02f), "SteelWhite", FXP | FZN | FZP); mb.BoxMM(V3(x + rad - 0.01f, PTop + 1.22f, z - 0.05f), V3(x + rad + 0.055f, PTop + 1.38f, z + 0.05f), "BoardBox");
        }

        // ================================================================== seats

        // side view of a moulded seat (z forward, y up): lip, hollow, back, rolled top
        static readonly Vector2[] SeatShell = { new Vector2(0.225f, 0.395f), new Vector2(0.205f, 0.440f), new Vector2(0.13f, 0.446f), new Vector2(-0.04f, 0.424f), new Vector2(-0.150f, 0.448f), new Vector2(-0.198f, 0.545f), new Vector2(-0.232f, 0.80f), new Vector2(-0.262f, 0.845f) };

        /// <summary>Four moulded seats on a steel beam, facing local +z, the seat centre `off` m in front of the root.</summary>
        static void BenchHalf(MB mb, Vector3 p, Quaternion r, float off)
        {
            int m = SeatShell.Length; var nrm = new Vector2[m];
            for (int i = 0; i < m; i++) { var d = SeatShell[Mathf.Min(m - 1, i + 1)] - SeatShell[Mathf.Max(0, i - 1)]; nrm[i] = new Vector2(-d.y, d.x).normalized; if (nrm[i].y < 0f && i < 4) nrm[i] = -nrm[i]; if (i >= 4 && nrm[i].x < 0f) nrm[i] = -nrm[i]; }
            const float pitch = 0.45f, hw = 0.212f, inner = 0.155f, rise = 0.030f;
            for (int s = 0; s < 4; s++)
            {
                float cx = (s - 1.5f) * pitch; var xs = new[] { -hw, -inner, inner, hw };
                System.Func<int, int, Vector3> P = (i, j) => { float e = j == 0 || j == 3 ? rise * Mathf.Clamp01(Mathf.Min(i, m - 1 - i) / 2f) : 0f; return p + r * V3(cx + xs[j], SeatShell[i].y + nrm[i].y * e, off + SeatShell[i].x + nrm[i].x * e); };
                System.Func<int, int, Vector3> N = (i, j) => r * V3(j == 0 ? 0.55f : j == 3 ? -0.55f : j == 1 ? 0.22f : -0.22f, nrm[i].y, nrm[i].x);
                for (int i = 0; i + 1 < m; i++)
                {
                    for (int j = 0; j < 3; j++) mb.QuadS(P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1), N(i, j), N(i + 1, j), N(i + 1, j + 1), N(i, j + 1), "BenchSeat");
                    // underside and back
                    Vector3 a = r * V3(0f, -nrm[i].y, -nrm[i].x), b = r * V3(0f, -nrm[i + 1].y, -nrm[i + 1].x); const float t = 0.012f;
                    mb.QuadS(P(i, 0) + a * t, P(i + 1, 0) + b * t, P(i + 1, 3) + b * t, P(i, 3) + a * t, a, b, b, a, "BenchSeat");
                }
            }
            LBox(mb, p, r, V3(0f, 0.375f, off - 0.02f), V3(1.72f, 0.05f, 0.07f), "BinSteel");
            foreach (float lx in new[] { -0.62f, 0.62f })
            {
                LBox(mb, p, r, V3(lx, 0.185f, off - 0.02f), V3(0.05f, 0.34f, 0.07f), "BinSteel", FAll & ~(FYN | FYP)); LBox(mb, p, r, V3(lx, 0.018f, off - 0.01f), V3(0.07f, 0.036f, 0.42f), "BinSteel", FNoBottom);
            }
        }

        // ================================================================== gates and machines

        /// <summary>Body of a gate between two lanes, gx0..gx1 long: rounded steel cabinet on a dark plinth, a sensor strip of black glass with a thin
        /// light line and the pink line on both sides, a black glass top. End faces, height and width are those the runtime and the marks use.</summary>
        static void GateCabinet(MB mb, float gx0, float gx1, float z0, float z1, float H)
        {
            float cx = (gx0 + gx1) * 0.5f, cz = (z0 + z1) * 0.5f, L = gx1 - gx0, W = z1 - z0; var o = V3(cx, DeckY, cz); var id = Quaternion.identity;
            mb.BoxMM(V3(gx0 + 0.03f, DeckY, z0 + 0.02f), V3(gx1 - 0.03f, DeckY + 0.09f, z1 - 0.02f), "BoardBox", FXN | FXP | FZN | FZP);
            RBox(mb, o, id, V3(0f, 0.09f + (H - 0.05f - 0.09f) * 0.5f, 0f), V3(L, H - 0.05f - 0.09f, W), 0.028f, "GateBody", FXN | FXP | FZN | FZP);
            RBox(mb, o, id, V3(0f, H - 0.025f, 0f), V3(L + 0.02f, 0.05f, W + 0.014f), 0.014f, "GateGlass", FNoBottom);
            foreach (float s in new[] { -1f, 1f })
            {
                float z = cz + s * W * 0.5f; int f = s < 0f ? FZN : FZP;
                mb.BoxMM(V3(gx0 + 0.07f, DeckY + 0.66f, Mathf.Min(z, z + s * 0.003f)), V3(gx1 - 0.07f, DeckY + 0.82f, Mathf.Max(z, z + s * 0.003f)), "GateGlass", f);            // sensors
                mb.BoxMM(V3(gx0 + 0.07f, DeckY + 0.625f, Mathf.Min(z, z + s * 0.004f)), V3(gx1 - 0.07f, DeckY + 0.652f, Mathf.Max(z, z + s * 0.004f)), "GatePink", f);
                mb.BoxMM(V3(gx0 + 0.09f, DeckY + 0.836f, Mathf.Min(z, z + s * 0.004f)), V3(gx1 - 0.09f, DeckY + 0.848f, Mathf.Max(z, z + s * 0.004f)), "GateLine", f);
                mb.BoxMM(V3(cx - 0.004f, DeckY + 0.10f, Mathf.Min(z, z + s * 0.002f)), V3(cx + 0.004f, DeckY + 0.62f, Mathf.Max(z, z + s * 0.002f)), "BoardBox", f);             // joint of the doors
                foreach (float kx in new[] { -0.12f, 0.12f }) mb.BoxMM(V3(cx + kx - 0.012f, DeckY + 0.50f, Mathf.Min(z, z + s * 0.003f)), V3(cx + kx + 0.012f, DeckY + 0.524f, Mathf.Max(z, z + s * 0.003f)), "BoardBox", f);
            }
        }

        /// <summary>What gives the front of a ticket machine its depth: rounded frame round the lit page, pillars at the sides, tray for tickets and
        /// change, dark foot. Frame as MachineBody (front at local z 0, the user looks along +z).</summary>
        static void MachineFront(MB mb, Vector3 p, Quaternion r, Vector2 page)
        {
            float hw = page.x * 0.5f + 0.035f, y0 = 1.102f - page.y * 0.5f - 0.035f, y1 = 1.102f + page.y * 0.5f + 0.035f;
            foreach (float s in new[] { -1f, 1f })
            {
                RBox(mb, p, r, V3(s * hw, (y0 + y1) * 0.5f, -0.018f), V3(0.045f, y1 - y0, 0.036f), 0.010f, "MachineBody", FAll & ~FZP);
                RBox(mb, p, r, V3(s * 0.455f, 0.87f, -0.010f), V3(0.04f, 1.42f, 0.020f), 0.008f, "MachineBody", FAll & ~(FZP | FYN));
            }
            RBox(mb, p, r, V3(0f, y1, -0.024f), V3(hw * 2f + 0.045f, 0.045f, 0.048f), 0.012f, "MachineBody", FAll & ~FZP); RBox(mb, p, r, V3(0f, y0, -0.018f), V3(hw * 2f + 0.045f, 0.035f, 0.036f), 0.010f, "MachineBody", FAll & ~FZP);
            RBox(mb, p, r, V3(0f, 0.42f, -0.012f), V3(0.40f, 0.17f, 0.024f), 0.010f, "MachineBody", FAll & ~FZP); LBox(mb, p, r, V3(0f, 0.425f, -0.0245f), V3(0.33f, 0.105f, 0.002f), "BoardBox", FZN); LBox(mb, p, r, V3(0f, 0.375f, -0.035f), V3(0.33f, 0.012f, 0.03f), "BinSteel", FNoBottom);
            LBox(mb, p, r, V3(0f, 0.05f, -0.003f), V3(0.95f, 0.10f, 0.006f), "BoardBox", FZN | FYP);
        }

        // ================================================================== stairs

        /// <summary>The tiled dado of the halls on the wall beside a flight (or a landing): from floor height ya at a to yb at b, on the side `n`. yMax: where the wall
        /// behind it ends (a stair well with a glass railing has none above the deck: the tiles stood there on their own, FR-681).</summary>
        static void SlopedDado(MB mb, Vector3 a, Vector3 b, float ya, float yb, Vector3 n, float yMax = 1e9f)
        {
            const float h = 1.20f; var d = n * 0.006f; float len = (new Vector2(b.x, b.z) - new Vector2(a.x, a.z)).magnitude, u = a.x + a.z;
            if (ya + h > yMax && ya < yMax && ya > yb)                               // falls from a to b and starts above the edge: a level top as far as the slope passes yMax
            {
                float t = Mathf.Min(1f, (ya + h - yMax) / (ya - yb)), ym = Mathf.Lerp(ya, yb, t); var m = Vector3.Lerp(a, b, t); float um = u + len * t;
                mb.QuadW(V3(a.x, ya, a.z) + d, V3(a.x, yMax, a.z) + d, V3(m.x, yMax, m.z) + d, V3(m.x, ym, m.z) + d, new Vector2(u, DeckY), new Vector2(u, DeckY + yMax - ya), new Vector2(um, DeckY + h), new Vector2(um, DeckY), n, "WallInner");
                if (t >= 1f) return; a = m; ya = ym; len *= 1f - t; u = um;
            }
            mb.QuadW(V3(a.x, ya, a.z) + d, V3(a.x, ya + h, a.z) + d, V3(b.x, yb + h, b.z) + d, V3(b.x, yb, b.z) + d, new Vector2(u, DeckY), new Vector2(u, DeckY + h), new Vector2(u + len, DeckY + h), new Vector2(u + len, DeckY), n, "WallInner");
        }

        /// <summary>Dado on both walls of a StairSet: two flights with a landing between them. The steps cut into its lower edge.</summary>
        static void StairDado(MB mb, Vector3 top, Vector3 dir, float width, float run, float drop, float landing, bool left = true, bool right = true, float yMax = 1e9f)
        {
            float fr = (run - landing) * 0.5f, fd = drop * 0.5f; var side = Vector3.Cross(Vector3.up, dir).normalized;
            foreach (float s in new[] { -1f, 1f })
            {
                if (s < 0f ? !left : !right) continue; var o = top + side * (s * width * 0.5f); System.Func<float, Vector3> P = a => o + dir * a;
                const float low = 0.10f;                                            // under the nosings: no gap between dado and steps
                SlopedDado(mb, P(0f), P(fr), top.y - low, top.y - fd - low, -side * s, yMax); SlopedDado(mb, P(fr), P(fr + landing), top.y - fd - low, top.y - fd - low, -side * s); SlopedDado(mb, P(fr + landing), P(run), top.y - fd - low, top.y - drop - low, -side * s);
            }
        }
    }
}
