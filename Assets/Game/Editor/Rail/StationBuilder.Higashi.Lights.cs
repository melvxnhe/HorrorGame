// StationBuilder.Higashi.Lights.cs  -  Higashi-Iwatsuki (TD-07): spawns (North, South, Island) and speaker anchors; the station's lights
// for the bake (cool white station fixtures = IwWorldConfig.CoolLamp, baked area lights 0.2 under the 2F ceiling panels, a few Mixed
// points at the stair feet, the gates and the plazas, at most 4 overlapping: the Iwatsuki overlap check); light probes over every walkable
// place (0.5 / 1.6 / 2.8 m above floors) and along the tracks; one baked reflection probe per area. Lighting rules: CLAUDE.md "Lighting",
// CONTRACT "Helper 1". No directional light here (the lead adds the sun). Night: Cfg.NightLight (MakeLight).
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using HL = Game.RailLayout.Higashi;

namespace Game.EditorTools
{
    public static partial class StationBuilder
    {
        // ================================================================== anchors: spawns, speakers

        static void HBuildAnchors()
        {
            var spawns = Node(s_station, StationNames.Spawns).transform;
            Anchor(spawns, "North", HL.SpawnNorth, Yaw(HL.SpawnNorthYaw));      // north plaza, facing the station
            Anchor(spawns, "South", HL.SpawnSouth, Yaw(HL.SpawnSouthYaw));      // south forecourt, facing the station
            Anchor(spawns, "Island", HL.SpawnIsland, Yaw(HL.SpawnIslandYaw));   // island, facing track 2

            // platform speakers under the canopy on the centre line (within 9 m of both tracks: PlatformTrain picks them by |z - track z|)
            var sp = Node(s_station, StationNames.Speakers).transform;
            var xs = new List<float>();
            for (float x = HL.CanopyX0 + 5f; x <= HL.CanopyX1 - 3f + 1e-3f; x += 20f)
            {
                float sx = x;
                foreach (var r in HStairFoot) if (sx > r.x0 - 1f && sx < r.x1 + 1f) sx = r.x1 + 1.5f;
                xs.Add(sx);
            }
            for (int k = 0; k < xs.Count; k++) Anchor(sp, "Island_" + k, V3(xs[k], CanopyY - 0.45f, HIslandMid + 0.6f), Quaternion.identity);
            var S = HPassage; var E = HEastWing; var D = HSouthDeck; var P = HPaid;
            var cp = new[] { V3((P.x0 + HL.GateLineX) * 0.5f, CeilY - 0.1f, P.Cz), V3((HOffice.x1 + S.x1) * 0.5f, CeilY - 0.1f, S.z1 - 6f), V3(S.Cx, CeilY - 0.1f, -4f),
                             V3(E.Cx, CeilY - 0.1f, E.Cz), V3(D.Cx, CeilY - 0.1f, D.Cz) };
            for (int k = 0; k < cp.Length; k++) Anchor(sp, "Concourse_" + k, cp[k], Quaternion.identity);
            Log("anchors: Spawns/North " + Vs(HL.SpawnNorth) + ", Spawns/South " + Vs(HL.SpawnSouth) + ", Spawns/Island " + Vs(HL.SpawnIsland) + "; " + xs.Count + " island + " + cp.Length + " concourse speakers");
        }

        // ================================================================== lights

