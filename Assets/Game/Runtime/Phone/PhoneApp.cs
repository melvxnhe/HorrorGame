// PhoneApp.cs  -  base of the three phone apps (ことづて messenger, スキマ feed, みちしるべ map; PLAN 1 #7). The controller shows
// one app at a time; an app gets Show / Hide, a per-frame Tick only while visible, and Rebind after a save was loaded.
using UnityEngine;

namespace Game
{
    public abstract class PhoneApp : MonoBehaviour
    {
        [Tooltip("messages | feed | map (PhoneSave.lastApp).")] public string appId;
        [Tooltip("Shown in the dock.")] public string displayName;
        [HideInInspector] public PhoneController phone;

        public bool Visible { get; private set; }

        /// <summary>Once, after the controller loaded the content (run time only).</summary>
        public virtual void Init(PhoneController pc) { phone = pc; }

        public void Show() { if (Visible) return; Visible = true; gameObject.SetActive(true); OnShow(); }
        public void Hide() { if (!Visible) { gameObject.SetActive(false); return; } Visible = false; OnHide(); gameObject.SetActive(false); }

        protected virtual void OnShow() { }
        protected virtual void OnHide() { }

        /// <summary>Every frame while the app is visible and the phone is up. `use` = Use mode (cursor on the phone), else Peek.</summary>
        public virtual void Tick(float unscaledDt, bool use) { }

        /// <summary>The phone was lowered or raised while this app stays the current one (e.g. pause the video, recentre the map).</summary>
        public virtual void OnPhoneState(PhoneState s) { }

        /// <summary>A save is being written: copy any transient state into GameState.Data.phone.</summary>
        public virtual void CaptureState() { }

        /// <summary>The save state was replaced (new game or load): rebuild from GameState.Data.phone.</summary>
        public virtual void Rebind() { }
    }
}
