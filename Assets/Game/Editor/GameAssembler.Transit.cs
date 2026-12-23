// GameAssembler.Transit.cs  -  step "Transit" of the game assembly (Design/Transit/BUILD_PROMPT.md 10, 12; RUNTIME_CONTRACT.md "Game side").
// Generator code only: every assembler run rebuilds GameRuntime/Transit with
//   TransitAudio   the game side's taxi cabin loops and the taxi / bus one-shots (own synthesis, Assets/Iwatsuki/Audio/Transit/*.wav, by path),
//   TaxiDirector   hail / call / ride / pay, with places.json (destinations, receipt names) and the no-stop zones of the layout (every zebra
//                  of iwatsuki_layout.json "junctions[].zebras" and "roads[].markings" kind zebra, every junction centre; BUILD_PROMPT 10.2; the bus
//                  stops of iwatsuki_transit.json, FR-133),
//   BusDirector    get on / tap card / stop button / get off, with iwatsuki_buses.json (fares, stop names),
//   TransitMenu    the taxi's destination list (a small panel at the right, uGUI built here; GameUiList input),
//   BusTimetables  one readable Inspectable per bus-stop pole, at its timetable plate (FR-48): the plate close up, the times in English on R.
// The taxi and bus bodies (IwTaxiRig, IwBusRig, cabins, seats, Hotspot_* triggers) and IwBusSystem are built by the Iwatsuki side
// (IwWorldBuilder.Traffic / .Transit); the directors put their TransitHotspot interactables on the hotspots at scene start (Iwatsuki never
// references Game). Missing Iwatsuki-side pieces are WARN lines (they are being built in parallel), the game-side wiring is CHECK lines.
// Only GameRuntime is replaced, so no re-bake is needed.
using System.Collections.Generic;
using System.IO;
using Iwatsuki;
using Iwatsuki.EditorTools;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;
using J = Iwatsuki.EditorTools.IwJson;

namespace Game.EditorTools
{
    public static partial class GameAssembler
    {
        public const string TransitAudioDir = "Assets/Iwatsuki/Audio/Transit";
        public const string PlacesJsonPath = "Assets/Game/Content/places.json";
        public const string ItemsJsonPath = "Assets/Game/Content/items.json";
        public const string BusTimetableJsonPath = "Assets/Iwatsuki/Layout/iwatsuki_buses.json";
        public const string LayoutJsonPath = "Assets/Iwatsuki/Layout/iwatsuki_layout.json";
        /// <summary>The station scene that switches the taxi's station destination on (the evening one; night is built with it).</summary>
        public static string StationScenePath { get { return GameScenes.PathOf(GameScenes.Station(RailNames.Iwatsuki, "evening")); } }
        public const int TransitMenuOrder = 37;   // above the pockets (36), below the save picker (50)
        /// <summary>Junction box radius of the no-stop zone around a junction centre (m; the stop also keeps 5 m from every lane end).</summary>
        public const float JunctionZoneRadius = 4f;
        /// <summary>A zebra given only as a road marking point (centre of the road): half its width plus the lane's offset from the road centre.</summary>
        public const float MarkingZebraRadius = 4.5f;
        /// <summary>FR-133, a bus stop: the zone line runs along the kerb BusStopKerb m left of the lane centre (with the clearance of 5 m it covers this lane and
        /// not the opposite one), from BusStopBehind m behind the point where the bus front stops to BusStopAhead m past it: a taxi that stands farther
        /// back is passed before the bus pulls over, one farther ahead leaves it the room to swing out (its rear 5.2 m past that point).</summary>
        public const float BusStopKerb = 2f, BusStopBehind = 20f, BusStopAhead = 0.6f;

