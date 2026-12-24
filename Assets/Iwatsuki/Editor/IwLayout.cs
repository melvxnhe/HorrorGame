// IwLayout.cs  -  typed read-only view of Assets/Iwatsuki/Layout/iwatsuki_layout.json (schema: WORLD.md "Layout JSON schema"; owner: layout).
// World grid: x east, z north, metres, y up; 2D points [x, z], 3D [x, y, z] (Unity axes). Unknown fields are ignored; missing lists are empty.
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using J = Iwatsuki.EditorTools.IwJson;

namespace Iwatsuki.EditorTools
{
    public class IwLayout
    {
        public class Spawn { public string id, note; public Vector3 pos; public float facing, pitch, eyeHeight = 1.6f; }
        public class Lamp { public string id, kind, color; public Vector3 pos; public float facing, range, intensity, reach, aim, fill = 1f; public Vector2 size; public bool mixed; public Throw second; }      // reach, aim, size: some of the small lamps only; fill: x the second light of a street lamp; second: another cone from the same head (lights_r2.py)
        /// <summary>A second cone from the head of a street lamp (layout `throw`): bearing, degrees under the horizon, cone, range, strength x core x lampFillScale.</summary>
        public class Throw { public float to, down, cone, range, strength; }
        public class Prop { public string id, kit; public Vector3 pos; public float facing; public int variant; }
        public class Veg { public string id, kind, kit; public Vector2 pos; public float height, radius, facing; public int variant; }
        public class Boundary { public string id, kind; public List<Vector2> polyline; public float height; }
        public class Road { public string id, kind; public List<Vector2> polyline; public float width; }
        /// <summary>Sound source of W§7 (layout `emitters`, WORLD.md schema): kind bell | crossing_bell | train_line | ... | cicadas | crows.
        /// `times` ("HH:MM", bell only) and `polyline` are optional. Read by the town audio (phase T, IwWorldBuilder.Town.cs).</summary>
        public class Emitter { public string id, kind; public Vector3 pos; public List<string> times = new List<string>(); public List<Vector2> polyline = new List<Vector2>(); }

        public Rect core, world;
        public readonly List<Spawn> spawns = new List<Spawn>();
        public readonly List<Lamp> lamps = new List<Lamp>();
        public readonly List<Prop> props = new List<Prop>();
        public readonly List<Veg> vegetation = new List<Veg>();
        public readonly List<Boundary> boundaries = new List<Boundary>();
        public readonly List<Road> roads = new List<Road>();
        public readonly List<Emitter> emitters = new List<Emitter>();
        public readonly List<Vector2> walkRoute = new List<Vector2>();
        public readonly List<Vector2> walkRoute2 = new List<Vector2>();     // walk_route_2 (2026-12-09): P7, Pref Rd 2 and the plaza

        /// <summary>The layout's walk routes by layout key (walk_route, walk_route_2), those with at least two points.</summary>
        public List<KeyValuePair<string, List<Vector2>>> WalkRoutes()
        {
            var r = new List<KeyValuePair<string, List<Vector2>>>();
            if (walkRoute.Count > 1) r.Add(new KeyValuePair<string, List<Vector2>>("walk_route", walkRoute));
            if (walkRoute2.Count > 1) r.Add(new KeyValuePair<string, List<Vector2>>("walk_route_2", walkRoute2));
            return r;
        }
        public int version;

        static Throw ThrowOf(object o)
        {
            var d = J.O(o); if (d == null) return null;
            return new Throw { to = J.F(d, "to"), down = J.F(d, "down"), cone = J.F(d, "cone", 60f), range = J.F(d, "range", 10f), strength = J.F(d, "strength", 1f) };
        }
        static Rect R(List<object> b) { return b != null && b.Count >= 4 ? Rect.MinMaxRect(J.F(b[0]), J.F(b[1]), J.F(b[2]), J.F(b[3])) : new Rect(-300, -300, 600, 600); }

