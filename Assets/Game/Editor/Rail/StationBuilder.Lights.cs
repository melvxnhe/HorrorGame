// StationBuilder.Lights.cs  -  spawns, edge triggers and speaker anchors; the station's lights for the bake; light probes and reflection
// probes. Lighting rules: CLAUDE.md "Lighting" (baked area lights, Mixed point lamps 3.2-4.6 m with at most 4 overlapping, soft shadows)
// and CONTRACT (station fixtures cool white = IwWorldConfig.CoolLamp). No directional light here: the lead adds the sun and the
// LightingSettings. At night every lamp runs at Cfg.NightLight (MakeLight; the picture gain is higher then, DECISIONS FR-20).
using System.Collections.Generic;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== anchors: spawns, edges, speakers

        static void BuildAnchors(Transform cols)
        {
            var spawns = Node(s_station, StationNames.Spawns).transform;
            Anchor(spawns, "FromTown", RailLayout.SpawnFromTown, Yaw(RailLayout.SpawnFromTownYaw));
            Anchor(spawns, "P1", V3(0f, PTop, P1Mid), Yaw(0f));                                  // faces track 1 (+z)
            Anchor(spawns, "Island", V3(0f, PTop, IslandMid + 1.5f), Yaw(0f));                   // faces track 3 (+z)

            var te = RailLayout.TownEdgeZ;
            Col(s_station, StationNames.TownEdge, V3((RailLayout.PlazaX.x + RailLayout.PlazaX.y) * 0.5f, RailLayout.PlazaY + 1.5f, (te.x + te.y) * 0.5f),
                V3(RailLayout.PlazaX.y - RailLayout.PlazaX.x, 3f, Mathf.Abs(te.y - te.x)), Quaternion.identity, true);
            var sx = StreetStairX;
            Col(s_station, StationNames.WestEdge, RailLayout.WestExitEdge + V3(0f, 1.5f, 0.75f), V3(sx.y - sx.x + 0.4f, 3f, 1.5f), Quaternion.identity, true);

            var sp = Node(s_station, StationNames.Speakers).transform;
            var xs = new List<float>();
            for (float x = -50f; x <= 50f + 1e-3f; x += 25f) xs.Add(InStairZoneX(x, 1f) ? StairBottomX + 2f : x);
            for (int k = 0; k < xs.Count; k++)
            {
                Anchor(sp, "P1_" + k, V3(xs[k], CanopyY - 0.45f, P1Mid + 0.6f), Quaternion.identity);
                Anchor(sp, "Island_" + k, V3(xs[k], CanopyY - 0.45f, IslandMid + 0.6f), Quaternion.identity);
            }
            var cp = new[] { V3(0f, CeilY - 0.1f, RailLayout.PassageZ.x + 6f), V3(0f, CeilY - 0.1f, -4f), V3(0f, CeilY - 0.1f, RailLayout.PassageZ.y - 6f),
                             V3((RailLayout.GateX1 + RailLayout.PaidX.y) * 0.5f, CeilY - 0.1f, (RailLayout.PaidZ.x + RailLayout.PaidZ.y) * 0.5f) };
            for (int k = 0; k < cp.Length; k++) Anchor(sp, "Concourse_" + k, cp[k], Quaternion.identity);
            Log("anchors: Spawns/FromTown " + Vs(RailLayout.SpawnFromTown) + ", P1, Island; TownEdge (trigger z " + F2(te.x) + ".." + F2(te.y) + "), WestEdge (trigger at " +
                Vs(RailLayout.WestExitEdge) + "); " + (xs.Count * 2 + cp.Length) + " speakers");
        }

        // ================================================================== lights

        static Light MakeLight(Transform parent, string name, LightType type, Vector3 pos, Quaternion rot, Color color, float intensity, float range, LightmapBakeType bake)
        {
            var t = Anchor(parent, name, pos, rot);
            var l = t.gameObject.AddComponent<Light>();
            l.type = type; l.color = color; l.intensity = s_night ? intensity * Cfg.NightLight : intensity;
            if (range > 0f) l.range = range;                                              // rectangles too: the baker cuts them hard at their range, Unity's 10 m stood as an edge across the plaza (FR-671)
            l.shadows = LightShadows.Soft;
            l.lightmapBakeType = bake;
            s_lights++;
            if (bake == LightmapBakeType.Mixed) s_mixed++;
            return l;
        }

        /// <summary>Baked lights of a stretch of canopy (group k = 5 m, Cfg.CanopyLightStep): one under every row that burns (CanopyGroup), so a wide
        /// island is lit to both edges.</summary>
        static int CanopyLights(Transform root, string name, float strength, int k, float x, params float[] rows)
        {
            float g = CanopyGroup(k, s_night) * strength * (s_night ? Cfg.CanopyNight : 1f); if (g <= 0f) return 0;
            foreach (float z in rows) MakeLight(root, name + "_" + F2(x) + "_" + F2(z), LightType.Point, V3(x, CanopyY - 0.45f, z), Quaternion.identity, Iwatsuki.EditorTools.IwWorldConfig.CoolLamp, g, Cfg.CanopyLightRange, LightmapBakeType.Baked);
            return rows.Length;
        }

        // A lamp pole carries its head on a short arm over the plaza: a lamp inside the pole lights nothing in the bake, and the shaft casts
        // no shadow at all (EmitShafts): 9 cm of steel beside the only strong lamp laid a hard black wedge over half the plaza.
        const float PoleArm = 0.85f;
        static float PoleDir(Vector2 pole, float centreX) { return pole.x > centreX ? -1f : 1f; }
        static Vector3 PoleLight(Vector2 pole, float centreX, float y) { return V3(pole.x + PoleDir(pole, centreX) * PoleArm, y, pole.y); }

        /// <summary>The shafts of the lamp poles, in a mesh of their own that casts no shadow.</summary>
        static void EmitShafts(MB shafts, Transform parent)
        {
            var go = Emit(shafts, parent); if (go != null) go.GetComponent<MeshRenderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        /// <summary>Arm, head and glowing underside of a lamp pole whose shaft ends at `top`.</summary>
        static void PoleHead(MB props, Vector2 p, float centreX, float top, string key)
        {
            float d = PoleDir(p, centreX), c = p.x + d * PoleArm, inner = c - d * 0.3f;
            props.BoxMM(V3(Mathf.Min(p.x, inner), top - 0.03f, p.y - 0.035f), V3(Mathf.Max(p.x, inner), top + 0.05f, p.y + 0.035f), key, FAll & ~(FXP | FXN));
            props.BoxMM(V3(c - 0.3f, top - 0.05f, p.y - 0.18f), V3(c + 0.3f, top + 0.08f, p.y + 0.18f), key, FAll & ~FYN);
            props.BoxMM(V3(c - 0.28f, top - 0.06f, p.y - 0.16f), V3(c + 0.28f, top - 0.05f, p.y + 0.16f), "LampHead", FYN);
        }

        static void BuildLights()
        {
            var root = Node(s_station, StationNames.Lights).transform;
            var cool = Iwatsuki.EditorTools.IwWorldConfig.CoolLamp;
            var mixed = new List<Light>();
            float mixedStairX = StairBottomX + 2f;

            // ---- platform canopies: Baked points under the tubes that burn, clear of hanging boards; Mixed at the stair feet
            int canopy = 0;
            foreach (bool p1 in new[] { true, false })
            {
                float mid = p1 ? P1Mid : IslandMid; string pn = p1 ? "P1" : "Island"; int k = -1;
                for (float x = Cfg.CanopyX0 + 2.5f; x <= Cfg.CanopyX1 - 2.5f + 1e-3f; x += Cfg.CanopyLightStep)
                {
                    k++; if (InStairZoneX(x, 0.5f) || Mathf.Abs(x - mixedStairX) < 0.5f) continue;
                    if (p1) canopy += CanopyLights(root, "Canopy_P1", Cfg.CanopyLightIntensity, k, x + (RailLayout.PlatformBoardX.Any(b => Mathf.Abs(b - x) < 1.2f) ? 2.1f : 0f), mid + 0.55f);     // beside a departure board, not left out: 10 m without a lamp was a dark hole (FR-670)
                    else canopy += CanopyLights(root, "Canopy_Island", Cfg.CanopyLightIntensity, k, x, mid - 2.3f, mid + 2.3f);
                }
                mixed.Add(StairFootLamp(root, pn + "_StairFoot", "Canopy_StairFoot_" + pn, mixedStairX, mid));
            }

            // ---- concourse: a Baked area light under every ceiling panel that burns; Mixed spots over the gates (both sides); ticket machines
            var panels = ConcoursePanels(); int area = PanelLights(root, panels, Cfg.ConcourseAreaIntensity);
            HallBounce(root, "Passage", RailLayout.PassageX.x, RailLayout.PassageX.y, RailLayout.PassageZ.x, RailLayout.PassageZ.y); HallBounce(root, "Paid", RailLayout.GateX1, RailLayout.PaidX.y, RailLayout.PaidZ.x, RailLayout.PaidZ.y);
            mixed.Add(GateSpot(root, "Mixed_Gate_Free", V3(RailLayout.GateLineX - 1.8f, CeilY, RailLayout.DepartureBoardFree.z), panels));
            mixed.Add(GateSpot(root, "Mixed_Gate_Paid", V3(RailLayout.GateX1 + 1.8f, CeilY, RailLayout.DepartureBoardPaid.z), panels));
            MachineSpot(root, "Machines", RailLayout.TicketMachine0 + V3(-0.75f, 0f, RailLayout.TicketMachinePitch)); MachineSpot(root, "FareAdjust", RailLayout.FareAdjust + V3(0.75f, 0f, 0f));
            MakeLight(root, "Booth", LightType.Point, V3((RailLayout.GateLineX + RailLayout.GateX1) * 0.5f, DeckY + 2.3f, (BoothZ0 + BoothZ1) * 0.5f), Quaternion.identity, cool, Cfg.SmallLightIntensity, 3f, LightmapBakeType.Baked);
            MakeLight(root, "Shop", LightType.Point, V3(RailLayout.PassageX.x - Cfg.WallT - 1.8f, DeckY + 2.3f, (ShopZ.x + ShopZ.y) * 0.5f), Quaternion.identity, cool, 0.8f, 5f, LightmapBakeType.Baked);

            // ---- stairs: three Baked points along every stairway, under its roof line
            int stair = 0;
            float run = RailLayout.StairRun;
            foreach (bool p1 in new[] { true, false })
            {
                var sz = StairZFor(p1); float zc = (sz.x + sz.y) * 0.5f;
                foreach (float a in new[] { 2f, run * 0.5f, run - 2f })
                {
                    float surf = DeckY - (DeckY - PTop) * a / run, roof = CeilY + (CanopyY - CeilY) * a / run;
                    MakeLight(root, "Stair_" + (p1 ? "P1" : "Island") + "_" + F2(a), LightType.Point, V3(RailLayout.StairTopX + a, Mathf.Min(surf + 2.4f, roof - 0.3f), zc), Quaternion.identity, cool, Cfg.StairLightIntensity, Cfg.StairLightRange, LightmapBakeType.Baked);
                    stair++;
                }
            }
            var sx = StreetStairX; float xc = (sx.x + sx.y) * 0.5f;
            foreach (var st in new[] { new { n = "East", zt = RailLayout.EastStairTopZ, dir = -1f, run = RailLayout.EastStairRun },
                                       new { n = "West", zt = RailLayout.WestStairTopZ, dir = 1f, run = RailLayout.WestStairRun } })
                foreach (float a in new[] { 2f, st.run * 0.5f, st.run - 2f })
                {
                    float surf = DeckY - (DeckY - RailLayout.PlazaY) * a / st.run, roof = CeilY + (RailLayout.PlazaY + 3.4f - CeilY) * a / st.run;
                    MakeLight(root, "Stair_" + st.n + "_" + F2(a), LightType.Point, V3(xc, Mathf.Min(surf + 2.4f, roof - 0.3f), st.zt + st.dir * a), Quaternion.identity, cool, Cfg.StairLightIntensity, Cfg.StairLightRange, LightmapBakeType.Baked);
                    stair++;
                }

            // ---- plaza: spot lights under the green poles (two Mixed near the town-side spawn), shelters, vending machines, police box, bike park
            var poles = PlazaPoles;
            for (int i = 0; i < poles.Length; i++)
            {
                var bake = i < 2 ? LightmapBakeType.Mixed : LightmapBakeType.Baked;
                var l = MakeLight(root, (i < 2 ? "Mixed_Plaza_" : "Plaza_") + i, LightType.Spot, PoleLight(poles[i], 0f, RailLayout.PlazaY + 5.88f), Quaternion.LookRotation(Vector3.down, Vector3.forward),
                                  cool, i < 2 ? Cfg.PlazaLampMixed : Cfg.PlazaLampBaked, Cfg.PlazaLampRange, bake);
                l.spotAngle = Cfg.PlazaLampAngle;
                if (i < 2) mixed.Add(l);
            }
            MakeLight(root, "Entrance", LightType.Point, V3(xc, RailLayout.PlazaY + 3.2f, EastStairBottomZ - 0.3f), Quaternion.identity,     // under the eave, below the name (FR 06-13)
                      Iwatsuki.EditorTools.IwWorldConfig.WarmLamp, 1.5f, Cfg.CanopyLightRange, LightmapBakeType.Baked);
            MakeLight(root, "Front_Spill", LightType.Point, V3(xc, RailLayout.PlazaY + 6.4f, EastStairBottomZ - 2.6f), Quaternion.identity, cool, 1.1f, 11f, LightmapBakeType.Baked);     // what the lit name throws on roof, gable and wings: the station stands out of the dark
            foreach (float bx in BusShelterX)
                MakeLight(root, "Shelter_" + F2(bx), LightType.Point, V3(bx, RailLayout.PlazaY + 2.3f, ShelterZ), Quaternion.identity, cool, 1.2f, 4f, LightmapBakeType.Baked);
            MakeLight(root, "Shelter_Taxi", LightType.Point, V3((TaxiShelterX.x + TaxiShelterX.y) * 0.5f, RailLayout.PlazaY + 2.35f, ShelterZ), Quaternion.identity, cool, 2.2f, 5f, LightmapBakeType.Baked);     // the lit taxi rank
            MakeLight(root, "PhoneBox", LightType.Point, PhoneBoxAt + Vector3.up * 1.78f, Quaternion.identity, new Color(0.86f, 0.95f, 0.92f), 0.8f, 6f, LightmapBakeType.Baked);      // the lamp in the telephone box
            int glows = GlowLights(root);                                             // vending machines, frames, screens, the shop window (AddGlow)
            MakeLight(root, "Koban_Lamp", LightType.Point, V3((KobanX.x + KobanX.y) * 0.5f - 0.1f, RailLayout.PlazaY + 3.15f, RailLayout.PlazaZ.y - 0.9f), Quaternion.identity, new Color(1f, 0.15f, 0.08f), 0.5f, 2.5f, LightmapBakeType.Baked);
            foreach (var t in BikeParkTubes(s_night))
                if (t.w > 0f) { bool back = t.z > RailLayout.PlazaZ.y + 4f; MakeLight(root, "BikePark_" + F2(t.x) + "_" + F2(t.y) + (back ? "_B" : ""), LightType.Point, V3(t.x, t.y - 0.35f, t.z), Quaternion.identity, cool, back ? 0.6f : 0.8f, 5f, LightmapBakeType.Baked); }      // the row at the back is the weaker one: the view from the taxi rank keeps its brightness

            // ---- the 4-Mixed-overlap rule (§10.3 step 6, bounding boxes as IwWorldBuilder.MaxBoxOverlap)
            Vector3 at; int max = MaxOverlap(mixed, out at);
            if (max > Cfg.MaxMixedOverlap) Warn("Mixed lights: " + max + " overlap at " + Vs(at) + " (rule: at most " + Cfg.MaxMixedOverlap + ")");
            Log("lights: " + s_lights + " (" + canopy + " canopy, " + area + " concourse area, " + stair + " stair, " + glows + " in front of lit pictures, " + s_mixed + " Mixed; max Mixed overlap " + max + " at " + Vs(at) +
                "), all cool white (IwWorldConfig.CoolLamp) except the police-box lamp and the warm one at the entrance; no sun (the lead adds it)");
        }

        /// <summary>What a tiled floor throws back at the ceiling: Baked rectangles just over it, facing up. The bake alone (panels facing down, few bounces)
        /// leaves the boards between the panels black, and the hall reads as a hole with lamps in it.</summary>
        static void HallBounce(Transform root, string name, float x0, float x1, float z0, float z1)
        {
            int nx = Mathf.Max(1, Mathf.RoundToInt((x1 - x0) / 5f)), nz = Mathf.Max(1, Mathf.RoundToInt((z1 - z0) / 5f)); float w = (x1 - x0) / nx, d = (z1 - z0) / nz;
            for (int i = 0; i < nx; i++) for (int k = 0; k < nz; k++)
                    MakeLight(root, "Bounce_" + name + "_" + i + "_" + k, LightType.Rectangle, V3(x0 + (i + 0.5f) * w, DeckY + 0.06f, z0 + (k + 0.5f) * d), Quaternion.LookRotation(Vector3.up, Vector3.forward), new Color(0.96f, 1f, 0.98f), Cfg.HallBounceIntensity, Cfg.PanelRange, LightmapBakeType.Baked).areaSize = new Vector2(w * 0.85f, d * 0.85f);
        }

        /// <summary>The polished floors take the reflection probe of their own hall only. By their bounds they also took others (a hall floor runs across tracks and
        /// platforms): with a position outside its box a box-projected probe turns the reflection round at the camera's own line, a hard edge down the floor.</summary>
        static void AnchorFloors(Transform probes, params string[] pairs)
        {
            for (int i = 0; i + 1 < pairs.Length; i += 2)
            {
                var a = probes.Find("Reflection_" + pairs[i + 1]); bool found = false;
                foreach (var r in s_station.GetComponentsInChildren<MeshRenderer>(true)) if (r.name == pairs[i]) { r.probeAnchor = a; found = true; }
                if (a == null || !found) Warn("no floor " + pairs[i] + " or probe " + pairs[i + 1]);
            }
        }

        /// <summary>Baked spot of 60 degrees from the ceiling onto the front of a machine (LI-9).</summary>
        static void MachineSpot(Transform root, string name, Vector3 foot)
        {
            MakeLight(root, "Spot_" + name, LightType.Spot, V3(foot.x, CeilY - 0.05f, foot.z), Quaternion.LookRotation(Vector3.down, Vector3.forward), Iwatsuki.EditorTools.IwWorldConfig.CoolLamp, 1.0f, 4.5f, LightmapBakeType.Baked).spotAngle = 75f;
        }

        /// <summary>The Mixed lamp at the foot of a platform stair, 15 cm under the centre beam of the canopy, and the tube fitting under that beam it belongs to. Unity
        /// leaves out of a lamp's shadow what is nearer than 0.2 m, so the beam threw none straight up and one farther out: two black rectangles with a hard front
        /// edge on the ceiling. The fitting covers the hot spot on the bare steel; it throws no shadow, the lamp stands 5 cm under it (FR-742).</summary>
        static Light StairFootLamp(Transform root, string name, string fitting, float x, float z)
        {
            var l = MakeLight(root, "Mixed_" + name, LightType.Point, V3(x, CanopyY - 0.5f, z), Quaternion.identity, Iwatsuki.EditorTools.IwWorldConfig.CoolLamp, Cfg.MixedIntensity, Cfg.MixedRange, LightmapBakeType.Mixed);
            l.shadowNearPlane = 0.05f;
            var mb = new MB(fitting); TubeFitting(mb, x, z, CanopyY - 0.35f, true);
            Emit(mb, s_station.Find(StationNames.Geometry + "/Canopies"), Lit.Probe).GetComponent<MeshRenderer>().shadowCastingMode = ShadowCastingMode.Off;
            return l;
        }

        static int MaxOverlap(IList<Light> lights, out Vector3 at)
        {
            at = Vector3.zero; int best = 0;
            var mins = lights.Select(l => l.transform.position - Vector3.one * l.range).ToArray();
            var maxs = lights.Select(l => l.transform.position + Vector3.one * l.range).ToArray();
            for (int i = 0; i < mins.Length; i++) for (int j = 0; j < mins.Length; j++) for (int k = 0; k < mins.Length; k++)
                    {
                        var p = new Vector3(mins[i].x, mins[j].y, mins[k].z); int c = 0;
                        for (int n = 0; n < mins.Length; n++)
                            if (p.x >= mins[n].x && p.x <= maxs[n].x && p.y >= mins[n].y && p.y <= maxs[n].y && p.z >= mins[n].z && p.z <= maxs[n].z) c++;
                        if (c > best) { best = c; at = p; }
                    }
            return best;
        }

        // ================================================================== probes

        static void BuildProbes()
        {
            var root = Node(s_station, StationNames.Probes).transform;
            var cells = new HashSet<Vector3Int>(); var pts = new List<Vector3>();
            System.Action<Vector3> add = p =>
            {
                var c = new Vector3Int(Mathf.RoundToInt(p.x / 0.4f), Mathf.RoundToInt(p.y / 0.4f), Mathf.RoundToInt(p.z / 0.4f));
                if (cells.Add(c)) pts.Add(p);
            };
            var hs = new[] { 0.5f, 1.6f, 2.8f };                                  // CONTRACT: 0.5, 1.6, 2.8 m above floors

            // platforms
            foreach (var zs in new[] { new[] { RailLayout.P1Z.x + 0.5f, P1Mid, RailLayout.P1Z.y - 0.5f },
                                       new[] { RailLayout.IslandZ.x + 0.5f, IslandMid - 2.2f, IslandMid, IslandMid + 2.2f, RailLayout.IslandZ.y - 0.5f } })
                for (float x = RailLayout.PlatformX0 + 0.5f; x <= RailLayout.PlatformX1 - 0.5f + 1e-3f; x += 5f)
                    foreach (float z in zs) foreach (float h in hs) add(V3(x, PTop + h, z));
            // concourse
            float PX0 = RailLayout.PassageX.x, PX1 = RailLayout.PassageX.y;
            for (float z = RailLayout.PassageZ.x + 0.6f; z <= RailLayout.PassageZ.y - 0.6f + 1e-3f; z += 3f)
                foreach (float x in new[] { PX0 + 0.6f, 0f, PX1 - 0.6f }) foreach (float h in hs) add(V3(x, DeckY + h, z));
            for (float x = RailLayout.GateX1 + 0.6f; x <= RailLayout.PaidX.y - 0.6f + 1e-3f; x += 3f)
                for (float z = RailLayout.PaidZ.x + 0.6f; z <= RailLayout.PaidZ.y - 0.6f + 1e-3f; z += 3f)
                    foreach (float h in hs) add(V3(x, DeckY + h, z));
            foreach (float lz in RailLayout.GateLaneZ) foreach (float h in hs) add(V3((RailLayout.GateLineX + RailLayout.GateX1) * 0.5f, DeckY + h, lz));
            // stairs (sampled along the slope)
            float run = RailLayout.StairRun;
            foreach (bool p1 in new[] { true, false })
            {
                var sz = StairZFor(p1);
                for (float a = 0f; a <= run + 1e-3f; a += 1.5f)
                    foreach (float z in new[] { sz.x + 0.5f, sz.y - 0.5f })
                        foreach (float h in hs) add(V3(RailLayout.StairTopX + a, DeckY - (DeckY - PTop) * a / run + h, z));
            }
            var sx = StreetStairX;
            foreach (var st in new[] { new { zt = RailLayout.EastStairTopZ, dir = -1f, run = RailLayout.EastStairRun }, new { zt = RailLayout.WestStairTopZ, dir = 1f, run = RailLayout.WestStairRun } })
                for (float a = 0f; a <= st.run + 1e-3f; a += 1.5f)
                    foreach (float x in new[] { sx.x + 0.6f, sx.y - 0.6f })
                        foreach (float h in hs) add(V3(x, DeckY - (DeckY - RailLayout.PlazaY) * a / st.run + h, st.zt + st.dir * a));
            for (float x = sx.x; x <= sx.y + 1e-3f; x += 3f) foreach (float h in hs) add(V3(x, RailLayout.WestExitEdge.y + h, WestStairBottomZ + 1.5f));
            // plaza (+ a high layer for the poles)
            for (float x = RailLayout.PlazaX.x + 1f; x <= RailLayout.PlazaX.y - 1f + 1e-3f; x += 4.5f)
                for (float z = RailLayout.PlazaZ.x + 1f; z <= RailLayout.PlazaZ.y - 1f + 1e-3f; z += 4.5f)
                {
                    foreach (float h in hs) add(V3(x, RailLayout.PlazaY + h, z));
                    add(V3(x, RailLayout.PlazaY + 5.0f, z));
                }
            // along the tracks: trains are probe-lit while they move (dense over the platforms, sparse beyond)
            for (int t = 1; t <= 3; t++)
            {
                float z = RailLayout.TrackZ(t);
                for (float x = RailLayout.LineX0; x <= RailLayout.LineX1 + 1e-3f; x += Mathf.Abs(x) < 100f ? 8f : 25f)
                    foreach (float h in new[] { 0.8f, 2.2f, 3.8f }) add(V3(x, h, z));
            }
            int solid = ClearOfSolids(pts);
            var lpg = Node(root, "LightProbes").AddComponent<LightProbeGroup>();
            lpg.probePositions = pts.ToArray();          // local to the probe object (identity under the Station root)

            // one baked reflection probe per area
            var areas = new[]
            {
                // one per hall (one box over both laid the paid side's lights into the passage floor)
                new { n = "Passage", c = V3(0f, DeckY + 1.7f, (RailLayout.PassageZ.x + RailLayout.PassageZ.y) * 0.5f), s = V3(PX1 - PX0, RailLayout.ConcourseCeiling, RailLayout.PassageZ.y - RailLayout.PassageZ.x), box = true },
                new { n = "Paid", c = V3((RailLayout.GateX1 + RailLayout.PaidX.y) * 0.5f, DeckY + 1.7f, (RailLayout.PaidZ.x + RailLayout.PaidZ.y) * 0.5f), s = V3(RailLayout.PaidX.y - RailLayout.GateX1, RailLayout.ConcourseCeiling, RailLayout.PaidZ.y - RailLayout.PaidZ.x), box = true },
                new { n = "P1", c = V3(0f, PTop + 1.8f, P1Mid), s = V3(RailLayout.PlatformX1 - RailLayout.PlatformX0, 4f, RailLayout.P1Z.y - RailLayout.P1Z.x + 3f), box = true },
                new { n = "Island", c = V3(0f, PTop + 1.8f, IslandMid), s = V3(RailLayout.PlatformX1 - RailLayout.PlatformX0, 4f, RailLayout.IslandZ.y - RailLayout.IslandZ.x + 3f), box = true },
                new { n = "Plaza", c = V3(0f, RailLayout.PlazaY + 2.5f, (RailLayout.PlazaZ.x + RailLayout.PlazaZ.y) * 0.5f),
                      s = V3(RailLayout.PlazaX.y - RailLayout.PlazaX.x + 4f, 12f, RailLayout.PlazaZ.y - RailLayout.PlazaZ.x + 4f), box = false },
                new { n = "Line", c = V3(0f, 3f, (Cfg.CorridorZ0 + RailLayout.NorthFenceZ) * 0.5f), s = V3(RailLayout.LineX1 - RailLayout.LineX0, 30f, 140f), box = false },
            };
            foreach (var a in areas)
            {
                var go = Anchor(root, "Reflection_" + a.n, a.c, Quaternion.identity).gameObject;
                var rp = go.AddComponent<ReflectionProbe>();
                rp.mode = ReflectionProbeMode.Baked; rp.resolution = Cfg.ReflectionResolution;
                rp.size = a.s; rp.boxProjection = a.box; bool hall = a.n == "Passage" || a.n == "Paid"; if (hall) rp.resolution = Cfg.HallReflection;
                rp.center = hall ? V3(0f, DeckY + RailLayout.ConcourseCeiling * 0.5f - a.c.y, 0f) : Vector3.zero;
                rp.intensity = Cfg.ReflectionIntensity; rp.importance = a.n == "Line" ? 0 : 1; rp.blendDistance = 1f; rp.hdr = true;
            }
            AnchorFloors(root, "Floor_Passage", "Passage", "Floor_Paid", "Paid");
            Log("probes: " + pts.Count + " light probes (platforms, concourse, stairs, plaza, along the tracks; " + solid + " inside solid things left out), " + areas.Length + " baked reflection probes");
        }

        /// <summary>Takes out the light probes that would stand inside something solid (a box under Colliders: machines, kiosks, planters, stair blocks, cars) or less than
        /// 3 cm beside it; returns their number. They are baked black, and whatever takes its light near them turns black with them: the drinks machine in the hall
        /// of Iwatsuki had two of them in its body (FR-740).</summary>
        static int ClearOfSolids(List<Vector3> pts)
        {
            var solids = s_station.Find(StationNames.Colliders).GetComponentsInChildren<BoxCollider>(true).Where(c => !c.isTrigger).ToArray();
            return pts.RemoveAll(p => solids.Any(c => InsideBox(c, s_station.TransformPoint(p), 0.03f)));
        }

        /// <summary>Whether a point of the world lies in a box collider made `more` metres larger on all sides (the station is never scaled).</summary>
        public static bool InsideBox(BoxCollider c, Vector3 world, float more)
        {
            var q = c.transform.InverseTransformPoint(world) - c.center; var h = c.size * 0.5f + Vector3.one * more;
            return Mathf.Abs(q.x) < h.x && Mathf.Abs(q.y) < h.y && Mathf.Abs(q.z) < h.z;
        }
    }
}
