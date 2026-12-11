// MenuPoseFinder.cs  -  picks the two poses of the main-menu backdrop glide (Phase C menus; lead decision: Route 122 west of the P7
// junction, looking east at the café on the NE corner of P7, 25-40 m away, eye 1.6 m on the pavement, translation < 1.5 m, yaw < 8 deg;
// RESEARCH_MENUS C.2). Reads the layout JSON (iwatsuki_layout.json: road r122, junction P7, building b_pref2_dollshop, which the café
// replaces, CAFE_DESIGN §2) and tests candidates against the scene's colliders (edit-mode physics, as IwWorldBuilder.GroundAt does):
//   ground  raycast down from 2.5 m (a start inside a building finds that building's floor, the overlap test then rejects it)
//   overlap capsule 0.35-1.75 m above the feet, radius 0.3 (props, poles, walls, buildings)
//   view    four linecasts from the eye to the café (aim point, centre at 2 m and 5 m, the junction corner at 2 m); a ray is clear when
//           it hits nothing or hits within 9 m of its target (the café itself)
// Fallback when no Route 122 candidate sees the café: the Prefectural Road 2 pavements south-west of P7 (WARN).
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
        public const float MinDistance = 25f, MaxDistance = 40f, EyeHeight = 1.6f, GlideMetres = 1.2f, GlideYawDeg = 3f;

        public sealed class Pose
        {
            public bool found, overlapA, overlapB;
            public Vector3 posA, posB, eulerA, eulerB, aim, feetA;
            public float distance;
            public int clearA, clearB;
            public string where = "", note = "";
            public float Score { get { return clearA * 10f + clearB * 10f - Mathf.Abs(distance - 32f) - (overlapA || overlapB ? 1000f : 0f); } }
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

        public static int ClearRays(Vector3 eye, Vector3[] targets)
        {
            int n = 0;
            foreach (var t in targets)
            {
                RaycastHit h;
                float dist = Vector3.Distance(eye, t);
                if (!Physics.Linecast(eye, t, out h, ~0, QueryTriggerInteraction.Ignore) || h.distance >= dist - 9f) n++;
            }
            return n;
        }

        static Vector3 Euler(Vector3 eye, Vector3 aim)
        {
            var d = aim - eye;
            float yaw = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
            float pitch = -Mathf.Atan2(d.y, new Vector2(d.x, d.z).magnitude) * Mathf.Rad2Deg;
            return new Vector3(pitch, yaw, 0f);
        }

        static Pose Evaluate(Vector2 p, Vector2 along, Vector3 aim, Vector3[] targets, string where)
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
            ps.found = true;
            return ps;
        }

        /// <summary>View targets on the café (aim point first); null when the café is not in the layout.</summary>
        public static Vector3[] Targets(out Vector3 aim)
        {
            aim = Vector3.zero;
            Vector2 centre, corner; float facing;
            if (!CafeGeometry(out centre, out corner, out facing)) return null;
            float gy = Ground(centre + 8f * Dir(facing)) ?? 0f;                 // pavement in front of the café
            var mid = (centre + corner) * 0.5f;
            aim = new Vector3(mid.x, gy + 3f, mid.y);
            return new[] { aim, new Vector3(centre.x, gy + 2f, centre.y), new Vector3(centre.x, gy + 5f, centre.y), new Vector3(corner.x, gy + 2f, corner.y) };
        }

        /// <summary>Best pose pair, or found = false with a note.</summary>
        public static Pose Find(IwLayout L)
        {
            Physics.SyncTransforms();
            Vector3 aim; var targets = Targets(out aim);
            if (targets == null) return new Pose { note = "café building not in the layout" };

            var cands = new List<Pose>();
            IwLayout.Road r122 = null, pref2 = null;
            if (L != null) foreach (var r in L.roads) { if (r.id == "r122") r122 = r; if (r.id == "pref2") pref2 = r; }
            if (r122 != null && r122.polyline.Count >= 2)
            {
                Vector2 end = r122.polyline[r122.polyline.Count - 1], prev = r122.polyline[r122.polyline.Count - 2];
                Vector2 d = (end - prev).normalized, right = new Vector2(d.y, -d.x);
                float half = r122.width * 0.5f;
                for (float s = 18f; s <= 48f; s += 1f)
                    foreach (float off in new[] { half + 0.75f, half + 0.4f, half + 1.1f })        // the 1.5 m pavement on the south side
                    {
                        var p = end - d * s + right * off;
                        float dist = Vector2.Distance(p, new Vector2(aim.x, aim.z));
                        if (dist < MinDistance || dist > MaxDistance) continue;
                        cands.Add(Evaluate(p, d, aim, targets, "Route 122 south pavement, " + s.ToString("0") + " m west of P7"));
                    }
            }
            var best = Pick(cands, 3);
            if (best != null) return best;
            if (pref2 != null && pref2.polyline.Count >= 2)
            {
                Vector2 p7 = pref2.polyline[1], start = pref2.polyline[0];
                Vector2 d = (p7 - start).normalized, right = new Vector2(d.y, -d.x);
                float half = pref2.width * 0.5f + 2f;
                for (float s = 8f; s <= 45f; s += 1f)
                    foreach (float side in new[] { 1f, -1f })
                    {
                        var p = p7 - d * s + right * half * side;
                        float dist = Vector2.Distance(p, new Vector2(aim.x, aim.z));
                        if (dist < MinDistance || dist > MaxDistance) continue;
                        cands.Add(Evaluate(p, d, aim, targets, "Prefectural Road 2 pavement (fallback), " + s.ToString("0") + " m SW of P7"));
                    }
            }
            best = Pick(cands, 3) ?? Pick(cands, 0);
            if (best == null) return new Pose { note = "no candidate within " + MinDistance + "-" + MaxDistance + " m" };
            if (best.clearA < 3) best.note = "view partly blocked (" + best.clearA + "/4 rays clear)";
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