        public static IwLayout Load(string path = IwWorldConfig.LayoutPath)
        {
            if (!File.Exists(path)) throw new FileNotFoundException("layout JSON missing: " + path);
            var root = J.O(IwJson.Parse(File.ReadAllText(path)));
            var L = new IwLayout();
            L.version = J.I(J.O(root, "meta"), "version");
            var bounds = J.O(root, "bounds");
            L.core = R(J.A(bounds, "core")); L.world = R(J.A(bounds, "world"));
            foreach (var o in J.A(root, "spawns") ?? new List<object>())
            {
                var d = J.O(o); var p = J.V3(J.Get(d, "pos")); if (p == null) continue;
                L.spawns.Add(new Spawn { id = J.S(d, "id", "spawn" + L.spawns.Count), note = J.S(d, "note", ""), pos = p.Value, facing = J.F(d, "facing"), pitch = J.F(d, "pitch"), eyeHeight = J.F(d, "eye_height", 1.6f) });
            }
            foreach (var o in J.A(root, "lamps") ?? new List<object>())
            {
                var d = J.O(o); var p = J.V3(J.Get(d, "pos")); if (p == null) continue;
                L.lamps.Add(new Lamp { id = J.S(d, "id", "lamp" + L.lamps.Count), kind = J.S(d, "kind", "pole_arm"), color = J.S(d, "color", "cool"), pos = p.Value,
                                       facing = J.F(d, "facing"), range = J.F(d, "range", 10f), intensity = J.F(d, "intensity", 1f), mixed = J.B(d, "mixed"),
                                       reach = J.F(d, "reach"), fill = J.F(d, "fill", 1f), aim = J.F(d, "aim", 62f), size = J.V2(J.Get(d, "size")) ?? Vector2.zero, second = ThrowOf(J.Get(d, "throw")) });
            }
            foreach (var o in J.A(root, "props") ?? new List<object>())
            {
                var d = J.O(o); var p = J.V3(J.Get(d, "pos")); var kit = J.S(d, "kit"); if (p == null || string.IsNullOrEmpty(kit)) continue;
                L.props.Add(new Prop { id = J.S(d, "id", "prop" + L.props.Count), kit = kit, pos = p.Value, facing = J.F(d, "facing"), variant = J.I(d, "variant") });
            }
            foreach (var o in J.A(root, "vegetation") ?? new List<object>())
            {
                var d = J.O(o); var p = J.V2(J.Get(d, "pos")); if (p == null) continue;
                L.vegetation.Add(new Veg { id = J.S(d, "id", "veg" + L.vegetation.Count), kind = J.S(d, "kind", "shrub"), kit = J.S(d, "kit"), pos = p.Value,
                                           height = J.F(d, "height", 1f), radius = J.F(d, "radius", 0.5f), facing = J.F(d, "facing"), variant = J.I(d, "variant") });
            }
            foreach (var o in J.A(root, "boundaries") ?? new List<object>())
            {
                var d = J.O(o); var pl = J.Polyline(J.Get(d, "polyline")); if (pl.Count < 2) continue;
                L.boundaries.Add(new Boundary { id = J.S(d, "id", "bnd" + L.boundaries.Count), kind = J.S(d, "kind", "invisible"), polyline = pl, height = J.F(d, "height", 2f) });
            }
            foreach (var o in J.A(root, "roads") ?? new List<object>())
            {
                var d = J.O(o); var pl = J.Polyline(J.Get(d, "polyline")); if (pl.Count < 2) continue;
                L.roads.Add(new Road { id = J.S(d, "id", "road" + L.roads.Count), kind = J.S(d, "kind", "lane"), polyline = pl, width = J.F(d, "width", 6f) });
            }
            foreach (var o in J.A(root, "emitters") ?? new List<object>())
            {
                var d = J.O(o); var p = J.V3(J.Get(d, "pos")); var kind = J.S(d, "kind"); if (p == null || string.IsNullOrEmpty(kind)) continue;
                var e = new Emitter { id = J.S(d, "id", "em" + L.emitters.Count), kind = kind, pos = p.Value, polyline = J.Polyline(J.Get(d, "polyline")) };
                foreach (var t in J.A(d, "times") ?? new List<object>()) if (t is string) e.times.Add((string)t);
                L.emitters.Add(e);
            }
            L.walkRoute.AddRange(J.Polyline(J.Get(root, "walk_route")));
            L.walkRoute2.AddRange(J.Polyline(J.Get(root, "walk_route_2")));
            return L;
        }

        /// <summary>Emitters of one kind, in layout order.</summary>
        public List<Emitter> EmittersOf(string kind) { var r = new List<Emitter>(); foreach (var e in emitters) if (e.kind == kind) r.Add(e); return r; }

        public Spawn FindSpawn(string id) { foreach (var s in spawns) if (s.id == id) return s; return spawns.Count > 0 ? spawns[0] : null; }

        public static float PolylineLength(List<Vector2> pl) { float l = 0f; for (int i = 1; i < pl.Count; i++) l += Vector2.Distance(pl[i - 1], pl[i]); return l; }

        /// <summary>Points every `step` metres along a polyline, with the unit tangent at each (x, z).</summary>
        public static List<KeyValuePair<Vector2, Vector2>> Sample(List<Vector2> pl, float step)
        {
            var r = new List<KeyValuePair<Vector2, Vector2>>();
            if (pl == null || pl.Count < 2 || step <= 0f) return r;
            float carry = 0f;
            for (int i = 1; i < pl.Count; i++)
            {
                Vector2 a = pl[i - 1], b = pl[i]; float len = Vector2.Distance(a, b); if (len < 1e-4f) continue;
                Vector2 t = (b - a) / len;
                float s = carry;
                for (; s <= len; s += step) r.Add(new KeyValuePair<Vector2, Vector2>(a + t * s, t));
                carry = s - len;                                   // distance into the next segment where the next sample falls
            }
            return r;
        }
    }
}
