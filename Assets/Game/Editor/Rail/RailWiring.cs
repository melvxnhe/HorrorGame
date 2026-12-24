// RailWiring.cs  -  adds the R3 / R4 runtime to a built station (Design/Train/BUILD_PROMPT.md R3, R4; CONTRACT.md anchor names).
// Generator code only (scenes are builder output): call WireStation after StationBuilder built "Station" and after GameAssembler built
// GameRuntime (GameRoot, player, HUD, interaction). Never throws: a missing anchor is a log line ("MISSING ...").
//   RailStation on the Station root (station id, timetable)        RailSounds ("RailAudio", clips from sounds.json)
//   TicketGate per Gates/Lane{i} + GateReader on both readers       FareMachine on TicketMachines/Machine{i}/Use (charge), FareAdjust/Use
//   StaffWindow on StaffWindow/Use and UsePaid                      DepartureBoard + a 3D TextMeshPro on every board Screen*
//   BenchWait on Benches/*/Use                                      PlatformTrain + a moving 6-car train per track that has trains
//   door-gap edge walls per track (6-car and 5-car stops)           RailSubtitle (overlay canvas, Japanese over English)
// The Japanese font asset (dynamic SDF from BIZ UDPGothic, OFL) is created on first use: EnsureJpFont().
using System;
using System.Collections.Generic;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;
using UnityEngine.UI;

namespace Game.EditorTools
{
    public static class RailWiring
    {
        public const string TimetablePath = "Assets/Iwatsuki/Layout/iwatsuki_trains.json";
        public const string FontTtfPath = "Assets/Game/Fonts/BIZUDPGothic-Regular.ttf";
        public const string JpFontPath = "Assets/Game/Fonts/BIZUDPGothic_SDF.asset";
        public const string AudioDir = "Assets/Iwatsuki/Station/Audio";
        public const string SoundsJson = AudioDir + "/sounds.json";
        public const string HudPrefabPath = "Assets/FtfLook/UI/Prefabs/FtfOverlayHud.prefab";
        public const string TrainsName = "Trains", AudioName = "RailAudio", SubtitleName = "RailSubtitle";

        static List<string> s_log;
        static int s_missing;
        static void Log(string m) { if (s_log != null) s_log.Add("rail wiring: " + m); }
        static void Missing(string what) { s_missing++; Log("MISSING " + what); }

        /// <summary>Wires the station runtime. Returns the number of missing anchors (0 = complete).</summary>
        public static int WireStation(GameObject stationRoot, string stationId, bool night, List<string> log)
        {
            s_log = log; s_missing = 0;
            try { Wire(stationRoot, stationId, night); }
            catch (Exception e) { Missing("exception " + e); }
            Log("done, " + s_missing + " missing");
            s_log = null;
            return s_missing;
        }

        static void Wire(GameObject stationRoot, string stationId, bool night)
        {
            if (stationRoot == null) { Missing("station root"); return; }
            var st = RailEditorUtil.Ensure<RailStation>(stationRoot.gameObject);
            st.stationId = stationId; st.night = night;
            st.timetableJson = AssetDatabase.LoadAssetAtPath<TextAsset>(TimetablePath);
            if (st.timetableJson == null) Missing(TimetablePath);
            var tt = RailTimetable.Parse(st.timetableJson != null ? st.timetableJson.text : "");
            Transform holder = stationRoot.transform.parent;              // runtime objects live beside Station (not static)
            var font = EnsureJpFont();
            if (font == null) Missing("Japanese font asset (" + FontTtfPath + ")");

            Sounds(holder);
            var gates = Gates(stationRoot.transform, stationId, font);
            Machines(stationRoot.transform, font, gates);
            Boards(stationRoot.transform, stationId, font);
            Benches(stationRoot.transform);
            Trains(stationRoot.transform, holder, stationId, tt);
            Subtitle(holder, font);
        }

        // ------------------------------------------------------------------ helpers
        static void DestroyChild(Transform parent, string name)
        {
            if (parent == null) return;
            for (int i = parent.childCount - 1; i >= 0; i--) if (parent.GetChild(i).name == name) UnityEngine.Object.DestroyImmediate(parent.GetChild(i).gameObject);
        }
        static T Ensure<T>(GameObject go) where T : Component { var c = go.GetComponent<T>(); return c != null ? c : go.AddComponent<T>(); }
        static void NonStatic(GameObject go) { GameObjectUtility.SetStaticEditorFlags(go, 0); }

