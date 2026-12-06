// LookLabAudioKeys.cs  -  demo only. The debug keys of the ambience (S§10.3): R alarm clock start / stop, 6 spawn one car now (evening),
// 7 force the other bed level. Keys come from the key table (LookLabKeyMap / LookLabKeys, DECISIONS LL16); the actions are plain
// FtfAmbienceController calls, so the audio capture scenarios call the same Press* methods. Every press leaves a `key` mark in the event log.
using UnityEngine;
using UnityEngine.InputSystem;

namespace LookLab
{
    public class LookLabAudioKeys : MonoBehaviour
    {
        public FtfAmbienceController ambience;
        public string LastAction { get; private set; }

        public void PressAlarm() { Mark("R alarm"); if (ambience != null) ambience.AlarmToggle(); }
        public void PressCar() { Mark("6 car"); if (ambience != null && !ambience.SpawnCarNow()) Debug.Log("LookLabAudioKeys: no car spawned (cars off or no spawner in this scene)"); }
        public void PressForceLevel() { Mark("7 force level"); if (ambience != null) ambience.ForceOtherLevel(); }

        void Mark(string what) { LastAction = what; FtfAudioEventLog.Mark("key", what); }

        void Update()
        {
            if (LookLabOverlayState.captureMode) return;          // audio renders press the keys through the Press* methods
            var kb = Keyboard.current; if (kb == null) return;
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioAlarm)) PressAlarm();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioCar)) PressCar();
            if (LookLabKeys.Pressed(kb, LookLabAction.AudioForceLevel)) PressForceLevel();
        }
    }
}
