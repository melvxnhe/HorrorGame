// InteractionAudio.cs  -  the sounds of doors, sliding doors, drawers, light switches, things that are taken and automatic doors (11-4,
// 01-2, DECISIONS FR-72). One per scene, added by GameRoot at run time. It listens to Interactable.Feedback and AutoDoor.Moving and
// plays one clip per event from a pool of 3D sources (values of FtfSource_Prop3D, mixer Foley > Props, S§2.1). The clips are our own
// synthesis in Assets/Game/Resources/Audio/Interaction (Tools/audio_synth); they are loaded once, a missing one is silent (GameplayTests
// fails on it). Restores raise no event, so a load stays silent, and nothing plays while the game is not in play.
// Rides, taxis, bikes and scooters have their own audio and are ignored here.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class InteractionAudio : MonoBehaviour
    {
        public const string Folder = "Audio/Interaction/";
        public static readonly string[] ClipNames =
        {
            "hinge_open", "hinge_close", "locked_rattle", "slide_open", "slide_close", "auto_open", "auto_close",
            "drawer_open", "drawer_close", "light_switch", "pick_up", "put_back",
        };
        const int HingeOpen = 0, HingeClose = 1, Locked = 2, SlideOpen = 3, SlideClose = 4, AutoOpen = 5, AutoClose = 6, DrawerOpen = 7, DrawerClose = 8, Switch = 9, PickUp = 10, PutBack = 11;
        const string Group = "Props";

        readonly AudioClip[] clips = new AudioClip[ClipNames.Length];
        readonly AudioSource[] pool = new AudioSource[4];
        int next;
        bool inited;

        /// <summary>Sounds started so far and the name of the last one (tests; counted also for a missing clip).</summary>
        public int Started { get; private set; }
        public string LastName { get; private set; }
        public AudioSource LastSource { get; private set; }

        void OnEnable() { Init(); Interactable.Feedback += OnFeedback; AutoDoor.Moving += OnAutoDoor; }
        void OnDisable() { Interactable.Feedback -= OnFeedback; AutoDoor.Moving -= OnAutoDoor; }

        void Init()
        {
            if (inited) return;
            inited = true;
            for (int i = 0; i < clips.Length; i++) clips[i] = Resources.Load<AudioClip>(Folder + ClipNames[i]);
            var root = FtfAudioRoot.Current;                                              // awake before GameRoot (execution order -9000)
            var g = root != null ? root.Group(Group) : null;
            for (int i = 0; i < pool.Length; i++)
            {
                var go = new GameObject("Audio_Interaction" + i); go.transform.SetParent(transform, false);
                var s = go.AddComponent<AudioSource>();
                s.playOnAwake = false; s.spatialBlend = 1f; s.rolloffMode = AudioRolloffMode.Logarithmic; s.minDistance = 1f; s.maxDistance = 500f;
                s.dopplerLevel = 0f; s.priority = 128; s.outputAudioMixerGroup = g;
                pool[i] = s;
            }
        }

        void OnAutoDoor(AutoDoor d, bool opening) { Play(opening ? AutoOpen : AutoClose, d.transform.position + Vector3.up, 1f); }

        void OnFeedback(Interactable it, string what)
        {
            int c = ClipOf(it, what);
            if (c < 0) return;
            Transform part = it.transform; float size = 1f;
            var h = it as DoorHinged; var sl = it as DoorSliding; var dr = it as Drawer;
            if (h != null && h.leaf != null) part = h.leaf;
            else if (sl != null && sl.leaf != null) part = sl.leaf;
            else if (dr != null && dr.body != null) part = dr.body;
            var rend = part.GetComponentInChildren<Renderer>(true);
            Vector3 at = part.position;
            if (rend != null)
            {
                at = rend.bounds.center;
                if (h != null) { var e = rend.bounds.size; if (Mathf.Max(e.x, e.z) < 0.55f) size = 1.12f; }     // a locker or cupboard door is lighter than a room door
            }
            Play(c, at, size);
        }

        /// <summary>The clip of an event, -1 for none. "unlock" is followed by "open" and "blocked" is a stop: both stay silent.</summary>
        static int ClipOf(Interactable it, string what)
        {
            if (it is DoorHinged) return what == "open" ? HingeOpen : what == "close" ? HingeClose : what == "locked" ? Locked : -1;
            if (it is DoorSliding) return what == "open" ? SlideOpen : what == "close" ? SlideClose : what == "locked" ? Locked : -1;
            if (it is Drawer) return what == "open" ? DrawerOpen : what == "close" ? DrawerClose : -1;
            if (it is LightSwitch) return what == "on" || what == "off" ? Switch : -1;
            var paper = it as Inspectable;
            if (it is PickupItem || (paper != null && paper.canKeep))                      // a board on the wall is only looked at
                return what == "inspect" || what == "take" || what == "keep" ? PickUp : what == "putback" ? PutBack : -1;
            return -1;
        }

        void Play(int clip, Vector3 at, float pitch)
        {
            var r = GameRoot.I;
            if (r != null && r.Mode != GameMode.Playing) return;                           // boot, load, menu, death card
            Started++; LastName = ClipNames[clip];
            var s = pool[next]; next = (next + 1) % pool.Length;
            LastSource = s;
            if (s == null || clips[clip] == null) return;
            s.transform.position = at;
            s.clip = clips[clip];
            s.pitch = pitch * Random.Range(0.97f, 1.03f);                                  // as the steps (S§5.4): the same door never sounds twice the same
            s.mute = FtfAudioStem.Muted(Group);
            s.Play();
        }
    }
}
