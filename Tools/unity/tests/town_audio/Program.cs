// Standalone tests of the town sound layer (phase T, Design/TownAudio/PLAN.md "Design" and "Performance rules"), no Unity needed:
// compiles the REAL Assets/Iwatsuki/Scripts/IwTownClock.cs, IwTownSoundProfile.cs, IwTownSoundscape.cs and FtfAudioMath.cs against
// UnityStub.cs and runs the soundscape frame by frame with a simulated playhead. Each Check prints "CHECK name: PASS|FAIL actual".
// Exit code 0 = all pass. Covers: clock parse / wrap / install, activity curves, crossing, seek after a jump, no replay far past,
// re-arm after a jump back, one event voice, voice cap 7 and bed cap 4, hotspot distance cull, stop at zero gain, suppression, and
// zero managed allocation per frame (GC.GetAllocatedBytesForCurrentThread over 2000 frames incl. the 4 Hz ticks).
using System;
using System.Globalization;
using System.Reflection;
using Iwatsuki;
using UnityEngine;

static class Program
{
    static int fails, checks;
    static void Check(string name, bool pass, string actual)
    {
        checks++; if (!pass) fails++;
        Console.WriteLine("CHECK " + name + ": " + (pass ? "PASS " : "FAIL ") + actual);
    }
    static string F(double v) { return v.ToString("0.###", CultureInfo.InvariantCulture); }
    static bool Near(double a, double b, double tol) { return Math.Abs(a - b) <= tol; }

    // ------------------------------------------------------------------ test world
    sealed class World
    {
        public IwTownSoundscape sc; public IwTownSoundProfile p; public Action update; public Transform listener;
        public AudioSource bell, chime; public AudioSource[] spots; public int maxVoices, maxBeds;
        public AudioSource Bed(string id) { foreach (var g in GameObject.All) if (g.name == "Bed_" + id) return g.GetComponent<AudioSource>(); return null; }
        public int PlayingBeds() { int n = 0; foreach (var g in GameObject.All) if (g.name.StartsWith("Bed_")) { var s = g.GetComponent<AudioSource>(); if (s != null && s.isPlaying) n++; } return n; }
        public int PlayingCicadas() { int n = PlayingBeds(); foreach (var s in spots) if (s.isPlaying) n++; return n; }
        public void Run(float seconds, float dt = 0.02f)
        {
            for (float t = 0f; t < seconds - 1e-6f; t += dt)
            {
                Time.time += dt; Time.unscaledDeltaTime = dt;
                foreach (var g in GameObject.All) { var s = g.GetComponent<AudioSource>(); if (s != null) s.Advance(dt); }
                update();
                maxVoices = Math.Max(maxVoices, sc.PlayingVoices); maxBeds = Math.Max(maxBeds, PlayingBeds());
            }
        }
    }

    static Vector2[] K(params float[] mdb) { var r = new Vector2[mdb.Length / 2]; for (int i = 0; i < r.Length; i++) r[i] = new Vector2(mdb[2 * i], mdb[2 * i + 1]); return r; }
    static float M(int h, int m) { return h * 60 + m; }

    static IwTownSoundProfile Profile(bool chimeAt1800 = false, bool fiveAtDusk = false)
    {
        var p = ScriptableObject.CreateInstance<IwTownSoundProfile>();
        Func<string, Vector2[], bool, IwTownSoundProfile.Species> sp = (id, act, hot) => new IwTownSoundProfile.Species
        { id = id, clips = new[] { AudioClip.Make("bed_" + id, 30f) }, hotspotClip = hot ? AudioClip.Make("hot_" + id, 20f) : null, activity = act, baseDb = -24f, atHotspots = hot };
        var dusk = K(0, -80, M(17, 0), -80, M(18, 0), 0, M(19, 0), 0, M(19, 30), -80);
        p.species = new[]
        {
            sp("aburazemi", K(0, -80, M(6, 0), -80, M(8, 0), 0, M(16, 0), 0, M(18, 30), -18, M(19, 0), -80), true),
            sp("higurashi", K(0, -80, M(4, 20), -80, M(5, 0), 0, M(6, 0), -80, M(17, 0), -80, M(18, 10), 0, M(18, 50), 0, M(19, 30), -80), true),
            sp("minmin", fiveAtDusk ? dusk : K(0, -80, M(7, 0), -80, M(10, 0), 0, M(15, 0), -80), false),
            sp("tsuku", fiveAtDusk ? dusk : K(0, -80, M(12, 0), -80, M(15, 0), 0, M(17, 30), -80), false),
            sp("extra", fiveAtDusk ? dusk : K(0, -80), false),
        };
        p.maxBedVoices = 4;
        p.bellClip = AudioClip.Make("bell", 60f); p.bellTimes = new[] { M(6, 0), M(12, 0), M(18, 0) };
        p.chimeClip = AudioClip.Make("chime", 90f); p.chimeTimes = chimeAt1800 ? new[] { M(18, 0) } : new[] { M(17, 0) };
        return p;
    }