        /// <summary>A 3D TextMeshPro over a screen quad (quad visible side = its local -z), sized in metres whatever the quad's scale.</summary>
        public static TextMeshPro ScreenText(Transform screen, TMP_FontAsset font, string name, TextAlignmentOptions align, Color color, float fill = 0.92f)
        {
            DestroyChild(screen, name);
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(screen, false);
            NonStatic(go);
            Vector3 sc = screen.localScale; float sx = Mathf.Max(1e-4f, Mathf.Abs(sc.x)), sy = Mathf.Max(1e-4f, Mathf.Abs(sc.y)), sz = Mathf.Max(1e-4f, Mathf.Abs(sc.z));
            go.transform.localScale = new Vector3(1f / sx, 1f / sy, 1f / sz);
            go.transform.localPosition = new Vector3(0f, 0f, -0.003f / sz);
            go.transform.localRotation = Quaternion.identity;
            var tmp = go.AddComponent<TextMeshPro>();
            if (font != null) { tmp.font = font; tmp.fontSharedMaterial = font.material; }
            ((RectTransform)go.transform).sizeDelta = new Vector2(sx * fill, sy * fill);
            tmp.enableAutoSizing = true; tmp.fontSizeMin = 0.02f; tmp.fontSizeMax = 6f;
            tmp.textWrappingMode = TextWrappingModes.NoWrap;
            tmp.alignment = align; tmp.color = color; tmp.richText = true;
            tmp.text = "";
            var r = go.GetComponent<MeshRenderer>();
            if (r != null) { r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; r.receiveShadows = false; r.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off; }
            return tmp;
        }

        // ------------------------------------------------------------------ font
        /// <summary>The dynamic SDF font asset made from BIZ UDPGothic (created and saved once; null when the TTF is missing).</summary>
        public static TMP_FontAsset EnsureJpFont()
        {
            var fa = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(JpFontPath);
            if (fa != null) return fa;
            var ttf = AssetDatabase.LoadAssetAtPath<Font>(FontTtfPath);
            if (ttf == null) return null;
            fa = TMP_FontAsset.CreateFontAsset(ttf, 90, 9, GlyphRenderMode.SDFAA, 1024, 1024, AtlasPopulationMode.Dynamic, true);
            if (fa == null) return null;
            fa.name = "BIZUDPGothic_SDF";
            AssetDatabase.CreateAsset(fa, JpFontPath);
            if (fa.atlasTextures != null && fa.atlasTextures.Length > 0 && fa.atlasTextures[0] != null)
            { fa.atlasTextures[0].name = fa.name + " Atlas"; AssetDatabase.AddObjectToAsset(fa.atlasTextures[0], fa); }
            if (fa.material != null) { fa.material.name = fa.name + " Material"; AssetDatabase.AddObjectToAsset(fa.material, fa); }
            EditorUtility.SetDirty(fa);
            AssetDatabase.SaveAssets();
            AssetDatabase.ImportAsset(JpFontPath);
            return AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(JpFontPath);
        }

        // ------------------------------------------------------------------ sounds
        [Serializable] class SoundEntry { public string id; public string file; public bool loop; }
        [Serializable] class SoundList { public SoundEntry[] items; }

