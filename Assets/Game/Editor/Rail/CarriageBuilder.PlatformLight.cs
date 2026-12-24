// CarriageBuilder.PlatformLight.cs  -  the light between a train and its platform, both ways.
//   LightFrom     the platform's light on the cars: every car carries a light probe volume (FR-690)
//   Spill         the car's light on the platform: a flat piece per car, additive (FR-692, IwTrainSpill.shader, Tools/world/station/train_spill.py)
//   Beams         the light of the head and tail lamps on the track (FR-696, same shader and script)
// Both move with the train; PlatformTrain refills the volumes on the way and tells the spill how far the doors are open and where the platform ends.
using System;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.EditorTools
{
    public static partial class CarriageBuilder
    {
        /// <summary>Points of a car's light volume: along the car every 1.25 m, up about every 1.05 m, across one row on each side at ProbeRow from the
        /// middle, where the probes over the platform edge stand. One probe for 20 m of steel gave six cars six brightnesses with a step of up to 47 grey
        /// levels from car to car (C7F-1); the same probes read at these points leave steps of 4 to 9.</summary>
        public const int LightPointsX = 16, LightPointsY = 4, LightPointsZ = 2;
        const float ProbeRow = 2.05f;                                // half the box: its two points across stand at a quarter and three quarters
        const float SpillDepth = 4.5f;                               // train_spill.py DEPTH
        const float SpillGain = 10f;                                 // light on the car's floor : light on the platform

        /// <summary>The body and the doors of a train at a platform take their light from the platform's probes, point by point; mirrors look from the side of the
        /// platform (`side` +1 / -1 = car +z / -z): the probe under the car sees only the dark track.</summary>
        public static void LightFrom(GameObject train, float side, bool night = false)
        {
            foreach (Transform car in train.transform)
            {
                var a = Child(car, "LightAnchor", new Vector3(0f, RailLayout.PlatformTopY + 1.6f, side * ProbeRow)).transform;
                var body = car.Find(CarNames.Body);
                if (body == null) { Warn(null, "no body in " + car.name + ": no light volume"); continue; }
                LightVolume(body.gameObject);
                foreach (var r in car.GetComponentsInChildren<MeshRenderer>(true))
                {
                    if (r.transform != body && r.transform.parent.name != CarNames.Doors) continue;
                    r.probeAnchor = a; r.lightProbeUsage = LightProbeUsage.UseProxyVolume;
                    r.lightProbeProxyVolumeOverride = r.transform == body ? null : body.gameObject;
                }
                Spill(car, side); Beams(car, night);
            }
            SetLampsForDirection(train, +1);
        }

        /// <summary>The volume of a car. Its box is the automatic one: a box given by hand is read wrongly by this engine (FR-551). The automatic box holds every
        /// renderer from the body down that takes a volume, so two of a millimetre without a material, ProbeRow x 2 to each side, make it wide enough.</summary>
        static void LightVolume(GameObject body)
        {
            var v = body.GetComponent<LightProbeProxyVolume>(); if (v == null) v = body.AddComponent<LightProbeProxyVolume>();      // no "??": Unity fake-null
            v.boundingBoxMode = LightProbeProxyVolume.BoundingBoxMode.AutomaticLocal; v.resolutionMode = LightProbeProxyVolume.ResolutionMode.Custom;
            v.probePositionMode = LightProbeProxyVolume.ProbePositionMode.CellCenter; v.refreshMode = LightProbeProxyVolume.RefreshMode.Automatic;
            v.gridResolutionX = LightPointsX; v.gridResolutionY = LightPointsY; v.gridResolutionZ = LightPointsZ;
            foreach (int e in new[] { -1, 1 })
            {
                string name = "LightVolumeEnd" + (e < 0 ? "R" : "L"); if (body.transform.Find(name) != null) continue;
                var g = Child(body.transform, name, new Vector3(0f, 2f, e * ProbeRow * 2f)); g.transform.localScale = Vector3.one * 0.001f;
                g.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
                var r = g.AddComponent<MeshRenderer>(); r.sharedMaterials = new Material[0]; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
                r.lightProbeUsage = LightProbeUsage.UseProxyVolume; r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            }
        }

        /// <summary>What is wrong with the light between a car and its platform; null = nothing (RailTests).</summary>
        public static string PlatformLightProblem(Transform car)
        {
            var body = car.Find(CarNames.Body); var v = body.GetComponent<LightProbeProxyVolume>(); if (v == null) return "without a light volume";
            if (v.boundingBoxMode != LightProbeProxyVolume.BoundingBoxMode.AutomaticLocal) return "volume " + v.boundingBoxMode;
            if (v.gridResolutionX != LightPointsX || v.gridResolutionY != LightPointsY || v.gridResolutionZ != LightPointsZ) return "volume of " + v.gridResolutionX + " x " + v.gridResolutionY + " x " + v.gridResolutionZ;
            if (body.Find("LightVolumeEndL") == null || body.Find("LightVolumeEndR") == null) return "volume as narrow as the car";
            foreach (var r in car.GetComponentsInChildren<MeshRenderer>(true))
                if ((r.transform == body || r.transform.parent.name == CarNames.Doors) && (r.lightProbeUsage != LightProbeUsage.UseProxyVolume || r.transform != body && r.lightProbeProxyVolumeOverride != body.gameObject)) return r.name + " beside the volume";
            var l = car.Find(CarNames.Lamps); if (l != null && l.GetComponentsInChildren<MeshRenderer>(true).Count(r => r.name.Contains("Beam")) != 2) return "without the light of its lamps on the track";
            var s = car.Find(CarNames.Spill); var q = s != null ? s.GetComponent<MeshRenderer>() : null; var mat = q != null ? q.sharedMaterial : null;
            return mat == null || mat.shader.name != "Iwatsuki/Train Spill" || mat.GetTexture("_MainTex") == null ? "without its light on the platform" : null;
        }

        /// <summary>The light of one car on the platform beside it. The picture has a car between two others and one with a cab at its +x end.</summary>
        static void Spill(Transform car, float side)
        {
            var mat = SpillMaterial("Car_Spill", "CarSpill", new Color(0.94f, 1f, 0.96f), SpillGain); if (mat == null || car.Find(CarNames.Spill) != null) return;
            var lamps = car.Find(CarNames.Lamps); int cab = lamps == null ? CabNone : lamps.Find("HeadP") != null ? CabPos : CabNeg; int s = side > 0 ? 1 : -1;
            var mesh = CachedMesh("Car_Spill_C" + cab + (s > 0 ? "_L" : "_R"), () => SpillMesh(cab, s), false, null);
            var g = Child(car, CarNames.Spill); var r = AddRenderer(g, mesh, new[] { mat }, false, false, false);
            r.lightProbeUsage = LightProbeUsage.Off; r.receiveShadows = false;
        }

        static MeshKit SpillMesh(int cab, int s)
        {
            var k = new MeshKit(1); float half = RailLayout.CarLength * 0.5f, y = RailLayout.PlatformTopY + 0.012f, z0 = RailLayout.PlatformEdgeGap + 0.01f, z1 = HalfW + SpillDepth;
            Func<float, float, Vector2> uv = (x, z) =>
            {
                float u = 0.5f + (cab == CabNeg ? -x : x) / RailLayout.CarLength, d = (z - HalfW) / SpillDepth * 0.5f;
                return new Vector2(u, cab == CabNone ? 0.5f + d : 0.5f - d);
            };
            k.Quad(new Vector3(-half, y, s * z0), new Vector3(half, y, s * z0), new Vector3(half, y, s * z1), new Vector3(-half, y, s * z1), uv(-half, z0), uv(half, z0), uv(half, z1), uv(-half, z1), Vector3.up);
            return k;
        }

        const float BeamWide = 7f, BeamGain = 3f, HeadAtNight = 2f; static readonly float[] BeamLong = { 60f, 6f };                // train_spill.py BEAM_W, BEAM_L; lamp : light on the track in the evening
        static readonly Color[] BeamColour = { new Color(1f, 0.98f, 0.90f), new Color(1f, 0.07f, 0.04f) };

        /// <summary>The lamps light the track before and behind the train, as those of the town's cars light the road (Iwatsuki/Road Glow). They hang beside the lamps
        /// under names that begin and end like theirs, so whatever turns the lamps on for a direction turns these on as well. The station's lamps go down at night
        /// (NightLight) and those of the train do not, so there they count for more; the white ones twice that, or only the plate between the rails shows that they burn (FR-748).</summary>
        static void Beams(Transform car, bool night)
        {
            var lamps = car.Find(CarNames.Lamps); if (lamps == null) return;
            for (int e = -1; e <= 1; e += 2)
                for (int t = 0; t < 2; t++)
                {
                    int end = e; bool head = t == 0; string kind = head ? "Head" : "Tail", id = kind + "Beam" + (e > 0 ? "P" : "N"); if (lamps.Find(kind + (e > 0 ? "P" : "N")) == null || lamps.Find(id) != null) continue;
                    var mat = SpillMaterial("Car_Beam_" + kind + (night ? "_Night" : ""), "CarBeam", BeamColour[t], BeamGain * (night ? (head ? HeadAtNight : 1f) / StationBuilder.Cfg.NightLight : 1f)); if (mat == null) return;
                    var mesh = CachedMesh("Car_Beam_" + kind + (e > 0 ? "P" : "N"), () => BeamMesh(end, head), false, null);
                    var r = AddRenderer(Child(lamps, id), mesh, new[] { mat }, false, false, false); r.lightProbeUsage = LightProbeUsage.Off; r.receiveShadows = false;
                }
        }

        /// <summary>From the front of the car outwards, 1 cm over the rails; the part beside the track disappears in the body of the platform.</summary>
        static MeshKit BeamMesh(int e, bool head)
        {
            var k = new MeshKit(1); float x0 = e * HalfBody, len = BeamLong[head ? 0 : 1], y = RailLayout.RailTopY + 0.01f, w = BeamWide * 0.5f, v = head ? 1f : 0f;
            k.Quad(new Vector3(x0, y, -w), new Vector3(x0 + e * len, y, -w), new Vector3(x0 + e * len, y, w), new Vector3(x0, y, w), new Vector2(0f, 0.5f), new Vector2(0f, v), new Vector2(1f, v), new Vector2(1f, 0.5f), Vector3.up);
            return k;
        }

        static Material SpillMaterial(string name, string picture, Color colour, float gain)
        {
            Material m; if (s_mats.TryGetValue(name, out m) && m != null) return m;
            var sh = Shader.Find("Iwatsuki/Train Spill"); if (sh == null) { Warn(null, "shader Iwatsuki/Train Spill missing: no light of the trains on platforms and tracks"); return null; }
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(StationBuilder.ArtDir + "/" + picture + ".png"); if (tex == null) { Warn(null, "picture " + picture + ".png missing (Tools/world/station/train_spill.py)"); return null; }
            m = MakeMat(name, x =>
            {
                x.shader = sh; x.SetTexture("_MainTex", tex); x.SetColor("_Color", colour); x.SetFloat("_Gain", gain);
                x.SetFloat("_Door", 0f); x.SetVector("_Clip", new Vector4(-1e5f, 1e5f, 0f, 0f)); x.renderQueue = -1;      // the last two: PlatformTrain, per train
            });
            return s_mats[name] = m;
        }
    }
}
