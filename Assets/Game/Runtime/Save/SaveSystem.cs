// SaveSystem.cs  -  saving and loading (Phase C, PLAN C4; RESEARCH_MENUS C.4, RESEARCH_PHONE_INTERACTION R7, PLAN 1 #10).
// Files: <persistentDataPath>/saves/  slot_1..3.json (manual, written only at save points), auto_0.json (newest autosave) and
// auto_1.json (the one before; rotated on every autosave, so a crash mid-write never loses both), each with an optional PNG
// thumbnail of the same name (320 x 180, the active camera rendered once through the look, without the overlay UI). JSON through
// JsonUtility, written by AtomicFile (temp file, replace, previous file kept as .bak); a file that does not parse falls back to its
// .bak. saveVersion: Migrate() lifts older files, newer files are refused. No quick save, no Save in the pause menu (RM C.4).
// Capture: GameState.Data (flags, pockets, clock, phone section) + the player (position, yaw, pitch, crouch) + every IGameStateful
// on an object with a GamePersistentId in the scene (key "<sceneKey>:<id>", so the three time-of-day scenes keep apart states) +
// the Capturing event (other systems add their sections). Restore: same scene = in place; other scene = GameSession loads the
// scene async and the new scene's SaveSystem applies the save in Start; the Restored event follows.
// Autosave: RequestAutosave(place) writes at once when allowed (playing, phone not in Use, no inspect, no modal UI, not scripted),
// else it waits for the next allowed frame. Callers (review C1-A #9): MenuController after New Game has handed over control, and the
// play timer here (GameSettings.autosaveMinutes, default 10; counts only while Playing with no phone / inspect / pockets / modal open).
// Save point ritual (RM C.4): slot picker -> 1 s fade to black -> write (the autosave
// mirrors it) -> fade in, "Saving" / "Saved" in the corner (GameHud).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using UnityEngine;

namespace Game
{
    public sealed class SaveSlotInfo
    {
        public SaveKind kind;
        public int slot;
        public string path;
        public bool exists;
        public SaveData header;              // the whole save (small); null when empty
        public DateTime savedUtc;
        public string thumbnailPath = "";    // "" when there is none
        public string Title
        {
            get { return kind == SaveKind.Auto ? (slot == 0 ? "Autosave" : "Previous autosave") : "Slot " + slot; }
        }
        /// <summary>"8月15日 (金) 21:40 · Café staff room · 0:42 played", or "Empty".</summary>
        public string Detail
        {
            get
            {
                if (!exists || header == null) return "Empty";
                var t = TimeSpan.FromSeconds(header.playSeconds);
                string played = (int)t.TotalHours + ":" + t.Minutes.ToString("00");
                return header.ClockLabel() + "  ·  " + (string.IsNullOrEmpty(header.placeName) ? "-" : header.placeName) + "  ·  " + played + " played";
            }
        }
    }

    [DefaultExecutionOrder(-500)]
    [DisallowMultipleComponent]
    public sealed class SaveSystem : MonoBehaviour
    {
        public static SaveSystem Instance { get; private set; }
        /// <summary>Tests point this at a scratch folder; null = persistentDataPath/saves.</summary>
        public static string DirectoryOverride;
        public static string Dir { get { return DirectoryOverride ?? Path.Combine(Application.persistentDataPath, "saves"); } }
        public const int ManualSlots = 3;
        public const string ScenePathPrefix = "Assets/Iwatsuki/Scenes/Iwatsuki_";

        [Header("Wiring (GameAssembler.Save)")]
        public GamePlayer player;
        public SavePicker picker;
        [Header("Thumbnail (RM C.4)")]
        public bool thumbnails = true;
        public int thumbWidth = 320, thumbHeight = 180;
        [Header("Save point ritual (RM C.4)")]
        public float fadeSeconds = 1f;
        public float holdSeconds = 0.3f;

        /// <summary>Before a save is written: add your section to the SaveData (the phone adds its state here).</summary>
        public event Action<SaveData> Capturing;
        /// <summary>After a save was applied to the scene (in place or after a scene load).</summary>
        public event Action<SaveData> Restored;
        /// <summary>After a file was written (kind, slot via the SaveData header).</summary>
        public event Action<SaveData> Saved;

