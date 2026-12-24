// CafeHours.cs  -  the café in the night town: open and lit until closing time, closed and dark after it (package CN, DECISIONS FR-260..FR-265;
// the owner, 2026-12-22: "Keep it open and lit until 22:00 ... It goes dark and locked at 22:00"). Only the night scene has this component; the
// evening and day scenes always show the open café.
// The night scene is baked twice, closed (its own LightingData) and open (IwLightState). This component shows one of the two: lightmap pages, light
// probes, the three reflection probes of the rooms, lit or dark materials, chairs on the floor or on the tables, shutters, plaque, locks,
// switches, the hum of the air conditioner. GameAssembler.Cafe fills it from cafe.json (scene states "night" and "night_open").
// When: before the first frame of a load, from the clock of the save (or of the trip) that is on its way. While the player is in the town the change waits
// until nobody can see it: not inside, 25 m away, no window or lit pavement in view for two seconds, or the picture fully black (CL-1). A
// player who is inside at closing time stays in the open café, also over a save and a load, until he has left it.
// Object states: the open café has its own keys in a save ("night_open:<id>"; closed = "night:<id>" as before), so a door left open or a light
// left on in one never shows up in the other.
// Back to "closed all night": ClosesAt = GameScenes.NightFrom.
// Dev console: cafe | cafe open | cafe closed | cafe auto.
using System;
using Iwatsuki;
using UnityEngine;

namespace Game
{
    [DefaultExecutionOrder(-90)]                     // after IwTimeOfDay (-100), which puts the night materials on; before the switches and doors wake up
    [DisallowMultipleComponent]
    public sealed class CafeHours : MonoBehaviour, IGameStateful
    {
        /// <summary>THE closing time in minutes of the day. The night town begins at GameScenes.NightFrom (19:20); set this to it for a café that is
        /// closed all night, above 24 * 60 for one that closes after midnight. Nothing has to be built or baked again.</summary>
        public const int ClosesAt = 22 * 60;

        /// <summary>Object states of the open café are saved under this scene key.</summary>
        public const string OpenScope = "night_open";
        /// <summary>Id of this component in a save.</summary>
        public const string Id = "cafe_hours";

        [Serializable] public struct Slot { public Renderer renderer; public int index; public Material closed, open; }
        [Serializable] public struct Lamp { public Light light; public float closed, open; public bool closedOn, openOn; }
        [Serializable] public struct Thing { public GamePersistentId id; [Tooltip("Start state in each café; empty = the one it has in the scene.")] public string closed, open; }

        [Header("Wiring (GameAssembler.Cafe)")]
        public IwLightState openLight;
        public IwIndoorZone zone;
        [Tooltip("In the closed café only: shutters, chairs on the tables, wet floor, the slip and the receipt.")] public GameObject[] closedOnly = new GameObject[0];
        [Tooltip("In the open café only: chairs, used tables, A-board, flags, the air conditioner's hum.")] public GameObject[] openOnly = new GameObject[0];
        public Slot[] slots = new Slot[0];
        [Tooltip("Lamps that are not only baked: brightness and on / off in each café.")] public Lamp[] lamps = new Lamp[0];
        [Tooltip("Doors, drawers, switches ... that stand in both.")] public Thing[] things = new Thing[0];
        public ReflectionProbe[] probes = new ReflectionProbe[0];
        [Tooltip("The lamps mirrored in stone, brass and glass.")] public IwRoomLamps lampImages;
        public LightSwitch[] switches = new LightSwitch[0];
        public MotionLight[] sensors = new MotionLight[0];
        [Tooltip("Weeds and pots round the café that keep a grid of the light probes.")] public LightProbeProxyVolume[] plants = new LightProbeProxyVolume[0];

        public static CafeHours I { get; private set; }

        public enum Order { Clock, Open, Closed }
        /// <summary>Dev console: one state whatever the clock says.</summary>
        public Order Forced { get; private set; }
        public bool IsOpen { get; private set; }

