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
// The time of day is not a place: a save loads into the town or station scene of its own clock (GameScenes.AtClock, FR-2), whatever
// variant it was made in; the object states stay per variant. After a load the player is moved off anything that stands there now. An
// object the save holds no state of (another variant, or added later) goes back to how the scene starts with it (StartStates, FR-243).
// The café of the night town has two variants in one scene (CafeHours): its objects change their key with Rescope (FR-262).
// Autosave: RequestAutosave(place) saves the state of this frame when allowed (playing, phone not in Use, no inspect, no modal UI, not
// scripted), else it waits for the next allowed frame. In play the work is spread out (01-14): state in this frame, picture in the next one,
// PNG and files on a worker thread; everything that reads or writes saves waits for it first (CompleteAutosave). Callers (review C1-A #9): MenuController after New Game has handed over control, and the
// play timer here (GameSettings.autosaveMinutes, default 10; counts only while Playing with no phone close up / inspect / pockets / modal
// open: walking with the phone in the hand counts), the end of a taxi, bus, car or train ride, and "Return to title" / "Quit game" of the
// pause menu (SaveOnLeave, in one frame). An autosave less than a minute of play after the last one of the same run replaces it, so the
// previous one stays worth something (FR-242).
// Save point ritual (RM C.4): slot picker -> 1 s fade to black -> write (the autosave
// mirrors it) -> fade in, "Saving" / "Saved" in the corner (GameHud).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Threading.Tasks;
using UnityEngine;
using UnityEngine.Rendering;

