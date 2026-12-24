// IwTownSoundscape.cs  -  the town's sound clock and cicadas (phase T, Design/TownAudio/PLAN.md "Soundscape", "Performance rules").
// One per world scene, built by IwWorldBuilder (IwWorldBuilder.Town.cs) under IwatsukiRuntime/Audio/Town; generator code only, no hand
// edits (CLAUDE.md audio rule 2). Story-neutral: it only reads IwTownClock and offers a neutral API for later phases.
//   Cicada beds   one looping 2D source per species that has a clip (Bed2D preset, mixer leaf Beds, so the PreScare / Death snapshots
//                 silence them); gain = DbToLin(baseDb + activity(clock) + scene dB); at most profile.maxBedVoices (4) play, loudest win.
//   Hotspots      one looping 3D source per layout `cicadas` emitter (leaf Positional), playing the hotspot species that is loudest now;
//                 plain logarithmic roll-off (min / max from the profile), no spatializer; faded out and stopped beyond max distance.
//   Bell          one 3D one-shot at em_bell (leaf Positional), large min distance; times from the profile.
//   Chime         one 2D one-shot (leaf Beds); outdoor echoes are baked into the clip (no run-time reverb, audio rule 8).
//   Scheduler     an event fires when the clock crosses its time while playing (clip from 0). After a load or a clock jump that lands
//                 inside an event's clip length, the clip starts at the matching offset (1 game minute = 60 s, the game clock's rate);
//                 a jump far past it does not replay it; a jump back re-arms it. Only ONE event voice: an event due while another plays
//                 waits and then seeks into its own window, so the town layer never exceeds 4 beds + 2 hotspots + 1 event = 7 voices.
//   Gains         targets recomputed at profile.updateHz (4 Hz); every frame each cicada source slews toward its target in dB
//                 (gainSlewDbPerSecond; review S2), no allocation, no Find after Awake; a source whose gain reaches 0 is Stop()ped (frees
//                 its voice), started again when its target rises.
//   Fade-in       cicadas fade in over sceneFadeInSeconds from fadeInFromDb (3 s from -40 dB, as the ambience bed, S§4.2) at scene start
//                 and after a hold; events fade in over 0.5 s. IwTownClock.Held (the game holds it while booting / loading, review S1)
//                 fades everything out and freezes the schedule; the release counts as a clock jump.
//   Machines      IwTownHums: drinks machines, air conditioners, transformers, at most 2 more voices (FR-413). IwTownHush: crickets that
//                 stop for some seconds, off (FR-418).
//   Stations      Game.StationRoom adds one of these to the station scenes (townPlaces off: no bell or chime, those are places of the town; the
//                 machines are the station's own, humPlaces, FR-527) and lowers the insects on the platforms by PlaceDb (FR-415).
//   Pause         nothing is ticked while AudioListener.pause is set (the pause menu; review S3), so no source is restarted or freed.
//   Indoors       inside an IwIndoorZone (the café) the whole layer is lowered by profile.indoorDb, ramped (DECISIONS T-9). The rest of the
//                 street follows (FR-58): the zone's bedOffsetDb goes to the scene's FtfAmbienceController (the bed), and OutsideGain
//                 is the same cut for what the traffic, the trains, the crossing bell and the place beats play. Level only, no filter.
// Not added (audio rule 8): reverb, spatializer, occlusion, ducking, run-time EQ. Event-log strings are built only inside
// `if (FtfAudioEventLog.Active)`.
using System.Globalization;
using System.Text;
using UnityEngine;
using UnityEngine.Audio;

namespace Iwatsuki
{
    /// <summary>Before the vehicles move (IwTrafficSystem, 0): ear and cabin zone are then both from the last frame. The other way round the zone was a frame ahead, and on the back
    /// bench of a fast bus at 30 frames a second the ear stood behind it, in the open street (R4_travel).</summary>
    [DisallowMultipleComponent, DefaultExecutionOrder(-50)]
    public sealed class IwTownSoundscape : MonoBehaviour
    {
        /// <summary>Voice budget of the whole town layer (PLAN performance rules: 4 beds + 2 hotspots + 1 event).</summary>
        public const int MaxVoices = 7;
        public static IwTownSoundscape Current { get; private set; }
        /// <summary>Linear level of everything that sounds in the street, where the listener is: 1 outdoors (and in a scene without a town layer),
        /// lower inside a building (IwIndoorZone.bedOffsetDb), ramped like the ambience bed.</summary>
        public static float OutsideGain { get; private set; } = 1f;