        /// <summary>Nearest distance (camera to the walls) at which the café may change behind the player's back.</summary>
        public const float SafeDistance = 25f;
        const float FarAway = 220f, Every = 0.5f;
        const int UnseenTicks = 4;

        LightmapData[] closedMaps, openMaps;
        LightProbes closedProbes;
        Texture[] closedReflections;
        bool bound, shown;
        float wait;
        int unseen;
        SaveSystem saves;

        /// <summary>Is the café open at this clock value in the night town?</summary>
        public static bool OpenAt(float clockMinutes)
        {
            float since = Mathf.Repeat(clockMinutes - GameScenes.NightFrom, 1440f);
            return since < ClosesAt - GameScenes.NightFrom;
        }

        void Awake()
        {
            I = this;
            Bind(SaveSystem.Instance);
            var d = GameSession.Pending;                                                   // a load: the café is right before anything is seen
            Show(d != null ? Wanted(d) : Wanted(GameState.Data.clockMinutes), true);
        }
        void OnDestroy() { if (saves != null) saves.Applying -= OnApplying; saves = null; if (I == this) I = null; }

        /// <summary>Connects to the save system (Awake; the edit-mode tests call it).</summary>
        public void Bind(SaveSystem s)
        {
            if (saves != null) saves.Applying -= OnApplying;
            saves = s; if (s != null) s.Applying += OnApplying;
        }

        // ------------------------------------------------------------------ which café

        bool Wanted(float clock) { return Forced == Order.Clock ? OpenAt(clock) : Forced == Order.Open; }

        /// <summary>A save: by its clock; and it stays open for a player who was in it, or in one of its doors, after closing time.</summary>
        bool Wanted(SaveData d)
        {
            if (Wanted(d.clockMinutes)) return true;
            return Forced == Order.Clock && d.GetObject(StateKey) == "open" && Inside(d.playerPos);
        }
        const string StateKey = "night:" + Id;

        /// <summary>A save of the evening or the day town (SaveSystem.Capture): the café is never closed there, whatever the clock says, and the load goes
        /// to the night town when it is late (CL-3).</summary>
        public static void CaptureOpen(SaveData d, string sceneKey) { if (GameScenes.IsTown(sceneKey) && sceneKey != "night") d.SetObject(StateKey, "open"); }
        /// <summary>A save from before the café had hours: made in the evening café after 22:00 it wakes up in the open one too (FR-609).</summary>
        public static void LiftOld(SaveData d) { if (d.GetObject(StateKey) == null) CaptureOpen(d, d.scene); }

        /// <summary>A save is about to be put into this scene (also one loaded in place): the café first, then the states of its doors.</summary>
        void OnApplying(SaveData d) { unseen = 0; Show(Wanted(d), true); }

        public string CaptureState() { return IsOpen ? "open" : "closed"; }
        public void RestoreState(string state) { }                                         // OnApplying has read it

        /// <summary>Dev console and tests: at once, in front of everybody's eyes.</summary>
        public void Force(Order o) { Forced = o; Show(Wanted(GameState.Data.clockMinutes), false); }

        // ------------------------------------------------------------------ the change while the player is in the town

        void Update()
        {
            if ((wait -= Time.unscaledDeltaTime) > 0f && !FtfScreenFade.AnyFull) return;       // black for a trip is half a second: asked in every frame of it
            wait = Every; Tick();
        }

        /// <summary>Twice a second: is a change due, and can nobody see it? No allocation. Tests call it directly.</summary>
        public void Tick()
        {
            bool want = Wanted(GameState.Data.clockMinutes);
            var r = GameRoot.I;
            if (want == IsOpen || r == null || GameSession.IsLoading || (r.Mode != GameMode.Playing && r.Mode != GameMode.Scripted)) { unseen = 0; return; }
            var p = r.Player; var rig = r.switcher != null ? r.switcher.Active : null; var cam = rig != null ? rig.Cam : null;
            if (p == null || cam == null || Inside(p.transform.position)) { unseen = 0; return; }
            if (!FtfScreenFade.AnyFull)                                                    // on its way to black is still in view (CL-1)
            {
                if (Seen(cam)) { unseen = 0; return; }
                if (++unseen < UnseenTicks) return;                                        // not in the moment a bus goes past
            }
            unseen = 0;
            Show(want, false);
        }

