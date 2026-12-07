// LookLabAudioGlue.cs  -  demo only. Connects the Look Lab to the FtfAudio events that the package cannot read itself (rule 8: FtfAudio never references the demo):
//   * the death stack flip (LookLabOverlayState.DeathChanged, raised in the call that sets `death`) -> FtfStingDirector.SetDeath on the same frame (S§6.1 key X);
//   * the UI showcase (F4 notification Show(), F5 title card, F6 texting window) -> FtfUiAudio (S§6.1, DECISIONS A10 options T1);
//   * the menu canvas entries: hover (the mouse enters an entry) and click -> FtfUiAudio.PlayHover / PlayClick (S§6.1; the menu has no buttons in FtfLook.UI, so the
//     rectangles of the `Entry_*` objects are tested against the mouse, as a button's pointer events would);
//   * voice lines (S§7): PlayNarration / PlayPhone / PlayBody show the HUD first so the subtitle appears on the clip's start frame. The audio capture scenarios call them
//     (AR-VOICE); AM4c RB-9: PlayNextVoice (key - / Minus, no S§10.3 key) plays the 9 lines in the AR-VOICE order, one per press, and wraps.
// FtfLook is not changed: the hooks live on LookLabUiShowcase (also demo code).
using UnityEngine;
using UnityEngine.InputSystem;

namespace LookLab
{
    [DefaultExecutionOrder(60)]
    public class LookLabAudioGlue : MonoBehaviour
    {
        public LookLabUiShowcase showcase;
        public FtfStingDirector director;
        public FtfUiAudio ui;
        public FtfVoicePlayer voice;

        RectTransform[] entries = new RectTransform[0]; int hovered = -1; GameObject entriesOf;

        void OnEnable()
        {
            LookLabOverlayState.DeathChanged += OnDeath;
            if (showcase != null) { showcase.NotificationShown += OnNotification; showcase.TextingChanged += OnTexting; showcase.TitleCardChanged += OnTitle; }
        }

        void OnDisable()
        {
            LookLabOverlayState.DeathChanged -= OnDeath;
            if (showcase != null) { showcase.NotificationShown -= OnNotification; showcase.TextingChanged -= OnTexting; showcase.TitleCardChanged -= OnTitle; }
        }

        void OnDeath(bool on) { if (director != null) director.SetDeath(on); }
        void OnNotification() { if (ui != null) ui.OnNotificationShown(); }
        void OnTexting(bool open) { if (ui != null) ui.OnTextingChanged(open); }
        void OnTitle(bool shown) { if (ui != null) ui.OnTitleCardChanged(shown); }

        // ---- voice (S§7)
        void Hud() { if (showcase != null) showcase.ShowHud(true); if (voice != null && showcase != null) voice.subtitle = showcase.Subtitle; }
        public bool PlayNarration(int i = -1) { Hud(); return voice != null && voice.PlayNarration(i); }
        public bool PlayPhone(int i = -1) { Hud(); return voice != null && voice.PlayPhone(i); }
        public bool PlayBody(int i = -1) { return voice != null && voice.PlayBody(i); }

        /// <summary>AM4c RB-9: the next voice line in the AR-VOICE order (narration 0..n-1, phone, body), wrapping after the last. A press while a line is
        /// still playing is ignored (S§6.3) and does not advance. No dialogue logic: only "next line".</summary>
        public bool PlayNextVoice()
        {
            if (voice == null) return false;
            int nN = voice.narration.Length, nP = voice.phone.Length, nB = voice.body.Length, total = nN + nP + nB;
            if (total == 0) return false;
            int i = NextVoiceIndex % total;
            bool ok = i < nN ? PlayNarration(i) : i < nN + nP ? PlayPhone(i - nN) : PlayBody(i - nN - nP);
            if (ok) { LastVoiceIndex = i; NextVoiceIndex = (i + 1) % total; }
            return ok;
        }
        /// <summary>Index (0..8) of the line the next key press plays; LastVoiceIndex the one played last (-1 none).</summary>
        public int NextVoiceIndex { get; private set; }
        public int LastVoiceIndex { get; private set; } = -1;

        // ---- menu entries
        void FindEntries()
        {
            var menu = showcase != null ? showcase.MenuObject : null;
            if (menu == entriesOf) return;
            entriesOf = menu;
            var l = new System.Collections.Generic.List<RectTransform>();
            if (menu != null) foreach (var t in menu.GetComponentsInChildren<RectTransform>(true)) if (t.name.StartsWith("Entry_")) l.Add(t);
            entries = l.ToArray(); hovered = -1;
        }

        /// <summary>Number of menu entries found on the menu canvas (0 while the menu was never shown).</summary>
        public int EntryCount { get { FindEntries(); return entries.Length; } }
        /// <summary>The pointer enters entry `i` (capture scenarios and the mouse path both end here).</summary>
        public void HoverEntry(int i) { if (ui != null && ui.MenuActive) ui.PlayHover(); hovered = i; }
        public void ClickEntry(int i) { if (ui != null && ui.MenuActive) ui.PlayClick(); }

        void Update()
        {
            if (LookLabOverlayState.captureMode || ui == null || !ui.MenuActive || showcase == null || !showcase.MenuVisible) return;
            var mouse = Mouse.current; if (mouse == null) return;
            FindEntries();
            var cam = showcase.menuRig != null ? showcase.menuRig.Cam : Camera.main;
            Vector2 pos = mouse.position.ReadValue(); int over = -1;
            for (int i = 0; i < entries.Length; i++) if (entries[i] != null && RectTransformUtility.RectangleContainsScreenPoint(entries[i], pos, cam)) { over = i; break; }
            if (over != hovered) { hovered = over; if (over >= 0) HoverEntry(over); }
            if (over >= 0 && mouse.leftButton.wasPressedThisFrame) ClickEntry(over);
        }
    }
}