        static partial void StepTransit(Ctx c)
        {
            var go = c.Child("Transit").gameObject;
            var au = WireTransitAudio(go);
            c.Check("transit: TransitAudio wired (" + TransitAudio.ClipNames.Length + " own clips from " + TransitAudioDir + ", Prop3D preset)",
                    au.Missing() == 0 && au.preset != null, au.Missing() + " clips missing, preset " + (au.preset != null));

            var menu = BuildTransitMenu(go.transform);
            c.Check("transit: destination menu built (" + TransitMenu.MaxRows + " rows, hidden)", menu != null && menu.rows.Length == TransitMenu.MaxRows && menu.group != null, menu != null ? menu.rows.Length : 0);

            var taxi = go.GetComponent<TaxiDirector>(); if (taxi == null) taxi = go.AddComponent<TaxiDirector>();
            taxi.sound = au; taxi.menu = menu;
            taxi.placesJson = AssetDatabase.LoadAssetAtPath<TextAsset>(PlacesJsonPath);
            taxi.stationEnabled = File.Exists(StationScenePath);
            List<Vector4> zones; List<float> radius;
            int zebras = ReadNoStopZones(LayoutJsonPath, out zones, out radius);
            taxi.noStopZones = zones.ToArray(); taxi.noStopRadius = radius.ToArray();
            c.Check("transit: no-stop zones from the layout (zebras, junctions and bus stops, BUILD_PROMPT 10.2)", zebras > 0 && zones.Count > zebras, zebras + " zebras, " + (zones.Count - zebras) + " junctions and bus stops");
            var places = taxi.placesJson != null ? JsonUtility.FromJson<PlacesFile>(taxi.placesJson.text) : null;
            int found = 0;
            string[] want = { "home", "cafe", "shrine", "museum", "konbini" };
            if (places != null && places.places != null) foreach (var w in want) foreach (var p in places.places) if (p != null && p.id == w) { found++; break; }
            c.Check("transit: places.json has the five taxi destinations (home, cafe, shrine, museum, konbini)", found == want.Length, found + " of " + want.Length);
            c.Check("transit: the taxi drives to the station (its scene exists; answer 11, FR-42)", taxi.stationEnabled, StationScenePath);

            var items = AssetDatabase.LoadAssetAtPath<TextAsset>(ItemsJsonPath);
            bool receipt = items != null && items.text.Contains("\"" + TransitMath.ReceiptItem + "\"");
            if (items != null) ItemDatabase.Load(items.text);
            var rd = ItemDatabase.Get(TransitMath.ReceiptItem);
            c.Check("transit: items.json has taxi_receipt with the {fare} {time} {from} {to} template (story rule: facts only)",
                    receipt && rd != null && rd.transcript.Contains("{fare}") && rd.transcript.Contains("{time}") && rd.transcript.Contains("{from}") && rd.transcript.Contains("{to}"), rd != null ? rd.name : "missing");

            var bus = go.GetComponent<BusDirector>(); if (bus == null) bus = go.AddComponent<BusDirector>();
            bus.sound = au;
            bus.busTimetable = AssetDatabase.LoadAssetAtPath<TextAsset>(BusTimetableJsonPath);
            c.Check("transit: BusDirector with iwatsuki_buses.json (fares IC 178 / cash 180)", bus.busTimetable != null
                    && TransitMath.BusFare(true, IwBusTimetable.FromJson(bus.busTimetable.text)) == 178 && TransitMath.BusFare(false, IwBusTimetable.FromJson(bus.busTimetable.text)) == 180,
                    bus.busTimetable != null ? bus.busTimetable.name : "missing");

            var map = c.root.GetComponentInChildren<MapApp>(true);
            if (map == null) c.Warn("transit: no MapApp under GameRuntime (phone step): no \"Call a taxi\" button");
            else c.Check("transit: Michishirube has the \"Call a taxi\" button under the place card, hidden until a destination is set (BUILD_PROMPT 10.3, answer 5)",
                         map.taxiButton != null && map.taxiText != null && !map.taxiButton.gameObject.activeSelf && map.taxiText.text == MapApp.TaxiCall,
                         map.taxiButton != null ? map.taxiText.text : "missing");

            c.Check("transit: CarPassenger on the player (seated state of the core)", c.player != null && c.player.GetComponent<CarPassenger>() != null, c.player != null ? c.player.name : "no player");

            // ---- the Iwatsuki side (built in parallel: WARN while missing, CHECK once present)
            var sys = c.iwRuntime.GetComponentInChildren<IwTrafficSystem>(true);
            c.Check("transit: traffic system present", sys != null, "IwatsukiRuntime/Traffic");
            var te = sys != null && sys.types != null && sys.types.Length > (int)IwTrafficSim.VType.Taxi ? sys.types[(int)IwTrafficSim.VType.Taxi] : null;
            var tp = te != null ? te.prefab : null;
            if (tp == null) c.Warn("transit: no taxi body in the traffic system's types[Taxi] yet (Iwatsuki side, IwWorldBuilder.Traffic Veh_Taxi)");
            else
            {
                var tr = tp.GetComponent<IwTaxiRig>();
                c.Check("transit: taxi body has IwTaxiRig with the rear seat, Hotspot_TaxiDoor and Hotspot_TaxiPay", tr != null && tr.RearSeat != null
                        && (tr.doorHotspot != null || TransitHotspot.FindByName(tp.transform, TransitHotspot.HotspotNames[0], false) != null)
                        && (tr.payHotspot != null || TransitHotspot.FindByName(tp.transform, TransitHotspot.HotspotNames[1], false) != null), tp.name);
            }
            var bsys = c.iwRuntime.GetComponentInChildren<IwBusSystem>(true);
            if (bsys == null) c.Warn("transit: no IwBusSystem under IwatsukiRuntime/Transit yet (Iwatsuki side, IwWorldBuilder.PatchTransitBatch)");
            else c.Check("transit: IwBusSystem has its poles", bsys.poles != null && bsys.poles.Length > 0, bsys.poles != null ? bsys.poles.Length : 0);
            if (sys != null && IwTrafficSystem.MaxRides < 4)
                c.Warn("transit: IwTrafficSystem.MaxRides = " + IwTrafficSystem.MaxRides + " (two buses, a taxi and a car lift can need 4 at once; Iwatsuki side)");

            int plates = BuildBusTimetables(go.transform, c.iwRuntime.GetComponentsInChildren<IwBusStop>(true), bus.busTimetable);
            c.Check("transit: every bus-stop pole has a readable timetable (FR-48)", plates == 4, plates + " of 4");

            c.Log("transit: TaxiDirector (" + zones.Count + " no-stop zones, station " + (taxi.stationEnabled ? "on" : "off") + "), BusDirector, TransitAudio, destination menu");
        }

