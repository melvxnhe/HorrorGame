// MenuPoseFinder.cs  -  picks the two poses of the main-menu backdrop glide (Phase C menus; RESEARCH_MENUS C.2; DECISIONS FR-370).
// The title looks at the café from the pavement on the other side of Prefectural Road 2: its front faces that road, so from there one sees
// the lit window, the sign and the evening sky, and the entries of the menu stand over the dark street to the right of it. (Until FR-370 the
// finder only knew Route 122 west of P7; the houses that were built there since hide the café, so it always fell back to a far corner
// with a signal pole in the middle of the picture.)
// Reads the layout JSON (iwatsuki_layout.json: road pref2, junction P7, building b_pref2_dollshop, which the café replaces, CAFE_DESIGN §2)
// and tests candidates against the scene's colliders (edit-mode physics, as IwWorldBuilder.GroundAt does):
//   ground  raycast down from 2.5 m (a start inside a building finds that building's floor, the overlap test then rejects it)
//   overlap capsule 0.35-1.75 m above the feet, radius 0.3 (props, poles, walls, buildings)
//   view    linecasts from the eye to five points of the café's front; a ray is clear when it hits nothing or hits close to its target
//   free    rays over the whole picture: nothing nearer than NearFree metres stands in it
using System;
using System.Collections.Generic;
using System.IO;
using Iwatsuki.EditorTools;
using UnityEngine;

namespace Game.EditorTools
{
    public static class MenuPoseFinder
    {
        public const string CafeBuildingId = "b_pref2_dollshop";
        public const float MinDistance = 14f, MaxDistance = 30f, EyeHeight = 1.6f, GlideMetres = 1.2f, GlideYawDeg = 1.5f;
        /// <summary>The café stands this far left of the picture's middle (the entries are on the right), and the camera looks this much down.</summary>
        public const float TurnDeg = 14f, PitchDeg = -3.5f;
        public const float NearFree = 5f;
        /// <summary>Best spot: beside the junction, looking up the road past the café. From the other side the neighbour's bright shop window would
        /// stand behind the entries.</summary>
        public const float BestDistance = 21.5f, BestAngle = 45f, OpenTo = 14f;
        public const int MinClear = 4;

        public sealed class Pose
        {
            public bool found, overlapA, overlapB;
            public Vector3 posA, posB, eulerA, eulerB, aim, feetA;
            public float distance;
            public int clearA, clearB;            // of the five points of the front
            public int near;                      // rays over the picture that hit something nearer than NearFree (A and B)
            public int posts;                     // rays over the café's side of the picture that hit something nearer than OpenTo (A)
            public float angle;                   // from the normal of the front to the spot, degrees; positive on the junction side
            public string where = "", note = "";
            public float Score { get { return clearA * 10f + clearB * 10f - near * 4f - posts * 0.8f - Mathf.Abs(distance - BestDistance) - Mathf.Abs(angle - BestAngle) * 0.4f - (overlapA || overlapB ? 1000f : 0f); } }
        }

        static Vector2 Dir(float bearingDeg) { float r = bearingDeg * Mathf.Deg2Rad; return new Vector2(Mathf.Sin(r), Mathf.Cos(r)); }   // x east, z north

        /// <summary>Café centre and aim points from the layout. The café grows 3 m back and 1 m toward the junction (CAFE_DESIGN §2) unless a
        /// building whose id contains "cafe" is already in the layout.</summary>
        public static bool CafeGeometry(out Vector2 centre, out Vector2 corner, out float facing)
        {
            centre = corner = Vector2.zero; facing = 145f;
            string path = IwWorldConfig.LayoutPath;
            if (!File.Exists(path)) return false;
            var root = IwJson.O(IwJson.Parse(File.ReadAllText(path)));
            Dictionary<string, object> best = null;
            foreach (var o in IwJson.A(root, "buildings") ?? new List<object>())
            {
                var d = IwJson.O(o); string id = IwJson.S(d, "id", "");
                if (id.Contains("cafe")) { best = d; break; }
                if (id == CafeBuildingId) best = d;
            }
            if (best == null) return false;
            var c = IwJson.V2(IwJson.Get(best, "center")); if (c == null) return false;
            facing = IwJson.F(best, "facing", 145f);
            Vector2 f = Dir(facing), sw = Dir(facing + 90f);                 // front normal; along the front toward the junction (SW for 145)
            centre = c.Value;
            if (!IwJson.S(best, "id", "").Contains("cafe")) centre += 0.5f * sw - 1.5f * f;   // 11 x 11 doll shop -> 12 x 14 café, front line kept
            corner = centre + 7f * f + 6f * sw;                                 // front corner on the junction side
            return true;
        }

