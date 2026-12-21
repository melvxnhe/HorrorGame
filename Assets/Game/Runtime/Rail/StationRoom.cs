// StationRoom.cs  -  the room tone of a station (finding 11-7, DECISIONS FR-13): the 2F hall and the roofed platforms had only the outdoor bed.
//   hall        inside the concourse boxes of RailLayout the 2D bed concourse_room plays and the outdoor bed goes down by HallBedDb
//   platforms   platform_hum (lamps, transformer) from three points under each roof, 3D, full level within 4 m
// Added by RailSounds.Start in the station scenes (no scene change). The boxes are IwIndoorZones and the bed offset is
// IwIndoorZone.BedOffsetAt, the rule the town layer uses for its buildings: whoever sets the offset sets the same number.
// Four box tests a second, no allocation per frame.
using Iwatsuki;
using UnityEngine;

namespace Game
{
    [DisallowMultipleComponent]
    public sealed class StationRoom : MonoBehaviour
    {
        // Loudness: evening bed R_E = -31.1 LUFS, night R_N = -39.6 (S§0). concourse_room measures -20.2, platform_hum -22.8 LUFS-I.
        public const float HallBedDb = -8f;                                        // outdoor bed inside the hall (glass front, open stairs)
        public const float HallDb = -14.9f, HumDb = -16.3f;                        // evening: R_E - 4 and R_E - 8
        public const float NightDb = -4f;                                          // both at night
        const float Ramp = 0.75f, Tick = 0.25f, HumMinDistance = 4f, LampY = 3f;   // ramp: S§4.2; LampY above the platform

        FtfAmbienceController amb;
        AudioSource hall;
        AudioSource[] hum = new AudioSource[0];
        float hallGain, humGain, tickT;
        bool inHall;

        void Start()
        {
            var g = GameRoot.I; var snd = RailSounds.I;
            string key = g != null ? g.sceneKey : "", station = GameScenes.StationOf(key);
            amb = FindFirstObjectByType<FtfAmbienceController>();
            foreach (var b in HallBoxes(station)) Zone(b);
            if (snd == null) return;
            float night = GameScenes.TimeOf(key) == "night" ? NightDb : 0f;
            hallGain = Mathf.Pow(10f, (HallDb + night) / 20f) * snd.GainOf("concourse_room");
            humGain = Mathf.Pow(10f, (HumDb + night) / 20f) * snd.GainOf("platform_hum");
            hall = snd.Loop("concourse_room", transform, RailGroup.Positional, HumMinDistance, 0f);
            var pts = HumPoints(station);
            hum = new AudioSource[pts.Length];
            for (int i = 0; i < pts.Length; i++)
            {
                hum[i] = snd.Loop("platform_hum", transform, RailGroup.Positional, HumMinDistance);
                hum[i].transform.position = pts[i];
                if (hum[i].clip != null) hum[i].time = hum[i].clip.length * i / pts.Length;      // the same file from several points: not in step
            }
        }

        void Update()
        {
            tickT -= Time.deltaTime;
            if (tickT <= 0f && amb != null)
            {
                tickT = Tick;
                float db = IwIndoorZone.BedOffsetAt(amb.ListenerPosition());
                inHall = db < 0f;
                amb.SetBedOffset(db);
            }
            float d = Time.deltaTime / Ramp;
            if (hall != null) hall.volume = Mathf.MoveTowards(hall.volume, inHall ? hallGain : 0f, d * hallGain);
            for (int i = 0; i < hum.Length; i++) hum[i].volume = Mathf.MoveTowards(hum[i].volume, humGain, d * humGain);
        }

        void Zone(Bounds b)
        {
            var go = new GameObject("Hall"); go.transform.SetParent(transform, false);
            go.transform.position = new Vector3(b.center.x, b.min.y, b.center.z);
            var z = go.AddComponent<IwIndoorZone>(); z.size = b.size; z.bedOffsetDb = HallBedDb;
        }

        /// <summary>The rooms of the 2F concourse (free and paid side, the gate line included).</summary>
        public static Bounds[] HallBoxes(string station)
        {
            if (station == RailNames.Higashi)
                return new[]
                {
                    Hall(new Vector2(RailLayout.Higashi.PaidX.x, RailLayout.Higashi.PassageX.x), RailLayout.Higashi.PaidZ),
                    Hall(RailLayout.Higashi.PassageX, RailLayout.Higashi.PassageZ),
                    Hall(RailLayout.Higashi.EastWingX, RailLayout.Higashi.EastWingZ),
                    Hall(RailLayout.Higashi.SouthDeckX, RailLayout.Higashi.SouthDeckZ),
                };
            return new[] { Hall(RailLayout.PassageX, RailLayout.PassageZ), Hall(RailLayout.PaidX, RailLayout.PaidZ) };
        }

        static Bounds Hall(Vector2 x, Vector2 z)
        {
            var b = new Bounds();
            b.SetMinMax(new Vector3(x.x, RailLayout.ConcourseY, z.x), new Vector3(x.y, RailLayout.ConcourseY + RailLayout.ConcourseCeiling, z.y));
            return b;
        }

        /// <summary>Three points under the roof of each platform, along its middle.</summary>
        public static Vector3[] HumPoints(string station)
        {
            float y = RailLayout.PlatformTopY + LampY;
            if (station == RailNames.Higashi)
            {
                float z = Mid(RailLayout.Higashi.IslandZ);
                return new[] { new Vector3(-38f, y, z), new Vector3(4f, y, z), new Vector3(46f, y, z) };
            }
            float a = Mid(RailLayout.P1Z), b = Mid(RailLayout.IslandZ);
            return new[]
            {
                new Vector3(-42f, y, a), new Vector3(0f, y, a), new Vector3(42f, y, a),
                new Vector3(-42f, y, b), new Vector3(0f, y, b), new Vector3(42f, y, b),
            };
        }
        static float Mid(Vector2 r) { return (r.x + r.y) * 0.5f; }
    }
}