        public static TransitAudio WireTransitAudio(GameObject go)
        {
            var a = go.GetComponent<TransitAudio>();
            if (a == null) a = go.AddComponent<TransitAudio>();
            a.preset = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(BikePresetPath);
            a.SetClips(n => AssetDatabase.LoadAssetAtPath<AudioClip>(TransitAudioDir + "/" + n + ".wav"));
            return a;
        }

        /// <summary>One Inspectable per pole at its timetable plate (transit_build.py bus_stop: 0.3 x 0.48 m, 1.5 m up, 9 cm in front of the pole, facing
        /// the pavement). Trigger only, nothing drawn in the world: the plate's sheet is a switched-off copy for the inspect view. Returns how many
        /// have a sheet with the pole's own timetable and a transcript.</summary>
        public static int BuildBusTimetables(Transform parent, IwBusStop[] poles, TextAsset timetable)
        {
            var old = parent.Find("BusTimetables"); if (old != null) Object.DestroyImmediate(old.gameObject);
            var root = new GameObject("BusTimetables").transform; root.SetParent(parent, false);
            var tt = timetable != null ? IwBusTimetable.FromJson(timetable.text) : null;
            int n = 0;
            foreach (var pole in poles)
            {
                Material mat = null;
                foreach (var r in pole.GetComponentsInChildren<MeshRenderer>(true)) foreach (var m in r.sharedMaterials) if (m != null && m.name.Contains("BusTimetable")) mat = m;
                var go = new GameObject("Timetable_" + pole.name); go.transform.SetParent(root, false);
                go.transform.SetPositionAndRotation(pole.transform.TransformPoint(new Vector3(0f, 1.5f, -0.0905f)), pole.transform.rotation);
                var box = go.AddComponent<BoxCollider>(); box.isTrigger = true; box.center = new Vector3(0f, 0f, -0.03f); box.size = new Vector3(0.36f, 0.54f, 0.12f);
                var sheet = new GameObject("Sheet"); sheet.transform.SetParent(go.transform, false); sheet.transform.localScale = new Vector3(0.3f, 0.48f, 1f);
                sheet.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
                var mr = sheet.AddComponent<MeshRenderer>(); mr.sharedMaterial = mat; mr.enabled = false;
                var ins = go.AddComponent<Inspectable>();
                ins.title = "時刻表  Bus timetable";
                ins.transcript = TransitMath.PlateText(tt, pole.stopId, pole.dir, tt != null && !tt.Boardable(pole.stopId, pole.dir));
                if (mat != null && ins.transcript.Length > 0) n++;
            }
            return n;
        }