        public static void Sounds(Transform holder)
        {
            DestroyChild(holder, AudioName);
            var go = new GameObject(AudioName); go.transform.SetParent(holder, false); NonStatic(go);
            var rs = go.AddComponent<RailSounds>();
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(SoundsJson);
            if (json == null) { Missing(SoundsJson); return; }
            var list = JsonUtility.FromJson<SoundList>("{\"items\":" + json.text + "}");
            var ids = new List<string>(); var clips = new List<AudioClip>();
            foreach (var e in list.items ?? new SoundEntry[0])
            {
                var c = AssetDatabase.LoadAssetAtPath<AudioClip>(AudioDir + "/" + e.file);
                if (c == null) { Missing("clip " + e.file); continue; }
                ids.Add(e.id); clips.Add(c);
            }
            rs.ids = ids.ToArray(); rs.clips = clips.ToArray();
            // the insects of the plazas (StationRoom, FR-415); the carriage scenes carry them too and never use them
            rs.town = AssetDatabase.LoadAssetAtPath<Iwatsuki.IwTownSoundProfile>(Iwatsuki.EditorTools.IwWorldBuilder.TownProfilePath); if (rs.town == null) Missing(Iwatsuki.EditorTools.IwWorldBuilder.TownProfilePath);
            string bed = FtfAudio.EditorTools.FtfAudioPresetBuilder.SourcePath("Bed2D");
            rs.townBed = AssetDatabase.LoadAssetAtPath<FtfAudioSourcePreset>(bed); if (rs.townBed == null) Missing(bed);
            Log("sounds: " + ids.Count + " clips");
        }

        // ------------------------------------------------------------------ gates
        static float[] LaneWidths(string station) { return station == RailNames.Higashi ? RailLayout.Higashi.GateLaneWidth : RailLayout.GateLaneWidth; }

        static List<TicketGate> Gates(Transform st, string station, TMP_FontAsset font)
        {
            var list = new List<TicketGate>();
            var widths = LaneWidths(station);
            for (int i = 0; i < 16; i++)
            {
                var lane = st.Find("Gates/Lane" + i);
                if (lane == null) break;
                var g = Ensure<TicketGate>(lane.gameObject);
                g.lane = i;
                var ps = new List<Transform>();
                foreach (var f in new[] { "FlapIn", "FlapOut" })
                    foreach (var p in new[] { "PaddleL", "PaddleR" }) { var t = lane.Find(f + "/" + p); if (t != null) ps.Add(t); else Missing("Lane" + i + "/" + f + "/" + p); }
                g.paddles = ps.ToArray();
                float w = i < widths.Length ? widths[i] : 0.55f;
                g.paddleTravel = Mathf.Max(0.02f, Mathf.Min(w * 0.5f, RailLayout.CabinetWidth - 0.01f) - 0.03f);   // StationNames.PaddleTravel for any station
                g.halfLength = RailLayout.GateLength * 0.5f; g.halfWidth = w * 0.5f + 0.1f; g.wide = w > 0.7f;
                var b = lane.Find("Blocker"); g.blocker = b != null ? b.GetComponent<Collider>() : null; if (g.blocker == null) Missing("Lane" + i + "/Blocker");
                var bb = g.blocker as BoxCollider;                    // only between the paddle pairs (FlapIn / FlapOut stand 0.5 m in from the ends)
                if (bb != null) bb.size = new Vector3(Mathf.Max(0.3f, RailLayout.GateLength - 1.0f), bb.size.y, bb.size.z);
                g.displayIn = Display(lane, "DisplayIn", font, i); g.displayOut = Display(lane, "DisplayOut", font, i);
                g.lampIn = R(lane, "LampIn", i); g.lampOut = R(lane, "LampOut", i);
                g.readerIn = Reader(lane, "ReaderIn", g, true, i); g.readerOut = Reader(lane, "ReaderOut", g, false, i);
                EditorUtility.SetDirty(g);
                list.Add(g);
            }
            if (list.Count == 0) Missing("Gates/Lane0..");
            Log("gates: " + list.Count + " lanes");
            return list;
        }
        static TMP_Text Display(Transform lane, string name, TMP_FontAsset font, int i)
        {
            var t = lane.Find(name); if (t == null) { Missing("Lane" + i + "/" + name); return null; }
            return ScreenText(t, font, "Text", TextAlignmentOptions.Center, new Color(0.85f, 0.95f, 1f), 0.9f);
        }
        static Renderer R(Transform lane, string name, int i) { var t = lane.Find(name); var r = t != null ? t.GetComponent<Renderer>() : null; if (r == null) Missing("Lane" + i + "/" + name); return r; }
        static Transform Reader(Transform lane, string name, TicketGate g, bool entry, int i)
        {
            var t = lane.Find(name); if (t == null) { Missing("Lane" + i + "/" + name); return null; }
            var bc = Ensure<BoxCollider>(t.gameObject); bc.isTrigger = true; bc.size = new Vector3(0.24f, 0.14f, 0.24f); bc.center = new Vector3(0f, 0.05f, 0f);
            t.gameObject.layer = 0;
            var rd = Ensure<GateReader>(t.gameObject); rd.gate = g; rd.entry = entry;
            NonStatic(t.gameObject);
            return t;
        }

