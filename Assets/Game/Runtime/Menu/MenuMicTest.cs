// MenuMicTest.cs  -  the live test meter of Options > Microphone (RESEARCH_MENUS C.5; audio spec S§8). Sits on the microphone page, so it
// runs only while that page is visible. The game's FtfMicInput is suspended on the Menu rig (S§8.2 #5, A70); to test there, this
// component opens its OWN FtfMicInput (child object, no rig switcher, closed again when the page closes): the exception to A70 the
// research asks for (proposed DECISIONS row in the menus report). In the pause menu the game's mic may already be recording; then its
// meter is read and no second recording is opened. Meter law clamp01(1 + dBFS/35) (S§8.1); the mark shows the trigger threshold.
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class MenuMicTest : MonoBehaviour
    {
        [Tooltip("Own recorder for the test (inactive child, no switcher / menu rig).")]
        public FtfMicInput testMic;
        public FtfMicInput gameMic;
        public RectTransform meterFill, thresholdMark;
        public Graphic hitFlash;
        public TMP_Text status;

        FtfMicInput reading;
        bool ownOpen;
        float flash;
        int lastState = -2;

        public bool UsingOwnRecorder { get { return ownOpen; } }

        void OnEnable()
        {
            MenuSettingsApplier.FillMicDevices();
            bool gameLive = gameMic != null && gameMic.isActiveAndEnabled && !gameMic.Suspended && (gameMic.State == FtfMicState.Recording || gameMic.State == FtfMicState.Starting);
            if (gameLive) { reading = gameMic; ownOpen = false; }
            else if (testMic != null)
            {
                testMic.switcher = null; testMic.menuRig = null; testMic.openOnEnable = false;
                testMic.gameObject.SetActive(true);
                testMic.SetDevice(GameSettings.Current.micDevice);
                testMic.Open();
                reading = testMic; ownOpen = true;
            }
            lastState = -2;
        }

        void OnDisable()
        {
            if (ownOpen && testMic != null)
            {
                testMic.Close();
                testMic.gameObject.SetActive(false);
                // FtfMicInput.Current pointed at the test recorder; give it back to the game's mic (FtfMicTrigger falls back to Current)
                if (gameMic != null && gameMic.isActiveAndEnabled) { gameMic.enabled = false; gameMic.enabled = true; }
            }
            ownOpen = false; reading = null;
        }

        /// <summary>The device changed on the page: restart the own recorder on it.</summary>
        public void DeviceChanged()
        {
            if (ownOpen && testMic != null) { testMic.SetDevice(GameSettings.Current.micDevice); if (testMic.State == FtfMicState.Off) testMic.Open(); }
        }

        void Update()
        {
            float th = GameSettings.Current.micThresholdDb;
            if (thresholdMark != null)
            {
                float x = Mathf.Clamp01(1f + th / 35f);
                var a = thresholdMark.anchorMin; if (Mathf.Abs(a.x - x) > 1e-4f) { thresholdMark.anchorMin = new Vector2(x, a.y); thresholdMark.anchorMax = new Vector2(x, thresholdMark.anchorMax.y); }
            }
            float m = reading != null ? reading.Meter01 : 0f;
            if (meterFill != null) { var a = meterFill.anchorMax; if (Mathf.Abs(a.x - m) > 1e-4f) { a.x = m; meterFill.anchorMax = a; } }
            if (reading != null && reading.PeakDbfs > th) flash = 0.25f;
            flash -= Time.unscaledDeltaTime;
            if (hitFlash != null && hitFlash.enabled != flash > 0f) hitFlash.enabled = flash > 0f;
            int st = reading != null ? (int)reading.State : -1;
            if (status != null && st != lastState)
            {
                lastState = st;
                string s;
                if (reading == null) s = "No recorder";
                else if (reading.State == FtfMicState.Unavailable) s = "Microphone not available: " + reading.UnavailableReason;
                else if (reading.State == FtfMicState.Recording) s = ownOpen ? "Listening (test only)" : "Listening";
                else if (reading.State == FtfMicState.Starting) s = "Starting...";
                else s = "Off";
                status.text = s;
            }
        }
    }
}
