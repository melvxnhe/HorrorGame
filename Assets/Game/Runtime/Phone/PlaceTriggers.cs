// PlaceTriggers.cs  -  story-time hooks by place (Town life M1, Design/TownLife/BUILD_PROMPT.md 5.4). Systems only: the file
// Assets/Game/Resources/place_triggers.json lists real places of the Iwatsuki layout (a circle or a box, optional facing); no story
// content is attached here (story rule, game-design memory). On every entry the controller fires the messenger beat
// "place:<id>" (messages.json: delivery.after = "beat:place:<id>"), and the first entry sets the story flag "visited.<id>".
// Checked four times a second; zero allocations after load.
using System;
using UnityEngine;

namespace Game
{
    [Serializable] public class PlaceTriggerFile { public int version; public bool placeholder; public PlaceTrigger[] places = new PlaceTrigger[0]; }

    [Serializable]
    public class PlaceTrigger
    {
        public string id = "", note = "";
        [Tooltip("Centre, world metres (x east, z north; WORLD.md).")] public float x, z;
        [Tooltip("Circle radius in metres; used when halfX / halfZ are 0.")] public float radius = 15f;
        [Tooltip("Axis-aligned box half sizes in metres (0 = circle).")] public float halfX, halfZ;
        [Tooltip("Facing yaw in degrees (0 = north, 90 = east); negative = any direction.")] public float facing = -1f;
        public float facingTolerance = 60f;
        [Tooltip("Fires only on foot: riding through does not count, getting off inside does (Design/Bike BUILD_PROMPT 9.1, BK-15).")]
        public bool requireOnFoot;

        public bool Contains(Vector2 p, float yaw)
        {
            float dx = p.x - x, dz = p.y - z;
            bool inside = halfX > 0f || halfZ > 0f ? Mathf.Abs(dx) <= halfX && Mathf.Abs(dz) <= halfZ : dx * dx + dz * dz <= radius * radius;
            if (!inside) return false;
            return facing < 0f || Mathf.Abs(Mathf.DeltaAngle(yaw, facing)) <= facingTolerance;
        }
    }

    public sealed class PlaceTriggers
    {
        public const string BeatPrefix = "place:", VisitedPrefix = "visited.";
        public const float Interval = 0.25f;
        public PlaceTriggerFile File { get; private set; }
        readonly bool[] inside;
        readonly string[] beatIds, flagKeys;
        float timer;

        /// <summary>(placeId) on every entry, after the beat was fired.</summary>
        public event Action<string> Entered;

        public PlaceTriggers(PlaceTriggerFile file)
        {
            File = file ?? new PlaceTriggerFile();
            if (File.places == null) File.places = new PlaceTrigger[0];
            int n = File.places.Length;
            inside = new bool[n]; beatIds = new string[n]; flagKeys = new string[n];
            for (int i = 0; i < n; i++) { var id = File.places[i] != null ? File.places[i].id : ""; beatIds[i] = BeatPrefix + id; flagKeys[i] = VisitedPrefix + id; }
        }

        public static PlaceTriggers Load()
        {
            var a = Resources.Load<TextAsset>("place_triggers");
            return new PlaceTriggers(PhoneContent.Parse<PlaceTriggerFile>(a));
        }

        public PlaceTrigger Find(string id)
        {
            foreach (var p in File.places) if (p != null && p.id == id) return p;
            return null;
        }

        /// <summary>A new game or a loaded save: everything counts as "outside" again (the next check may fire entries).</summary>
        public void Reset() { for (int i = 0; i < inside.Length; i++) inside[i] = false; timer = Interval; }

        /// <summary>Game time. pos = player (x, z), yaw in degrees.</summary>
        public void Tick(float dt, Vector2 pos, float yaw, PhoneController phone)
        {
            timer += dt;
            if (timer < Interval) return;
            timer = 0f;
            Check(pos, yaw, phone);
        }

        /// <summary>One check now (tests call it directly).</summary>
        public void Check(Vector2 pos, float yaw, PhoneController phone)
        {
            bool riding = GameRoot.I != null && GameRoot.I.Riding;
            for (int i = 0; i < File.places.Length; i++)
            {
                var p = File.places[i]; if (p == null || string.IsNullOrEmpty(p.id)) continue;
                bool now = p.Contains(pos, yaw) && !(p.requireOnFoot && riding);
                if (now && !inside[i])
                {
                    if (GameState.Flag(flagKeys[i]) == 0) GameState.SetFlag(flagKeys[i], 1);
                    if (phone != null) phone.FireBeat(beatIds[i]);
                    var h = Entered; if (h != null) h(p.id);
                }
                inside[i] = now;
            }
        }
    }
}