        static void HBuildLights()
        {
            var root = Node(s_station, StationNames.Lights).transform;
            var cool = Iwatsuki.EditorTools.IwWorldConfig.CoolLamp;
            var mixed = new List<Light>();
            float mid = HIslandMid;
            float mixEsc = Mathf.Min(HL.EscStairBottomX, HL.EscStairTopX) - 1.5f, mixB = Mathf.Max(HL.StairBBottomX, HL.StairBTopX) + 1.5f;

            // ---- canopy: Baked points under the centre beam; beside the stairs over both walkways; Mixed at the two stair feet
            int canopy = 0;
            for (float x = HL.CanopyX0 + 2.5f; x <= HL.CanopyX1 - 2.5f + 1e-3f; x += Cfg.CanopyLightStep)
            {
                if (Mathf.Abs(x - mixEsc) < 1.5f || Mathf.Abs(x - mixB) < 1.5f) continue;
                HRect st = default(HRect); bool inStair = false;
                foreach (var r in HStairFoot) if (x > r.x0 - 0.5f && x < r.x1 + 0.5f) { st = r; inStair = true; }
                if (!inStair)
                {
                    MakeLight(root, "Canopy_" + F2(x), LightType.Point, V3(x, CanopyY - 0.5f, mid), Quaternion.identity, cool, Cfg.CanopyLightIntensity, Cfg.CanopyLightRange, LightmapBakeType.Baked);
                    canopy++;
                    continue;
                }
                bool board = false; foreach (float b in HL.PlatformBoardX) if (Mathf.Abs(b - x) < 1.3f) board = true;
                if (board) continue;
                foreach (float z in new[] { (HL.IslandZ.x + st.z0) * 0.5f, (st.z1 + HL.IslandZ.y) * 0.5f })
                {
                    MakeLight(root, "Canopy_" + F2(x) + "_" + F2(z), LightType.Point, V3(x, CanopyY - 0.3f, z), Quaternion.identity, cool, Cfg.CanopyLightIntensity * 0.8f, Cfg.CanopyLightRange - 1f, LightmapBakeType.Baked);
                    canopy++;
                }
            }
            mixed.Add(MakeLight(root, "Mixed_Island_EscFoot", LightType.Point, V3(mixEsc, CanopyY - 0.5f, mid), Quaternion.identity, cool, Cfg.MixedIntensity, Cfg.MixedRange, LightmapBakeType.Mixed));
            mixed.Add(MakeLight(root, "Mixed_Island_StairBFoot", LightType.Point, V3(mixB, CanopyY - 0.5f, mid), Quaternion.identity, cool, Cfg.MixedIntensity, Cfg.MixedRange, LightmapBakeType.Mixed));

            // ---- 2F: Baked area lights facing down under every ceiling panel; Mixed points over the gate line (both sides); booth, office
            int area = 0;
            foreach (var p in HConcourseLightPositions())
            {
                var l = MakeLight(root, "Area_" + F2(p.x) + "_" + F2(p.z), LightType.Rectangle, p + V3(0f, -0.035f, 0f), Quaternion.Euler(90f, 0f, 0f), cool, Cfg.ConcourseAreaIntensity, 0f, LightmapBakeType.Baked);
                l.areaSize = Cfg.ConcourseAreaSize;
                area++;
            }
            mixed.Add(MakeLight(root, "Mixed_Gate_Free", LightType.Point, V3(HL.GateX1 + 1.8f, CeilY - 0.4f, HL.DepartureBoardFree.z), Quaternion.identity, cool, Cfg.MixedIntensity, Cfg.MixedRange, LightmapBakeType.Mixed));
            mixed.Add(MakeLight(root, "Mixed_Gate_Paid", LightType.Point, V3(HL.GateLineX - 1.8f, CeilY - 0.4f, HL.DepartureBoardPaid.z), Quaternion.identity, cool, Cfg.MixedIntensity, Cfg.MixedRange, LightmapBakeType.Mixed));
            MakeLight(root, "Booth", LightType.Point, V3((HL.GateLineX + HL.GateX1) * 0.5f, DeckY + 2.3f, (HBoothZ0 + HBoothZ1) * 0.5f), Quaternion.identity, cool, Cfg.SmallLightIntensity, 3f, LightmapBakeType.Baked);

            // ---- stairs: three Baked points along every flight, under its roof line (stairs B: under the 2F slab beyond the well)
            int stair = 0;
            {
                float xt = HL.EscStairTopX, dirX = Mathf.Sign(HL.EscStairBottomX - xt), run = HEscRun, zc = (HEscZ0 + HEscZ1) * 0.5f;
                foreach (float a in new[] { 2f, run * 0.5f, run - 2f })
                {
                    float surf = DeckY - HDrop * a / run, roof = CeilY + (CanopyY - CeilY) * a / run;
                    MakeLight(root, "Stair_Esc_" + F2(a), LightType.Point, V3(xt + dirX * a, Mathf.Min(surf + 2.4f, roof - 0.3f), zc), Quaternion.identity, cool, Cfg.StairLightIntensity, Cfg.StairLightRange, LightmapBakeType.Baked);
                    stair++;
                }
            }
            {
                float xt = HL.StairBTopX, dirX = HStairBDir, run = HStairBRun, zc = (HL.StairBZ.x + HL.StairBZ.y) * 0.5f;
                foreach (float a in new[] { 2f, run * 0.5f, run - 2f })
                {
                    float surf = DeckY - HDrop * a / run, roof = a < HCfg.StairBWellRun ? CeilY : SlabBottom;
                    MakeLight(root, "Stair_B_" + F2(a), LightType.Point, V3(xt + dirX * a, Mathf.Min(surf + 2.4f, roof - 0.3f), zc), Quaternion.identity, cool, Cfg.StairLightIntensity, Cfg.StairLightRange, LightmapBakeType.Baked);
                    stair++;
                }
            }
            foreach (var st in HStreetStairList)
            {
                float run = Mathf.Abs(st.zb - st.zt), dir = Mathf.Sign(st.zb - st.zt), xc = (st.s0 + st.s1) * 0.5f;
                foreach (float a in new[] { 2f, run * 0.5f, run - 2f })
                {
                    float surf = DeckY - (DeckY - RailLayout.PlazaY) * a / run, roof = CeilY + (RailLayout.PlazaY + 3.4f - CeilY) * a / run;
                    MakeLight(root, "Stair_" + st.n + "_" + F2(a), LightType.Point, V3(xc, Mathf.Min(surf + 2.4f, roof - 0.3f), st.zt + dir * a), Quaternion.identity, cool, Cfg.StairLightIntensity, Cfg.StairLightRange, LightmapBakeType.Baked);
                    stair++;
                }
            }

            // ---- plazas: spot lights under the poles (the first pole of each plaza is Mixed), police-box lamp, vending, bike parking, shop fronts
            int plaza = 0;
            foreach (var set in new[] { new { n = "North", p = HNorthPoles }, new { n = "South", p = HSouthPoles } })
                for (int i = 0; i < set.p.Length; i++)
                {
                    var bake = i == 0 ? LightmapBakeType.Mixed : LightmapBakeType.Baked;
                    var l = MakeLight(root, (i == 0 ? "Mixed_" : "") + set.n + "Plaza_" + i, LightType.Spot, V3(set.p[i].x, RailLayout.PlazaY + 5.82f, set.p[i].y), Quaternion.LookRotation(Vector3.down, Vector3.forward),
                                      cool, Cfg.PlazaLampIntensity, Cfg.PlazaLampRange, bake);
                    l.spotAngle = Cfg.PlazaLampAngle;
                    if (i == 0) mixed.Add(l);
                    plaza++;
                }
            var R = HNorthPlaza;
            MakeLight(root, "Koban_Lamp", LightType.Point, V3((HCfg.KobanX.x + HCfg.KobanX.y) * 0.5f - 0.1f, RailLayout.PlazaY + 3.15f, R.z1 - 0.9f), Quaternion.identity, new Color(1f, 0.15f, 0.08f), 0.5f, 2.5f, LightmapBakeType.Baked);
            MakeLight(root, "Vending_North", LightType.Point, V3(HL.NorthStairX.x - 2.35f, RailLayout.PlazaY + 1.2f, R.z0 + 1.6f), Quaternion.identity, cool, 0.5f, 3f, LightmapBakeType.Baked);
            MakeLight(root, "Vending_South", LightType.Point, V3(HL.SouthStairX.y + 0.8f, RailLayout.PlazaY + 1.2f, HL.SouthStairBottomZ - 1.75f), Quaternion.identity, cool, 0.5f, 3f, LightmapBakeType.Baked);
            foreach (var bk in new[] { new Vector3(HCfg.NBikeX.x + 6f, 0f, (HCfg.NBikeZ.x + HCfg.NBikeZ.y) * 0.5f), new Vector3(HCfg.NBikeX.y - 6f, 0f, (HCfg.NBikeZ.x + HCfg.NBikeZ.y) * 0.5f),
                                       new Vector3((HL.SouthBikeX.x + HL.SouthBikeX.y) * 0.5f, 0f, HCfg.SBikeZ.x + 6f), new Vector3((HL.SouthBikeX.x + HL.SouthBikeX.y) * 0.5f, 0f, HCfg.SBikeZ.y - 6f) })
                MakeLight(root, "BikePark_" + F2(bk.x) + "_" + F2(bk.z), LightType.Point, V3(bk.x, RailLayout.PlazaY + 2.2f, bk.z), Quaternion.identity, cool, Cfg.SmallLightIntensity, 6f, LightmapBakeType.Baked);
            // lit shop fronts on the north edge (the store and the café): a soft point in front of each
            foreach (float sx in new[] { R.x0 + 5f, R.x0 + 15.25f, HCfg.KobanX.y + 6.75f })
                MakeLight(root, "ShopFront_" + F2(sx), LightType.Point, V3(sx, RailLayout.PlazaY + 2.4f, R.z1 - 1.2f), Quaternion.identity, new Color(0.92f, 0.92f, 0.88f), 0.6f, 5f, LightmapBakeType.Baked);
            // under the south deck (pilotis, toilets) and at the stair feet outside
            MakeLight(root, "SouthDeck_Under", LightType.Point, V3(HSouthDeck.Cx, SlabBottom - 0.4f, (HCfg.SouthBlockZ1 + HSouthDeck.z1) * 0.5f), Quaternion.identity, cool, Cfg.SmallLightIntensity, 5f, LightmapBakeType.Baked);

            // ---- the 4-Mixed-overlap rule (§10.3 step 6, bounding boxes as IwWorldBuilder.MaxBoxOverlap; the Iwatsuki check)
            Vector3 at; int max = MaxOverlap(mixed, out at);
            if (max > Cfg.MaxMixedOverlap) Warn("Mixed lights: " + max + " overlap at " + Vs(at) + " (rule: at most " + Cfg.MaxMixedOverlap + ")");
            Log("lights: " + s_lights + " (" + canopy + " canopy, " + area + " 2F area, " + stair + " stair, " + plaza + " plaza poles, " + s_mixed + " Mixed; max Mixed overlap " + max + " at " + Vs(at) +
                "), cool white (IwWorldConfig.CoolLamp) except the police-box lamp and the shop fronts; no sun (the lead adds it)");
        }