        /// <summary>No-stop zones of the layout: each junction zebra as a segment a-b (radius = half its width), each road-marking zebra as a
        /// point (MarkingZebraRadius), each junction centre as a point (JunctionZoneRadius), then the kerb at each bus stop (radius 0). Returns the
        /// number of zebra zones (listed first).</summary>
        public static int ReadNoStopZones(string path, out List<Vector4> zones, out List<float> radius)
        {
            zones = new List<Vector4>(); radius = new List<float>();
            if (!File.Exists(path)) return 0;
            var root = J.O(IwJson.Parse(File.ReadAllText(path)));
            var juncs = J.A(root, "junctions") ?? new List<object>();
            foreach (var o in juncs)
            {
                var d = J.O(o);
                foreach (var zo in J.A(d, "zebras") ?? new List<object>())
                {
                    var z = J.O(zo);
                    var a = J.V2(J.Get(z, "a")); var b = J.V2(J.Get(z, "b"));
                    if (a == null || b == null) continue;
                    zones.Add(new Vector4(a.Value.x, a.Value.y, b.Value.x, b.Value.y)); radius.Add(J.F(z, "width", 4f) * 0.5f);
                }
            }
            foreach (var o in J.A(root, "roads") ?? new List<object>())
            {
                var d = J.O(o);
                foreach (var mo in J.A(d, "markings") ?? new List<object>())
                {
                    var m = J.O(mo);
                    if (J.S(m, "kind") != "zebra") continue;
                    var at = J.V2(J.Get(m, "at")); if (at == null) continue;
                    zones.Add(new Vector4(at.Value.x, at.Value.y, at.Value.x, at.Value.y)); radius.Add(MarkingZebraRadius);
                }
            }
            int zebras = zones.Count;
            foreach (var o in juncs)
            {
                var p = J.V2(J.Get(J.O(o), "pos")); if (p == null) continue;
                zones.Add(new Vector4(p.Value.x, p.Value.y, p.Value.x, p.Value.y)); radius.Add(JunctionZoneRadius);
            }
            if (File.Exists(IwWorldBuilder.TransitLayoutPath))
                foreach (var o in J.A(J.O(IwJson.Parse(File.ReadAllText(IwWorldBuilder.TransitLayoutPath))), "poles") ?? new List<object>())
                {
                    var d = J.O(o); var at = J.V3(J.Get(d, "stopPoint")); if (at == null) continue;
                    var along = Quaternion.Euler(0f, J.F(d, "busHeading"), 0f) * Vector3.forward;
                    Vector3 kerb = at.Value + new Vector3(-along.z, 0f, along.x) * BusStopKerb, a = kerb - along * BusStopBehind, b = kerb + along * BusStopAhead;
                    zones.Add(new Vector4(a.x, a.z, b.x, b.z)); radius.Add(0f);
                }
            return zebras;
        }

        // ---- the destination menu (TransitMenu): a panel at the right like the pockets panel at the left (GameplayBuild sizes)
        static readonly Color TxPanel = new Color(0f, 0f, 0f, 0.78f), TxGrey = new Color(0.78f, 0.78f, 0.76f, 1f);

