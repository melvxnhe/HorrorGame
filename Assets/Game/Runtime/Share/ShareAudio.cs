// ShareAudio.cs  -  the rental e-scooter sounds (Design/Scooter/BUILD_PROMPT.md 8.3; DECISIONS SC-9). On the ShareSystem object: one set
// of 3D sources (FtfSource_Prop3D, Foley > Props) made once in Awake and moved onto the scooter that matters (the ridden or rented one,
// else the one a rent attempt was made on). Loops while ridden: hub-motor whine (pitch by speed, louder under throttle), solid-tyre
// roll, wind above 3 m/s (the bike's clip), brake rub (the bike's clip). One-shots: unlock chime (rented), error (refused), lock beep
// (returned, temporary stop), mode beep (pavement mode), low-battery beep (battery falls under 10 %), horn (Ride map Bell), stand
// (getting on / off). Clips are own synthesis (Tools/share_audio/share_audio.py, A92: no ElevenLabs for foley). No allocation per frame.
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class ShareAudio : MonoBehaviour
    {
        [Header("Wiring (filled by GameAssembler.Share)")]
        public ShareSystem system;
        public FtfAudioSourcePreset preset;
        [Tooltip("Mixer group name (S§2.1: Foley > Props).")] public string group = "Props";

        [Header("Clips")]
        public AudioClip motor, tyre, wind, brake, unlock, lockBeep, modeBeep, lowBattery, horn, error, stand;

        [Header("Levels (dB on the clip; first values, render-calibrated later)")]
        public float motorDb = -14f, tyreDb = -18f, windDb = -12f, brakeDb = -14f;
        public float unlockDb = -8f, lockDb = -8f, modeDb = -10f, lowDb = -8f, hornDb = -6f, errorDb = -8f, standDb = -12f;

        Transform rigT;
        AudioSource sMotor, sTyre, sWind, sBrake, sShot;
        ShareScooter at;
        bool wasLow, wasRidden; string lastRental = "";
        float lowT;

        public int Missing()
        {
            int n = 0;
            foreach (var c in new[] { motor, tyre, wind, brake, unlock, lockBeep, modeBeep, lowBattery, horn, error, stand }) if (c == null) n++;
            return n;
        }

        void Awake()
        {
            if (system == null) system = GetComponent<ShareSystem>();
            var root = FtfAudioRoot.Current;
            var g = root != null ? root.Group(group) : null;
            rigT = new GameObject("ShareAudioRig").transform; rigT.SetParent(transform, false);
            sMotor = Loop("Motor", motor, g); sTyre = Loop("Tyre", tyre, g); sWind = Loop("Wind", wind, g); sBrake = Loop("Brake", brake, g);
            sShot = Make("OneShot", g); sShot.loop = false;
        }

        void OnEnable()
        {
            BikeRider.BellRung += OnBell; BikeRider.RideChanged += OnRide;
            ShareScooter.RentTried += OnRent; ShareScooter.ModeChanged += OnMode;
            if (system != null && system.Model != null) system.Model.RideEnded += OnEnded;
        }

        void OnDisable()
        {
            BikeRider.BellRung -= OnBell; BikeRider.RideChanged -= OnRide;
            ShareScooter.RentTried -= OnRent; ShareScooter.ModeChanged -= OnMode;
            if (system != null && system.Model != null) system.Model.RideEnded -= OnEnded;
        }

        void Start() { if (system != null && system.Model != null) { system.Model.RideEnded -= OnEnded; system.Model.RideEnded += OnEnded; } }

        AudioSource Make(string n, UnityEngine.Audio.AudioMixerGroup g)
        {
            var go = new GameObject("Audio_" + n); go.transform.SetParent(rigT, false); go.transform.localPosition = new Vector3(0f, 0.4f, 0f);
            var s = go.AddComponent<AudioSource>();
            if (preset != null) preset.Apply(s); else { s.spatialBlend = 1f; s.minDistance = 1f; s.maxDistance = 60f; s.playOnAwake = false; }
            s.outputAudioMixerGroup = g;
            return s;
        }

        AudioSource Loop(string n, AudioClip c, UnityEngine.Audio.AudioMixerGroup g) { var s = Make(n, g); s.clip = c; s.loop = true; s.volume = 0f; return s; }

        static void Run(AudioSource s, float vol, float pitch)
        {
            if (s == null || s.clip == null) return;
            s.volume = vol; s.pitch = pitch;
            if (vol > 1e-4f) { if (!s.isPlaying) { s.timeSamples = 0; s.Play(); } }
            else if (s.isPlaying) s.Stop();
        }

        void Shot(AudioClip c, float db) { if (c != null && sShot != null) sShot.PlayOneShot(c, BikeAudio.Db(db)); }

        void MoveTo(ShareScooter s)
        {
            if (s == null || rigT == null) return;
            at = s;
            rigT.position = s.transform.position;
        }

        void OnRent(ShareScooter s, ShareRentResult r) { MoveTo(s); Shot(r == ShareRentResult.Ok ? unlock : error, r == ShareRentResult.Ok ? unlockDb : errorDb); }
        void OnMode(ShareScooter s, bool on) { MoveTo(s); Shot(modeBeep, modeDb); }
        void OnEnded(ShareReceipt rc) { Shot(lockBeep, lockDb); }
        void OnBell(Vector3 p) { var s = Ridden(); if (s != null) Shot(horn, hornDb); }
        void OnRide(bool on) { var s = Ridden(); if (s != null || wasRidden) Shot(stand, standDb); if (!on && wasRidden) Shot(lockBeep, lockDb); }

        ShareScooter Ridden()
        {
            if (system == null) return null;
            var s = system.RentalScooter;
            return s != null && s.Ridden ? s : null;
        }

        void Update()
        {
            if (system == null || system.Model == null) return;
            var s = system.RentalScooter;
            if (s != null) MoveTo(s); else if (at != null) rigT.position = at.transform.position;
            var r = s != null ? s.Rider : null;
            bool ridden = r != null && r.Riding;
            float v = ridden ? Mathf.Abs(r.Speed) : 0f;
            float top = s != null ? Mathf.Max(0.1f, s.Profile.topSpeed) : 5.56f;
            float u = Mathf.Clamp01(v / top);
            bool driving = ridden && r.Pedalling;                            // throttle open (BikeRider: pedal input with a moving scooter)
            float brk = ridden ? r.BrakeInput : 0f;
            Run(sMotor, ridden && (v > 0.2f || driving) ? BikeAudio.Db(motorDb) * (0.45f + 0.55f * (driving ? 1f : 0.4f)) * Mathf.Clamp01(0.3f + u) : 0f, 0.6f + 0.9f * u);
            Run(sTyre, ridden && v > 0.2f ? BikeAudio.Db(tyreDb) * Mathf.Pow(u, 0.8f) : 0f, 0.85f + 0.3f * u);
            Run(sWind, ridden && v > 3f ? BikeAudio.Db(windDb) * Mathf.Clamp01((v - 3f) / 2.5f) : 0f, 0.9f + 0.2f * u);
            Run(sBrake, ridden && brk > 0.05f && v > 0.3f ? BikeAudio.Db(brakeDb) * brk * Mathf.Clamp01(v / 2f) : 0f, 0.95f + 0.1f * u);
            // low battery: one beep when it falls under the threshold, then every 20 s while ridden
            lowT -= Time.deltaTime;
            bool low = s != null && s.Battery < system.Content.lowBattery;
            if (ridden && low && (!wasLow || lowT <= 0f)) { Shot(lowBattery, lowDb); lowT = 20f; }
            wasLow = low;
            wasRidden = r != null && r.Active;
        }
    }
}