        /// <summary>UTC time and kind of the last save written in this session (pause menu "Last saved ..."), or null.</summary>
        public static SaveData LastWritten { get; private set; }
        /// <summary>The save this playthrough was last written to or loaded from (the pause / quit warnings, review C1-A #9); null after
        /// New Game until the game saves. Survives scene loads (static).</summary>
        public static SaveData RunSave { get; private set; }
        /// <summary>Seconds of play counted towards the next timed autosave (review C1-A #9).</summary>
        public float AutosaveTimer { get { return playTimer; } }

        string pendingAutosave;
        float playTimer;
        // carried across a RailTravel scene load (one SaveSystem per scene): a waiting autosave and the 10-minute timer survive the ride
        // and are written after it (DECISIONS R-18; review R2 #1)
        static string carriedPending; static float carriedTimer; static bool carried;
        public static void CarryForTravel()
        {
            var s = Instance; if (s == null) return;
            carriedPending = s.pendingAutosave; carriedTimer = s.playTimer; carried = true;
        }
        bool ritual;
        float ritualAlpha;

        public bool RitualRunning { get { return ritual; } }

        void Awake()
        {
            Instance = this;
            var r = GameRoot.I; if (r != null && r.Saves == null) r.Saves = this;
            if (player == null) player = r != null ? r.Player as GamePlayer : null;
        }
        void OnDestroy() { if (Instance == this) Instance = null; }

        void Start()
        {
            var d = GameSession.TakePending();
            if (d != null) { ApplyInPlace(d); GameSession.NotifyApplied(d); }
        }

        GamePlayer Player
        {
            get
            {
                if (player == null && GameRoot.I != null) player = GameRoot.I.Player as GamePlayer;
                return player;
            }
        }

        string SceneKey { get { return GameRoot.I != null ? GameRoot.I.sceneKey : GameRootSceneKeyFallback; } }
        /// <summary>Scene key used when there is no GameRoot (tests).</summary>
        public static string GameRootSceneKeyFallback = "evening";

        // ================================================================== files

        public static string FileBase(SaveKind kind, int slot) { return kind == SaveKind.Auto ? "auto_" + slot : "slot_" + slot; }
        public static string PathOf(SaveKind kind, int slot) { return Path.Combine(Dir, FileBase(kind, slot) + ".json"); }
        /// <summary>Scene file of a save's scene key (town or rail scene: GameScenes).</summary>
        public static string ScenePathOf(string sceneKey) { return GameScenes.PathOf(sceneKey); }

        /// <summary>Reads a save; a missing or unreadable file falls back to its .bak; older versions are migrated. Null = nothing usable.</summary>
        public static SaveData ReadFile(string path)
        {
            var d = TryParse(path);
            if (d == null)
            {
                d = TryParse(path + ".bak");
                if (d != null) Debug.LogWarning("SaveSystem: " + Path.GetFileName(path) + " unreadable, using its .bak");
            }
            return d != null ? Migrate(d) : null;
        }

        static SaveData TryParse(string p)
        {
            try
            {
                if (!File.Exists(p)) return null;
                string text = File.ReadAllText(p);
                if (string.IsNullOrWhiteSpace(text)) return null;
                var d = JsonUtility.FromJson<SaveData>(text);
                if (d == null || string.IsNullOrEmpty(d.savedUtc) || d.saveVersion <= 0) return null;
                return d;
            }
            catch (Exception) { return null; }
        }

        /// <summary>saveVersion migration hook: lifts older saves step by step to SaveData.CurrentVersion; null for saves of a newer game.</summary>
        public static SaveData Migrate(SaveData d)
        {
            if (d == null) return null;
            if (d.saveVersion > SaveData.CurrentVersion) { Debug.LogWarning("SaveSystem: save version " + d.saveVersion + " is newer than this game (" + SaveData.CurrentVersion + ")"); return null; }
            // while (d.saveVersion < SaveData.CurrentVersion) { switch (d.saveVersion) { case 1: /* 1 -> 2 */ break; } d.saveVersion++; }
            var h = Migrating; if (h != null && d.saveVersion < SaveData.CurrentVersion) h(d);
            if (d.flags == null) d.flags = new List<FlagEntry>();
            if (d.objects == null) d.objects = new List<ObjectState>();
            if (d.pockets == null) d.pockets = new List<string>();
            if (d.inspectedItems == null) d.inspectedItems = new List<string>();
            if (d.firedBeats == null) d.firedBeats = new List<string>();
            if (d.phone == null) d.phone = new PhoneSave();
            if (d.bike == null) d.bike = new BikeSave();                       // saves from before the bike: parked at home (Design/Bike)
            LiftPhone(d.phone);
            IcCard.Lift(d);                    // rail section (train ride R1): old saves get the PASMO card and the placeholder money
            d.saveVersion = SaveData.CurrentVersion;
            return d;
        }
        /// <summary>PhoneSave section versions (Town life M1): 0/1 -> 2 adds PendingMessage.heldSeconds (reads 0, nothing to convert)
        /// and the visited.* place flags (none yet). Missing lists are created.</summary>
        public static void LiftPhone(PhoneSave p)
        {
            if (p == null) return;
            if (p.threads == null) p.threads = new List<ThreadSave>();
            if (p.pending == null) p.pending = new List<PendingMessage>();
            if (p.version < 2) { /* 1 -> 2: no data change */ }
            p.version = PhoneSave.CurrentVersion;
        }

