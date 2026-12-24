// IwTownHums.cs  -  the machines that stand in the street and hum: drinks machines, air conditioners, pole transformers (full review
// round 3, R3A-4; DECISIONS FR-413). The layout has their places as emitters; IwWorldBuilder.Town.cs copies them into the sound profile
// (kinds and levels: "hums" in town_sound.json), so a change needs no scene rebuild. Part of IwTownSoundscape, which makes it in the
// scenes that lie in the town's coordinates, and in the stations for the drinks machines there (Game.StationRoom gives the places, FR-527),
// and calls it: Choose at its 4 Hz tick, Step every frame (not in the pause menu).
//   Voices        at most two sources, for the two places that are loudest at the listener; all others are only a point in a list. A place
//                 keeps its source until another one is Better dB louder, so nothing flaps halfway between two machines.
//   Level         plain logarithmic roll-off of the source, faded to nothing between EdgeStart and 1 of the kind's max distance; a source
//                 fades out before it moves to the next place and is stopped when silent (no voice). Times the level of the street
//                 (OutsideGain): behind the café's wall or a car door it is quieter. A machine inside a building (wallDb) the other way round.
// Own synthesis (Tools/audio_synth/game_foley.py), mixer leaf Positional: the scare and death snapshots silence it. No allocation per frame.
using UnityEngine;
using UnityEngine.Audio;

namespace Iwatsuki
{
    public sealed class IwTownHums
    {
        public const int Voices = 2;
        public const float EdgeStart = 0.7f, Better = 2f, FadeSeconds = 0.6f;

        sealed class Voice { public AudioSource src; public int spot = -1, want = -1; public float level, target, applied = -1f; }

        readonly IwTownSoundProfile p;
        readonly IwTownSoundProfile.HumSpot[] spots;
        readonly Voice[] voices = new Voice[Voices];
        readonly int[] pick = new int[Voices];
        float outside = 1f;

        public IwTownHums(IwTownSoundProfile profile, IwTownSoundProfile.HumSpot[] places, Transform parent, AudioMixerGroup group)
        {
            p = profile; spots = places;
            for (int i = 0; i < Voices; i++)
            {
                var go = new GameObject("Hum" + i); go.transform.SetParent(parent, false);
                var s = go.AddComponent<AudioSource>();
                s.spatialBlend = 1f; s.rolloffMode = AudioRolloffMode.Logarithmic; s.dopplerLevel = 0f; s.spatialize = false;
                s.playOnAwake = false; s.loop = true; s.volume = 0f; s.outputAudioMixerGroup = group;
                s.priority = 200;                                        // the first to go when the 32 real voices are not enough
                voices[i] = new Voice { src = s };
            }
        }

        /// <summary>Fade (0..1) of a kind at a distance, on top of the source's roll-off: 1 near, 0 from the max distance on.</summary>
        public static float Edge(IwTownSoundProfile.Hum k, float d)
        {
            float a = k.maxDistance * EdgeStart;
            return d <= a ? 1f : Mathf.Clamp01((k.maxDistance - d) / Mathf.Max(0.1f, k.maxDistance - a));
        }

        /// <summary>Level (dB on the clip) at a distance, roll-off and fade included; SilentDb out of range.</summary>
        public static float LevelDb(IwTownSoundProfile.Hum k, float d)
        {
            float e = Edge(k, d);
            if (k.clip == null || e <= 0f) return IwTownSoundProfile.SilentDb;
            return k.db + FtfAudioMath.LinToDb(Mathf.Min(1f, k.minDistance / Mathf.Max(0.01f, d)) * e);
        }

        /// <summary>Level of a place at the ear, by the walls between them: in the open the level of the street; in a building full inside it, wallDb outside.</summary>
        float Wall(int spot) { float w = spots[spot].wallDb; return w < 0f ? Mathf.Min(1f, FtfAudioMath.DbToLin(w) + 1f - outside) : outside; }

        IwTownSoundProfile.Hum Kind(int spot) { int k = spots[spot].hum; return k >= 0 && k < p.hums.Length ? p.hums[k] : null; }