        /// <summary>The two street stairways (name, top z, bottom z, stairs x range) as HBuildStairs builds them.</summary>
        struct HStreetStair { public string n; public float zt, zb, s0, s1; }
        static HStreetStair[] HStreetStairList
        {
            get
            {
                return new[]
                {
                    new HStreetStair { n = "North", zt = HL.NorthStairTopZ, zb = HL.NorthStairBottomZ, s0 = HL.NorthStairX.x, s1 = HL.NorthStairX.x + HCfg.NorthStairsW },
                    new HStreetStair { n = "South", zt = HL.SouthStairTopZ, zb = HL.SouthStairBottomZ, s0 = HL.SouthStairX.x, s1 = HL.SouthStairX.x + HCfg.SouthStairsW },
                };
            }
        }

        // ================================================================== probes

        static void HBuildProbes()
        {
            var root = Node(s_station, StationNames.Probes).transform;
            var cells = new HashSet<Vector3Int>(); var pts = new List<Vector3>();
            System.Action<Vector3> add = p =>
            {
                var c = new Vector3Int(Mathf.RoundToInt(p.x / 0.4f), Mathf.RoundToInt(p.y / 0.4f), Mathf.RoundToInt(p.z / 0.4f));
                if (cells.Add(c)) pts.Add(p);
            };
            var hs = new[] { 0.5f, 1.6f, 2.8f };                                  // CONTRACT: 0.5, 1.6, 2.8 m above floors

            // the island (not inside the stair enclosures / elevator)
            var iz = HL.IslandZ; float mid = HIslandMid;
            var zs = new[] { iz.x + 0.5f, (iz.x + mid) * 0.5f - 0.6f, mid, (mid + iz.y) * 0.5f + 0.6f, iz.y - 0.5f };
            for (float x = HL.PlatformX0 + 0.5f; x <= HL.PlatformX1 - 0.5f + 1e-3f; x += 5f)
                foreach (float z in zs)
                {
                    if (HInStairFoot(x, z, 0.15f)) continue;
                    foreach (float h in hs) add(V3(x, PTop + h, z));
                }
            // 2F: every floor rectangle on a 3 m grid (not in the well, the elevator shaft or the office)
            var off = HOffice; var el = HElevatorRect; var well = new HRect(HWellX0, HWellX1, HL.StairBZ.x, HL.StairBZ.y);
            foreach (var f in new[] { HPaid, HPassage, HEastWing, HSouthDeck })
                for (float x = f.x0 + 0.6f; x <= f.x1 - 0.6f + 1e-3f; x += 3f)
                    for (float z = f.z0 + 0.6f; z <= f.z1 - 0.6f + 1e-3f; z += 3f)
                    {
                        if (off.Contains(x, z, 0.1f) || el.Contains(x, z, 0.1f) || well.Contains(x, z, 0.1f)) continue;
                        foreach (float h in hs) add(V3(x, DeckY + h, z));
                    }
            foreach (float lz in HL.GateLaneZ) foreach (float h in hs) add(V3((HL.GateLineX + HL.GateX1) * 0.5f, DeckY + h, lz));
            // platform stairs (sampled along the slope)
            {
                float xt = HL.EscStairTopX, dirX = Mathf.Sign(HL.EscStairBottomX - xt), run = HEscRun;
                for (float a = 0f; a <= run + 1e-3f; a += 1.5f)
                    foreach (float h in hs) add(V3(xt + dirX * a, DeckY - HDrop * a / run + h, (HL.EscStairZ.x + HL.EscStairZ.y) * 0.5f));
            }
            {
                float xt = HL.StairBTopX, dirX = HStairBDir, run = HStairBRun;
                for (float a = 0f; a <= run + 1e-3f; a += 1.5f)
                    foreach (float h in new[] { 0.5f, 1.6f }) add(V3(xt + dirX * a, DeckY - HDrop * a / run + h, (HL.StairBZ.x + HL.StairBZ.y) * 0.5f));
            }
            // street stairs
            foreach (var st in HStreetStairList)
            {
                float run = Mathf.Abs(st.zb - st.zt), dir = Mathf.Sign(st.zb - st.zt);
                for (float a = 0f; a <= run + 1e-3f; a += 1.5f)
                    foreach (float x in new[] { st.s0 + 0.6f, st.s1 - 0.6f })
                        foreach (float h in hs) add(V3(x, DeckY - (DeckY - RailLayout.PlazaY) * a / run + h, st.zt + dir * a));
            }
            // plazas (+ a high layer for the poles)
            foreach (var r in new[] { HNorthPlaza, HSouthPlaza })
                for (float x = r.x0 + 1f; x <= r.x1 - 1f + 1e-3f; x += 4.5f)
                    for (float z = r.z0 + 1f; z <= r.z1 - 1f + 1e-3f; z += 4.5f)
                    {
                        foreach (float h in hs) add(V3(x, RailLayout.PlazaY + h, z));
                        add(V3(x, RailLayout.PlazaY + 5.0f, z));
                    }
            // along the tracks: moving trains are probe-lit (dense over the platform, sparse beyond)
            for (int t = 1; t <= 2; t++)
            {
                float z = HL.TrackZ(t);
                for (float x = RailLayout.LineX0; x <= RailLayout.LineX1 + 1e-3f; x += Mathf.Abs(x) < 100f ? 8f : 25f)
                    foreach (float h in new[] { 0.8f, 2.2f, 3.8f }) add(V3(x, h, z));
            }
            var lpg = Node(root, "LightProbes").AddComponent<LightProbeGroup>();
            lpg.probePositions = pts.ToArray();

            // one baked reflection probe per area
            var P = HPaid; var S = HPassage; var E = HEastWing; var D = HSouthDeck; var N = HNorthPlaza; var So = HSouthPlaza;
            float cy = (DeckY + CeilY) * 0.5f, ch = RailLayout.ConcourseCeiling;
            var areas = new[]
            {
                new { n = "Paid", c = V3(P.Cx, cy, P.Cz), s = V3(P.x1 - P.x0, ch, P.z1 - P.z0), box = true },
                new { n = "Passage", c = V3(S.Cx, cy, S.Cz), s = V3(S.x1 - S.x0, ch, S.z1 - S.z0), box = true },
                new { n = "EastWing", c = V3((E.x0 + E.x1) * 0.5f, cy, (D.z0 + E.z1) * 0.5f), s = V3(E.x1 - E.x0, ch, E.z1 - D.z0), box = true },
                new { n = "Island", c = V3((HL.PlatformX0 + HL.PlatformX1) * 0.5f, PTop + 1.8f, mid), s = V3(HL.PlatformX1 - HL.PlatformX0, 4f, iz.y - iz.x + 3f), box = true },
                new { n = "NorthPlaza", c = V3(N.Cx, RailLayout.PlazaY + 2.5f, N.Cz), s = V3(N.x1 - N.x0 + 4f, 12f, N.z1 - N.z0 + 4f), box = false },
                new { n = "SouthPlaza", c = V3(So.Cx, RailLayout.PlazaY + 2.5f, So.Cz), s = V3(So.x1 - So.x0 + 4f, 12f, So.z1 - So.z0 + 4f), box = false },
                new { n = "Line", c = V3(0f, 3f, 0f), s = V3(RailLayout.LineX1 - RailLayout.LineX0, 30f, 140f), box = false },
            };
            foreach (var a in areas)
            {
                var go = Anchor(root, "Reflection_" + a.n, a.c, Quaternion.identity).gameObject;
                var rp = go.AddComponent<ReflectionProbe>();
                rp.mode = ReflectionProbeMode.Baked; rp.resolution = Cfg.ReflectionResolution;
                rp.size = a.s; rp.center = Vector3.zero; rp.boxProjection = a.box;
                rp.intensity = Cfg.ReflectionIntensity; rp.importance = a.n == "Line" ? 0 : 1; rp.blendDistance = 1f; rp.hdr = true;
            }
            Log("probes: " + pts.Count + " light probes (island, 2F, stairs, plazas, along the tracks), " + areas.Length + " baked reflection probes");
        }
    }
}