        /// <summary>Raised for a save older than CurrentVersion before it is marked current (systems lift their own sections).</summary>
        public static event Action<SaveData> Migrating;

        public static SaveData Read(SaveKind kind, int slot) { return ReadFile(PathOf(kind, slot)); }

        // ---- header cache (review C1-A #15): the pause menu, the confirm boxes and the picker list the 5 saves often; a file is parsed
        // again only when it (or its .bak) changed on disk (size / write time) or this process wrote or deleted a save.
        sealed class CachedInfo { public long len, bakLen; public DateTime time, bakTime; public SaveSlotInfo info; }
        static readonly Dictionary<string, CachedInfo> infoCache = new Dictionary<string, CachedInfo>();

        public static void InvalidateInfoCache() { infoCache.Clear(); }

        static void Stamp(string p, out long len, out DateTime time)
        {
            len = -1; time = default(DateTime);
            try { var f = new FileInfo(p); if (f.Exists) { len = f.Length; time = f.LastWriteTimeUtc; } } catch (Exception) { }
        }

        public static SaveSlotInfo Info(SaveKind kind, int slot)
        {
            string path = PathOf(kind, slot);
            long len, bakLen; DateTime time, bakTime;
            Stamp(path, out len, out time); Stamp(path + ".bak", out bakLen, out bakTime);
            CachedInfo c;
            if (infoCache.TryGetValue(path, out c) && c.len == len && c.time == time && c.bakLen == bakLen && c.bakTime == bakTime) return c.info;
            var info = ReadInfo(kind, slot, path);
            infoCache[path] = new CachedInfo { len = len, time = time, bakLen = bakLen, bakTime = bakTime, info = info };
            return info;
        }

        static SaveSlotInfo ReadInfo(SaveKind kind, int slot, string path)
        {
            var i = new SaveSlotInfo { kind = kind, slot = slot, path = path };
            i.header = ReadFile(i.path);
            i.exists = i.header != null;
            if (i.exists)
            {
                DateTime t; if (DateTime.TryParse(i.header.savedUtc, CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out t)) i.savedUtc = t.ToUniversalTime();
                if (!string.IsNullOrEmpty(i.header.thumbnailFile))
                {
                    string tp = Path.Combine(Dir, i.header.thumbnailFile);
                    if (File.Exists(tp)) i.thumbnailPath = tp;
                }
            }
            return i;
        }

        /// <summary>The load page list: Autosave, Previous autosave, Slot 1-3 (fixed order; empty entries included).</summary>
        public static List<SaveSlotInfo> List()
        {
            var l = new List<SaveSlotInfo> { Info(SaveKind.Auto, 0), Info(SaveKind.Auto, 1) };
            for (int s = 1; s <= ManualSlots; s++) l.Add(Info(SaveKind.Manual, s));
            return l;
        }

        /// <summary>Existing saves, newest first (RM C.4 load page order).</summary>
        public static List<SaveSlotInfo> ListNewestFirst()
        {
            var l = List(); l.RemoveAll(i => !i.exists);              // List() builds a new list every call; the infos are shared
            l.Sort((a, b) => b.savedUtc.CompareTo(a.savedUtc));
            return l;
        }

        /// <summary>Continue = the newest save of all by real time (RM C.4); null when there is none.</summary>
        public static SaveSlotInfo Newest() { var l = ListNewestFirst(); return l.Count > 0 ? l[0] : null; }
        public static bool AnySaveExists { get { return Newest() != null; } }