        [Header("Wiring (filled by IwWorldBuilder)")]
        public IwTownSoundProfile profile;
        [Tooltip("The scene's FtfAudioRoot (mixer groups). Empty = FtfAudioRoot.Current.")] public FtfAudioRoot audioRoot;
        [Tooltip("Scene time name (evening / night / day) for the per-scene dB and the default clock start.")] public IwTimeOfDay timeOfDay;
        [Tooltip("Bed2D source preset (S§3) for the 2D beds and the chime.")] public FtfAudioSourcePreset bedPreset;
        [Tooltip("The scene's one AudioListener (hotspot distance fade). Empty = found once in Awake.")] public Transform listener;
        [Tooltip("The scene's ambience bed, lowered inside buildings. Empty = found once in Awake.")] public FtfAmbienceController ambience;
        public Transform bellAnchor;
        public Transform[] hotspotAnchors = new Transform[0];
        [Tooltip("The scene lies in the town's coordinates: bell, chime and machines sound. Off in the station scenes.")] public bool townPlaces = true;
        /// <summary>Machines of a scene that does not lie in the town's coordinates (kinds of the profile); set before Awake.</summary>
        [System.NonSerialized] public IwTownSoundProfile.HumSpot[] humPlaces;
        public string bedsGroup = "Beds", positionalGroup = "Positional";
        [Tooltip("Picks the bed clip per species and the loop start offsets (deterministic renders).")] public int seed = 1;

        enum EventKind { None, Bell, Chime }

        sealed class Voice
        {
            public AudioSource src;
            public float gain, target, rate;      // linear gain, its target, slew (gain per second)
            public bool cicada;                   // scaled by the suppression factor
            public float hush = 1f;               // IwTownHush: the cricket bed only
            public int salt;                      // loop start offset key (species index, 100 + hotspot index): deterministic
            public float applied = -1f;           // last volume written (skip redundant writes)
            public int species = -1, want = -1;   // hotspots: species whose clip is loaded / wanted
            public Transform anchor;
        }

        Voice[] beds = new Voice[0];               // index = species index (null: no clip)
        Voice[] spots = new Voice[0];
        Voice bell, chime;
        float[] speciesDb = new float[0];
        bool[] bedAllowed = new bool[0];

        float[] evTimes = new float[0];            // minute of day
        EventKind[] evKind = new EventKind[0];
        float[] evHandled = new float[0];          // unwrapped minute of the occurrence already handled
        EventKind eventPlaying = EventKind.None;
        float eventOccurrence = float.NaN;         // unwrapped start minute of the playing event; NaN = manual (PlayBell / PlayChime)

        float suppress = 1f, suppressTarget = 1f, suppressRate = 1f;
        const float FloorDb = -60f;                // dB slew floor: below it a source with target 0 is silent
        float fade, eventFade;                     // 0..1 scene / hold fade-in of the cicadas and of the events
        float indoor, indoorTarget;                // 0..1 inside an IwIndoorZone
        float outsideDb, outsideTargetDb, outsideRate;   // OutsideGain in dB, its target, dB per second
        const float OutsideRamp = 0.75f;           // as the bed's level change (S§4.2)
        float place;                               // PlaceDb, ramped
        IwTownHums hums; IwTownHush hush; int hushBed = -1;
        float cicadaMul = 0f, eventMul = 0f;       // per-frame product of suppress, fade and indoor (cicadas) / eventFade and indoor (events)
        bool held;
        float tickTimer, lastNow;
        int lastRevision;
        bool first = true;
        string timeName = "evening";
        int bestSpot = -1;

        // ------------------------------------------------------------------ public API (neutral, for later phases and the console)

        public bool CicadasSuppressed { get { return suppressTarget <= 0f; } }
        /// <summary>Set by the traffic system: a car drives near the listener, or a train passes (IwTownHush keeps out of its way).</summary>
        public static bool StreetBusy;
        /// <summary>Extra level (dB, 0 or lower) of the insects at the listener's place, ramped: the roofed platforms of a station.</summary>
        public float PlaceDb { get; set; }
        /// <summary>The machines of the street; null in a scene without them.</summary>
        public IwTownHums Hums { get { return hums; } }
        /// <summary>Stops the crickets once now (console, for listening). False when they do not sing.</summary>
        public bool Hush() { if (hush == null || hushBed < 0 || beds[hushBed] == null || !beds[hushBed].src.isPlaying) return false; hush.Begin(); return true; }
        /// <summary>The bell or the chime is playing now (Living Iwatsuki M2: place beats keep quiet meanwhile).</summary>
        public bool EventPlaying { get { return eventPlaying != EventKind.None; } }
        public IwTownSoundProfile Profile { get { return profile; } }

