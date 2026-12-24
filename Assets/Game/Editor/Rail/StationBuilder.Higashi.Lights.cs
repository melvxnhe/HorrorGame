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
            int canopy = 0, k = -1;
            for (float x = HL.CanopyX0 + 2.5f; x <= HL.CanopyX1 - 2.5f + 1e-3f; x += Cfg.CanopyLightStep)
            {
                k++; if (Mathf.Abs(x - mixEsc) < 1.5f || Mathf.Abs(x - mixB) < 1.5f) continue;
                HRect st = default(HRect); bool inStair = false;
                foreach (var r in HStairFoot) if (x > r.x0 - 0.5f && x < r.x1 + 0.5f) { st = r; inStair = true; }
                if (!inStair)
                {
                    canopy += CanopyLights(root, "Canopy", Cfg.HCanopyLightIntensity, k, x, mid - 2.3f, mid + 2.3f);
                    continue;
                }
                bool board = false; foreach (float b in HL.PlatformBoardX) if (Mathf.Abs(b - x) < 1.3f) board = true;
                if (board) continue;
                canopy += CanopyLights(root, "Canopy", Cfg.HCanopyLightIntensity, k, x, (HL.IslandZ.x + st.z0) * 0.5f, (st.z1 + HL.IslandZ.y) * 0.5f);
            }
            mixed.Add(MakeLight(root, "Mixed_Island_EscFoot", LightType.Point, V3(mixEsc, CanopyY - 0.5f, mid), Quaternion.identity, cool, Cfg.MixedIntensity, Cfg.MixedRange, LightmapBakeType.Mixed));
            mixed.Add(MakeLight(root, "Mixed_Island_StairBFoot", LightType.Point, V3(mixB, CanopyY - 0.5f, mid), Quaternion.identity, cool, Cfg.MixedIntensity, Cfg.MixedRange, LightmapBakeType.Mixed));

            // ---- 2F: a Baked area light under every ceiling panel that burns; Mixed spots over the gates (both sides); machines, booth
            var panels = HConcoursePanels(); int area = PanelLights(root, panels, Cfg.HConcourseAreaIntensity);
            { var a = HPaid; HallBounce(root, "Paid", a.x0, a.x1, a.z0, a.z1); a = HPassage; HallBounce(root, "Passage", a.x0, a.x1, a.z0, a.z1); a = HEastWing; HallBounce(root, "EastWing", a.x0, a.x1, a.z0, a.z1); a = HSouthDeck; HallBounce(root, "SouthDeck", a.x0, a.x1, a.z0, a.z1); }
            mixed.Add(GateSpot(root, "Mixed_Gate_Free", V3(HL.GateX1 + 1.8f, CeilY, HL.DepartureBoardFree.z), panels));
            mixed.Add(GateSpot(root, "Mixed_Gate_Paid", V3(HL.GateLineX - 1.8f, CeilY, HL.DepartureBoardPaid.z), panels));
            MachineSpot(root, "Machines", HL.TicketMachine0 + V3(HL.TicketMachinePitch * 0.5f, 0f, -0.75f)); MachineSpot(root, "FareAdjust", HL.FareAdjust + V3(-0.75f, 0f, 0f));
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

            // ---- the entrances: warm lamp under the eave, what the lit name throws on the roof and the walls round it (as at Iwatsuki)
            foreach (var e in new[] { V3((HL.NorthStairX.x + HL.NorthStairX.y) * 0.5f, 1f, HL.NorthStairBottomZ), V3((HL.SouthStairX.x + HL.SouthStairX.y) * 0.5f, -1f, HL.SouthStairBottomZ) })
            {
                string side = e.y > 0f ? "North" : "South";
                MakeLight(root, "Entrance_" + side, LightType.Point, V3(e.x, RailLayout.PlazaY + HCfg.EntranceLampY - 0.16f, e.z + e.y * 0.3f), Quaternion.identity, s_night ? cool : Iwatsuki.EditorTools.IwWorldConfig.WarmLamp, s_night ? 1.2f * HCfg.EntranceNight : 1.2f, Cfg.CanopyLightRange, LightmapBakeType.Baked);
                MakeLight(root, "Front_Spill_" + side, LightType.Point, V3(e.x, RailLayout.PlazaY + 6.2f, e.z + e.y * 2.6f), Quaternion.identity, cool, 0.45f, 11f, LightmapBakeType.Baked);      // 1.1 for the old board of 8.2 m2, now 3.2 m2
            }

            // ---- plazas: spot lights under the poles (the first pole of each plaza is Mixed), police-box lamp, vending, bike parking, shop fronts
            int plaza = 0;
            foreach (var set in new[] { new { n = "North", p = HNorthPoles }, new { n = "South", p = HSouthPoles } })
                for (int i = 0; i < set.p.Length; i++)
                {
                    if (HLampOut(i)) continue;                                        // StationBuilder.Higashi.Wear.cs
                    var bake = i == 0 ? LightmapBakeType.Mixed : LightmapBakeType.Baked;
                    var l = MakeLight(root, (i == 0 ? "Mixed_" : "") + set.n + "Plaza_" + i, LightType.Spot, PoleLight(set.p[i], HPoleCentre(set.p[i]), RailLayout.PlazaY + 5.88f), Quaternion.LookRotation(Vector3.down, Vector3.forward),
                                      cool, i == 0 ? Cfg.PlazaLampMixed : Cfg.PlazaLampBaked, Cfg.PlazaLampRange, bake);
                    l.spotAngle = Cfg.PlazaLampAngle;
                    if (i == 0) mixed.Add(l);
                    plaza++;
                }
            var R = HNorthPlaza;
            MakeLight(root, "Koban_Lamp", LightType.Point, V3((HCfg.KobanX.x + HCfg.KobanX.y) * 0.5f - 0.1f, RailLayout.PlazaY + 3.15f, R.z1 - 0.9f), Quaternion.identity, new Color(1f, 0.15f, 0.08f), 0.5f, 2.5f, LightmapBakeType.Baked);
            int glows = GlowLights(root);                                             // vending machines, frames, screens (AddGlow)
            foreach (var bk in HBikeLamps) if (bk.z > 0f)                             // the tubes: HBikePark
                    MakeLight(root, "BikePark_" + F2(bk.x) + "_" + F2(bk.y), LightType.Point, V3(bk.x, RailLayout.PlazaY + 2.2f, bk.y), Quaternion.identity, cool, Cfg.SmallLightIntensity, 6f, LightmapBakeType.Baked);
            { var cl = MakeLight(root, "Crossing_Lamp", LightType.Spot, HCrossingLamp + V3(0f, -0.2f, 0f), Quaternion.LookRotation(Vector3.down, Vector3.forward), cool, 2.4f, 15f, LightmapBakeType.Baked); cl.spotAngle = 118f; }
            MakeLight(root, "PhoneBox", LightType.Point, V3(R.x0 + 1.05f, RailLayout.PlazaY + 1.78f, R.z0 + 8.4f), Quaternion.identity, cool, 0.7f, 4.5f, LightmapBakeType.Baked);
            // lit shop fronts on the north edge (the store, the café): a soft point in front of each
            MakeLight(root, "ShopFront", LightType.Point, V3(R.x0 + 15.25f, RailLayout.PlazaY + 2.4f, R.z1 - 1.2f), Quaternion.identity, new Color(0.92f, 0.92f, 0.88f), 0.6f, 5f, LightmapBakeType.Baked);
            if (!s_night) MakeLight(root, "CafeFront", LightType.Point, V3(R.x0 + 5f, RailLayout.PlazaY + 2.2f, R.z1 - 1.2f), Quaternion.identity, new Color(1f, 0.74f, 0.48f), 0.6f, 5f, LightmapBakeType.Baked);      // closed at night (HRoom)
            // under the south deck (pilotis, toilets) and at the stair feet outside
            MakeLight(root, "SouthDeck_Under", LightType.Point, V3(HSouthDeck.Cx, SlabBottom - 0.4f, (HCfg.SouthBlockZ1 + HSouthDeck.z1) * 0.5f), Quaternion.identity, cool, Cfg.SmallLightIntensity, 5f, LightmapBakeType.Baked);

            // ---- the 4-Mixed-overlap rule (§10.3 step 6, bounding boxes as IwWorldBuilder.MaxBoxOverlap; the Iwatsuki check)
            Vector3 at; int max = MaxOverlap(mixed, out at);
            if (max > Cfg.MaxMixedOverlap) Warn("Mixed lights: " + max + " overlap at " + Vs(at) + " (rule: at most " + Cfg.MaxMixedOverlap + ")");
            Log("lights: " + s_lights + " (" + canopy + " canopy, " + area + " 2F area, " + stair + " stair, " + plaza + " plaza poles, " + glows + " in front of lit pictures, " + s_mixed + " Mixed; max Mixed overlap " + max + " at " + Vs(at) +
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
                new { n = "EastWing", c = V3(E.Cx, cy, E.Cz), s = V3(E.x1 - E.x0, ch, E.z1 - E.z0), box = true },
                new { n = "SouthDeck", c = V3(D.Cx, cy, D.Cz), s = V3(D.x1 - D.x0, ch, D.z1 - D.z0), box = true },
                new { n = "Island", c = V3((HL.PlatformX0 + HL.PlatformX1) * 0.5f, PTop + 1.8f, mid), s = V3(HL.PlatformX1 - HL.PlatformX0, 4f, iz.y - iz.x + 3f), box = true },
                new { n = "NorthPlaza", c = V3(N.Cx, RailLayout.PlazaY + 2.5f, N.Cz), s = V3(N.x1 - N.x0 + 4f, 12f, N.z1 - N.z0 + 4f), box = false },
                new { n = "SouthPlaza", c = V3(So.Cx, RailLayout.PlazaY + 2.5f, So.Cz), s = V3(So.x1 - So.x0 + 4f, 12f, So.z1 - So.z0 + 4f), box = false },
                new { n = "Line", c = V3(0f, 3f, 0f), s = V3(RailLayout.LineX1 - RailLayout.LineX0, 30f, 140f), box = false },
            };
            foreach (var a in areas)
            {
                var go = Anchor(root, "Reflection_" + a.n, a.c, Quaternion.identity).gameObject;
                var rp = go.AddComponent<ReflectionProbe>();
                rp.mode = ReflectionProbeMode.Baked; rp.resolution = a.c.y > DeckY ? Cfg.HallReflection : Cfg.ReflectionResolution;
                rp.size = a.s; rp.center = Vector3.zero; rp.boxProjection = a.box;
                rp.intensity = Cfg.ReflectionIntensity; rp.importance = a.n == "Line" ? 0 : 1; rp.blendDistance = 1f; rp.hdr = true;
            }
            AnchorFloors(root, "Hi_Floor_Paid", "Paid", "Hi_Floor_Passage", "Passage", "Hi_Floor_EastWing", "EastWing", "Hi_Floor_SouthDeck", "SouthDeck");
            // the street stairs mirror the open sky, not the hall at their top (its windows lay as a red patch on the steps)
            foreach (var r in s_station.GetComponentsInChildren<MeshRenderer>(true)) if (r.name.StartsWith("Hi_Stair_North") || r.name.StartsWith("Hi_Stair_South")) r.reflectionProbeUsage = ReflectionProbeUsage.Off;
            Log("probes: " + pts.Count + " light probes (island, 2F, stairs, plazas, along the tracks), " + areas.Length + " baked reflection probes");
        }
    }
}