        /// <summary>Deletes a save, its .bak and its thumbnail.</summary>
        public static bool Delete(SaveKind kind, int slot)
        {
            string p = PathOf(kind, slot); bool any = false;
            foreach (var f in new[] { p, p + ".bak", p + ".tmp", Path.ChangeExtension(p, ".png") })
                try { if (File.Exists(f)) { File.Delete(f); any = true; } } catch (Exception e) { Debug.LogWarning("SaveSystem: delete failed " + f + ": " + e.Message); }
            InvalidateInfoCache();
            return any;
        }

        static SaveData Clone(SaveData d) { return JsonUtility.FromJson<SaveData>(JsonUtility.ToJson(d)); }

        // ================================================================== menu API (MenuSaveBridge reaches these by name; keep them)

        /// <summary>Any readable save exists (Continue / Load shown).</summary>
        public bool HasAnySave { get { return AnySaveExists; } }
        /// <summary>The save Continue loads (newest by real time), or null.</summary>
        public SaveData NewestSave() { var n = Newest(); return n != null ? n.header : null; }
        /// <summary>Existing saves for the load page, newest first (kind, slot, header, thumbnailFile inside each SaveData;
        /// the thumbnail path is Path.Combine(SaveSystem.Dir, d.thumbnailFile)).</summary>
        public IList<SaveData> ListSaves()
        {
            var l = new List<SaveData>();
            foreach (var i in ListNewestFirst()) { i.header.kind = i.kind; i.header.slot = i.slot; l.Add(i.header); }
            return l;
        }
        public void DeleteSlot(SaveKind kind, int slot) { Delete(kind, slot); }
        /// <summary>Fresh game state in this scene (placeholder start clock per scene). Deletes nothing: the autosaves are replaced
        /// when the new game first autosaves, the manual slots are kept (RM C.4).</summary>
        public void NewGame()
        {
            string k = SceneKey;
            GameState.NewGame(k, k == "night" ? 23 * 60 + 30 : k == "day" ? 10 * 60 : SaveData.StartClock);
            pendingAutosave = null; playTimer = 0f;
            RunSave = null;                                                        // "Not saved yet" until this game saves (C1-A #9)
            if (GameRoot.I != null) { GameRoot.I.PhoneLocked = false; GameRoot.I.Frozen = false; }   // C1-A #12
        }
        /// <summary>"4 min ago (Autosave)" for the pause menu (RM C.4): the save THIS playthrough last wrote or loaded (RunSave), not
        /// the newest file on disk, which may belong to another game (review C1-A #9). "" = not saved yet.</summary>
        public string LastSavedLabel() { return LabelFor(RunSave, DateTime.UtcNow); }

        public static string LabelFor(SaveData d, DateTime nowUtc)
        {
            if (d == null || string.IsNullOrEmpty(d.savedUtc)) return "";
            DateTime t;
            if (!DateTime.TryParse(d.savedUtc, CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out t)) return "";
            t = t.ToUniversalTime();
            double min = (nowUtc - t).TotalMinutes;
            string ago = min < 1 ? "just now" : min < 60 ? (int)min + " min ago" : min < 48 * 60 ? (int)(min / 60) + " h ago" : t.ToLocalTime().ToString("d MMM", CultureInfo.InvariantCulture);
            string title = d.kind == SaveKind.Auto ? "Autosave" : d.kind == SaveKind.Chapter ? "Chapter start" : "Slot " + d.slot;
            return ago + " (" + title + ")";
        }

        // ================================================================== capture and write

        string ObjectKey(string id, int index, IGameStateful comp)
        {
            return SceneKey + ":" + id + (index > 0 ? "#" + comp.GetType().Name : "");
        }

        /// <summary>The current game as a SaveData (not written).</summary>
        public SaveData Capture(SaveKind kind, int slot, string placeName)
        {
            var d = Clone(GameState.Data);
            d.saveVersion = SaveData.CurrentVersion;
            d.buildId = Application.version;
            if (d.phone != null) d.phone.version = PhoneSave.CurrentVersion;
            IcCard.Lift(d);
            d.savedUtc = DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture);
            d.kind = kind; d.slot = slot;
            d.placeName = placeName ?? "";
            d.scene = SceneKey;
            d.thumbnailFile = "";
            if (Player != null) Player.CaptureInto(d);
            foreach (var pid in FindObjectsByType<GamePersistentId>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (pid == null || string.IsNullOrEmpty(pid.id)) continue;
                var comps = pid.GetComponents<IGameStateful>();
                for (int i = 0; i < comps.Length; i++)
                {
                    string st = comps[i].CaptureState();
                    if (st != null) d.SetObject(ObjectKey(pid.id, i, comps[i]), st);
                }
            }
            var h = Capturing; if (h != null) h(d);
            return d;
        }