        /// <summary>Fades all cicadas (beds and hotspots) out (true) or back in (false) over `fadeSeconds`. Bell and chime are not affected.</summary>
        public void SetCicadasSuppressed(bool suppressed, float fadeSeconds = 1f)
        {
            suppressTarget = suppressed ? 0f : 1f;
            suppressRate = fadeSeconds > 1e-3f ? 1f / fadeSeconds : 1e6f;
            if (FtfAudioEventLog.Active) FtfAudioEventLog.Mark("town", "cicadas " + (suppressed ? "suppressed" : "released") + " over " + F(fadeSeconds) + " s");
        }

        /// <summary>Plays the bell now from the start (replaces a playing bell or chime). False when there is no bell clip.</summary>
        public bool PlayBell() { return StartEvent(EventKind.Bell, 0f, float.NaN); }

        /// <summary>Plays the chime now from the start (replaces a playing bell or chime). False when there is no chime clip.</summary>
        public bool PlayChime() { return StartEvent(EventKind.Chime, 0f, float.NaN); }

        /// <summary>Upper bound of simultaneous voices for a profile and hotspot count: min(species with clips, bed cap) + hotspots + 1 event.</summary>
        public static int PlannedMaxVoices(IwTownSoundProfile p, int hotspots)
        {
            if (p == null) return hotspots + 1;
            int withClip = 0; if (p.species != null) foreach (var s in p.species) if (s != null && s.HasClip) withClip++;
            return Mathf.Min(withClip, Mathf.Max(0, p.maxBedVoices)) + hotspots + 1;
        }

        /// <summary>Sources playing right now (beds, hotspots, the event voice; the machines have their own two, Hums.Playing).</summary>
        public int PlayingVoices
        {
            get
            {
                int n = 0;
                for (int i = 0; i < beds.Length; i++) if (beds[i] != null && beds[i].src.isPlaying) n++;
                for (int i = 0; i < spots.Length; i++) if (spots[i].src.isPlaying) n++;
                if (bell != null && bell.src.isPlaying) n++;
                if (chime != null && chime.src.isPlaying) n++;
                return n;
            }
        }

        /// <summary>Clock, sources, gains (console `town`). Built only on demand; allocates.</summary>
        public string Describe()
        {
            var sb = new StringBuilder(512);
            float now = IwTownClock.Minutes;
            sb.Append("clock ").Append(IwTownClock.Format(now)).Append(" (").Append(IwTownClock.SourceName).Append(", scene ").Append(timeName).Append(")");
            if (profile == null) { sb.Append("\nno profile"); return sb.ToString(); }
            if (profile.placeholder) sb.Append("  [placeholder data]");
            sb.Append("\nvoices ").Append(PlayingVoices).Append(" / ").Append(MaxVoices).Append(", cicadas ").Append(CicadasSuppressed ? "off" : "on")
              .Append(" (x").Append(F(suppress)).Append(")");
            var sp = profile.species ?? new IwTownSoundProfile.Species[0];
            for (int i = 0; i < sp.Length; i++)
            {
                var s = sp[i]; if (s == null) continue;
                float db = profile.SpeciesDb(s, IwTownClock.Wrap(now), timeName);
                sb.Append("\n  ").Append(s.id).Append(": ").Append(db <= IwTownSoundProfile.SilentDb ? "silent" : F(db) + " dB");
                var v = i < beds.Length ? beds[i] : null;
                if (v == null) sb.Append(", no clip");
                else sb.Append(v.src.isPlaying ? ", playing " : ", stopped ").Append("gain ").Append(F(v.gain));
            }
            for (int i = 0; i < spots.Length; i++)
            {
                var v = spots[i];
                sb.Append("\n  hotspot ").Append(v.anchor != null ? v.anchor.name : i.ToString(CultureInfo.InvariantCulture)).Append(": ")
                  .Append(v.species >= 0 && v.species < sp.Length && sp[v.species] != null ? sp[v.species].id : "-")
                  .Append(v.src.isPlaying ? ", playing gain " + F(v.gain) : ", stopped");
                if (listener != null && v.anchor != null) sb.Append(", ").Append(F(Vector3.Distance(listener.position, v.anchor.position))).Append(" m");
            }
            sb.Append("\n  bell ").Append(profile.bellClip != null ? Times(profile.bellTimes) : "no clip")
              .Append(" | chime ").Append(profile.chimeClip != null ? Times(profile.chimeTimes) : "no clip");
            if (hums != null)
                for (int i = 0; i < IwTownHums.Voices; i++) sb.Append("\n  machine ").Append(hums.Spot(i)).Append(" volume ").Append(F(hums.Volume(i)));
            sb.Append("\n  event: ").Append(eventPlaying == EventKind.None ? "none" : eventPlaying.ToString().ToLowerInvariant());
            var ev = eventPlaying == EventKind.Bell ? bell : eventPlaying == EventKind.Chime ? chime : null;
            if (ev != null) sb.Append(" at ").Append(F(ev.src.time)).Append(" s");
            return sb.ToString();
        }

