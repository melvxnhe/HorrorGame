// LookLabAudioKeys.cs  -  demo only. The debug keys of the ambience (S§10.3): R alarm clock start / stop, 6 spawn one car now (evening),
// 7 force the other bed level, 8 footsteps ep1Exact on/off (S§5.4), K big sting with pre-dip, Y soft sting, U located event (S§6.1), 9 options T1 on/off,
// 0 option T2 (rig-switch duck -12 dB / 0 dB; DECISIONS A10). Keys come from the key table (LookLabKeyMap / LookLabKeys, DECISIONS LL16); the actions are plain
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

        /// <summary>Key 9: options T1 on / off together: F6 plays the message sound and F5 fades the beds (DECISIONS A10, default off).</summary>
        public void PressOptionT1()
        {
            if (ui == null) return;
            bool on = !(ui.incomingMessageSound && ui.titleCardBedFade);
            ui.incomingMessageSound = on; ui.titleCardBedFade = on;
            Mark("9 option T1 " + (on ? "on" : "off"));
        }

        /// <summary>Key 0: option T2, the rig-switch duck between 0 dB (Ep 1) and -12 dB (DECISIONS A10).</summary>
        public void PressOptionT2()
        {
            if (ui == null) return;
            ui.rigSwitchDuckDb = ui.rigSwitchDuckDb < 0f ? 0f : -12f;
            Mark("0 option T2 duck " + ui.rigSwitchDuckDb.ToString("0") + " dB");
        }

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
        }
    }
}
