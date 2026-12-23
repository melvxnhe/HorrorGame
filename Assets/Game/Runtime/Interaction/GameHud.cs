// GameHud.cs  -  the crisp overlay HUD of the game (Phase C, PLAN C2/C4; §10.6 "Overlay UI: Screen Space - Overlay (crisp)"):
// crosshair (FtfCrosshair: white ring + grey dot over interactables, §8.2), one prompt line under it ("E  Open", Inter, RP R5.2; two rows with long key names),
// the 0.6 s hold fill ring (RP R5.3), a small toast ("Took: Back-door key", RP R5.7) and the "Saving" / "Saved" corner indicator
// (RP R7, RM C.4: bottom right, at least 1.5 s, our wording, no camcorder REC dot §10.11). Built by GameAssembler.Interaction
// (GameplayBuild.BuildHud); each changing element sits on its own nested canvas so a text change never rebuilds the others.
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class GameHud : MonoBehaviour
    {
        public static GameHud I { get; private set; }

        [Header("Wiring (GameplayBuild.BuildHud)")]
        public Canvas canvas;
        public FtfCrosshair crosshair;
        public RectTransform crosshairRoot;
        public Image ring;
        public TextMeshProUGUI prompt;
        public Image holdFill;
        public TextMeshProUGUI toast;
        public CanvasGroup toastGroup;
        public TextMeshProUGUI saveLabel;
        public CanvasGroup saveGroup;

        [Header("Timing")]
        [Tooltip("Shortest time of a toast; longer texts stay longer.")] public float toastSeconds = 2.2f;
        public float savedSeconds = 2f;            // RM C.4: "Saved" for 2 s
        public float minSavingSeconds = 1.5f;      // RP R7: shown for at least 1.5 s

        float toastT, saveT, savingSince = -1f;
        bool savingNow, lastOver, lastVisible = true;
        string lastPrompt; float promptRoom;
        CrosshairSetting lastSetting = (CrosshairSetting)(-1);

        void Awake()
        {
            I = this;
            if (toastGroup != null) toastGroup.alpha = 0f;
            if (saveGroup != null) saveGroup.alpha = 0f;
            if (holdFill != null) holdFill.fillAmount = 0f;
            if (prompt != null) prompt.text = "";
            lastPrompt = "";
            WrapToast();
        }

        /// <summary>Room for three lines: a notice longer than one (the fare sentence of the staff window is 646 of 420 units) goes on in lines
        /// above instead of ending in "..." (13-10). GameplayBuild builds it so; set here again for scenes built before.</summary>
        public const float ToastHeight = 40f;
        void WrapToast()
        {
            if (toast == null) return;
            toast.textWrappingMode = TextWrappingModes.Normal;
            toast.rectTransform.sizeDelta = new Vector2(toast.rectTransform.sizeDelta.x, ToastHeight);
        }
        void OnDestroy() { if (I == this) I = null; }

        /// <summary>Room of the prompt line (R5U-3): 480 of the 800 units; 350 while the phone is in the hand, which leaves 176 units right of the middle on a
        /// 5:4 screen. Every line with the default keys fits in one row (at most 318); with longer key names ("Backspace", arrow keys to walk) it goes on
        /// in a second row at its last wide gap (LastGap). GameplayBuild builds the box so; it is set here too, for scenes built before.</summary>
        public const float PromptWidth = 480f, PromptWidthHand = 350f, PromptHeight = 30f;
        void WritePrompt(float room)
        {
            promptRoom = room;
            prompt.textWrappingMode = TextWrappingModes.Normal;                                       // a single part longer than the room still shows all of itself
            prompt.rectTransform.sizeDelta = new Vector2(room, PromptHeight);
            int gap = lastPrompt.Length > 0 && prompt.GetPreferredValues(lastPrompt, float.PositiveInfinity, float.PositiveInfinity).x > room ? LastGap(lastPrompt) : -1;
            prompt.text = gap < 0 ? lastPrompt : lastPrompt.Substring(0, gap).TrimEnd() + "\n" + lastPrompt.Substring(gap).TrimStart();
        }

        /// <summary>Start of the last gap of three or more spaces: what a prompt puts between its parts ("E  Wait for the next train     W/A/S/D  Stand
        /// up", "E  Open   (puts the phone away)"); a key and its word are two apart. -1: none.</summary>
        static int LastGap(string s)
        {
            int i = s.LastIndexOf("   ", System.StringComparison.Ordinal);
            return i > 0 ? i : -1;
        }

        /// <summary>A first-minutes hint ("Tab  Phone", FirstHints): shown on the prompt line while nothing else is, off with the prompt
        /// option. Null = none.</summary>
        [System.NonSerialized] public string Hint;
        /// <summary>The hint is on the line now (no other prompt covers it).</summary>
        public bool HintVisible { get { return !string.IsNullOrEmpty(Hint) && lastPrompt == Hint && lastVisible; } }

        /// <summary>Crosshair dot and prompt line. promptText null or empty = no prompt line. Changes the text only when it changes.</summary>
        public void SetTarget(bool over, string promptText)
        {
            if (crosshair != null && over != lastOver) { crosshair.overInteractable = over; lastOver = over; }
            if (!GameSettings.Current.interactionPrompts) promptText = null;
            else if (string.IsNullOrEmpty(promptText)) promptText = Hint;
            if (promptText == null) promptText = "";
            if (prompt == null) return;
            float room = GameRoot.I != null && GameRoot.I.PhoneMode == PhoneState.InHand ? PromptWidthHand : PromptWidth;
            if (room == promptRoom && (ReferenceEquals(promptText, lastPrompt) || promptText == lastPrompt)) return;
            lastPrompt = promptText; WritePrompt(room);
        }

        /// <summary>Hold fill 0..1 (0 hides it).</summary>
        public void SetHold(float k) { if (holdFill != null && !Mathf.Approximately(holdFill.fillAmount, k)) holdFill.fillAmount = k; }

        public void Toast(string text)
        {
            if (toast == null) return;
            toast.text = text;
            toastT = Mathf.Clamp(1f + (text != null ? text.Length : 0) / 15f, toastSeconds, 9f);      // long lines stay long enough to read (15 characters a second, 13-10)
            if (toastGroup != null) toastGroup.alpha = 1f;
        }

        public void SaveStarted()
        {
            savingNow = true; savingSince = Time.unscaledTime;
            if (saveLabel != null) saveLabel.text = "Saving";
            if (saveGroup != null) saveGroup.alpha = 1f;
        }

        public void SaveFinished(bool ok)
        {
            savingNow = false;
            float shown = savingSince < 0f ? 0f : Time.unscaledTime - savingSince;
            saveT = Mathf.Max(savedSeconds, minSavingSeconds - shown);
            if (saveLabel != null) saveLabel.text = ok ? "Saved" : "Save failed";
            if (saveGroup != null) saveGroup.alpha = 1f;
        }

        public bool SaveIndicatorVisible { get { return savingNow || saveT > 0f; } }

        void Update()
        {
            float dt = Time.unscaledDeltaTime;
            if (toastT > 0f)
            {
                toastT -= dt;
                if (toastGroup != null) toastGroup.alpha = Mathf.Clamp01(toastT / 0.4f);
            }
            if (!savingNow && saveT > 0f)
            {
                saveT -= dt;
                if (saveGroup != null) saveGroup.alpha = Mathf.Clamp01(saveT / 0.4f);
            }
            // crosshair visibility: only while walking around (not in menus, phone use, inspect, pockets, modal UI)
            var r = GameRoot.I;
            bool visible = r == null || (r.Mode == GameMode.Playing && r.PhoneMode != PhoneState.Use && !r.Inspecting && !r.PocketsOpen && !r.UiModal);
            var setting = GameSettings.Current.crosshair;
            if (visible != lastVisible || setting != lastSetting)
            {
                lastVisible = visible; lastSetting = setting;
                if (crosshairRoot != null) crosshairRoot.gameObject.SetActive(visible && setting != CrosshairSetting.Off);
                if (ring != null) ring.color = new Color(ring.color.r, ring.color.g, ring.color.b, setting == CrosshairSetting.DotOnly ? 0f : 1f);
                if (prompt != null) prompt.gameObject.SetActive(visible);
                if (holdFill != null) holdFill.gameObject.SetActive(visible);
            }
        }
    }
}