        // ------------------------------------------------------------------ lifecycle

        void Awake()
        {
            Current = this; OutsideGain = 1f;
            timeName = timeOfDay != null ? timeOfDay.Name : "evening";
            IwTownClock.BeginScene(timeName);                 // the default clock (no game installed) starts at the scene's start time
            if (listener == null) { var al = FindFirstObjectByType<AudioListener>(); if (al != null) listener = al.transform; }
            if (ambience == null) ambience = FindFirstObjectByType<FtfAmbienceController>();
            if (profile == null) { Debug.LogWarning("IwTownSoundscape: no profile, the town layer is silent"); enabled = false; return; }

            var root = audioRoot != null ? audioRoot : FtfAudioRoot.Current;
            AudioMixerGroup gBeds = root != null ? root.Group(bedsGroup) : null, gPos = root != null ? root.Group(positionalGroup) : null;
            if (gBeds == null || gPos == null) Debug.LogWarning("IwTownSoundscape: mixer group " + (gBeds == null ? bedsGroup : positionalGroup) + " not found; sources play unrouted");

            var sp = profile.species ?? new IwTownSoundProfile.Species[0];
            int hotspotCount = hotspotAnchors != null ? hotspotAnchors.Length : 0;
            beds = new Voice[sp.Length]; speciesDb = new float[sp.Length]; bedAllowed = new bool[sp.Length];
            for (int i = 0; i < sp.Length; i++)
            {
                var s = sp[i]; if (s == null || !s.HasClip) continue;
                var clip = PickClip(s.clips, seed + i); if (clip == null) continue;
                var go = new GameObject("Bed_" + s.id); go.transform.SetParent(transform, false);
                var src = go.AddComponent<AudioSource>();
                Setup2D(src, gBeds, 32); src.clip = clip; src.loop = true;
                beds[i] = new Voice { src = src, cicada = true, salt = i, rate = Mathf.Max(0.1f, profile.gainSlewDbPerSecond) };
            }
            int nSpots = 0; for (int i = 0; i < hotspotCount; i++) if (hotspotAnchors[i] != null) nSpots++;
            spots = new Voice[nSpots]; nSpots = 0;
            for (int i = 0; i < hotspotCount; i++)
            {
                var a = hotspotAnchors[i]; if (a == null) continue;
                var src = a.gameObject.AddComponent<AudioSource>();
                Setup3D(src, gPos, profile.hotspotMinDistance, profile.hotspotMaxDistance, 64); src.loop = true;
                spots[nSpots] = new Voice { src = src, cicada = true, anchor = a, salt = 100 + nSpots, rate = Mathf.Max(0.1f, profile.gainSlewDbPerSecond) };
                nSpots++;
            }
            if (bellAnchor != null)
            {
                var src = bellAnchor.gameObject.AddComponent<AudioSource>();
                Setup3D(src, gPos, profile.bellMinDistance, profile.bellMaxDistance, 24); src.loop = false; src.clip = profile.bellClip;
                bell = new Voice { src = FtfAudioDevice.Keep(src), anchor = bellAnchor };
            }
            else if (townPlaces) Debug.LogWarning("IwTownSoundscape: no bell anchor (layout emitter em_bell)");
            var machines = townPlaces ? profile.humSpots : humPlaces;
            if (machines != null && machines.Length > 0) hums = new IwTownHums(profile, machines, transform, gPos);
            for (int i = 0; i < beds.Length; i++) if (beds[i] != null && sp[i].id == profile.hushSpecies) hushBed = i;
            if (townPlaces && hushBed >= 0) hush = new IwTownHush(profile, seed);
            {
                var go = new GameObject("Chime"); go.transform.SetParent(transform, false);
                var src = go.AddComponent<AudioSource>();
                Setup2D(src, gBeds, 24); src.loop = false; src.clip = profile.chimeClip;
                chime = new Voice { src = FtfAudioDevice.Keep(src) };
            }

            int nb = townPlaces && profile.bellTimes != null ? profile.bellTimes.Length : 0, nc = townPlaces && profile.chimeTimes != null ? profile.chimeTimes.Length : 0;
            evTimes = new float[nb + nc]; evKind = new EventKind[nb + nc]; evHandled = new float[nb + nc];
            for (int i = 0; i < nb; i++) { evTimes[i] = IwTownClock.Wrap(profile.bellTimes[i]); evKind[i] = EventKind.Bell; }
            for (int i = 0; i < nc; i++) { evTimes[nb + i] = IwTownClock.Wrap(profile.chimeTimes[i]); evKind[nb + i] = EventKind.Chime; }
            for (int i = 0; i < evHandled.Length; i++) evHandled[i] = float.NegativeInfinity;
        }