        // ------------------------------------------------------------------ machines and the staff window
        static void Machines(Transform st, TMP_FontAsset font, List<TicketGate> gates)
        {
            int n = 0, closed = 0;
            for (int i = 0; i < 8; i++)
            {
                var m = st.Find("TicketMachines/Machine" + i); if (m == null) break;
                if (m.Find("Screen") == null) { closed++; continue; }                          // out of order or asleep (FR-488): nothing to use
                if (Machine(m, FareMachine.Mode.Charge, font)) n++;
            }
            var fa = st.Find("FareAdjust");
            if (fa == null) Missing("FareAdjust"); else Machine(fa, FareMachine.Mode.Adjust, font);
            var sw = st.Find("StaffWindow");
            if (sw == null) Missing("StaffWindow");
            else
            {
                var wide = gates.LastOrDefault(g => g.wide) ?? gates.LastOrDefault();
                foreach (var side in new[] { "Use", "UsePaid" })
                {
                    var u = sw.Find(side); if (u == null) { Missing("StaffWindow/" + side); continue; }
                    var w = Ensure<StaffWindow>(u.gameObject); w.wideLane = wide; w.paidSide = side == "UsePaid";
                }
            }
            Log("machines: " + n + " ticket machines (" + closed + " closed), fare adjustment " + (fa != null) + ", staff window " + (sw != null));
        }
        static bool Machine(Transform root, FareMachine.Mode mode, TMP_FontAsset font)
        {
            var use = root.Find("Use"); if (use == null) { Missing(root.name + "/Use"); return false; }
            var fm = Ensure<FareMachine>(use.gameObject); fm.mode = mode; fm.soundAt = root;
            var scr = root.Find("Screen");
            if (scr == null) Missing(root.name + "/Screen");
            else fm.screen = ScreenText(scr, font, "Text", TextAlignmentOptions.Center, new Color(0.9f, 0.95f, 1f), 0.9f);
            if (fm.screen != null) fm.screen.text = FareMachine.IdleText(mode);
            return true;
        }

        // ------------------------------------------------------------------ boards
        static void Boards(Transform st, string station, TMP_FontAsset font)
        {
            var boards = st.Find("Boards"); if (boards == null) { Missing("Boards"); return; }
            int n = 0;
            foreach (Transform b in boards)
            {
                bool concourse = b.name == "Free" || b.name == "Paid";
                foreach (Transform scr in b)
                {
                    if (!scr.name.StartsWith("Screen", StringComparison.Ordinal)) continue;
                    var tmp = ScreenText(scr, font, "Text", TextAlignmentOptions.MidlineLeft, DepartureBoard.Amber, 0.94f);
                    var db = Ensure<DepartureBoard>(scr.gameObject);
                    db.text = tmp; db.track = concourse ? 0 : FacingTrack(scr, station);
                    n++;
                }
            }
            Log("boards: " + n + " screens");
        }
        /// <summary>The track a platform board screen faces: the visible side of a quad is its local -z.</summary>
        public static int FacingTrack(Transform screen, string station)
        {
            Vector3 normal = -screen.forward;
            int best = 0; float bd = float.MaxValue;
            foreach (int t in RailStation.TracksOf(station))
            {
                float dz = RailStation.TrackZOf(station, t) - screen.position.z;
                if (Mathf.Sign(dz) != Mathf.Sign(normal.z) || Mathf.Abs(normal.z) < 0.3f) continue;
                if (Mathf.Abs(dz) < bd) { bd = Mathf.Abs(dz); best = t; }
            }
            return best;
        }