    static World Make(IwTownSoundProfile p, string timeName = "evening", bool townPlaces = true)
    {
        GameObject.All.Clear(); IwTownClock.Source = null; IwTownClock.Setter = null; Time.time = 100f;
        var w = new World { p = p };
        var rootGo = new GameObject("Audio"); var root = rootGo.AddComponent<FtfAudioRoot>();
        root.groups["Beds"] = new UnityEngine.Audio.AudioMixerGroup { name = "Beds" }; root.groups["Positional"] = new UnityEngine.Audio.AudioMixerGroup { name = "Positional" };
        var todGo = new GameObject("TimeOfDay"); var tod = todGo.AddComponent<IwTimeOfDay>(); tod.timeName = timeName;
        var lis = new GameObject("AudioListener"); lis.AddComponent<AudioListener>(); w.listener = lis.transform;
        var townGo = new GameObject("Town"); var sc = townGo.AddComponent<IwTownSoundscape>();
        var bellGo = new GameObject("Bell_em_bell"); bellGo.transform.position = new Vector3(539f, 9f, 42f);
        var near = new GameObject("Hotspot_near"); near.transform.position = new Vector3(10f, 0f, 0f);
        var far = new GameObject("Hotspot_far"); far.transform.position = new Vector3(500f, 0f, 0f);
        sc.profile = p; sc.audioRoot = root; sc.timeOfDay = tod; sc.listener = lis.transform; sc.bellAnchor = bellGo.transform;
        sc.townPlaces = townPlaces; if (!townPlaces) sc.bellAnchor = null;
        sc.hotspotAnchors = new[] { near.transform, far.transform }; sc.bedPreset = ScriptableObject.CreateInstance<FtfAudioSourcePreset>();
        var awake = typeof(IwTownSoundscape).GetMethod("Awake", BindingFlags.Instance | BindingFlags.NonPublic);
        awake.Invoke(sc, null);
        w.update = (Action)Delegate.CreateDelegate(typeof(Action), sc, typeof(IwTownSoundscape).GetMethod("Update", BindingFlags.Instance | BindingFlags.NonPublic));
        w.sc = sc; w.bell = bellGo.GetComponent<AudioSource>(); if (w.bell == null) w.bell = bellGo.AddComponent<AudioSource>(); w.spots = new[] { near.GetComponent<AudioSource>(), far.GetComponent<AudioSource>() };
        foreach (var g in GameObject.All) if (g.name == "Chime") w.chime = g.GetComponent<AudioSource>();
        return w;
    }

    static float gameMinutes;
    static readonly Func<float> gameSource = () => gameMinutes;
    static readonly Action<float> gameSetter = m => gameMinutes = m;

