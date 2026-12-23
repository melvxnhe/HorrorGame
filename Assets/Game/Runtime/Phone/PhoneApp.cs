// PhoneApp.cs  -  base of the phone apps (ことづて messenger, スキマ feed, みちしるべ map; PLAN 1 #7; のりば scooter rental,
// Design/Scooter/BUILD_PROMPT.md 7). The controller shows
// one app at a time; an app gets Show / Hide, a per-frame Tick only while visible, and Rebind after a save was loaded.
using UnityEngine;

namespace Game
{
    public abstract class PhoneApp : MonoBehaviour
    {
        [Tooltip("messages | feed | map | share (PhoneSave.lastApp).")] public string appId;
        [Tooltip("Shown in the dock.")] public string displayName;
        [HideInInspector] public PhoneController phone;

        public bool Visible { get; private set; }

        /// <summary>The status bar over this app: its ground (may be clear, the app's picture then reaches up under it) and its ink.</summary>
        public virtual Color StatusBack { get { return new Color(0f, 0f, 0f, 0.92f); } }
        public virtual Color StatusInk { get { return PhoneStyle.StatusText; } }

        /// <summary>Once, after the controller loaded the content (run time only).</summary>
        public virtual void Init(PhoneController pc) { phone = pc; }

        public void Show() { if (Visible) return; Visible = true; gameObject.SetActive(true); OnShow(); }
        public void Hide() { if (!Visible) { gameObject.SetActive(false); return; } Visible = false; OnHide(); gameObject.SetActive(false); }

        protected virtual void OnShow() { }
        protected virtual void OnHide() { }

        /// <summary>Every frame while the app is visible and the phone is up. `use` = Use / Focus (cursor on the phone), else InHand.</summary>
        public virtual void Tick(float unscaledDt, bool use) { }

        /// <summary>The phone was lowered or raised while this app stays the current one (e.g. pause the video, recentre the map).</summary>
        public virtual void OnPhoneState(PhoneState s) { }

        /// <summary>The game was paused (true) or resumed (false) while this app is shown: stop / restart media (review C1-A #6).</summary>
        public virtual void OnPause(bool paused) { }

        /// <summary>Gamepad (review C1-A #3): the button the selection should be on now (a reply choice, the first thread, the picker row
        /// ...), or null for "any". The controller selects it when it changes and draws the focus frame around the selection.</summary>
        public virtual GameObject PadDefault() { return null; }

        /// <summary>Gamepad right stick, vertical (-1..1), every frame in Use: scroll a list or step clips.</summary>
        public virtual void PadScroll(float y, float unscaledDt) { }

        /// <summary>Phone in hand while walking (Town life M1, BUILD_PROMPT 5.3): the wheel / pad d-pad moved by `steps` notches
        /// (+1 = wheel up / d-pad up). No cursor: the app moves its own highlight, scrolls or steps.</summary>
        public virtual void WalkScroll(int steps) { }

        /// <summary>Phone in hand: PhoneSelect (left mouse, Enter, pad A) on the highlighted thing.</summary>
        public virtual void WalkSelect() { }

        /// <summary>Phone in hand: the button that carries the amber highlight now, or null (the controller draws the frame).</summary>
        public virtual GameObject WalkFocus() { return null; }

        /// <summary>A save is being written: copy any transient state into GameState.Data.phone.</summary>
        public virtual void CaptureState() { }

        /// <summary>The save state was replaced (new game or load): rebuild from GameState.Data.phone.</summary>
        public virtual void Rebind() { }
    }
}
