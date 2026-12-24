// PhoneAudio.cs  -  the phone's handling sounds (11-14, DECISIONS FR-120): cloth when it comes up or goes away, a quiet tap for a press on its
// screen. One 2D source on the UI group at full volume: the level is in the clips (R_E + 2 to + 4 LU). The messenger stays silent: the
// texting window has no sound (S§6.1), and there is no typing sound (S§15). PhoneController makes one at run time, no scene has to be built.
// Our own synthesis (Tools/audio_synth/game_foley.py), loaded once; a missing clip is silent (PhoneTests fails on it).
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class PhoneAudio : MonoBehaviour
    {
        public static readonly string[] ClipNames = { "phone_raise", "phone_lower", "phone_tap" };
        public const int Raise = 0, Lower = 1, Tap = 2;
        const string Group = "UI";

        readonly AudioClip[] clips = new AudioClip[ClipNames.Length];
        /// <summary>The source, made with the first sound.</summary>
        public AudioSource Source { get; private set; }
        /// <summary>Sounds started so far and the last one (tests; counted also for a missing clip).</summary>
        public int Started { get; private set; }
        public int Last { get; private set; } = -1;

        public void Play(int clip)
        {
            var r = GameRoot.I;
            if (r != null && r.Mode != GameMode.Playing) return;                  // as the doors: silent in loads, menus and scripted moments
            if (Source == null)
            {
                for (int i = 0; i < clips.Length; i++) clips[i] = Resources.Load<AudioClip>(InteractionAudio.Folder + ClipNames[i]);
                var root = FtfAudioRoot.Current;
                Source = gameObject.AddComponent<AudioSource>();
                Source.playOnAwake = false; Source.spatialBlend = 0f; Source.dopplerLevel = 0f; Source.priority = 128;
                Source.outputAudioMixerGroup = root != null ? root.Group(Group) : null;
            }
            Started++; Last = clip;
            Source.mute = FtfAudioStem.Muted(Group);
            if (clips[clip] != null) Source.PlayOneShot(clips[clip]);             // a quick up and down overlaps instead of cutting
        }
    }
}