        void OnDestroy() { if (Current == this) { Current = null; OutsideGain = 1f; } }

        void Update()
        {
            if (profile == null) return;
            if (AudioListener.pause) return;                   // pause menu: sources are paused; tick nothing, restart nothing (review S3)
            float dt = Time.unscaledDeltaTime;                 // fades finish while the game is paused with timeScale 0
            bool h = IwTownClock.Held;
            if (h && !held)
            {
                if (eventPlaying != EventKind.None) FadeOutEvent(eventPlaying == EventKind.Bell ? bell : chime);
                if (FtfAudioEventLog.Active) FtfAudioEventLog.Mark("town", "clock held: fade out");
            }
            held = h;
            if (!held)
            {
                tickTimer -= dt;
                if (first || tickTimer <= 0f)
                {
                    tickTimer = 1f / Mathf.Max(0.5f, profile.updateHz);
                    Tick();
                }
                fade = Mathf.MoveTowards(fade, 1f, dt / Mathf.Max(0.05f, profile.sceneFadeInSeconds));
                eventFade = Mathf.MoveTowards(eventFade, 1f, dt / 0.5f);
            }
            else { fade = Mathf.MoveTowards(fade, 0f, dt / 0.5f); eventFade = Mathf.MoveTowards(eventFade, 0f, dt / 0.5f); }
            suppress = Mathf.MoveTowards(suppress, suppressTarget, suppressRate * dt);
            indoor = Mathf.MoveTowards(indoor, indoorTarget, dt / Mathf.Max(0.05f, profile.indoorRampSeconds));
            float indoorLin = FtfAudioMath.DbToLin(indoor * profile.indoorDb);
            if (outsideDb != outsideTargetDb) { outsideDb = Mathf.MoveTowards(outsideDb, outsideTargetDb, outsideRate * dt); OutsideGain = FtfAudioMath.DbToLin(outsideDb); }
            place = Mathf.MoveTowards(place, Mathf.Min(0f, PlaceDb), 12f * dt);
            cicadaMul = suppress * indoorLin * FtfAudioMath.DbToLin(place) * (fade <= 0f ? 0f : FtfAudioMath.DbToLin(Mathf.Lerp(profile.fadeInFromDb, 0f, fade)));
            eventMul = indoorLin * (eventFade <= 0f ? 0f : FtfAudioMath.DbToLin(Mathf.Lerp(profile.fadeInFromDb, 0f, eventFade)));
            if (hush != null)
            {
                if ((profile.hushEnabled || hush.Running) && listener != null) hush.Step(listener.position, beds[hushBed].gain > 0.1f && suppressTarget > 0f && !held && outsideTargetDb == 0f, StreetBusy, dt);
                beds[hushBed].hush = hush.Gain;
            }
            if (hums != null) hums.Step(OutsideGain, eventFade <= 0f ? 0f : FtfAudioMath.DbToLin(Mathf.Lerp(profile.fadeInFromDb, 0f, eventFade)), dt);
            for (int i = 0; i < beds.Length; i++) if (beds[i] != null) Slew(beds[i], dt);
            for (int i = 0; i < spots.Length; i++) SlewSpot(spots[i], dt);
            if (bell != null) SlewEvent(bell, dt, EventKind.Bell);
            if (chime != null) SlewEvent(chime, dt, EventKind.Chime);
        }

        // ------------------------------------------------------------------ 4 Hz targets