        public static TransitMenu BuildTransitMenu(Transform parent)
        {
            var old = parent.Find("TransitMenu"); if (old != null) Object.DestroyImmediate(old.gameObject);
            var go = new GameObject("TransitMenu"); go.transform.SetParent(parent, false);
            var tm = go.AddComponent<TransitMenu>();
            var root = TxRect("TransitMenuCanvas", go.transform);
            var cv = root.gameObject.AddComponent<Canvas>(); cv.renderMode = RenderMode.ScreenSpaceOverlay; cv.sortingOrder = TransitMenuOrder; cv.pixelPerfect = false;
            GameUi.ConfigureScaler(root.gameObject.AddComponent<CanvasScaler>());
            var g = root.gameObject.AddComponent<CanvasGroup>(); g.interactable = false; g.blocksRaycasts = false;
            tm.group = g;
            const float w = 250f; int n = TransitMenu.MaxRows;
            float rowH = tm.rowHeight, head = tm.headHeight, foot = tm.footHeight;
            var panel = TxRect("Panel", root);
            TxAnchor(panel, new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), new Vector2(-34f, 0f), new Vector2(w, head + n * rowH + foot));
            TxImg(panel, TxPanel);
            tm.panel = panel;
            var title = TxRect("Title", panel);
            TxAnchor(title, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(18f, -9f), new Vector2(w - 36f, 20f));
            tm.title = TxTxt(title, "Where to?", GameplayBuild.Bold, 14f, Color.white, TextAlignmentOptions.Left);
            GameplayBuild.Hairline(panel, 1f, -35.5f, 18f);
            tm.rows = new RectTransform[n]; tm.highlights = new Image[n]; tm.labels = new TextMeshProUGUI[n];
            for (int i = 0; i < n; i++)
            {
                var row = TxRect("Row" + (i + 1), panel);
                TxAnchor(row, new Vector2(0f, 1f), new Vector2(0f, 1f), new Vector2(8f, -head - i * rowH), new Vector2(w - 16f, rowH - 4f));
                tm.highlights[i] = TxImg(row, new Color(1f, 1f, 1f, 0f)); GameplayBuild.RowMark(row);
                var l = TxRect("Label", row);
                TxAnchor(l, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(10f, 0f), new Vector2(w - 36f, 18f));
                tm.labels[i] = TxTxt(l, "", GameplayBuild.Medium, 11.5f, Color.white, TextAlignmentOptions.MidlineLeft);
                tm.rows[i] = row;
                row.gameObject.SetActive(false);
            }
            var ft = TxRect("Footer", panel);
            TxAnchor(ft, new Vector2(0f, 0f), new Vector2(0f, 0f), new Vector2(18f, 8f), new Vector2(w - 36f, 14f));
            tm.footer = TxTxt(ft, "", GameplayBuild.Regular, 8.5f, TxGrey, TextAlignmentOptions.BottomLeft);
            root.gameObject.SetActive(false);
            return tm;
        }

        static RectTransform TxRect(string name, Transform parent)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }
        static void TxAnchor(RectTransform r, Vector2 anchor, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            r.anchorMin = r.anchorMax = anchor; r.pivot = pivot; r.anchoredPosition = pos; r.sizeDelta = size;
        }
        static Image TxImg(RectTransform r, Color c) { var i = r.gameObject.AddComponent<Image>(); i.color = c; i.raycastTarget = false; return i; }
        static TextMeshProUGUI TxTxt(RectTransform r, string text, TMP_FontAsset font, float size, Color color, TextAlignmentOptions align)
        {
            var t = r.gameObject.AddComponent<TextMeshProUGUI>();
            if (font != null) { t.font = font; t.fontSharedMaterial = font.material; }
            t.fontSize = size; t.enableAutoSizing = false; t.color = color; t.alignment = align;
            t.textWrappingMode = TextWrappingModes.NoWrap; t.overflowMode = TextOverflowModes.Ellipsis;
            t.raycastTarget = false; t.richText = false; t.text = text;
            return t;
        }
    }
}