namespace Game
{
    public sealed class SaveSlotInfo
    {
        public SaveKind kind;
        public int slot;
        public string path;
        public bool exists;
        /// <summary>There is a file (or its .bak) but it cannot be used: damaged, or written by a newer version of the game (01-12).</summary>
        public bool unreadable, newer;
        public SaveData header;              // the whole save (small); null when empty
        public DateTime savedUtc;
        public string thumbnailPath = "";    // "" when there is none
        public string Title
        {
            get { return kind == SaveKind.Auto ? (slot == 0 ? "Autosave" : "Previous autosave") : "Slot " + slot; }
        }
        /// <summary>"Fri 15 Aug, 21:40 · Café staff room · 42 min played", "Empty", or why a file cannot be used.</summary>
        public string Detail
        {
            get
            {
                if (!exists || header == null) return !unreadable ? "Empty" : newer ? "From a newer version of the game" : "Cannot be read";
                return MenuTexts.ShortDate(header, null) + "  ·  " + (string.IsNullOrEmpty(header.placeName) ? "" : header.placeName + "  ·  ") + MenuTexts.PlayTime(header.playSeconds) + " played";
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
        /// <summary>A save is about to be applied: game state and player are there, the objects not yet (the café picks its state, FR-262).</summary>
        public event Action<SaveData> Applying;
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
        /// <summary>saveThere: the trip ends in the next scene, an autosave follows there (a taxi from a station, R2P-3).</summary>
        public static void CarryForTravel(bool saveThere = false)
        {
            var s = Instance; if (s == null) return;
            carriedPending = s.pendingAutosave ?? (saveThere ? "" : null); carriedTimer = s.playTimer; carried = true;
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
        void OnDestroy()
        {
            if (job != null && job.owner == this) CompleteAutosave();        // a load, a train or quitting: the save on its way is finished first
            ReleasePicture();
            if (Instance == this) Instance = null;
        }

        void Start()
        {
            NoteStartStates();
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
            if (d.droneNight < 0 && GameScenes.TimeOf(d.scene) == "night") d.droneNight = d.NightNow;      // made in the night town before FR-417: heard
            if (d.bike == null) d.bike = new BikeSave();                       // saves from before the bike: parked at home (Design/Bike)
            CafeHours.LiftOld(d);              // saves from before the café closed at 22:00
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

        public static SaveData Read(SaveKind kind, int slot) { CompleteAutosave(); return Own(ReadFile(PathOf(kind, slot)), kind, slot); }

        /// <summary>Kind, slot and picture of a save follow its file name: the previous autosave is a plain copy of the newest one.</summary>
        static SaveData Own(SaveData d, SaveKind kind, int slot)
        {
            if (d == null) return null;
            d.kind = kind; d.slot = slot;
            if (!string.IsNullOrEmpty(d.thumbnailFile)) d.thumbnailFile = FileBase(kind, slot) + ".png";
            return d;
        }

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
            CompleteAutosave();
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
            i.header = Own(ReadFile(i.path), kind, slot);
            i.exists = i.header != null;
            if (!i.exists && (File.Exists(path) || File.Exists(path + ".bak")))
            {
                i.unreadable = true;
                var raw = TryParse(path) ?? TryParse(path + ".bak");
                i.newer = raw != null && raw.saveVersion > SaveData.CurrentVersion;
            }
            if (i.exists)
            {
                i.header.scene = GameScenes.AtClock(i.header.scene, i.header.clockMinutes);      // the scene the load goes to (FR-2; the menu loads header.scene)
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
            CompleteAutosave();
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
            CompleteAutosave();                                                    // the old game's save does not become this one's "last saved"
            string k = SceneKey;
            GameState.NewGame(k, k == "night" ? 23 * 60 + 30 : k == "day" ? 10 * 60 : SaveData.StartClock);
            pendingAutosave = null; playTimer = 0f; lastAutoSeconds = double.NaN;
            RunSave = null;                                                        // "Not saved yet" until this game saves (C1-A #9)
            if (GameRoot.I != null) { GameRoot.I.PhoneLocked = false; GameRoot.I.Frozen = false; }   // C1-A #12
        }
        /// <summary>"4 min ago (Autosave)" for the pause menu (RM C.4): the save THIS playthrough last wrote or loaded (RunSave), not
        /// the newest file on disk, which may belong to another game (review C1-A #9). "" = not saved yet.</summary>
        public string LastSavedLabel() { CompleteAutosave(); return LabelFor(RunSave, DateTime.UtcNow); }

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

        static string ObjectKey(string scope, string id, int index, IGameStateful comp)
        {
            return scope + ":" + id + (index > 0 ? "#" + comp.GetType().Name : "");
        }

        /// <summary>The current game as a SaveData (not written).</summary>
        public SaveData Capture(SaveKind kind, int slot, string placeName)
        {
            var d = Clone(GameState.Data);
            d.saveVersion = SaveData.CurrentVersion;
            d.buildId = BuildInfo.Label;
            if (d.phone != null) d.phone.version = PhoneSave.CurrentVersion;
            IcCard.Lift(d);
            d.savedUtc = DateTime.UtcNow.ToString("o", CultureInfo.InvariantCulture);
            d.kind = kind; d.slot = slot;
            d.placeName = kind == SaveKind.Auto && string.IsNullOrEmpty(placeName) ? PlaceLabel() : placeName ?? "";
            d.scene = SceneKey;
            d.thumbnailFile = "";
            if (Player != null) Player.CaptureInto(d);
            EachObject((key, o) => { string st = o.CaptureState(); if (st != null) d.SetObject(key, st); });
            CafeHours.CaptureOpen(d, SceneKey);
            Each(Capturing, d);
            return d;
        }

        /// <summary>Every object of the scene that has a state, with its key in a save. One broken object must not cost the player the whole
        /// save or the rest of a load (01-15): it is logged and left as it is.</summary>
        void EachObject(Action<string, IGameStateful> f)
        {
            foreach (var pid in FindObjectsByType<GamePersistentId>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (pid == null || string.IsNullOrEmpty(pid.id)) continue;
                var comps = pid.GetComponents<IGameStateful>();
                for (int i = 0; i < comps.Length; i++)
                    try { f(ObjectKey(pid.scope ?? SceneKey, pid.id, i, comps[i]), comps[i]); } catch (Exception e) { Debug.LogException(e, pid); }
            }
        }

        // the state every object of this scene starts with: what a load gives back to an object its save knows nothing of (R2G-1)
        readonly Dictionary<string, string> startStates = new Dictionary<string, string>();
        /// <summary>Notes the start states: once, before any save is put into the scene (Start; the edit-mode tests call it).</summary>
        public void NoteStartStates()
        {
            startStates.Clear();
            EachObject((key, o) => { string st = o.CaptureState(); if (st != null) startStates[key] = st; });
        }

        /// <summary>One object with two lives in one scene (a door of the café, open or closed for the night: FR-262). From now on its state is saved
        /// under `scope` (null = the scene key). The state of the life that ends is kept in the running game, and it takes up what it was in the
        /// other one: what the running game knows, else `start` (its first component), else how the scene began. loading: a save is being applied
        /// or the scene is waking up; only the start state is set, the save's own states follow.</summary>
        public static void Rescope(SaveSystem s, GamePersistentId pid, string scope, string start, bool loading)
        {
            if (pid.scope == scope && !loading) return;
            var comps = pid.GetComponents<IGameStateful>();
            string from = pid.scope ?? (s != null ? s.SceneKey : GameRootSceneKeyFallback), to = scope ?? (s != null ? s.SceneKey : GameRootSceneKeyFallback);
            pid.scope = scope;
            for (int i = 0; i < comps.Length; i++)
            {
                string old = ObjectKey(from, pid.id, i, comps[i]), key = ObjectKey(to, pid.id, i, comps[i]), first = i == 0 && !string.IsNullOrEmpty(start) ? start : null, known;
                if (!loading) { string was = comps[i].CaptureState(); if (was != null) GameState.Data.SetObject(old, was); }
                if (first == null && s != null && !s.startStates.TryGetValue(key, out first)) s.startStates.TryGetValue(old, out first);
                if (s != null && first != null) s.startStates[key] = first;
                known = loading ? null : GameState.Data.GetObject(key);
                if ((known ?? first) != null) comps[i].RestoreState(known ?? first);
            }
        }

        /// <summary>Every listener gets the save, also when one before it threw (01-15).</summary>
        static void Each(Action<SaveData> h, SaveData d)
        {
            if (h == null) return;
            foreach (Action<SaveData> f in h.GetInvocationList())
                try { f(d); } catch (Exception e) { Debug.LogException(e); }
        }

        /// <summary>The place of an autosave without a name of its own (13-15): the station, the train, or the nearest place in town.</summary>
        string PlaceLabel()
        {
            string k = SceneKey;
            if (GameScenes.IsStation(k)) return RailNames.Get(GameScenes.StationOf(k)).en + " Station";
            if (GameScenes.IsTrain(k)) return "On the train";
            var t = TaxiDirector.Current;
            return t != null && Player != null ? t.PlaceNameNear(Player.transform.position) : "Iwatsuki, Honcho";
        }

        /// <summary>Tools that drive the game (the perf walk, Town life M0) set this so they never touch the player's saves.</summary>
        public static bool SuppressWrites;

        /// <summary>No Unity object and no cache is touched: the autosave calls it on a worker thread (JsonUtility is thread safe).
        /// A picture that cannot be written (held open by another program) does not cost the save (FR-663).</summary>
        static bool WriteFile(SaveData d, string path, byte[] png)
        {
            try
            {
                if (png != null) d.thumbnailFile = WritePicture(Path.ChangeExtension(path, ".png"), png) ? Path.GetFileName(Path.ChangeExtension(path, ".png")) : "";
                AtomicFile.WriteAllText(path, JsonUtility.ToJson(d, true));
                return true;
            }
            catch (Exception e) { Debug.LogWarning("SaveSystem: could not write " + path + ": " + e.Message); return false; }
        }

        static bool WritePicture(string path, byte[] png)
        {
            try { AtomicFile.WriteAllBytes(path, png); return true; }
            catch (Exception e) { Debug.LogWarning("SaveSystem: saved without its picture " + path + ": " + e.Message); return false; }
        }

        /// <summary>Writes a manual slot (1-3). With mirrorAutosave the autosave gets the same state (RM C.4 (b)).</summary>
        public bool WriteManual(int slot, string placeName, bool mirrorAutosave = true, byte[] thumbnail = null)
        {
            if (SuppressWrites) return false;
            if (slot < 1 || slot > ManualSlots) { Debug.LogWarning("SaveSystem: no manual slot " + slot); return false; }
            CompleteAutosave();
            var d = Capture(SaveKind.Manual, slot, placeName);
            bool ok = WriteFile(d, PathOf(SaveKind.Manual, slot), thumbnail);
            bool manualOk = ok;
            if (ok) Done(d);
            if (mirrorAutosave) ok &= WriteAutosaveNow(placeName, thumbnail);
            if (manualOk) RunSave = d;                                                 // C2-A #7: "Last saved" names the slot, not its mirror
            return ok;
        }

        /// <summary>Writes a new auto_0 now, in this frame; the one before becomes auto_1 (2 rolling entries, RM C.4 / RP R7).</summary>
        public bool WriteAutosaveNow(string placeName, byte[] thumbnail = null)
        {
            if (SuppressWrites) return false;
            CompleteAutosave();
            var d = Capture(SaveKind.Auto, 0, placeName);
            bool ok = WriteAutoFiles(d, Dir, thumbnail, Replaces(d));
            InvalidateInfoCache();
            if (ok) Done(d);
            return ok;
        }

        // "Return to title" and "Quit game" of the pause menu (R2P-3)
        /// <summary>Why the player cannot be saved at this moment when he leaves the game, as a sentence for the box; null when he can.
        /// The rules of an autosave apart from the pause itself; the phone or a thing in the hand does not matter, the loaded game starts
        /// without them.</summary>
        public string LeaveBlocked
        {
            get
            {
                var r = GameRoot.I;
                if (RideInProgress || (r != null && (r.InCar || r.CarTransition))) return "The game cannot be saved during a ride.";
                if (ritual || SuppressWrites || (r != null && r.Mode != GameMode.Paused && r.Mode != GameMode.Playing)) return "The game cannot be saved at this moment.";
                return null;
            }
        }
        /// <summary>The autosave of leaving, written in this frame. False when it was not possible or the file could not be written.</summary>
        public bool SaveOnLeave()
        {
            if (LeaveBlocked != null) return false;
            pendingAutosave = null;
            return WriteAutosaveNow("", CaptureThumbnail());
        }

        // ---- two autosaves in short order (R2P-3)
        /// <summary>Play time between two autosaves of a run for the older one to be kept as "Previous autosave".</summary>
        public const double KeepPreviousSeconds = 60.0;
        static double lastAutoSeconds = double.NaN;                            // play time of auto_0 when this run wrote or loaded it
        /// <summary>`d` takes the place of the newest autosave, and the previous one stays: a ride that ends, then "Quit" a few seconds later,
        /// would else leave two saves of the same moment and nothing before it.</summary>
        static bool Replaces(SaveData d) { double s = d.playSeconds - lastAutoSeconds; return s >= 0.0 && s < KeepPreviousSeconds; }      // NaN: no

        /// <summary>auto_0 -> auto_1 (not with `replace`), then the new auto_0; also on a worker thread. The files are copied, so a crash at any point leaves a whole
        /// save; an auto_0 that cannot be used does not push out the older one. Nobody is asked before an autosave, so the autosaves of a newer
        /// version of the game are copied aside first (FR-136); when that fails, nothing is written.</summary>
        static bool WriteAutoFiles(SaveData d, string dir, byte[] png, bool replace)
        {
            string a0 = Path.Combine(dir, FileBase(SaveKind.Auto, 0) + ".json"), a1 = Path.Combine(dir, FileBase(SaveKind.Auto, 1) + ".json");
            string p0 = Path.ChangeExtension(a0, ".png"), p1 = Path.ChangeExtension(a1, ".png");
            try { KeepNewer(a0); KeepNewer(a1); }
            catch (Exception e) { Debug.LogWarning("SaveSystem: no autosave, the one of a newer version could not be kept: " + e.Message); return false; }
            try
            {
                string prev = replace ? null : Usable(a0) ? a0 : Usable(a0 + ".bak") ? a0 + ".bak" : null;
                if (prev != null)
                {
                    if (File.Exists(p0)) WritePicture(p1, File.ReadAllBytes(p0)); else TryDelete(p1);
                    AtomicFile.WriteAllText(a1, File.ReadAllText(prev));
                }
            }
            catch (Exception e) { Debug.LogWarning("SaveSystem: could not keep the previous autosave: " + e.Message); }
            if (png == null) TryDelete(p0);
            return WriteFile(d, a0, png);
        }

        /// <summary>auto_0.json of a newer version -> auto_0.newer.json with its picture. This version never writes such a save itself, so what
        /// is found here is later than a copy from before. Renamed back, the newer game reads it.</summary>
        static void KeepNewer(string path)
        {
            string from = path; var d = TryParse(path);
            if (d == null) d = TryParse(from = path + ".bak");
            if (d == null || d.saveVersion <= SaveData.CurrentVersion) return;
            string aside = Path.ChangeExtension(path, NewerSuffix), png = Path.ChangeExtension(path, ".png");
            if (File.Exists(png)) AtomicFile.WriteAllBytes(Path.ChangeExtension(aside, ".png"), File.ReadAllBytes(png));
            AtomicFile.WriteAllText(aside, File.ReadAllText(from));
            Debug.LogWarning("SaveSystem: " + Path.GetFileName(path) + " is from a newer version of the game, kept as " + Path.GetFileName(aside));
        }
        public const string NewerSuffix = ".newer.json";

        static bool Usable(string path) { var d = TryParse(path); return d != null && d.saveVersion <= SaveData.CurrentVersion; }

        // ---- the autosave in steps (01-14)
        /// <summary>One autosave on its way: the state is captured, the files may still be missing.</summary>
        sealed class AutoJob
        {
            public SaveSystem owner; public SaveData d; public string dir; public bool replace;
            public byte[] rgba; public int w, h;                  // the picture, rows from the bottom (as Texture2D)
            public Task<bool> task;                               // set once the worker runs
        }
        static AutoJob job;
        /// <summary>An autosave is being written (tests, the perf walk).</summary>
        public static bool AutosaveRunning { get { return job != null; } }

        /// <summary>Finishes the autosave that is on its way, if there is one: waits for the worker (some milliseconds), or writes it here
        /// without a picture when the worker has not started. Everything that reads or writes save files calls this first.</summary>
        public static void CompleteAutosave()
        {
            var j = job;
            if (j == null) return;
            job = null;
            bool ok = false;
            try { ok = j.task != null ? j.task.Result : WriteAutoFiles(j.d, j.dir, null, j.replace); }
            catch (Exception e) { Debug.LogException(e); }
            InvalidateInfoCache();
            if (ok && !ReferenceEquals(j.owner, null)) j.owner.Done(j.d);
            var hud = GameHud.I; if (hud != null) hud.SaveFinished(ok);
        }

        IEnumerator AutosaveSteps(AutoJob j)
        {
            yield return null;                                                             // the picture in a frame of its own
            if (job != j) yield break;
            picture = RenderPicture();
            if (picture != null)
            {
                j.w = thumbWidth; j.h = thumbHeight;
                if (SystemInfo.supportsAsyncGPUReadback)
                {
                    var q = AsyncGPUReadback.Request(picture, 0, TextureFormat.RGBA32);
                    for (int i = 0; i < 60 && !q.done; i++) yield return null;
                    if (job != j) { ReleasePicture(); yield break; }
                    if (q.done && !q.hasError) j.rgba = q.GetData<byte>().ToArray();
                }
                if (j.rgba == null) j.rgba = ReadPicture(picture);
                ReleasePicture();
            }
            j.task = Task.Run(() => WriteAutoFiles(j.d, j.dir, EncodePng(j.rgba, j.w, j.h), j.replace));
            while (!j.task.IsCompleted) { yield return null; if (job != j) yield break; }
            if (job == j) CompleteAutosave();
        }

        /// <summary>RGBA rows to a PNG without alpha (the camera's alpha means nothing); null for no picture. Any thread.</summary>
        static byte[] EncodePng(byte[] rgba, int w, int h)
        {
            if (rgba == null || rgba.Length < w * h * 4) return null;
            try
            {
                var rgb = new byte[w * h * 3];
                for (int i = 0, o = 0; o < rgb.Length; i += 4, o += 3) { rgb[o] = rgba[i]; rgb[o + 1] = rgba[i + 1]; rgb[o + 2] = rgba[i + 2]; }
                return ImageConversion.EncodeArrayToPNG(rgb, UnityEngine.Experimental.Rendering.GraphicsFormat.R8G8B8_UNorm, (uint)w, (uint)h);
            }
            catch (Exception e) { Debug.LogWarning("SaveSystem: thumbnail skipped: " + e.Message); return null; }
        }

        static void TryDelete(string f) { try { if (File.Exists(f)) File.Delete(f); } catch (Exception) { } }

        void Done(SaveData d)
        {
            LastWritten = d; RunSave = d; playTimer = 0f; InvalidateInfoCache();
            if (d.kind == SaveKind.Auto) lastAutoSeconds = d.playSeconds;
            Each(Saved, d);
        }

        /// <summary>True when an autosave may be written now: playing, phone not in Use, no inspect, no modal UI, not scripted (RP R7).</summary>
        public bool CanAutosaveNow
        {
            get
            {
                if (ritual || job != null) return false;                                       // one save at a time: the next one waits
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

        /// <summary>Autosave after a story beat / at a chapter start (RM C.4). Saves the state of this frame when allowed (true), otherwise waits
        /// for the next allowed frame (false; the latest request wins).</summary>
        public bool RequestAutosave(string placeName)
        {
            if (CanAutosaveNow) { pendingAutosave = null; DoAutosave(placeName); return true; }
            pendingAutosave = placeName ?? "";
            return false;
        }
        public bool AutosavePending { get { return pendingAutosave != null; } }

        void DoAutosave(string place)
        {
            var hud = GameHud.I;
            if (Application.isPlaying && isActiveAndEnabled && !SuppressWrites)
            {
                if (hud != null) hud.SaveStarted();
                job = new AutoJob { owner = this, d = Capture(SaveKind.Auto, 0, place), dir = Dir };
                job.replace = Replaces(job.d);
                StartCoroutine(AutosaveSteps(job));
                return;
            }
            if (hud != null) hud.SaveStarted();                                            // edit-mode tests: all in one call
            bool ok = WriteAutosaveNow(place, CaptureThumbnail());
            if (hud != null) hud.SaveFinished(ok);
        }

        void Update()
        {
            FlushPendingAutosave();
            TickAutosaveTimer(Time.deltaTime);
        }

        /// <summary>The timed autosave (review C1-A #9): every GameSettings.autosaveMinutes of play (0 = off), counted only while the game
        /// is Playing and no phone close up / inspect / pockets / modal UI / dev console is open (the phone in the hand counts: one can walk
        /// for minutes with the map, R2P-2); any save written resets it. Tests call it directly.</summary>
        public void TickAutosaveTimer(float dt)
        {
            int minutes = GameSettings.Current.autosaveMinutes;
            if (minutes <= 0 || ritual) return;
            var r = GameRoot.I;
            if (r == null || r.Mode != GameMode.Playing || r.PhoneMode == PhoneState.Use || r.Inspecting || r.PocketsOpen || r.UiModal || GameRoot.DevConsoleOpen) return;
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

        /// <summary>The active camera once into 320 x 180 through the look (overlay UI is not part of it); PNG bytes or null (batch mode, no
        /// graphics device, any failure). In one frame: the save point, behind its fade.</summary>
        public byte[] CaptureThumbnail()
        {
            var rt = RenderPicture();
            if (rt == null) return null;
            try { return EncodePng(ReadPicture(rt), thumbWidth, thumbHeight); }
            finally { RenderTexture.ReleaseTemporary(rt); }
        }

        RenderTexture picture;                 // the picture of the autosave on its way
        void ReleasePicture() { if (picture != null) RenderTexture.ReleaseTemporary(picture); picture = null; }

        /// <summary>The view rendered into a temporary target (the caller releases it), or null.</summary>
        RenderTexture RenderPicture()
        {
            if (!thumbnails || Application.isBatchMode || SystemInfo.graphicsDeviceType == GraphicsDeviceType.Null) return null;
            Camera cam = null;
            var r = GameRoot.I;
            if (r != null && r.switcher != null && r.switcher.Active != null) cam = r.switcher.Active.Cam;
            if (cam == null) cam = Camera.main;
            if (cam == null) return null;
            RenderTexture rt = null;
            var prevTarget = cam.targetTexture; var prevActive = RenderTexture.active;
            try
            {
                rt = RenderTexture.GetTemporary(thumbWidth, thumbHeight, 24, RenderTextureFormat.ARGB32);
                cam.targetTexture = rt; cam.Render();
                return rt;
            }
            catch (Exception e)
            {
                Debug.LogWarning("SaveSystem: thumbnail skipped: " + e.Message);
                if (rt != null) { cam.targetTexture = prevTarget; RenderTexture.ReleaseTemporary(rt); }
                return null;
            }
            finally { cam.targetTexture = prevTarget; RenderTexture.active = prevActive; }
        }

        /// <summary>The pixels of a target, read back at once (waits for the GPU); null on a failure.</summary>
        static byte[] ReadPicture(RenderTexture rt)
        {
            Texture2D tex = null; var prevActive = RenderTexture.active;
            try
            {
                RenderTexture.active = rt;
                tex = new Texture2D(rt.width, rt.height, TextureFormat.RGBA32, false);
                tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
                return tex.GetRawTextureData();
            }
            catch (Exception e) { Debug.LogWarning("SaveSystem: thumbnail skipped: " + e.Message); return null; }
            finally { RenderTexture.active = prevActive; if (tex != null) Destroy(tex); }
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
            var hud = GameHud.I;
            bool ok = false;
            try
            {
                CompleteAutosave();
                byte[] png = CaptureThumbnail();                                           // the view as it was, before the black
                if (hud != null) hud.SaveStarted();
                for (float t = 0f; t < fadeSeconds; t += Time.unscaledDeltaTime) { ritualAlpha = t / fadeSeconds; yield return null; }
                ritualAlpha = 1f;
                yield return null;
                ok = WriteManual(slot, place, true, png);
                for (float t = 0f; t < holdSeconds; t += Time.unscaledDeltaTime) yield return null;
                for (float t = 0f; t < fadeSeconds; t += Time.unscaledDeltaTime) { ritualAlpha = 1f - t / fadeSeconds; yield return null; }
            }
            finally                                                                        // also after an error: never black or without control (01-15)
            {
                ritualAlpha = 0f;
                ritual = false;
                if (r != null && r.Mode == GameMode.Scripted && before == GameMode.Playing) r.SetMode(GameMode.Playing);
                if (hud != null) hud.SaveFinished(ok);
            }
        }

        // ================================================================== restore

        /// <summary>Loads a save: in place when its place and time of day are this scene, else through GameSession (async scene load).</summary>
        public bool Load(SaveData d)
        {
            if (d == null) return false;
            CompleteAutosave();
            string scene = string.IsNullOrEmpty(d.scene) ? SceneKey : GameScenes.AtClock(d.scene, d.clockMinutes);      // FR-2
            if (scene == SceneKey) { ApplyInPlace(d); return true; }
            var r = GameRoot.I; var before = r != null ? r.Mode : GameMode.Playing;
            if (r != null) r.SetMode(GameMode.Loading);
            GameSession.Instance.LoadAndApply(ScenePathOf(scene), Clone(d), before);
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
            if (!travel) lastAutoSeconds = save != null && save.kind == SaveKind.Auto && save.slot == 0 ? save.playSeconds : double.NaN;   // from another save: the newest autosave belongs to the game that was left
            if (!travel) RunSave = save;   // the pause line counts from the loaded save (C1-A #9); a scene change by train is no save (R1 #14)
            if (!travel && d.rail != null) { d.rail.rideStage = ""; d.rail.arriveAt = ""; }   // a real save never carries a ride (R-18; review R2 #3)
            GameState.Adopt(d);
            try { if (Player != null) Player.RestoreFrom(d); } catch (Exception e) { Debug.LogException(e); }
            Each(Applying, d);
            EachObject((key, o) =>
            {
                string st = d.GetObject(key);
                if (st == null) startStates.TryGetValue(key, out st);                      // R2G-1: not what the run that was left did to it
                if (st != null) o.RestoreState(st);
            });
            Each(Restored, d);
            if (!travel && Player != null) Player.ClearSpot();                             // another time of day can have a closed door or a chair here (FR-2)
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