        /// <summary>Tools that drive the game (the perf walk, Town life M0) set this so they never touch the player's saves.</summary>
        public static bool SuppressWrites;

        static bool WriteFile(SaveData d, string path, byte[] png)
        {
            try
            {
                if (png != null)
                {
                    string pp = Path.ChangeExtension(path, ".png");
                    AtomicFile.WriteAllBytes(pp, png);
                    d.thumbnailFile = Path.GetFileName(pp);
                }
                AtomicFile.WriteAllText(path, JsonUtility.ToJson(d, true));
                InvalidateInfoCache();
                return true;
            }
            catch (Exception e) { Debug.LogWarning("SaveSystem: could not write " + path + ": " + e.Message); return false; }
        }

        /// <summary>Writes a manual slot (1-3). With mirrorAutosave the autosave gets the same state (RM C.4 (b)).</summary>
        public bool WriteManual(int slot, string placeName, bool mirrorAutosave = true, byte[] thumbnail = null)
        {
            if (SuppressWrites) return false;
            if (slot < 1 || slot > ManualSlots) { Debug.LogWarning("SaveSystem: no manual slot " + slot); return false; }
            var d = Capture(SaveKind.Manual, slot, placeName);
            bool ok = WriteFile(d, PathOf(SaveKind.Manual, slot), thumbnail);
            bool manualOk = ok;
            if (ok) Done(d);
            if (mirrorAutosave) ok &= WriteAutosaveNow(placeName, thumbnail);
            if (manualOk) RunSave = d;                                                 // C2-A #7: "Last saved" names the slot, not its mirror
            return ok;
        }

        /// <summary>Rotates auto_0 -> auto_1 and writes a new auto_0 (2 rolling entries, RM C.4 / RP R7).</summary>
        public bool WriteAutosaveNow(string placeName, byte[] thumbnail = null)
        {
            if (SuppressWrites) return false;
            string a0 = PathOf(SaveKind.Auto, 0), a1 = PathOf(SaveKind.Auto, 1);
            var prev = ReadFile(a0);
            if (prev != null)
            {
                prev.slot = 1; prev.kind = SaveKind.Auto;
                string p0 = Path.ChangeExtension(a0, ".png");
                byte[] prevPng = null;
                try { if (!string.IsNullOrEmpty(prev.thumbnailFile) && File.Exists(p0)) prevPng = File.ReadAllBytes(p0); } catch (Exception) { }
                prev.thumbnailFile = "";
                if (prevPng == null) TryDelete(Path.ChangeExtension(a1, ".png"));
                WriteFile(prev, a1, prevPng);
            }
            var d = Capture(SaveKind.Auto, 0, placeName);
            if (thumbnail == null) TryDelete(Path.ChangeExtension(a0, ".png"));
            bool ok = WriteFile(d, a0, thumbnail);
            if (ok) Done(d);
            return ok;
        }

        static void TryDelete(string f) { try { if (File.Exists(f)) File.Delete(f); } catch (Exception) { } }

        void Done(SaveData d) { LastWritten = d; RunSave = d; playTimer = 0f; InvalidateInfoCache(); var h = Saved; if (h != null) h(d); }

        /// <summary>True when an autosave may be written now: playing, phone not in Use, no inspect, no modal UI, not scripted (RP R7).</summary>
        public bool CanAutosaveNow
        {
            get
            {
                if (ritual) return false;
                var r = GameRoot.I;
                if (RideInProgress) return false;                                      // train ride: no saving on a train (R review R1 #4)
                return r == null || (r.Mode == GameMode.Playing && r.PhoneMode != PhoneState.Use && !r.Inspecting && !r.UiModal && !r.InCar && !r.CarTransition);   // no save in a car (Design/CarRides 6.5)
            }
        }

        /// <summary>True while the player rides a train (locked to a moving car, in the carriage scene, or with a ride stage saved):
        /// autosaves wait until the ride is over (Design/Train/BUILD_PROMPT.md "no saving on a train"; DECISIONS R-18).</summary>
        public static bool RideInProgress
        {
            get
            {
                if (RideController.Riding) return true;
                var r = GameRoot.I;
                if (r != null && GameScenes.IsTrain(r.sceneKey)) return true;
                var rail = GameState.Data != null ? GameState.Data.rail : null;
                return rail != null && !string.IsNullOrEmpty(rail.rideStage);
            }
        }