        static float? Ground(Vector2 p)
        {
            RaycastHit h;
            if (Physics.Raycast(new Vector3(p.x, 2.5f, p.y), Vector3.down, out h, 10f, ~0, QueryTriggerInteraction.Ignore)) return h.point.y;
            return null;
        }

        public static bool Overlaps(Vector3 feet)
        {
            return Physics.CheckCapsule(feet + Vector3.up * 0.35f, feet + Vector3.up * 1.75f, 0.3f, ~0, QueryTriggerInteraction.Ignore);
        }

        /// <summary>How many of `targets` the eye sees: nothing in between, or a hit within 2.5 m of the target (the front itself).</summary>
        public static int ClearRays(Vector3 eye, Vector3[] targets)
        {
            int n = 0;
            foreach (var t in targets)
            {
                RaycastHit h;
                float dist = Vector3.Distance(eye, t);
                if (!Physics.Linecast(eye, t, out h, ~0, QueryTriggerInteraction.Ignore) || h.distance >= dist - 2.5f) n++;
            }
            return n;
        }

        /// <summary>Rays over the picture (47.3 degrees high, 16:9) that hit something nearer than NearFree above knee height: a pole, a sign, a wall
        /// next to the camera.</summary>
        public static int NearHits(Vector3 eye, Vector3 euler)
        {
            int n = 0; var r = Quaternion.Euler(euler);
            for (int x = -9; x <= 9; x++)
                for (int y = -1; y <= 3; y++)
                {
                    RaycastHit h; var d = r * new Vector3(Mathf.Tan(4f * x * Mathf.Deg2Rad), Mathf.Tan(6f * y * Mathf.Deg2Rad), 1f).normalized;
                    if (Physics.Raycast(eye, d, out h, NearFree, ~0, QueryTriggerInteraction.Ignore)) n++;
                }
            return n;
        }

        /// <summary>Rays over the left and the middle of the picture, where the café stands (the entries stand on the right), that hit something
        /// nearer than OpenTo: posts and signs between the camera and the café.</summary>
        public static int PostHits(Vector3 eye, Vector3 euler)
        {
            int n = 0; var r = Quaternion.Euler(euler);
            for (int x = -36; x <= 10; x++)
                for (int y = 0; y <= 2; y++)
                {
                    RaycastHit h; var d = r * new Vector3(Mathf.Tan(x * Mathf.Deg2Rad), Mathf.Tan((1f + 8f * y) * Mathf.Deg2Rad), 1f).normalized;
                    if (Physics.Raycast(eye, d, out h, OpenTo, ~0, QueryTriggerInteraction.Ignore)) n++;
                }
            return n;
        }

        /// <summary>The picture from `eye`: the café left of the middle, slightly down.</summary>
        static Vector3 Euler(Vector3 eye, Vector3 aim)
        {
            var d = aim - eye;
            return new Vector3(PitchDeg, Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg + TurnDeg, 0f);
        }