    static int Main()
    {
        // ---- clock text
        float m;
        Check("TryParse 18:40", IwTownClock.TryParse("18:40", out m) && m == 1120f, F(m));
        Check("TryParse 0600 / 6 / 24:00", IwTownClock.TryParse("0600", out m) && m == 360f && IwTownClock.TryParse("6", out m) && m == 360f && IwTownClock.TryParse("24:00", out m) && m == 1440f, F(m));
        Check("TryParse rejects 25:00, 12:60, abc", !IwTownClock.TryParse("25:00", out m) && !IwTownClock.TryParse("12:60", out m) && !IwTownClock.TryParse("abc", out m), "");
        Check("Format wraps (1440+65 -> 01:05, -10 -> 23:50)", IwTownClock.Format(1505f) == "01:05" && IwTownClock.Format(-10f) == "23:50", IwTownClock.Format(1505f) + " " + IwTownClock.Format(-10f));
        Check("start times evening / night / day", IwTownClock.StartMinutesFor("evening") == 1120f && IwTownClock.StartMinutesFor("night") == 1410f && IwTownClock.StartMinutesFor("day") == 600f, "");

        // ---- activity curve (linear in dB, wraps at 24:00)
        var keys = K(M(4, 0), -80, M(5, 0), 0, M(19, 0), 0, M(20, 0), -80);
        Check("activity midpoint 04:30 = -40 dB", Near(IwTownSoundProfile.ActivityDb(keys, M(4, 30)), -40, 1e-3), F(IwTownSoundProfile.ActivityDb(keys, M(4, 30))));
        Check("activity plateau 12:00 = 0 dB", Near(IwTownSoundProfile.ActivityDb(keys, M(12, 0)), 0, 1e-3), F(IwTownSoundProfile.ActivityDb(keys, M(12, 0))));
        Check("activity across midnight 02:00 = -80 (wrap segment 20:00 -> 04:00)", Near(IwTownSoundProfile.ActivityDb(keys, M(2, 0)), -80, 1e-3), F(IwTownSoundProfile.ActivityDb(keys, M(2, 0))));
        var wrapKeys = K(M(1, 0), -20, M(23, 0), 0);
        Check("activity wrap interpolation 00:00 = -10", Near(IwTownSoundProfile.ActivityDb(wrapKeys, 0f), -10, 1e-3), F(IwTownSoundProfile.ActivityDb(wrapKeys, 0f)));
        var pr = Profile();
        Check("higurashi leads at 18:30", pr.SpeciesDb(pr.species[1], M(18, 30), "evening") > pr.SpeciesDb(pr.species[0], M(18, 30), "evening"),
              F(pr.SpeciesDb(pr.species[1], M(18, 30), "evening")) + " vs " + F(pr.SpeciesDb(pr.species[0], M(18, 30), "evening")));
        Check("all silent at 03:00", Array.TrueForAll(pr.species, s => pr.SpeciesDb(s, M(3, 0), "evening") <= IwTownSoundProfile.SilentDb), "");

        // ---- default clock: scene start + real time
        var w = Make(Profile());
        Check("default clock starts at the scene time (evening 18:40)", Near(IwTownClock.Minutes, 1120, 1e-3), F(IwTownClock.Minutes));
        w.Run(60f);
        Check("default clock runs at real time (60 s = 1 min)", Near(IwTownClock.Minutes, 1121, 0.01), F(IwTownClock.Minutes));
        Check("18:40 load: the 18:00 bell (60 s clip) is not replayed", w.bell.plays == 0, "plays " + w.bell.plays);

        // ---- crossing while playing: bell from 0
        w = Make(Profile());
        IwTownClock.Set(M(18, 0) - 10f / 60f); w.Run(15f);
        Check("bell crossing 18:00: plays once", w.bell.plays == 1 && w.bell.isPlaying, "plays " + w.bell.plays);
        Check("bell crossing starts at offset 0 (time ~5 s after 5 s)", Near(w.bell.time, 5.0, 0.35), F(w.bell.time));
        Check("chime silent at 18:00", !w.chime.isPlaying, "");
        w.Run(60f);
        Check("bell ended, voice freed", !w.bell.isPlaying, "");
        IwTownClock.Set(M(18, 0) - 2f / 60f); w.Run(5f);
        Check("jump back re-arms: bell plays again", w.bell.plays == 2 && w.bell.isPlaying, "plays " + w.bell.plays);

        // ---- jump into the window: seek
        w = Make(Profile());
        IwTownClock.Set(M(18, 0) + 0.5f); w.Run(0.5f);
        Check("jump to 18:00:30 seeks the bell to ~30 s", w.bell.isPlaying && Near(w.bell.time, 30.5, 0.4), F(w.bell.time));
        IwTownClock.Set(M(18, 0) + 0.75f); w.Run(0.3f);
        Check("jump within the window re-seeks the playing bell (~45 s)", w.bell.isPlaying && Near(w.bell.time, 45.3, 0.4) && w.bell.plays == 1, F(w.bell.time) + " plays " + w.bell.plays);
        IwTownClock.Set(M(18, 10)); w.Run(1f);
        Check("jump past the window fades the bell out", !w.bell.isPlaying, F(w.bell.volume));

        // ---- jump far past: no replay
        w = Make(Profile());
        IwTownClock.Set(M(18, 10)); w.Run(2f);
        Check("jump to 18:10 does not replay the bell", w.bell.plays == 0, "plays " + w.bell.plays);

        // ---- one event voice: bell and chime both at 18:00
        w = Make(Profile(chimeAt1800: true));
        IwTownClock.Set(M(18, 0) - 5f / 60f); w.Run(10f);
        Check("one event voice: only one of bell / chime plays", (w.bell.isPlaying ? 1 : 0) + (w.chime.isPlaying ? 1 : 0) == 1, "bell " + w.bell.isPlaying + " chime " + w.chime.isPlaying);
        w.Run(56f);
        Check("the waiting event seeks into its own window after the first ends (chime ~61 s)", w.chime.isPlaying && Near(w.chime.time, 61, 1.0), F(w.chime.time));

        // ---- cicadas, caps, hotspots, stop at zero
        w = Make(Profile(fiveAtDusk: true));
        IwTownClock.Set(M(18, 30)); w.Run(5f);
        Check("18:30: higurashi bed playing", w.Bed("higurashi").isPlaying, F(w.Bed("higurashi").volume));
        Check("bed cap 4 with 5 species active", w.maxBeds <= 4 && w.PlayingBeds() == 4, "max " + w.maxBeds + ", now " + w.PlayingBeds());
        Check("near hotspot (10 m) plays, far one (500 m > 120 m) stopped", w.spots[0].isPlaying && !w.spots[1].isPlaying, w.spots[0].isPlaying + "/" + w.spots[1].isPlaying);
        Check("near hotspot plays a hotspot species (higurashi, loudest)", w.spots[0].clip != null && w.spots[0].clip.name == "hot_higurashi", w.spots[0].clip != null ? w.spots[0].clip.name : "null");
        // per-species hotspot offset (DECISIONS T-6): a quiet bed species with a hotspot_db wins the hotspot over a louder bed species
        var pq = Profile(); pq.species[1].baseDb = -44f;                  // higurashi bed -44 dB at 18:20, aburazemi about -39.6 dB
        var wq = Make(pq); IwTownClock.Set(M(18, 20)); wq.Run(5f);
        Check("hotspot without offset: the louder bed species (aburazemi)", wq.spots[0].clip != null && wq.spots[0].clip.name == "hot_aburazemi", wq.spots[0].clip != null ? wq.spots[0].clip.name : "null");
        pq = Profile(); pq.species[1].baseDb = -44f; pq.species[1].hotspotDb = 10f;
        wq = Make(pq); IwTownClock.Set(M(18, 20)); wq.Run(5f);
        Check("hotspot with higurashi hotspotDb +10: higurashi", wq.spots[0].clip != null && wq.spots[0].clip.name == "hot_higurashi", wq.spots[0].clip != null ? wq.spots[0].clip.name : "null");
        w = Make(Profile(fiveAtDusk: true)); IwTownClock.Set(M(18, 30)); w.Run(5f);
        w.sc.PlayBell(); w.Run(1f);
        Check("voice cap 7 (4 beds + hotspots + event)", w.maxVoices <= IwTownSoundscape.MaxVoices, "max " + w.maxVoices);
        Check("PlannedMaxVoices = 4 + 2 + 1", IwTownSoundscape.PlannedMaxVoices(w.p, 2) == 7, IwTownSoundscape.PlannedMaxVoices(w.p, 2).ToString());
        w.sc.SetCicadasSuppressed(true, 1f); w.Run(3f);
        Check("suppressed: every cicada source stopped (voice freed)", w.PlayingCicadas() == 0, w.PlayingCicadas().ToString());
        Check("suppressed: the bell still plays", w.bell.isPlaying, "");
        w.sc.SetCicadasSuppressed(false, 1f); w.Run(3f);
        Check("released: beds back", w.PlayingBeds() == 4, w.PlayingBeds().ToString());
        IwTownClock.Set(M(3, 0)); w.Run(5f);
        Check("03:00: every cicada source stopped (gain 0 = Stop)", w.PlayingCicadas() == 0, w.PlayingCicadas().ToString());

        // ---- review fixes: fade-in (S2), pause (S3), hold (S1), re-arm on an explicit set (S4), indoors (T-9)
        w = Make(Profile(fiveAtDusk: true)); IwTownClock.Set(M(18, 30)); w.Run(0.5f);
        float early = w.Bed("higurashi").volume; w.Run(4f); float later = w.Bed("higurashi").volume;
        Check("scene start: beds fade in (0.5 s volume < 20 % of 4.5 s)", later > 0f && early < later * 0.2f, F(early) + " / " + F(later));
        AudioListener.pause = true; IwTownClock.Set(M(3, 0)); w.Run(2f);
        Check("pause: nothing is ticked (beds still playing at their level)", w.Bed("higurashi").isPlaying && Near(w.Bed("higurashi").volume, later, 1e-4), F(w.Bed("higurashi").volume));
        AudioListener.pause = false; w.Run(5f);
        Check("after the pause: 03:00 is read, cicadas stopped", w.PlayingCicadas() == 0, w.PlayingCicadas().ToString());
        IwTownClock.Set(M(18, 30)); w.Run(6f);
        IwTownClock.Hold(true); w.Run(1.5f);
        Check("hold: every cicada source fades out and stops", w.PlayingCicadas() == 0, w.PlayingCicadas().ToString());
        int bellBefore = w.bell.plays; IwTownClock.Set(M(18, 0)); w.Run(1f);
        Check("hold: a set into the bell window starts nothing", w.bell.plays == bellBefore && !w.bell.isPlaying, "plays " + w.bell.plays);
        IwTownClock.Hold(false); w.Run(1f);
        Check("hold release: the schedule is re-read (bell starts at its offset)", w.bell.isPlaying && w.bell.plays == bellBefore + 1 && w.bell.time > 0.5f, "plays " + w.bell.plays + " t " + F(w.bell.time));

        w = Make(Profile()); IwTownClock.Set(M(18, 0) - 0.02f); w.Run(3f);
        Check("bell rang at 18:00", w.bell.plays == 1, "plays " + w.bell.plays);
        w.Run(70f); IwTownClock.Set(M(18, 0)); w.Run(0.5f);
        Check("console `clock 18:00` after it rang: the bell plays again (re-arm on set)", w.bell.plays == 2 && w.bell.isPlaying, "plays " + w.bell.plays);

        w = Make(Profile(fiveAtDusk: true)); w.listener.position = new Vector3(100f, 0f, 0f); IwTownClock.Set(M(18, 30)); w.Run(6f);
        float outside = w.Bed("higurashi").volume;
        var zGo = new GameObject("Indoor"); zGo.transform.position = new Vector3(100f, 0f, 0f); zGo.transform.yaw = 45f;
        var zone = zGo.AddComponent<IwIndoorZone>(); zone.size = new Vector3(12f, 3.5f, 14f);
        Check("indoor zone: rotated box (inside centre, outside a corner of its axis-aligned bounds)", zone.Contains(new Vector3(100f, 1f, 0f)) && !zone.Contains(new Vector3(108.5f, 1f, 0f)), "");
        w.Run(2f); float inside = w.Bed("higurashi").volume;
        Check("indoors: the beds drop by profile.indoorDb (-14 dB)", Near(FtfAudioMath.LinToDb(inside) - FtfAudioMath.LinToDb(outside), w.p.indoorDb, 0.3), F(FtfAudioMath.LinToDb(inside) - FtfAudioMath.LinToDb(outside)) + " dB");
        w.listener.position = new Vector3(300f, 0f, 0f); w.Run(2f);
        Check("outdoors again: back to the outside level", Near(w.Bed("higurashi").volume, outside, 1e-3), F(w.Bed("higurashi").volume));
        typeof(IwIndoorZone).GetMethod("OnDisable", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(zone, null);

        // ---- installed (game) clock
        w = Make(Profile());
        gameMinutes = 1440f + 1100f; IwTownClock.Source = gameSource; IwTownClock.Setter = gameSetter;
        IwTownClock.SetTimeOfDay(M(6, 0));
        Check("installed setter: SetTimeOfDay keeps the day", gameMinutes == 1440f + 360f, F(gameMinutes));
        gameMinutes = 1440f + M(18, 0) - 0.05f; w.Run(0.5f);
        for (int i = 0; i < 300; i++) { gameMinutes += 0.02f / 60f; w.Run(0.02f); }     // 6 s: crosses 18:00 3 s in
        Check("installed clock past midnight (day 2) crosses 18:00: bell", w.bell.plays == 1 && w.bell.isPlaying, "plays " + w.bell.plays);
        IwTownClock.Uninstall(() => 0f);
        Check("Uninstall with another delegate keeps the installed clock", IwTownClock.Installed, "");
        IwTownClock.Uninstall(gameSource);
        Check("Uninstall with the installed delegate removes it", !IwTownClock.Installed && IwTownClock.Setter == null, "");

        // ---- no allocation per frame (PLAN performance rules), incl. 4 Hz ticks, beds, hotspots and an event playing
        w = Make(Profile(fiveAtDusk: true));
        gameMinutes = M(18, 0) - 0.1f; IwTownClock.Source = gameSource; IwTownClock.Setter = gameSetter;
        w.Run(2f);
        long before = GC.GetAllocatedBytesForCurrentThread();
        for (int i = 0; i < 2000; i++)
        {
            gameMinutes += 0.02f / 60f; Time.time += 0.02f; Time.unscaledDeltaTime = 0.02f;
            foreach (var g in GameObject.All) { var s = g.GetComponent<AudioSource>(); if (s != null) s.Advance(0.02f); }
            w.update();
        }
        long allocBytes = GC.GetAllocatedBytesForCurrentThread() - before;
        // the loop's own foreach over List<GameObject> / List<Component> uses struct enumerators: no allocation from the harness
        Check("zero managed allocation over 2000 frames (beds, hotspots, bell crossing)", allocBytes == 0 && w.bell.plays == 1, allocBytes + " bytes, bell plays " + w.bell.plays);
        Check("event log off: no rows", FtfAudioEventLog.rows == 0, FtfAudioEventLog.rows.ToString());

        FrE();
        FrDusk(); FrHums(); FrStation(); FrHush();
        Console.WriteLine("town_audio tests: " + (checks - fails) + " / " + checks + " PASS");
        return fails == 0 ? 0 : 1;
    }

    // ---- FR E: the street indoors (FR-58) and the night crickets (FR-59)
    static void FrE()
    {
        var w = Make(Profile()); w.sc.ambience = new GameObject("Ambience").AddComponent<FtfAmbienceController>();
        w.listener.position = new Vector3(100f, 0f, 0f); w.Run(1f);
        Check("outdoors: the street at full level, bed offset 0", IwTownSoundscape.OutsideGain == 1f && w.sc.ambience.bedOffset == 0f, F(IwTownSoundscape.OutsideGain));
        var zGo = new GameObject("Indoor"); zGo.transform.position = new Vector3(100f, 0f, 0f);
        var zone = zGo.AddComponent<IwIndoorZone>(); zone.bedOffsetDb = 0f; w.Run(2f);
        Check("a zone without a bed offset leaves the street alone", IwTownSoundscape.OutsideGain == 1f && w.sc.ambience.bedOffset == 0f, F(IwTownSoundscape.OutsideGain));
        zone.bedOffsetDb = -12f; w.Run(0.5f);
        float mid = FtfAudioMath.LinToDb(IwTownSoundscape.OutsideGain); w.Run(1f);
        Check("walking in: the bed gets -12 dB", w.sc.ambience.bedOffset == -12f, F(w.sc.ambience.bedOffset));
        Check("walking in: the street follows over 0.75 s to -12 dB", mid < -2f && mid > -11f && Near(FtfAudioMath.LinToDb(IwTownSoundscape.OutsideGain), -12, 0.05), F(mid) + " then " + F(FtfAudioMath.LinToDb(IwTownSoundscape.OutsideGain)));
        w.listener.position = new Vector3(300f, 0f, 0f); w.Run(1.5f);
        Check("walking out: both back", IwTownSoundscape.OutsideGain == 1f && w.sc.ambience.bedOffset == 0f, F(IwTownSoundscape.OutsideGain));
        w.listener.position = new Vector3(100f, 0f, 0f); w.Run(1.5f);
        typeof(IwTownSoundscape).GetMethod("OnDestroy", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(w.sc, null);
        Check("the scene unloads while indoors: the next scene starts at full level", IwTownSoundscape.OutsideGain == 1f, F(IwTownSoundscape.OutsideGain));
        typeof(IwIndoorZone).GetMethod("OnDisable", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(zone, null);

        // the crickets' own keys, as town_sound.json has them: a bed over midnight, no hotspot, silent by day
        var keys = JsonKeys("crickets");
        Check("crickets in town_sound.json", keys != null && keys.Length > 3, keys != null ? keys.Length + " keys" : "missing");
        if (keys == null) return;
        Func<int, int, float> a = (h, min) => IwTownSoundProfile.ActivityDb(keys, M(h, min));
        Check("crickets full 19:45, 22:00, 00:00, 02:00, 04:00", a(19, 45) == 0f && a(22, 0) == 0f && a(0, 0) == 0f && a(2, 0) == 0f && a(4, 0) == 0f, F(a(22, 0)));
        Check("crickets silent 04:40, 06:00, 12:00, 18:40", a(4, 40) <= IwTownSoundProfile.SilentDb && a(6, 0) <= IwTownSoundProfile.SilentDb && a(12, 0) <= IwTownSoundProfile.SilentDb && a(18, 40) <= IwTownSoundProfile.SilentDb, F(a(12, 0)));
        var p = Profile(); p.species[4] = new IwTownSoundProfile.Species { id = "crickets", clips = new[] { AudioClip.Make("bed_crickets", 48f) }, activity = keys, baseDb = -13.6f, atHotspots = false };
        w = Make(p, "night"); IwTownClock.Set(M(23, 0)); w.Run(6f);
        Check("23:00: the cricket bed plays alone, no hotspot", w.Bed("crickets").isPlaying && w.PlayingCicadas() == 1, w.PlayingCicadas() + " playing, volume " + F(w.Bed("crickets").volume));
        Check("23:00: at its own level (-13.6 dB)", Near(FtfAudioMath.LinToDb(w.Bed("crickets").volume), -13.6, 0.1), F(FtfAudioMath.LinToDb(w.Bed("crickets").volume)));
        IwTownClock.Set(M(23, 59) + 0.9f); w.Run(20f);
        Check("over midnight: still playing, never restarted", w.Bed("crickets").isPlaying && w.Bed("crickets").plays == 1, "plays " + w.Bed("crickets").plays);
        IwTownClock.Set(M(12, 0)); w.Run(6f);
        Check("12:00: stopped", !w.Bed("crickets").isPlaying, "");
    }

    // ---- FR-412 (R3A-3): insects all the time from New Game into the night, with the repo's own curves. Every bed clip is -23 LUFS-I.
    static void FrDusk()
    {
        var ids = new[] { "aburazemi", "tsukutsukuboshi", "niiniizemi", "higurashi", "crickets" }; var keys = new Vector2[ids.Length][]; var db = new float[ids.Length];
        for (int i = 0; i < ids.Length; i++) { keys[i] = JsonKeys(ids[i]); db[i] = JsonNumber(ids[i], "base_db"); }
        Func<int, float, double> lufs = (i, m) => { float a = IwTownSoundProfile.ActivityDb(keys[i], m); return a <= IwTownSoundProfile.SilentDb ? -200 : -23 + db[i] + a; };
        double least = 0, step = 0, last = double.NaN; float at = 0;
        for (float m = M(17, 58); m <= M(19, 30); m += 1f)
        {
            double p = 0; for (int i = 0; i < ids.Length; i++) p += Math.Pow(10, lufs(i, m) / 10);
            double v = 10 * Math.Log10(p); if (v < least) { least = v; at = m; }
            if (!double.IsNaN(last)) step = Math.Max(step, Math.Abs(v - last)); last = v;
        }
        Check("dusk 17:58-19:30: never without insects (at least R_E - 8.5 = -39.6 LUFS, at most 2 dB a minute)", least >= -39.6 && step <= 2, F(least) + " at " + IwTownClock.Format(at) + ", " + F(step) + " dB a minute");
        int heard = 0; for (int i = 0; i < ids.Length; i++) if (lufs(i, M(17, 58)) > -31.1 - 16) heard++;
        Check("17:58: three kinds can be heard", heard == 3, heard + "");
        bool tail = true; foreach (var k in keys) for (int i = 1; i < k.Length; i++) if (k[i].y <= -80f && k[i - 1].y > -80f && k[i - 1].y > -19f && k[i].x > M(12, 0)) tail = false;
        Check("no evening curve falls straight from its song to -80 (a ramp in dB is silent after its first quarter)", tail, "");
    }

    // ---- FR-413 (R3A-4): machines in the street
    static IwTownSoundProfile Hums(params Vector3[] at)
    {
        var p = Profile();
        p.hums = new[] { new IwTownSoundProfile.Hum { id = "vending_hum", clip = AudioClip.Make("hum_vending", 60f), db = -6f, minDistance = 1f, maxDistance = 14f } };
        p.humSpots = new IwTownSoundProfile.HumSpot[at.Length]; for (int i = 0; i < at.Length; i++) p.humSpots[i] = new IwTownSoundProfile.HumSpot { id = "m" + i, hum = 0, pos = at[i] };
        return p;
    }
    static void FrHums()
    {
        var w = Make(Hums(new Vector3(0f, 1f, 200f), new Vector3(8f, 1f, 200f), new Vector3(16f, 1f, 200f), new Vector3(100f, 1f, 200f)), "night"); IwTownClock.Set(M(23, 0));
        w.listener.position = new Vector3(50f, 1.6f, 200f); w.Run(3f);
        Check("machines: none within 14 m: no voice", w.sc.Hums != null && w.sc.Hums.Playing == 0, w.sc.Hums != null ? w.sc.Hums.Playing + "" : "none made");
        if (w.sc.Hums == null) return;
        w.listener.position = new Vector3(1f, 1.6f, 200f); w.Run(3f);
        Check("machines: at one, its hum plays at its level, the next one as the second voice", w.sc.Hums.Playing == 2 && w.sc.Hums.Spot(0) == "m0" && Near(FtfAudioMath.LinToDb(w.sc.Hums.Volume(0)), -6, 0.1), w.sc.Hums.Spot(0) + " " + F(FtfAudioMath.LinToDb(w.sc.Hums.Volume(0))) + " dB, " + w.sc.Hums.Spot(1));
        int most = 0; float jump = 0f, v0 = w.sc.Hums.Volume(0), v1 = w.sc.Hums.Volume(1);
        for (float x = 1f; x < 60f; x += 0.03f) { w.listener.position = new Vector3(x, 1.6f, 200f); w.Run(0.02f); most = Math.Max(most, w.sc.Hums.Playing); jump = Math.Max(jump, Math.Max(Math.Abs(w.sc.Hums.Volume(0) - v0), Math.Abs(w.sc.Hums.Volume(1) - v1))); v0 = w.sc.Hums.Volume(0); v1 = w.sc.Hums.Volume(1); }
        Check("machines: walking past three of them: at most 2 voices, no jump, silent and stopped at the end", most == 2 && jump < 0.05f && w.sc.Hums.Playing == 0, most + " voices, step " + F(jump));
        w.listener.position = new Vector3(100f, 1.6f, 200f); w.Run(3f); float open = Math.Max(w.sc.Hums.Volume(0), w.sc.Hums.Volume(1));
        var zGo = new GameObject("Indoor"); zGo.transform.position = new Vector3(100f, 0f, 200f); var zone = zGo.AddComponent<IwIndoorZone>(); zone.bedOffsetDb = -12f; w.Run(3f);
        float shut = Math.Max(w.sc.Hums.Volume(0), w.sc.Hums.Volume(1));
        Check("machines: quieter behind a wall, like the street", Near(FtfAudioMath.LinToDb(shut) - FtfAudioMath.LinToDb(open), -12, 0.2), F(FtfAudioMath.LinToDb(shut) - FtfAudioMath.LinToDb(open)) + " dB");
        AudioListener.pause = true; w.listener.position = new Vector3(0f, 1.6f, 200f); w.Run(2f); bool still = Near(Math.Max(w.sc.Hums.Volume(0), w.sc.Hums.Volume(1)), shut, 1e-5); AudioListener.pause = false;
        Check("machines: nothing moves or starts in the pause menu", still, "");
        typeof(IwIndoorZone).GetMethod("OnDisable", BindingFlags.Instance | BindingFlags.NonPublic).Invoke(zone, null);
        IwTownClock.Hold(true); w.Run(2f); bool black = w.sc.Hums.Volume(0) == 0f && w.sc.Hums.Volume(1) == 0f; IwTownClock.Hold(false);
        Check("machines: silent while a scene loads", black, "");
        long before = GC.GetAllocatedBytesForCurrentThread(); for (int i = 0; i < 1000; i++) { w.listener.position = new Vector3(i * 0.02f, 1.6f, 200f); w.update(); }
        Check("machines: no allocation over 1000 frames", GC.GetAllocatedBytesForCurrentThread() - before == 0, (GC.GetAllocatedBytesForCurrentThread() - before) + " B");
    }

    // ---- FR-415 (R3A-6): the same layer in a station scene, without the places of the town
    static void FrStation()
    {
        var w = Make(Hums(new Vector3(0f, 1f, 0f)), "evening", false); IwTownClock.Set(M(17, 0) - 0.05f); w.Run(6f);
        Check("station: no bell, no chime, no machines of the town", w.bell.plays == 0 && w.chime.plays == 0 && w.sc.Hums == null, w.chime.plays + " chimes");
        IwTownClock.Set(M(18, 30)); w.Run(6f); float plaza = w.Bed("higurashi").volume; w.sc.PlaceDb = -8f; w.Run(0.3f); float mid = w.Bed("higurashi").volume; w.Run(2f); float platform = w.Bed("higurashi").volume;
        Check("station: insects on the plaza, 8 dB fainter on the platform, ramped", plaza > 0.01f && mid < plaza && mid > platform * 1.05f && Near(FtfAudioMath.LinToDb(platform) - FtfAudioMath.LinToDb(plaza), -8, 0.1), F(plaza) + " / " + F(mid) + " / " + F(platform));
    }

    // ---- FR-418 (R3A-9): the crickets stop, off
    static World Night(bool on, float chance)
    {
        var p = Profile(); p.species[4] = new IwTownSoundProfile.Species { id = "crickets", clips = new[] { AudioClip.Make("bed_crickets", 48f) }, activity = new Vector2[0], baseDb = -13.6f, atHotspots = false };
        p.hushEnabled = on; p.hushChance = chance; p.hushPlaces = new[] { new Vector3(0f, 300f, 12f) };
        var w = Make(p, "night"); IwTownClock.Set(M(23, 0)); w.listener.position = new Vector3(0f, 0f, 400f); w.Run(6f); return w;
    }
    static float Quiet(World w, float seconds) { float q = 0f; for (float t = 0f; t < seconds; t += 0.1f) { w.Run(0.1f); if (w.Bed("crickets").volume < 0.0001f) q += 0.1f; } return q; }
    static void FrHush()
    {
        string path = Environment.GetEnvironmentVariable("TOWN_JSON");
        using (var doc = System.Text.Json.JsonDocument.Parse(System.IO.File.ReadAllText(path)))
            Check("hush: switched off in town_sound.json (the owner decides)", !doc.RootElement.GetProperty("hush").GetProperty("enabled").GetBoolean(), "");
        IwTownSoundscape.StreetBusy = false;
        var w = Night(false, 1f); w.listener.position = new Vector3(0f, 0f, 300f); float q = Quiet(w, 40f);
        Check("hush off: the crickets sing on", q == 0f, F(q) + " s");
        w = Night(true, 1f); w.listener.position = new Vector3(0f, 0f, 300f); q = Quiet(w, 40f); float back = w.Bed("crickets").volume;
        Check("hush on: silent for 8 to 20 s, then back at the same level", q >= 7.9f && q <= 20.3f && Near(FtfAudioMath.LinToDb(back), -13.6, 0.1), F(q) + " s");
        w.listener.position = new Vector3(0f, 0f, 400f); w.Run(1f); w.listener.position = new Vector3(0f, 0f, 300f); q = Quiet(w, 40f);
        Check("hush on: not again at the next visit (8 minutes of rest)", q == 0f, F(q) + " s");
        w = Night(true, 1f); IwTownSoundscape.StreetBusy = true; w.listener.position = new Vector3(0f, 0f, 300f); q = Quiet(w, 30f); IwTownSoundscape.StreetBusy = false;
        Check("hush on: not while a car is near", q == 0f, F(q) + " s");
    }

    static float JsonNumber(string id, string field)
    {
        using (var doc = System.Text.Json.JsonDocument.Parse(System.IO.File.ReadAllText(Environment.GetEnvironmentVariable("TOWN_JSON"))))
            foreach (var s in doc.RootElement.GetProperty("species").EnumerateArray()) if (s.GetProperty("id").GetString() == id) return s.GetProperty(field).GetSingle();
        return -200f;
    }

    /// <summary>The activity keys of one species in the repo's town_sound.json (run.sh passes the path in TOWN_JSON).</summary>
    static Vector2[] JsonKeys(string id)
    {
        string path = Environment.GetEnvironmentVariable("TOWN_JSON");
        if (string.IsNullOrEmpty(path) || !System.IO.File.Exists(path)) return null;
        using (var doc = System.Text.Json.JsonDocument.Parse(System.IO.File.ReadAllText(path)))
            foreach (var s in doc.RootElement.GetProperty("species").EnumerateArray())
            {
                if (s.GetProperty("id").GetString() != id) continue;
                var act = s.GetProperty("activity"); var r = new Vector2[act.GetArrayLength()]; int i = 0;
                foreach (var k in act.EnumerateArray()) { float min; IwTownClock.TryParse(k[0].GetString(), out min); r[i++] = new Vector2(min, k[1].GetSingle()); }
                return r;
            }
        return null;
    }
}