        /// <summary>Autosave after a story beat / at a chapter start (RM C.4). Writes now when allowed (true), otherwise waits for the
        /// next allowed frame (false; the latest request wins).</summary>
        public bool RequestAutosave(string placeName)
        {
            if (CanAutosaveNow) { pendingAutosave = null; DoAutosave(placeName); return true; }
            pendingAutosave = placeName ?? "";
            return false;
        }
        public bool AutosavePending { get { return pendingAutosave != null; } }

        void DoAutosave(string place)
        {
            var hud = GameHud.I; if (hud != null) hud.SaveStarted();
            bool ok = WriteAutosaveNow(place, CaptureThumbnail());
            if (hud != null) hud.SaveFinished(ok);
        }

        void Update()
        {
            FlushPendingAutosave();
            TickAutosaveTimer(Time.deltaTime);
        }

        /// <summary>The timed autosave (review C1-A #9): every GameSettings.autosaveMinutes of play (0 = off), counted only while the game
        /// is Playing and no phone / inspect / pockets / modal UI / dev console is open; any save written resets it. Tests call it directly.</summary>
        public void TickAutosaveTimer(float dt)
        {
            int minutes = GameSettings.Current.autosaveMinutes;
            if (minutes <= 0 || ritual) return;
            var r = GameRoot.I;
            if (r == null || r.Mode != GameMode.Playing || r.PhoneMode != PhoneState.Down || r.Inspecting || r.PocketsOpen || r.UiModal || GameRoot.DevConsoleOpen) return;
            playTimer += dt;
            if (playTimer >= minutes * 60f) { playTimer = 0f; RequestAutosave(""); }
        }

        /// <summary>Writes a waiting autosave if it is allowed now (Update calls it every frame; tests call it directly).</summary>
        public void FlushPendingAutosave()
        {
            if (pendingAutosave != null && CanAutosaveNow) { var p = pendingAutosave; pendingAutosave = null; DoAutosave(p); }
        }

        void LateUpdate()
        {
            // after FtfRigSwitcher.Update has pushed its own alpha: the ritual's black wins while it runs
            if (!ritual) return;
            var r = GameRoot.I;
            var f = r != null && r.switcher != null ? r.switcher.fade : null;
            if (f != null) f.Alpha = Mathf.Max(f.Alpha, ritualAlpha);
        }