        /// <summary>In the café or in one of its doors.</summary>
        public bool Inside(Vector3 at) { return zone != null && Outside(at) < 0.6f; }

        /// <summary>Metres from the walls of the café (0 inside), on the ground plan.</summary>
        float Outside(Vector3 at)
        {
            Vector3 l = zone.transform.InverseTransformPoint(at);
            float x = Mathf.Max(0f, Mathf.Abs(l.x) - zone.size.x * 0.5f), z = Mathf.Max(0f, Mathf.Abs(l.z) - zone.size.z * 0.5f);
            return Mathf.Sqrt(x * x + z * z);
        }

        /// <summary>What changes for somebody in the street, in the axes of the zone (x to the side street at +x, z to the front): the windows of the front
        /// and the side, the sign, the office above, the pavement in the light, the yard door.</summary>
        static readonly Vector3[] Looks =
        {
            new Vector3(-4f, 1.6f, 7.7f), new Vector3(0f, 1.6f, 7.7f), new Vector3(4.6f, 1.6f, 7.7f), new Vector3(-4f, 3.7f, 8.1f), new Vector3(4f, 3.7f, 8.1f), new Vector3(0f, 6f, 7.8f),
            new Vector3(-4f, 0.3f, 9.6f), new Vector3(3.5f, 0.3f, 9.6f), new Vector3(6.8f, 1.6f, 4.5f), new Vector3(6.8f, 1.6f, 0.5f), new Vector3(8.2f, 0.3f, 2.5f), new Vector3(-1.5f, 2.2f, -8f),
        };

        /// <summary>The camera is close, or one of the Looks is in its picture with nothing solid in between.</summary>
        bool Seen(Camera cam)
        {
            Vector3 from = cam.transform.position;
            float far = Outside(from);
            if (far < SafeDistance) return true;
            if (far > FarAway) return false;
            for (int i = 0; i < Looks.Length; i++)
            {
                Vector3 to = zone.transform.TransformPoint(Looks[i]), v = cam.WorldToViewportPoint(to);
                if (v.z <= 0f || v.x < -0.1f || v.x > 1.1f || v.y < -0.1f || v.y > 1.1f) continue;
                Vector3 start = from + (to - from).normalized * 2.5f;                       // past the car or bike the player sits on
                if (!IwSight.Blocked(start, to)) return true;                              // the invisible boxes at the edge of the town hide nothing (CL-2)
            }
            return false;
        }

        // ------------------------------------------------------------------ the two cafés

        /// <summary>Shows one of the two. loading: a save follows (or the scene has just started), it gives every object its state; else the objects
        /// keep what they were in the state that ends and take up what they were in the other one.</summary>
        public void Show(bool open, bool loading)
        {
            if (shown && open == IsOpen) return;
            shown = true; IsOpen = open;
            Dress(open);
            for (int i = 0; i < things.Length; i++) if (things[i].id != null) SaveSystem.Rescope(saves, things[i].id, open ? OpenScope : null, open ? things[i].open : things[i].closed, loading);
            foreach (var s in switches) if (s != null) s.Rebind();
            foreach (var m in sensors) if (m != null) m.Restart();
            Light(open);
            Physics.SyncTransforms();
            if (Application.isPlaying) Debug.Log("CafeHours: " + (open ? "open" : "closed") + " at " + GameState.ClockText() + (loading ? " (load)" : ""));
        }