        void Tick()
        {
            float now = IwTownClock.Minutes;
            int rev = IwTownClock.Revision;
            bool rearm = first || rev != lastRevision;                                  // an explicit Set / load / hold release (review S4)
            bool jump = rearm || now < lastNow - 1e-3f || now - lastNow > profile.jumpThresholdMinutes;
            indoorTarget = listener != null && IwIndoorZone.Inside(listener.position) ? 1f : 0f;
            float cut = listener != null ? IwIndoorZone.BedOffsetAt(listener.position) : 0f;
            if (cut != outsideTargetDb) { outsideTargetDb = cut; outsideRate = Mathf.Abs(cut - outsideDb) / OutsideRamp; }
            if (ambience != null) ambience.SetBedOffset(cut);                           // no-op while it is the same
            float mod = IwTownClock.Wrap(now);
            var sp = profile.species;
            int ns = sp != null ? Mathf.Min(sp.Length, beds.Length) : 0;       // the asset may be edited during play mode

            // beds: level per species, the loudest maxBedVoices (clamped to the budget) are allowed
            int cap = Mathf.Clamp(profile.maxBedVoices, 0, MaxVoices - spots.Length - 1);
            for (int i = 0; i < beds.Length; i++) { speciesDb[i] = i < ns ? profile.SpeciesDb(sp[i], mod, timeName) : IwTownSoundProfile.SilentDb; bedAllowed[i] = false; }
            for (int n = 0; n < cap; n++)
            {
                int best = -1;
                for (int i = 0; i < beds.Length; i++)
                    if (beds[i] != null && !bedAllowed[i] && speciesDb[i] > IwTownSoundProfile.SilentDb && (best < 0 || speciesDb[i] > speciesDb[best])) best = i;
                if (best < 0) break;
                bedAllowed[best] = true;
            }
            for (int i = 0; i < beds.Length; i++) if (beds[i] != null) beds[i].target = bedAllowed[i] ? FtfAudioMath.DbToLin(speciesDb[i]) : 0f;

            // hotspots: the species loudest AT the hotspot now (bed level + its own hotspot offset; any species with a clip, beds or not)
            bestSpot = -1;
            for (int i = 0; i < ns; i++)
            {
                var s = sp[i];
                if (s == null || !s.atHotspots || s.HotspotClip == null || speciesDb[i] <= IwTownSoundProfile.SilentDb) continue;
                if (bestSpot < 0 || SpotDb(i) > SpotDb(bestSpot)) bestSpot = i;
            }
            for (int h = 0; h < spots.Length; h++) TickSpot(spots[h]);
            if (hums != null && listener != null) hums.Choose(listener.position);

            Schedule(now, jump, rearm);
            lastNow = now; lastRevision = rev; first = false;
        }

        void TickSpot(Voice v)
        {
            int want = bestSpot;
            // hysteresis 1 dB: keep the loaded species while it is within 1 dB of the loudest (no flapping at a crossover)
            if (v.species >= 0 && want >= 0 && v.species != want && speciesDb[v.species] > IwTownSoundProfile.SilentDb && SpotDb(v.species) >= SpotDb(want) - 1f) want = v.species;
            v.want = want;
            float dist = 1f;
            if (listener != null && v.anchor != null)
            {
                float d = Vector3.Distance(listener.position, v.anchor.position), max = Mathf.Max(1f, profile.hotspotMaxDistance);
                float start = profile.hotspotCullFadeStart * max;
                dist = d <= start ? 1f : d >= max ? 0f : 1f - (d - start) / Mathf.Max(1e-3f, max - start);
            }
            if (want < 0 || dist <= 0f) { v.target = 0f; return; }
            if (v.species != want && v.src.isPlaying) { v.target = 0f; return; }      // fade the old species out first (SlewSpot swaps at 0)
            v.target = FtfAudioMath.DbToLin(SpotDb(want) + profile.hotspotDb) * dist;
        }

        /// <summary>Level of species i at a hotspot before the global hotspot level and distance: bed dB + the species' own hotspot offset.</summary>
        float SpotDb(int i) { var s = profile.species[i]; return speciesDb[i] + (s != null ? s.hotspotDb : 0f); }