        // ------------------------------------------------------------------ benches
        static void Benches(Transform st)
        {
            var root = st.Find("Benches"); if (root == null) { Missing("Benches"); return; }
            int n = 0;
            foreach (Transform b in root)
            {
                var use = b.Find("Use"); if (use == null) { Missing(b.name + "/Use"); continue; }
                var bw = Ensure<BenchWait>(use.gameObject);
                var seats = new List<Transform>();
                foreach (var s in new[] { "Seat", "Seat2" }) { var t = b.Find(s); if (t != null) seats.Add(t); }
                if (seats.Count == 0) Missing(b.name + "/Seat");
                bw.seats = seats.ToArray();
                n++;
            }
            Log("benches: " + n);
        }

        // ------------------------------------------------------------------ trains
        static void Trains(Transform st, Transform holder, string station, RailTimetable tt)
        {
            DestroyChild(holder, TrainsName);
            var root = new GameObject(TrainsName); root.transform.SetParent(holder, false); NonStatic(root);
            var speakers = new List<Transform>();
            var sp = st.Find("Speakers");
            if (sp != null) foreach (Transform t in sp) speakers.Add(t); else Missing("Speakers");
            var tmpSt = st.GetComponent<RailStation>();
            int built = 0;
            foreach (int track in RailStation.TracksOf(station))
            {
                int runs = 0;
                for (int i = 0; i < tt.Runs.Count; i++) if (tmpSt.TrackOfRun(tt.Runs[i]) == track) runs++;
                var edge = st.Find("PlatformEdges/Track" + track);
                if (edge == null) Missing("PlatformEdges/Track" + track);
                if (runs == 0) { Log("track " + track + ": no timetabled trains, no train built"); continue; }
                var holderT = new GameObject("Track" + track); holderT.transform.SetParent(root.transform, false);
                var log = new List<string>();
                var train = CarriageBuilder.BuildTrain(holderT.transform, "Train", RailLayout.CarsPerTrain, false, log, st.GetComponent<RailStation>().night);
                if (s_log != null) foreach (var l in log) s_log.Add(l);
                var pt = holderT.AddComponent<PlatformTrain>();
                pt.track = track; pt.train = train;
                var rb = RailEditorUtil.Ensure<Rigidbody>(train.gameObject);     // a moving collider set needs a kinematic body (PhysX)
                rb.isKinematic = true; rb.useGravity = false; rb.interpolation = RigidbodyInterpolation.None;
                float tz = RailStation.TrackZOf(station, track);
                pt.speakers = speakers.Where(s => Mathf.Abs(s.position.z - tz) < 9f && s.position.y < RailLayout.ConcourseY - 1f).ToArray();
                if (edge != null)
                {
                    CarriageBuilder.LightFrom(train, Mathf.Sign(edge.GetComponent<Collider>().bounds.center.z - tz), st.GetComponent<RailStation>().night);
                    pt.edgeFull = edge.GetComponent<Collider>();
                    pt.gaps6 = Gaps(edge, track, 6); pt.gaps5 = Gaps(edge, track, 5);
                }
                train.SetActive(false);
                built++;
                Log("track " + track + ": " + runs + " trains, " + pt.speakers.Length + " speakers");
            }
            Log("trains: " + built + " platform trains");
        }

        /// <summary>The platform edge wall of a track with door openings for an n-car train stopped centred (inactive; PlatformTrain toggles it).</summary>
        static GameObject Gaps(Transform edge, int track, int cars)
        {
            var parent = edge.parent;
            string name = "Track" + track + "_Gaps" + cars;
            DestroyChild(parent, name);
            var go = new GameObject(name); go.transform.SetParent(parent, false);
            go.transform.position = Vector3.zero; go.transform.rotation = Quaternion.identity; go.transform.localScale = Vector3.one;
            NonStatic(go);
            var col = edge.GetComponent<Collider>();
            if (col == null) { Missing(edge.name + " collider"); return go; }
            Bounds b = col.bounds;
            var open = new List<Vector2>();
            for (int c = 0; c < cars; c++)
                for (int i = 0; i < RailLayout.DoorX.Length; i++)
                {
                    float x = RailLayout.CarCenterX(c, cars) + RailLayout.DoorX[i], h = RailLayout.DoorWidth * 0.5f + 0.15f;
                    open.Add(new Vector2(x - h, x + h));
                }
            open.Sort((p, q) => p.x.CompareTo(q.x));
            float x0 = b.min.x; int segs = 0;
            foreach (var o in open.Concat(new[] { new Vector2(b.max.x, b.max.x) }))
            {
                float x1 = Mathf.Min(o.x, b.max.x);
                if (x1 - x0 > 0.05f)
                {
                    var bc = go.AddComponent<BoxCollider>();
                    bc.center = new Vector3((x0 + x1) * 0.5f, b.center.y, b.center.z);
                    bc.size = new Vector3(x1 - x0, b.size.y, b.size.z);
                    segs++;
                }
                x0 = Mathf.Max(x0, o.y);
            }
            go.SetActive(false);
            return go;
        }

