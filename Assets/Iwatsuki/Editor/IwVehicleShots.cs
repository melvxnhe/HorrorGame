// IwVehicleShots.cs  -  pictures of moving vehicles, their drivers and the player's seats in the baked town (graphics loop round 2, P5).
// The fixed views of IwWorldCapture show parked cars only: traffic exists in play mode alone. This batch puts vehicle prefabs of
// Assets/Iwatsuki/Generated/Traffic on the road (ground height from the chunks, light from the scene's probes, paint, lamp state, steering
// angle, open doors, figures) and hands the views to IwWorldCapture, so camera, post stack and filter are the game's.
//   Iwatsuki.EditorTools.IwVehicleShots.CaptureBatch -vehPoses <json> [-mipLimit 1] [-vehBuild mats,prefabs] + the arguments of IwWorldCapture (-iwScene, -iwRes, -iwOut, -iwNoWalk)
// JSON: { "vehicles": [ { "prefab", "pos": [x, z], "yaw", "lamps" (0 off, 1 on, 2 brake, 3 both), "paint" ("White" ...), "ind" (-1, 1, 2),
//           "top" (rider top 0-6), "crank" (deg), "people" (bus passengers), "dash" (cabin lit), "doors" (bus 0-1) } ],
//         "shots":    [ { "name", "veh": index, "local": [x, y, z], "look": [x, y, z] }            both in the vehicle's space
//                       { "name", "veh": index, "seat": "front_left", "yaw", "pitch" }              from the player's seat
//                       { "name", "pos": [x, y, z], "yaw", "pitch" } ], "only": ["Evening", "Night"] optional per shot }
// "scene" = true in a vehicle: a picture of the parked kit pieces instead (nothing is placed, only the shot's space): { "kit": "pr_keicar_010" }.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwVehicleShots
    {
        [Serializable] class Veh { public string prefab, paint, kit; public float[] pos; public float yaw, crank, doors; public int lamps, ind, top = -1, people; public bool dash; }
        [Serializable] class Shot { public string name, seat; public int veh = -1; public float[] local, look, pos; public float yaw, pitch; public string[] only; }
        [Serializable] class Spec { public Veh[] vehicles; public Shot[] shots; }

        static Spec spec;

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, name);
            return i >= 0 && i + 1 < a.Length ? a[i + 1] : null;
        }
        static Vector3 V(float[] a) { return new Vector3(a[0], a[1], a[2]); }
        static string F(float v) { return v.ToString("0.####", CultureInfo.InvariantCulture); }

        public static void CaptureBatch()
        {
            string build = Arg("-vehBuild") ?? "";                                       // "mats,prefabs": the same Editor start builds materials and vehicle prefabs first
            if (build.Contains("mats")) Debug.Log("FTF-BUILD materials " + (IwMaterialBuilder.Build() ? "ok" : "with FAIL"));
            if (build.Contains("prefabs")) Debug.Log("FTF-BUILD vehicles " + (IwWorldBuilder.BuildVehicles() ? "ok" : "with FAIL"));
            if (build != "" && Arg("-vehPoses") == null) { EditorApplication.Exit(0); return; }
            if (!Prepare()) { EditorApplication.Exit(2); return; }
            IwWorldCapture.CaptureBatch();
        }

        /// <summary>Reads -vehPoses (and -mipLimit) and places the vehicles in every scene that IwWorldCapture opens from now on.</summary>
        public static bool Prepare()
        {
            string path = Arg("-vehPoses");
            if (string.IsNullOrEmpty(path) || !File.Exists(path)) { Debug.LogError("FTF-CAPTURE vehicle poses missing: " + path); return false; }
            spec = JsonUtility.FromJson<Spec>(File.ReadAllText(path));
            int mip; if (int.TryParse(Arg("-mipLimit"), out mip)) QualitySettings.globalTextureMipmapLimit = mip;      // a machine short of memory
            IwWorldCapture.BeforeCapture -= Pose; IwWorldCapture.BeforeCapture += Pose;
            return true;
        }

        static void Pose(IwTimeSet ts)
        {
            var placed = new List<Transform>();
            foreach (var v in spec.vehicles ?? new Veh[0]) placed.Add(Place(v));
            Physics.SyncTransforms();
            var sb = new StringBuilder("[");
            foreach (var s in spec.shots ?? new Shot[0])
            {
                if (s.only != null && s.only.Length > 0 && !s.only.Contains(ts.name, StringComparer.OrdinalIgnoreCase)) continue;
                Vector3 p; Quaternion q;
                var t = s.veh >= 0 && s.veh < placed.Count ? placed[s.veh] : null;
                if (!string.IsNullOrEmpty(s.seat) && t != null)
                {
                    var a = t.GetComponentsInChildren<IwSeatAnchor>(true).FirstOrDefault(x => x.id == s.seat);
                    if (a == null) { Debug.LogError("FTF-CAPTURE no seat " + s.seat + " in " + t.name); continue; }
                    p = a.Eye; q = a.Rest * Quaternion.Euler(s.pitch, s.yaw, 0f);
                }
                else if (s.local != null && s.local.Length == 3 && t != null)
                {
                    p = t.TransformPoint(V(s.local));
                    q = Quaternion.LookRotation(t.TransformPoint(V(s.look)) - p, Vector3.up);
                }
                else if (s.pos != null && s.pos.Length == 3) { p = V(s.pos); q = Quaternion.Euler(s.pitch, s.yaw, 0f); }
                else { Debug.LogError("FTF-CAPTURE vehicle shot without a place: " + s.name); continue; }
                var e = q.eulerAngles;
                if (sb.Length > 1) sb.Append(",\n");
                sb.Append("{\"set\":\"veh\",\"name\":\"pv_" + s.name + "\",\"pos\":[" + F(p.x) + "," + F(p.y) + "," + F(p.z) + "],\"yaw\":" + F(e.y) + ",\"pitch\":" + F(e.x > 180f ? e.x - 360f : e.x) + "}");
            }
            sb.Append("]");
            string file = Path.GetFullPath("Temp/veh_shots.json");
            File.WriteAllText(file, sb.ToString());
            Environment.SetEnvironmentVariable("IW_EXTRA_SHOTS", file);                // read by IwWorldCapture right after this hook
        }

        static Transform Place(Veh v)
        {
            if (!string.IsNullOrEmpty(v.kit))
            {
                var k = UnityEngine.Object.FindObjectsByType<Transform>(FindObjectsInactive.Exclude, FindObjectsSortMode.None).FirstOrDefault(x => x.name == v.kit);
                if (k == null) Debug.LogError("FTF-CAPTURE kit piece missing: " + v.kit);
                return k;
            }
            var pf = AssetDatabase.LoadAssetAtPath<GameObject>(v.prefab.Contains("/") ? v.prefab : IwWorldBuilder.TrafficGenDir + "/" + v.prefab + ".prefab");
            if (pf == null) { Debug.LogError("FTF-CAPTURE prefab missing: " + v.prefab); return null; }
            var go = (GameObject)UnityEngine.Object.Instantiate(pf); go.name = v.prefab;
            float y = v.pos.Length > 2 ? v.pos[1] : 0f;
            if (v.pos.Length == 2) { bool real; y = IwWorldBuilder.GroundAt(new Vector2(v.pos[0], v.pos[1]), out real) ?? 0f; }
            go.transform.SetPositionAndRotation(new Vector3(v.pos[0], y, v.pos[v.pos.Length - 1]), Quaternion.Euler(0f, v.yaw, 0f));
            var rig = go.GetComponent<IwVehicleRig>();
            if (rig == null) return go.transform;
            rig.Init();
            if (!string.IsNullOrEmpty(v.paint)) rig.ApplyPaint(AssetDatabase.LoadAssetAtPath<Material>(IwWorldBuilder.TrafficMatDir + "/TL_" + v.paint + ".mat"));
            if (v.top >= 0) rig.ApplyRiderTop(AssetDatabase.LoadAssetAtPath<Material>(IwWorldBuilder.TrafficMatDir + "/TL_RiderTop_" + v.top + ".mat"));
            rig.SetLamps(v.lamps); rig.SetIndicator(v.ind, true); rig.SetFx((v.lamps & 1) != 0);
            if (rig.crank != null) { rig.crankAngle = v.crank; rig.Spin(0f, false, 0f); }
            if (rig.bus != null) { rig.bus.SetPassengers(v.people); rig.bus.SetDestination(0); rig.bus.SetNextStop(4); rig.bus.SetDoors(v.doors, v.doors); }
            var cabin = go.GetComponent<IwCabin>();
            if (cabin != null && v.dash) cabin.SetDash(true);
            return go.transform;
        }
    }
}