        static Pose Evaluate(Vector2 p, Vector2 along, Vector2 front, Vector3 aim, Vector3[] targets, string where)
        {
            var ps = new Pose { where = where, aim = aim };
            float? g = Ground(p);
            if (g == null) { ps.note = "no ground"; return ps; }
            ps.feetA = new Vector3(p.x, g.Value, p.y);
            ps.posA = ps.feetA + Vector3.up * EyeHeight;
            ps.distance = Vector2.Distance(p, new Vector2(aim.x, aim.z));
            ps.overlapA = Overlaps(ps.feetA);
            ps.clearA = ClearRays(ps.posA, targets);
            Vector2 pb = p + along * GlideMetres;
            float? gb = Ground(pb);
            var feetB = new Vector3(pb.x, gb ?? g.Value, pb.y);
            ps.posB = feetB + Vector3.up * EyeHeight;
            ps.overlapB = Overlaps(feetB);
            ps.clearB = ClearRays(ps.posB, targets);
            ps.eulerA = Euler(ps.posA, aim);
            ps.eulerB = Euler(ps.posB, aim) + new Vector3(0f, GlideYawDeg, 0f);   // a slow pan on top of the dolly (RM C.2: yaw < 8 deg)
            ps.near = NearHits(ps.posA, ps.eulerA) + NearHits(ps.posB, ps.eulerB);
            ps.posts = PostHits(ps.posA, ps.eulerA);
            ps.angle = Vector2.SignedAngle(p - new Vector2(aim.x, aim.z), front);
            ps.found = true;
            return ps;
        }

        /// <summary>Points of the café's front (its middle first): window left, middle and right, the sign over it, the entrance side; null when the
        /// café is not in the layout.</summary>
        public static Vector3[] Targets(out Vector3 aim)
        {
            aim = Vector3.zero;
            Vector2 centre, corner; float facing;
            if (!CafeGeometry(out centre, out corner, out facing)) return null;
            Vector2 f = Dir(facing), sw = Dir(facing + 90f), front = centre + 7f * f;       // the café is 12 wide and 14 deep
            float gy = Ground(front + 1f * f) ?? 0f;                                        // pavement in front of the café
            Vector3 At(float along, float up) { var q = front + sw * along; return new Vector3(q.x, gy + up, q.y); }
            aim = At(0f, 1.8f);
            return new[] { aim, At(-4.5f, 1.8f), At(4.5f, 1.8f), At(-2f, 3.3f), At(2.5f, 5.5f) };
        }

        /// <summary>Best pose pair, or found = false with a note.</summary>
        public static Pose Find(IwLayout L)
        {
            Physics.SyncTransforms();
            Vector3 aim; var targets = Targets(out aim);
            if (targets == null) return new Pose { note = "café building not in the layout" };
            IwLayout.Road pref2 = null;
            if (L != null) foreach (var r in L.roads) if (r.id == "pref2") pref2 = r;
            if (pref2 == null || pref2.polyline.Count < 3) return new Pose { note = "Prefectural Road 2 not in the layout" };

            Vector2 centre, corner; float facing; CafeGeometry(out centre, out corner, out facing);
            Vector2 p7 = pref2.polyline[1], d = (pref2.polyline[2] - p7).normalized, right = new Vector2(d.y, -d.x), a2 = new Vector2(aim.x, aim.z);
            if (Vector2.Dot(right, a2 - p7) > 0f) right = -right;                          // the pavement across the road from the café
            var cands = new List<Pose>();
            for (float s = -14f; s <= 40f; s += 1f)
                foreach (float off in new[] { 0.8f, 1.4f, 2f, 2.6f })
                {
                    var p = p7 + d * s + right * (pref2.width * 0.5f + off);
                    float dist = Vector2.Distance(p, a2);
                    if (dist < MinDistance || dist > MaxDistance) continue;
                    cands.Add(Evaluate(p, d, Dir(facing), aim, targets, "pavement of Prefectural Road 2 across from the café, " + s.ToString("0") + " m from P7, " + off.ToString("0.0") + " m from the kerb"));
                }
            var best = Pick(cands, MinClear) ?? Pick(cands, 0);
            if (best == null) return new Pose { note = "no candidate within " + MinDistance + "-" + MaxDistance + " m" };
            if (best.clearA < MinClear) best.note = "view partly blocked (" + best.clearA + "/5 rays clear)";
            return best;
        }

        static Pose Pick(List<Pose> c, int minClear)
        {
            Pose b = null;
            foreach (var p in c)
            {
                if (!p.found || p.overlapA || p.overlapB || p.clearA < minClear || p.clearB < minClear) continue;
                if (b == null || p.Score > b.Score) b = p;
            }
            return b;
        }

        public static float YawDelta(Pose p) { return Mathf.Abs(Mathf.DeltaAngle(p.eulerA.y, p.eulerB.y)); }
    }
}