        float At(int spot, Vector3 ear) { var k = Kind(spot); return k != null ? LevelDb(k, Vector3.Distance(ear, spots[spot].pos)) : IwTownSoundProfile.SilentDb; }

        /// <summary>The loudest places at the ear get the voices.</summary>
        public void Choose(Vector3 ear)
        {
            for (int n = 0; n < Voices; n++)
            {
                int best = -1; float bestDb = IwTownSoundProfile.SilentDb;
                for (int i = 0; i < spots.Length; i++)
                {
                    bool taken = false; for (int j = 0; j < n; j++) taken |= pick[j] == i;
                    if (taken) continue;
                    float db = At(i, ear); if (db <= IwTownSoundProfile.SilentDb) continue;
                    if (spots[i].wallDb < 0f) db += FtfAudioMath.LinToDb(Wall(i) / Mathf.Max(0.01f, outside));
                    for (int j = 0; j < Voices; j++) if (voices[j].spot == i) db += Better;
                    if (db > bestDb) { bestDb = db; best = i; }
                }
                pick[n] = best;
            }
            for (int j = 0; j < Voices; j++) voices[j].want = -1;
            for (int n = 0; n < Voices; n++) for (int j = 0; j < Voices; j++) if (pick[n] >= 0 && voices[j].spot == pick[n]) { voices[j].want = pick[n]; pick[n] = -1; }
            for (int n = 0; n < Voices; n++) for (int j = 0; j < Voices && pick[n] >= 0; j++) if (voices[j].want < 0) { voices[j].want = pick[n]; pick[n] = -1; }
            for (int j = 0; j < Voices; j++)
            {
                var v = voices[j]; var k = v.want >= 0 ? Kind(v.want) : null;
                v.target = k != null ? FtfAudioMath.DbToLin(k.db) * Edge(k, Vector3.Distance(ear, spots[v.want].pos)) : 0f;
            }
        }

        /// <summary>One frame: the levels glide; street = the level of the street here, fade = the scene's fade.</summary>
        public void Step(float street, float fade, float dt)
        {
            outside = street;
            for (int j = 0; j < Voices; j++)
            {
                var v = voices[j];
                if (v.spot != v.want && v.level <= 0f) Move(v);
                float to = v.spot == v.want ? v.target : 0f;
                var k = v.spot >= 0 ? Kind(v.spot) : null;
                if (k != null) v.level = Mathf.MoveTowards(v.level, to, FtfAudioMath.DbToLin(k.db) * dt / FadeSeconds);
                float vol = v.spot >= 0 ? v.level * Wall(v.spot) * fade : 0f;
                if (vol != v.applied) { v.src.volume = vol; v.applied = vol; }
                if (v.level <= 0f && to <= 0f) { if (v.src.isPlaying) v.src.Stop(); }
                else if (!v.src.isPlaying && v.src.clip != null) { v.src.timeSamples = Offset(v.src.clip, v.spot); v.src.Play(); }
            }
        }

        void Move(Voice v)
        {
            if (v.src.isPlaying) v.src.Stop();
            v.spot = v.want;
            if (v.spot < 0) { v.src.clip = null; return; }
            var k = Kind(v.spot);
            v.src.clip = k.clip; v.src.minDistance = k.minDistance; v.src.maxDistance = Mathf.Max(k.minDistance + 1f, k.maxDistance);
            v.src.transform.position = spots[v.spot].pos;
        }

        /// <summary>Two machines side by side are not in step: each place starts the loop elsewhere, always at the same point.</summary>
        static int Offset(AudioClip c, int spot) { return Mathf.Clamp((int)(Mathf.Repeat(0.31f + spot * 0.6180339f, 1f) * c.samples), 0, Mathf.Max(0, c.samples - 1)); }

        public int Playing { get { int n = 0; for (int j = 0; j < Voices; j++) if (voices[j].src.isPlaying) n++; return n; } }
        /// <summary>Id of the place voice j sounds for ("-" = none), its volume (console, tests).</summary>
        public string Spot(int j) { return voices[j].spot >= 0 ? spots[voices[j].spot].id : "-"; }
        public float Volume(int j) { return voices[j].src.volume; }
    }
}