        /// <summary>Things, materials and lamps of one state. Also used in edit mode: by the bake (the lamps' bounce and the baked lamps are the
        /// assembler's) and for pictures.</summary>
        public void Dress(bool open)
        {
            foreach (var g in open ? closedOnly : openOnly) if (g != null) g.SetActive(false);
            foreach (var g in open ? openOnly : closedOnly) if (g != null) g.SetActive(true);
            Renderer last = null; Material[] mats = null;
            for (int i = 0; i <= slots.Length; i++)                                        // slots of one renderer stand together
            {
                var r = i < slots.Length ? slots[i].renderer : null;
                if (r != last && last != null) last.sharedMaterials = mats;
                if (r == null) { last = null; continue; }
                if (r != last) { mats = r.sharedMaterials; last = r; }
                if (slots[i].index < mats.Length) mats[slots[i].index] = open ? slots[i].open : slots[i].closed;
            }
            foreach (var l in lamps) if (l.light != null) { l.light.intensity = open ? l.open : l.closed; l.light.enabled = open ? l.openOn : l.closedOn; }
            if (lampImages != null) lampImages.Show(open);
        }

        /// <summary>The baked light of one state: pages, light probes, reflection probes. Without an open bake the café opens in the dark light of the
        /// closed one (GameSceneChecks refuses such a build).</summary>
        public void Light(bool open)
        {
            if (!bound)
            {
                bound = true; closedMaps = LightmapSettings.lightmaps; closedProbes = LightmapSettings.lightProbes;
                closedReflections = new Texture[probes.Length];
                for (int i = 0; i < probes.Length; i++) closedReflections[i] = probes[i] != null ? probes[i].bakedTexture : null;
                if (openLight != null && openLight.pages.Length == closedMaps.Length && closedMaps.Length > 0) openMaps = openLight.Maps();
                else Debug.LogWarning("CafeHours: no light for the open café (" + (openLight != null ? openLight.pages.Length + " pages, the scene has " + closedMaps.Length : "none baked") + "): IwWorldBuilder.BakeNightBatch");
            }
            if (openMaps == null) return;
            LightmapSettings.lightmaps = open ? openMaps : closedMaps;
            LightmapSettings.lightProbes = open && openLight.probes != null ? openLight.probes : closedProbes;
            for (int i = 0; i < probes.Length; i++)
                if (probes[i] != null) probes[i].bakedTexture = open && i < openLight.reflections.Length && openLight.reflections[i] != null ? openLight.reflections[i] : closedReflections[i];
            foreach (var v in plants) if (v != null) v.Update();
        }

        // ------------------------------------------------------------------ dev console

        static bool added;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        public static void Register()
        {
            if (added) return;
            added = true;
            IwDevConsole.Extra.Add(Run);
            IwDevConsole.ExtraHelp.Add("cafe [open|closed|auto]    the café in the night town: state, or show one at once (auto = by the clock)");
        }

        /// <summary>(verb, rest) -> lines, or null when the verb is not "cafe". Public for the tests.</summary>
        public static string[] Run(string verb, string rest)
        {
            if (verb != "cafe") return null;
            var h = I; if (h == null) return new[] { "the café is always open in this scene (closing time: night town only)" };
            string a = (rest ?? "").Trim().ToLowerInvariant();
            if (a == "open" || a == "closed" || a == "auto") h.Force(a == "open" ? Order.Open : a == "closed" ? Order.Closed : Order.Clock);
            else if (a.Length > 0) return new[] { "cafe [open|closed|auto]" };
            bool want = h.Wanted(GameState.Data.clockMinutes);
            return new[] { "café " + (h.IsOpen ? "open" : "closed") + (h.Forced != Order.Clock ? " (forced)" : want != h.IsOpen ? ", " + (want ? "opens" : "closes") + " as soon as nobody looks" : "") + ", clock " + GameState.ClockText() + ", closing time " + (ClosesAt / 60 % 24).ToString("00") + ":" + (ClosesAt % 60).ToString("00") };
        }
    }
}