        /// <summary>Renders the active camera once into 320 x 180 through the look (overlay UI is not part of it); PNG bytes or null
        /// (batch mode, no graphics device, any failure).</summary>
        public byte[] CaptureThumbnail()
        {
            if (!thumbnails || Application.isBatchMode || SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null) return null;
            Camera cam = null;
            var r = GameRoot.I;
            if (r != null && r.switcher != null && r.switcher.Active != null) cam = r.switcher.Active.Cam;
            if (cam == null) cam = Camera.main;
            if (cam == null) return null;
            RenderTexture rt = null; Texture2D tex = null;
            var prevTarget = cam.targetTexture; var prevActive = RenderTexture.active;
            try
            {
                rt = RenderTexture.GetTemporary(thumbWidth, thumbHeight, 24, RenderTextureFormat.ARGB32);
                cam.targetTexture = rt; cam.Render();
                RenderTexture.active = rt;
                tex = new Texture2D(thumbWidth, thumbHeight, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, thumbWidth, thumbHeight), 0, 0); tex.Apply(false);
                return tex.EncodeToPNG();
            }
            catch (Exception e) { Debug.LogWarning("SaveSystem: thumbnail skipped: " + e.Message); return null; }
            finally
            {
                cam.targetTexture = prevTarget; RenderTexture.active = prevActive;
                if (rt != null) RenderTexture.ReleaseTemporary(rt);
                if (tex != null) Destroy(tex);
            }
        }

        // ================================================================== save point

        /// <summary>Opens the slot picker (SavePoint). Ignored during a ritual or when the picker is missing.</summary>
        public void OpenPicker(string placeName)
        {
            if (ritual) return;
            if (picker == null) { Debug.LogWarning("SaveSystem: no SavePicker wired"); return; }
            picker.Open(placeName, this);
        }

        /// <summary>The picker chose a slot: fade, write (autosave mirrors it), fade back (RM C.4).</summary>
        public void SaveFromPicker(int slot, string placeName)
        {
            if (ritual) return;
            StartCoroutine(Ritual(slot, placeName));
        }

        IEnumerator Ritual(int slot, string place)
        {
            ritual = true;
            var r = GameRoot.I;
            var before = r != null ? r.Mode : GameMode.Playing;
            if (r != null && before == GameMode.Playing) r.SetMode(GameMode.Scripted);     // no input, cursor locked, clock runs
            byte[] png = CaptureThumbnail();                                               // the view as it was, before the black
            var hud = GameHud.I; if (hud != null) hud.SaveStarted();
            for (float t = 0f; t < fadeSeconds; t += Time.unscaledDeltaTime) { ritualAlpha = t / fadeSeconds; yield return null; }
            ritualAlpha = 1f;
            yield return null;
            bool ok = WriteManual(slot, place, true, png);
            for (float t = 0f; t < holdSeconds; t += Time.unscaledDeltaTime) yield return null;
            for (float t = 0f; t < fadeSeconds; t += Time.unscaledDeltaTime) { ritualAlpha = 1f - t / fadeSeconds; yield return null; }
            ritualAlpha = 0f;
            if (r != null && r.Mode == GameMode.Scripted && before == GameMode.Playing) r.SetMode(GameMode.Playing);
            ritual = false;
            if (hud != null) hud.SaveFinished(ok);
        }

        // ================================================================== restore

        /// <summary>Loads a save: in place when it belongs to this scene, else through GameSession (async scene load).</summary>
        public bool Load(SaveData d)
        {
            if (d == null) return false;
            if (string.IsNullOrEmpty(d.scene) || d.scene == SceneKey) { ApplyInPlace(d); return true; }
            var r = GameRoot.I; if (r != null) r.SetMode(GameMode.Loading);
            GameSession.Instance.LoadAndApply(ScenePathOf(d.scene), Clone(d));
            return true;
        }

        public bool LoadSlot(SaveKind kind, int slot) { return Load(Read(kind, slot)); }

        /// <summary>Continue = newest save of all (RM C.4). False when there is none.</summary>
        public bool Continue() { var n = Newest(); return n != null && Load(n.header); }

        /// <summary>Applies a save to the loaded scene: game state, player, world objects, then Restored (phone etc.).</summary>
        public void ApplyInPlace(SaveData save)
        {
            var d = Clone(save);
            if (InspectView.I != null) InspectView.I.ForceClose();
            if (PocketsView.I != null) PocketsView.I.ForceClose();
            if (picker != null) picker.ForceClose();                                   // C1-A #7: a picker open before a pause + load
            bool travel = save != null && save.placeName == RailTravel.TravelPlace;
            pendingAutosave = null; playTimer = 0f;
            if (travel && carried) { pendingAutosave = carriedPending; playTimer = carriedTimer; }
            carried = false; carriedPending = null;
            if (!travel) RunSave = save;   // the pause line counts from the loaded save (C1-A #9); a scene change by train is no save (R1 #14)
            if (!travel && d.rail != null) { d.rail.rideStage = ""; d.rail.arriveAt = ""; }   // a real save never carries a ride (R-18; review R2 #3)
            GameState.Adopt(d);
            if (Player != null) Player.RestoreFrom(d);
            foreach (var pid in FindObjectsByType<GamePersistentId>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (pid == null || string.IsNullOrEmpty(pid.id)) continue;
                var comps = pid.GetComponents<IGameStateful>();
                for (int i = 0; i < comps.Length; i++)
                {
                    string st = d.GetObject(ObjectKey(pid.id, i, comps[i]));
                    if (st != null) comps[i].RestoreState(st);
                }
            }
            var h = Restored; if (h != null) h(d);
            var r = GameRoot.I;
            if (r != null)
            {
                if (r.switcher != null && r.walkingRig != null && r.switcher.Active != r.walkingRig) r.switcher.SwitchImmediate(r.walkingRig);
                r.PhoneLocked = false;                                                 // C1-A #12: a story lock never survives a load
                // C1-A #1: when the menu runs the transition (Loading: loading card on screen) it hands over control itself after the card
                // (MenuController.FinishIntoPlay); only a direct load (tests, a boot without the menu) goes to Playing here
                if (r.Mode != GameMode.Loading) r.SetMode(GameMode.Playing);
            }
        }
    }
}
