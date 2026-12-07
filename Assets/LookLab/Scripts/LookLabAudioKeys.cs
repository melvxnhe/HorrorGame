// LookLabAudioKeys.cs  -  demo only. The debug keys of the ambience (S§10.3): R alarm clock start / stop, 6 spawn one car now (evening),
// 7 force the other bed level, 8 footsteps ep1Exact on/off (S§5.4), K big sting with pre-dip, Y soft sting, U located event (S§6.1), 9 options T1 on/off,
// 0 option T2 (rig-switch duck -12 dB / 0 dB; DECISIONS A10), V mic meter show / hide + mic open / close, I inject a -5 dBFS mic frame (S§8.4), - next voice line in order (AM4c RB-9). Keys come from the key table (LookLabKeyMap / LookLabKeys, DECISIONS LL16); the actions are plain
// FtfAmbienceController calls, so the audio capture scenarios call the same Press* methods. Every press leaves a `key` mark in the event log.
using UnityEngine;
using UnityEngine.InputSystem;

namespace LookLab
{
    public class LookLabAudioKeys : MonoBehaviour
    {
        public FtfAmbienceController ambience;
        public FtfFootsteps footsteps;
        public FtfStingDirector director;
        public FtfUiAudio ui;
        public FtfMicInput mic;
        [Tooltip("AM4c RB-9: key - plays the next voice line through the glue (which shows the HUD, so the subtitle appears).")]
        public LookLabAudioGlue glue;
        [Tooltip("The meter instance (FtfLook.UI); its level comes from mic.onMeter as a persistent call (S§8.3).")]
        public FtfLevelMeter meter;
        public string LastAction { get; private set; }

        public void PressAlarm() { Mark("R alarm"); if (ambience != null) ambience.AlarmToggle(); }
        public void PressCar() { Mark("6 car"); if (ambience != null && !ambience.SpawnCarNow()) Debug.Log("LookLabAudioKeys: no car spawned (cars off or no spawner in this scene)"); }
        public void PressForceLevel() { Mark("7 force level"); if (ambience != null) ambience.ForceOtherLevel(); }

        /// <summary>Key 8 (S§10.3): FtfFootsteps.ep1Exact on / off for the human's A/B by ear (S§5.4).</summary>
        public void PressEp1Exact() { Mark("8 ep1Exact"); if (footsteps != null) footsteps.ToggleEp1Exact(); }

        /// <summary>Key K (S§10.3): PreScare now, big sting at +4.5 s, restore 10 s after the sting; pressed again: restore now.</summary>
        public void PressBigSting() { Mark("K big sting"); if (director != null) director.PressBigSting(); }
        /// <summary>Key Y: soft sting (evening swell, night low hit).</summary>
        public void PressSoftSting() { Mark("Y soft sting"); if (director != null) director.PressSoftSting(); }
        /// <summary>Key U: located 3D event at the emitter outside the hall window.</summary>
        public void PressLocated() { Mark("U located event"); if (director != null) director.PressLocated(); }

        /// <summary>Key 9: options T1 on / off together: F6 plays the message sound and F5 fades the beds (DECISIONS A10, default on since A106).</summary>
        public void PressOptionT1()
        {
            if (ui == null) return;
            bool on = !(ui.incomingMessageSound && ui.titleCardBedFade);
            ui.incomingMessageSound = on; ui.titleCardBedFade = on;
            Mark("9 option T1 " + (on ? "on" : "off"));
        }

        /// <summary>Capture scenarios (A106): set T1 explicitly instead of relying on the package default; same marks as the key.</summary>
        public void SetOptionT1(bool on)
        {
            if (ui == null) return;
            ui.incomingMessageSound = on; ui.titleCardBedFade = on;
            Mark("T1 set " + (on ? "on" : "off") + " (scenario)");
        }

        /// <summary>Capture scenarios (A106): set the T2 rig-switch duck (0 = off) explicitly.</summary>
        public void SetOptionT2(float db)
        {
            if (ui == null) return;
            ui.rigSwitchDuckDb = db;
            Mark("T2 set " + db.ToString("0") + " dB (scenario)");
        }

        /// <summary>Key 0: option T2, the rig-switch duck between 0 dB (Ep 1) and -12 dB (DECISIONS A10).</summary>
        public void PressOptionT2()
        {
            if (ui == null) return;
            ui.rigSwitchDuckDb = ui.rigSwitchDuckDb < 0f ? 0f : -12f;
            Mark("0 option T2 duck " + ui.rigSwitchDuckDb.ToString("0") + " dB");
        }

        /// <summary>Key V (S§8.4): shows the meter and opens the mic, or hides it and closes the mic (the mic is closed by default, S§8.2 #5).</summary>
        public void PressMicMeter()
        {
            bool on = meter != null ? !meter.Visible : !(mic != null && mic.Wanted);
            if (meter != null) meter.SetVisible(on);
            if (mic != null) { if (on) mic.Open(); else mic.Close(); }
            Mark("V mic meter " + (on ? "on" : "off") + (mic != null ? " (mic " + mic.State + (mic.State == FtfMicState.Unavailable ? ": " + mic.UnavailableReason : "") + ")" : " (no mic)"));
        }

        /// <summary>Key I (S§8.4): injects a -5 dBFS mic frame for one frame (meter jump + LoudPeak; the container has no microphone, M§9.9).</summary>
        public void PressMicInject() { Mark("I mic inject -5 dBFS"); if (mic != null) mic.Inject(-5f); }

        /// <summary>Key - (Minus, AM4c RB-9): the next voice line in order, with its subtitle (S§7); no dialogue logic.</summary>
        public void PressNextVoice() { Mark("- next voice line " + (glue != null ? glue.NextVoiceIndex.ToString() : "(no glue)")); if (glue != null) glue.PlayNextVoice(); }

        void Mark(string what) { LastAction = what; FtfAudioEventLog.Mark("key", what); }

        void Update()
        {
            if (LookLabOverlayState.captureMode) return;          // audio renders press the keys through the Press* methods
            var kb = Keyboard.current; if (kb == null) return;
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioAlarm)) PressAlarm();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioCar)) PressCar();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioForceLevel)) PressForceLevel();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioEp1Exact)) PressEp1Exact();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioBigSting)) PressBigSting();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioSoftSting)) PressSoftSting();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioLocated)) PressLocated();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioOptionT1)) PressOptionT1();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioOptionT2)) PressOptionT2();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioMicMeter)) PressMicMeter();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioMicInject)) PressMicInject();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioNextVoice)) PressNextVoice();
        }
    }
}
