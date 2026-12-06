// LookLabAudioGlue.cs  -  demo only. Connects the Look Lab to the FtfAudio events that the package cannot read itself (rule 8: FtfAudio never references the demo):
//   * the death stack flip (LookLabOverlayState.DeathChanged, raised in the call that sets `death`) -> FtfStingDirector.SetDeath on the same frame (S§6.1 key X);
//   * the UI showcase (F4 notification Show(), F5 title card, F6 texting window) -> FtfUiAudio (S§6.1, DECISIONS A10 options T1);
//   * the menu canvas entries: hover (the mouse enters an entry) and click -> FtfUiAudio.PlayHover / PlayClick (S§6.1; the menu has no buttons in FtfLook.UI, so the
//     rectangles of the `Entry_*` objects are tested against the mouse, as a button's pointer events would);
//   * voice lines (S§7): PlayNarration / PlayPhone / PlayBody show the HUD first so the subtitle appears on the clip's start frame. No key is free for them in the
//     Look Lab (S§10.3), so the audio capture scenarios call them (AR-VOICE).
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