        void Schedule(float now, bool jump, bool rearm)
        {
            if (jump)
            {
                // a jump back re-arms; an explicit set (console `clock`, a load, a hold release) re-arms every event, so landing inside an
                // event's window that already rang plays it again from the matching offset (review S4); far past its clip it stays silent
                for (int e = 0; e < evHandled.Length; e++) if (rearm || evHandled[e] > now) evHandled[e] = float.NegativeInfinity;
                if (eventPlaying != EventKind.None && !float.IsNaN(eventOccurrence))
                {
                    var v = eventPlaying == EventKind.Bell ? bell : chime;
                    float off = (now - eventOccurrence) * 60f;
                    if (v.src.clip == null || off < 0f || off >= v.src.clip.length - 0.05f) FadeOutEvent(v);
                    else v.src.time = off;                                                  // re-seek the playing event to the new clock
                }
            }
            if (eventPlaying != EventKind.None) return;                                     // one event voice (PLAN voice budget)
            for (int e = 0; e < evTimes.Length; e++)
            {
                float occ = now - IwTownClock.Wrap(now - evTimes[e]);                       // the latest occurrence at or before now (unwrapped)
                if (occ <= evHandled[e] + 0.01f) continue;                                  // same occurrence (float rounding of the unwrapped minute)
                evHandled[e] = occ;
                var clip = evKind[e] == EventKind.Bell ? profile.bellClip : profile.chimeClip;
                if (clip == null || (evKind[e] == EventKind.Bell && bell == null)) continue;
                bool crossed = !jump && occ > lastNow;                                      // crossed while playing: start with the attack
                float off = crossed ? 0f : (now - occ) * 60f;
                if (off < clip.length - 0.05f) { StartEvent(evKind[e], off, occ); return; }
                // far past its clip: not replayed
            }
        }

        // ------------------------------------------------------------------ per-frame slew

        void Slew(Voice v, float dt)
        {
            float target = v.cicada ? v.target * suppressTarget * (held ? 0f : 1f) : v.target;
            if (!v.src.isPlaying)
            {
                if (target <= 0f || v.src.clip == null) { v.gain = 0f; return; }
                v.gain = 0f; v.src.volume = 0f; v.applied = 0f;
                v.src.timeSamples = LoopOffset(v.src.clip, v.salt);
                v.src.Play();
                if (FtfAudioEventLog.Active) FtfAudioEventLog.Log("town", v.src.clip.name, FtfAudioMath.LinToDb(target), 1f, v.src.spatialBlend > 0f ? (Vector3?)v.src.transform.position : null, Group(v.src), "", "start " + v.src.gameObject.name);
            }
            // slew in dB (review S2): v.rate is dB per second; below FloorDb a source whose target is 0 is silent
            float curDb = v.gain > 0f ? Mathf.Max(FloorDb, FtfAudioMath.LinToDb(v.gain)) : FloorDb;
            float tgtDb = v.target > 0f ? Mathf.Max(FloorDb, FtfAudioMath.LinToDb(v.target)) : FloorDb;
            curDb = Mathf.MoveTowards(curDb, tgtDb, v.rate * dt);
            v.gain = (v.target <= 0f && curDb <= FloorDb + 1e-3f) ? 0f : FtfAudioMath.DbToLin(curDb);
            float eff = v.cicada ? v.gain * cicadaMul * v.hush : v.gain;
            if (eff != v.applied) { v.src.volume = eff; v.applied = eff; }
            if (eff <= 0f && target <= 0f)
            {
                v.src.Stop();                                                               // frees the voice (PLAN performance rules)
                if (FtfAudioEventLog.Active) FtfAudioEventLog.Mark("town", "stop " + v.src.gameObject.name);
            }
        }

        void SlewSpot(Voice v, float dt)
        {
            if (v.species != v.want && (!v.src.isPlaying || v.gain <= 0f))
            {
                if (v.src.isPlaying) v.src.Stop();
                v.species = v.want;
                var sp = profile.species;
                v.src.clip = v.want >= 0 && sp != null && v.want < sp.Length && sp[v.want] != null ? sp[v.want].HotspotClip : null;
                v.gain = 0f;
            }
            float baseRate = Mathf.Max(0.1f, profile.gainSlewDbPerSecond);           // dB per second
            v.rate = v.species != v.want ? Mathf.Max(baseRate, -FloorDb / Mathf.Max(0.02f, profile.eventFadeOutSeconds)) : baseRate;
            Slew(v, dt);
        }

        void SlewEvent(Voice v, float dt, EventKind kind)
        {
            if (!v.src.isPlaying)
            {
                if (eventPlaying == kind) { eventPlaying = EventKind.None; eventOccurrence = float.NaN; }
                return;
            }
            v.gain = Mathf.MoveTowards(v.gain, v.target, v.rate * dt);
            float eff = v.gain * eventMul;
            if (eff != v.applied) { v.src.volume = eff; v.applied = eff; }
            if (v.gain <= 0f && v.target <= 0f)
            {
                v.src.Stop();
                if (eventPlaying == kind) { eventPlaying = EventKind.None; eventOccurrence = float.NaN; }
            }
        }

