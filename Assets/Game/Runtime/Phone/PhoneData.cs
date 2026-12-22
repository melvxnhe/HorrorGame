// PhoneData.cs  -  the phone's authored data (Design/PhaseC/PLAN.md C3 / C7, RESEARCH_PHONE_INTERACTION.md R2-R4): JsonUtility
// classes for Assets/Game/Content/messages.json, feed.json, places.json and walkgraph.json, plus the world <-> map transform.
// The JSON files are placeholders of chapter "Shift 0" (PLAN 1 #14); places.json and walkgraph.json are written by
// Tools/game/map/build_map.py from the world layout (do not edit them by hand).
using System;
using UnityEngine;

namespace Game
{
    // ------------------------------------------------------------------ messages.json (ことづて)
    [Serializable] public class MessagesFile { public int version; public bool placeholder; public string chapter; public MsgThread[] threads = new MsgThread[0]; }

    [Serializable]
    public class MsgThread
    {
        public string id, contact, avatarColor = "#666666", avatarLetter = "?";
        [Tooltip("The contact reads the player's replies (既読 appears) after readDelay seconds.")] public bool readsReplies = true;
        public float readDelay = 2.5f;
        public Msg[] messages = new Msg[0];
    }

    [Serializable]
    public class Msg
    {
        public string id, from = "them", text = "";
        [Tooltip("Already in the thread at the start: no typing, no notification.")] public bool history;
        [Tooltip("A スキマ clip id shown as a link card under the text; tapping it opens the clip.")] public string attachClip = "";
        [Tooltip("Story flag set (to 1) when this message arrives.")] public string deliverFlag = "";
        public MsgChoice[] choices = new MsgChoice[0];
        [Tooltip("Town life M1: seconds after delivery when unanswered choices lapse (0 = never). The answer is then recorded as " +
                 "\"expired\", so a follow-up with delivery.choice = \"expired\" can react to the silence.")]
        public float expiresAfter;
        public MsgDelivery delivery = new MsgDelivery();
        public bool Incoming { get { return from != "me"; } }
        public bool HasChoices { get { return choices != null && choices.Length > 0; } }
    }

    [Serializable] public class MsgChoice { public string id, text, replyText, setFlag = ""; }

    [Serializable]
    public class MsgDelivery
    {
        [Tooltip("start | <message id> | beat:<id> | flag:<key>; empty = only by script (PhoneController.Deliver / Schedule).")] public string after = "";
        [Tooltip("Only after this answer to the 'after' message.")] public string choice = "";
        public float delaySeconds;
        [Tooltip("Dropped if this message id was answered before the delivery (one follow-up at most, RP R2).")] public string cancelOn = "";
        [Tooltip("Town life M1: \"walking\" = when its delay is over it waits (before the typing time) until the player has walked " +
                 "outdoors for 5 s, at most maxWaitSeconds. Empty = arrives on time.")] public string prefer = "";
        public float maxWaitSeconds = 180f;
        public bool PrefersWalking { get { return prefer == "walking"; } }
    }

    // ------------------------------------------------------------------ feed.json (スキマ)
    [Serializable] public class FeedFile { public int version; public bool placeholder; public ClipDef[] clips = new ClipDef[0]; }

    [Serializable]
    public class ClipDef
    {
        public string id, handle, caption, place;
        [Tooltip("When it was posted, \"yyyy-MM-dd HH:mm\" on the town's calendar (a new game starts 2025-08-15 17:58). The app shows the age " +
                 "by the game clock. Empty = no age.")] public string posted = "";
        public int likes, shares;
        public float duration = 8f;
        public string lockedUntilFlag = "";
        [Tooltip("Town life M1: a place id of place_triggers.json; while the player is within nearRadius metres of it, an unwatched " +
                 "clip moves up to the next position of the feed.")] public string nearPlace = "";
        public float nearRadius = 40f;
        public ClipMedia media = new ClipMedia();
        public ClipComment[] comments = new ClipComment[0];
    }

    [Serializable] public class ClipMedia { public string type = "still", path = "", poster = ""; public float[] pan = new float[0]; }
    [Serializable] public class ClipComment { public string handle, text; }

    // ------------------------------------------------------------------ places.json (みちしるべ)
    [Serializable] public class PlacesFile { public int version; public bool placeholder; public PlaceDef[] places = new PlaceDef[0]; }