        // ------------------------------------------------------------------ subtitles
        public static void Subtitle(Transform holder, TMP_FontAsset font)
        {
            DestroyChild(holder, SubtitleName);
            var go = new GameObject(SubtitleName, typeof(RectTransform)); go.transform.SetParent(holder, false); NonStatic(go);
            var canvas = go.AddComponent<Canvas>(); canvas.renderMode = RenderMode.ScreenSpaceOverlay; canvas.sortingOrder = 20;
            var cs = go.AddComponent<CanvasScaler>();
            cs.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize; cs.referenceResolution = FtfUiStyle.HudReference; cs.matchWidthOrHeight = FtfUiStyle.HudMatch;
            // copy the look of the package subtitle (FtfOverlayHud/Subtitle): font, size, colour, rect
            TMP_Text proto = null;
            var hud = AssetDatabase.LoadAssetAtPath<GameObject>(HudPrefabPath);
            if (hud != null) { var t = hud.transform.Find("Subtitle"); if (t == null) foreach (var x in hud.GetComponentsInChildren<Transform>(true)) if (x.name == "Subtitle") t = x; if (t != null) proto = t.GetComponent<TMP_Text>(); }
            if (proto == null) Missing("subtitle prototype in " + HudPrefabPath);
            var en = Line(go.transform, "English", proto != null ? proto.font : null, proto, 26f, 56f);
            var ja = Line(go.transform, "Japanese", font, proto, 82f, 40f);
            var fs = en.gameObject.AddComponent<FtfSubtitle>(); fs.text = en;
            var rs = go.AddComponent<RailSubtitle>(); rs.english = fs; rs.japanese = ja;
            en.enabled = false; ja.enabled = false;
            Log("subtitle canvas built (English " + (proto != null ? proto.font.name : "default font") + ", Japanese " + (font != null ? font.name : "none") + ")");
        }
        static TextMeshProUGUI Line(Transform parent, string name, TMP_FontAsset font, TMP_Text proto, float bottom, float height)
        {
            var go = new GameObject(name, typeof(RectTransform)); go.transform.SetParent(parent, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = new Vector2(0.05f, 0f); rt.anchorMax = new Vector2(0.95f, 0f); rt.pivot = new Vector2(0.5f, 0f);
            rt.anchoredPosition = new Vector2(0f, bottom); rt.sizeDelta = new Vector2(0f, height);
            if (proto != null)
            {
                var pr = proto.rectTransform;
                if (name == "English") { rt.anchorMin = pr.anchorMin; rt.anchorMax = pr.anchorMax; rt.pivot = pr.pivot; rt.anchoredPosition = pr.anchoredPosition; rt.sizeDelta = pr.sizeDelta; }
                else { rt.anchorMin = pr.anchorMin; rt.anchorMax = pr.anchorMax; rt.pivot = pr.pivot; rt.anchoredPosition = pr.anchoredPosition + new Vector2(0f, pr.rect.height > 1f ? pr.rect.height : 56f); rt.sizeDelta = new Vector2(pr.sizeDelta.x, height); }
            }
            var t = go.AddComponent<TextMeshProUGUI>();
            if (font != null) { t.font = font; t.fontSharedMaterial = font.material; }
            t.fontSize = proto != null ? proto.fontSize : FtfUiStyle.SubtitleSize;
            t.color = (Color)FtfUiStyle.SubtitleColor;
            t.alignment = TextAlignmentOptions.Bottom;
            t.textWrappingMode = TextWrappingModes.Normal;
            t.raycastTarget = false; t.richText = false;
            t.text = "";
            return t;
        }
    }
}