        // ------------------------------------------------------------------ helpers

        bool StartEvent(EventKind kind, float offset, float occurrence)
        {
            if (profile == null) return false;
            var v = kind == EventKind.Bell ? bell : chime;
            var clip = kind == EventKind.Bell ? profile.bellClip : profile.chimeClip;
            if (v == null || clip == null) return false;
            if (bell != null && bell.src.isPlaying) bell.src.Stop();                        // one event voice: a manual call replaces
            if (chime != null && chime.src.isPlaying) chime.src.Stop();
            float db = kind == EventKind.Bell ? profile.bellDb : profile.chimeDb;
            v.src.clip = clip;
            v.target = FtfAudioMath.DbToLin(db); v.gain = v.target; v.rate = 1f / Mathf.Max(0.02f, profile.eventFadeOutSeconds);
            v.src.volume = v.gain * eventMul; v.applied = v.src.volume;
            v.src.Play();
            if (offset > 0f) v.src.time = Mathf.Min(offset, Mathf.Max(0f, clip.length - 0.05f));
            eventPlaying = kind; eventOccurrence = occurrence;
            if (FtfAudioEventLog.Active)
                FtfAudioEventLog.Log("town", clip.name, db, 1f, kind == EventKind.Bell ? (Vector3?)v.src.transform.position : null, Group(v.src), "",
                                     (kind == EventKind.Bell ? "bell" : "chime") + (float.IsNaN(occurrence) ? " manual" : " at " + IwTownClock.Format(occurrence)) + " offset " + F(offset) + " s");
            return true;
        }

        void FadeOutEvent(Voice v)
        {
            v.target = 0f; v.rate = 1f / Mathf.Max(0.02f, profile.eventFadeOutSeconds);
            if (FtfAudioEventLog.Active) FtfAudioEventLog.Mark("town", "fade out " + v.src.gameObject.name + " (clock jump)");
        }

        void Setup2D(AudioSource s, AudioMixerGroup g, int priority)
        {
            if (bedPreset != null) bedPreset.Apply(s);
            else { s.spatialBlend = 0f; s.dopplerLevel = 0f; s.spatialize = false; s.playOnAwake = false; s.reverbZoneMix = 1f; }
            s.priority = priority; s.outputAudioMixerGroup = g; s.playOnAwake = false; s.volume = 0f;
        }

        static void Setup3D(AudioSource s, AudioMixerGroup g, float min, float max, int priority)
        {
            s.spatialBlend = 1f; s.rolloffMode = AudioRolloffMode.Logarithmic;
            s.minDistance = Mathf.Max(0.1f, min); s.maxDistance = Mathf.Max(s.minDistance + 1f, max);
            s.spread = 0f; s.dopplerLevel = 0f; s.spatialize = false;                       // S§3: no spatializer, static source
            s.bypassEffects = false; s.bypassListenerEffects = false; s.bypassReverbZones = false; s.reverbZoneMix = 1f;
            s.priority = priority; s.pitch = 1f; s.panStereo = 0f; s.playOnAwake = false; s.volume = 0f;
            s.outputAudioMixerGroup = g;
        }

        static AudioClip PickClip(AudioClip[] clips, int k)
        {
            if (clips == null || clips.Length == 0) return null;
            int n = clips.Length, start = ((k % n) + n) % n;
            for (int i = 0; i < n; i++) { var c = clips[(start + i) % n]; if (c != null) return c; }
            return null;
        }

        int LoopOffset(AudioClip c, int salt)
        {
            if (c == null || c.samples <= 1) return 0;
            float u = Mathf.Repeat(seed * 0.6180339f + salt * 0.3819661f, 1f);              // deterministic per source and seed
            return Mathf.Clamp((int)(u * c.samples), 0, c.samples - 1);
        }

        static string Group(AudioSource s) { return s.outputAudioMixerGroup != null ? s.outputAudioMixerGroup.name : ""; }
        static string F(float v) { return v.ToString("0.##", CultureInfo.InvariantCulture); }
        static string Times(float[] t)
        {
            if (t == null || t.Length == 0) return "no times";
            var sb = new StringBuilder();
            for (int i = 0; i < t.Length; i++) { if (i > 0) sb.Append(' '); sb.Append(IwTownClock.Format(t[i])); }
            return sb.ToString();
        }
    }
}