    [Serializable]
    public class PlaceDef
    {
        public string id, name_ja = "", name_en = "", gloss = "", symbol = "", note = "";
        public float x, z, routeX, routeZ;
        public bool routable = true;
        public Vector2 Pos { get { return new Vector2(x, z); } }
        public Vector2 RouteTarget { get { return new Vector2(routeX, routeZ); } }
        /// <summary>Display name on the phone, in English (C-52): the English name, with the gloss of the player's own places in
        /// brackets (PLAN 1 #8) unless the name already says it ("Yotaka Coffee (Work)", "Iwatsuki Station", "Home"). Falls back to
        /// the Japanese name only when a place has no English name.</summary>
        public string Label
        {
            get
            {
                string n = !string.IsNullOrEmpty(name_en) ? name_en : name_ja;
                if (string.IsNullOrEmpty(n)) return gloss;
                if (string.IsNullOrEmpty(gloss) || n.IndexOf(gloss, System.StringComparison.OrdinalIgnoreCase) >= 0) return n;
                return n + " (" + gloss + ")";
            }
        }
    }

    // ------------------------------------------------------------------ walkgraph.json
    [Serializable]
    public class WalkGraphFile
    {
        public int version;
        public MapInfo map = new MapInfo();
        public RoadInfo[] roads = new RoadInfo[0];
        public GraphNode[] nodes = new GraphNode[0];
        public GraphEdge[] edges = new GraphEdge[0];
        /// <summary>The railway line of the picture, west to east (the player's dot in the train, MapLocation).</summary>
        public GraphNode[] railway = new GraphNode[0];
    }

    [Serializable] public class MapInfo { public float x0, z0, x1, z1; public int ppm = 4, width, height; public string day, night; }
    [Serializable] public class RoadInfo { public string id, name_ja, name_en, kind; }
    [Serializable] public class GraphNode { public float x, z; }
    [Serializable] public class GraphEdge { public int a, b; public float len, cost = 1f; public string kind, road; }

    /// <summary>World (x east, z north, metres; WORLD.md) to map picture and back. Mirrors build_map.py's MapTransform:
    /// px = (x - x0) * ppm, py = (z1 - z) * ppm (pixels, top-left origin); u = (x - x0) / (x1 - x0), v = (z - z0) / (z1 - z0).</summary>
    [Serializable]
    public struct MapTransform
    {
        public float x0, z0, x1, z1, ppm;
        public int width, height;

        public static MapTransform From(MapInfo m)
        {
            return new MapTransform { x0 = m.x0, z0 = m.z0, x1 = m.x1, z1 = m.z1, ppm = m.ppm, width = m.width, height = m.height };
        }

        /// <summary>Pixel of the map picture, origin top-left, y down.</summary>
        public Vector2 ToPixel(Vector2 world) { return new Vector2((world.x - x0) * ppm, (z1 - world.y) * ppm); }
        public Vector2 ToWorld(Vector2 pixel) { return new Vector2(pixel.x / ppm + x0, z1 - pixel.y / ppm); }
        /// <summary>Texture UV, origin bottom-left (Unity).</summary>
        public Vector2 ToUv(Vector2 world) { return new Vector2((world.x - x0) / (x1 - x0), (world.y - z0) / (z1 - z0)); }
        /// <summary>Local position under a map content RectTransform whose pivot is its top-left corner (1 unit = 1 pixel).</summary>
        public Vector2 ToLocal(Vector2 world) { var p = ToPixel(world); return new Vector2(p.x, -p.y); }
        public bool Valid { get { return ppm > 0 && x1 > x0 && z1 > z0; } }
    }

    /// <summary>Loads the phone's JSON content (TextAssets wired by the assembler; Resources-free).</summary>
    public static class PhoneContent
    {
        public static T Parse<T>(TextAsset a) where T : class, new()
        {
            if (a == null) return new T();
            try { var v = JsonUtility.FromJson<T>(a.text); return v ?? new T(); }
            catch (Exception e) { Debug.LogError("PhoneContent: " + a.name + " unreadable: " + e.Message); return new T(); }
        }

        public static Color ParseColor(string hex, Color fallback)
        {
            Color c; return !string.IsNullOrEmpty(hex) && ColorUtility.TryParseHtmlString(hex, out c) ? c : fallback;
        }
    }
}
