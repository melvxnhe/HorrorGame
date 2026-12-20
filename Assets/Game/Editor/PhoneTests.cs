// PhoneTests.cs  -  scene-free checks of the phone (Phase C, PLAN C3 / C7):
//   * the content JSON parses and every id resolves (messages: unique ids, delivery after / choice / cancelOn, attachClip, flags;
//     feed: unique ids, media files exist; places: unique ids, positions inside the map, snapped within 25 m of the walk graph);
//   * A* from P0 to the café (よたか珈琲店) is within 10 % of the walk along Route 122 (P0 -> r122 vertex 1 -> P7 -> café door);
//   * the world <-> map transform round-trips and gives the documented pixel for P7 (same formula as Tools/game/map/build_map.py);
//   * Town life M1: walking delivery (prefer walking, maxWaitSeconds), expiring choices, place triggers (file, ids, entry flag
//     and event), feed nearPlace ids, PhoneSave section migration;
//   * the messenger: a scripted Deliver updates the thread state (delivered, unread, notification event), Schedule + Tick
//     delivers after the typing time, Answer records the choice, sets its flag, schedules the follow-up and the 既読 timer.
// Prints FTF-CHECK lines; exit code 0 = no FAIL.  Run: Tools/unity/run_method.sh Game.EditorTools.PhoneTests.RunBatch
using System;
using System.Collections.Generic;
using System.IO;
using Iwatsuki.EditorTools;
using UnityEditor;
using UnityEngine;

namespace Game.EditorTools
{
    public static class PhoneTests
    {
        static int fails, passes;

        static void Check(string name, bool ok, object detail)
        {
            if (ok) passes++; else fails++;
            Debug.Log("FTF-CHECK phone " + name + ": " + (ok ? "PASS" : "FAIL") + " " + detail);
        }

        public static void RunBatch()
        {
            int code = 1;
            try { code = Run() ? 0 : 1; }
            catch (Exception e) { Debug.LogError("FTF-CHECK phone exception: " + e); code = 1; }
            EditorApplication.Exit(code);
        }

        [MenuItem("Tools/Game/Phone Tests")]
        static void Menu() { Run(); }

        public static bool Run()
        {
            fails = passes = 0;
            TextAsset Load(string n) { return AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PhoneContentDir + "/" + n); }
            var msgA = Load("messages.json"); var feedA = Load("feed.json"); var placesA = Load("places.json"); var graphA = Load("walkgraph.json");
            Check("content files present", msgA != null && feedA != null && placesA != null && graphA != null,
                (msgA != null) + "/" + (feedA != null) + "/" + (placesA != null) + "/" + (graphA != null));
            if (msgA == null || feedA == null || placesA == null || graphA == null) return Finish();

            var msgs = PhoneContent.Parse<MessagesFile>(msgA);
            var feed = PhoneContent.Parse<FeedFile>(feedA);
            var places = PhoneContent.Parse<PlacesFile>(placesA);
            var gfile = PhoneContent.Parse<WalkGraphFile>(graphA);
            Check("JSON parses", msgs.threads.Length > 0 && feed.clips.Length > 0 && places.places.Length > 0 && gfile.nodes.Length > 0,
                msgs.threads.Length + " threads, " + feed.clips.Length + " clips, " + places.places.Length + " places, " + gfile.nodes.Length + " nodes, " + gfile.edges.Length + " edges");

            CheckMessages(msgs, feed);
            CheckFeed(feed);
            var graph = new WalkGraph(gfile);
            CheckPlaces(places, graph);
            CheckTransform(graph.map);
            CheckRoute(places, graph);
            CheckMessenger(msgs);
            CheckTownLife(feed);
            return Finish();
        }

        static bool Finish()
        {
            Debug.Log("FTF-CHECK phone summary: " + passes + " PASS, " + fails + " FAIL");
            return fails == 0;
        }

        // ------------------------------------------------------------------ content ids
        static void CheckMessages(MessagesFile f, FeedFile feed)
        {
            var ids = new HashSet<string>(); var threadIds = new HashSet<string>(); int dup = 0;
            var choiceOf = new Dictionary<string, HashSet<string>>();
            foreach (var t in f.threads)
            {
                if (!threadIds.Add(t.id)) dup++;
                foreach (var m in t.messages)
                {
                    if (string.IsNullOrEmpty(m.id) || !ids.Add(m.id)) dup++;
                    var cs = new HashSet<string>(); foreach (var c in m.choices) if (!cs.Add(c.id)) dup++;
                    choiceOf[m.id] = cs;
                }
            }
            Check("messages: thread, message and choice ids unique", dup == 0, dup + " duplicates");
            var clipIds = new HashSet<string>(); foreach (var c in feed.clips) clipIds.Add(c.id);
            var bad = new List<string>();
            foreach (var t in f.threads)
                foreach (var m in t.messages)
                {
                    var d = m.delivery;
                    if (d != null && !string.IsNullOrEmpty(d.after) && d.after != "start" && !d.after.StartsWith("beat:") && !d.after.StartsWith("flag:") && !ids.Contains(d.after)) bad.Add(m.id + ".after=" + d.after);
                    if (d != null && !string.IsNullOrEmpty(d.choice) && (!choiceOf.ContainsKey(d.after ?? "") || !choiceOf[d.after].Contains(d.choice))) bad.Add(m.id + ".choice=" + d.choice);
                    if (d != null && !string.IsNullOrEmpty(d.cancelOn) && !ids.Contains(d.cancelOn)) bad.Add(m.id + ".cancelOn=" + d.cancelOn);
                    if (!string.IsNullOrEmpty(m.attachClip) && !clipIds.Contains(m.attachClip)) bad.Add(m.id + ".attachClip=" + m.attachClip);
                    if (m.from != "me" && m.from != "them") bad.Add(m.id + ".from=" + m.from);
                    if (m.HasChoices && m.from == "me") bad.Add(m.id + " choices on an outgoing message");
                    foreach (var c in m.choices) if (string.IsNullOrEmpty(c.replyText) && string.IsNullOrEmpty(c.text)) bad.Add(m.id + "." + c.id + " empty");
                }
            Check("messages: references resolve (after, choice, cancelOn, attachClip)", bad.Count == 0, bad.Count == 0 ? "all" : string.Join(", ", bad));
        }

        static void CheckFeed(FeedFile f)
        {
            var ids = new HashSet<string>(); int dup = 0; var missing = new List<string>();
            foreach (var c in f.clips)
            {
                if (!ids.Add(c.id)) dup++;
                if (c.media == null || !File.Exists("Assets/Game/" + c.media.path)) missing.Add(c.id);
            }
            Check("feed: clip ids unique", dup == 0, dup);
            Check("feed: media files exist", missing.Count == 0, missing.Count == 0 ? f.clips.Length + " files" : string.Join(", ", missing));
        }

        static void CheckPlaces(PlacesFile f, WalkGraph g)
        {
            var ids = new HashSet<string>(); int dup = 0; var far = new List<string>(); var outside = new List<string>();
            foreach (var p in f.places)
            {
                if (!ids.Add(p.id)) dup++;
                var px = g.map.ToPixel(p.Pos);
                if (px.x < 0 || px.y < 0 || px.x > g.map.width || px.y > g.map.height) outside.Add(p.id);
                var s = g.SnapTo(p.RouteTarget);
                if (s.distance > 25f) far.Add(p.id + " " + s.distance.ToString("0.0") + " m");
            }
            Check("places: ids unique", dup == 0, dup);
            Check("places: inside the map picture", outside.Count == 0, outside.Count == 0 ? "all" : string.Join(", ", outside));
            Check("places: route targets within 25 m of the walk graph", far.Count == 0, far.Count == 0 ? "all" : string.Join(", ", far));
            foreach (var need in new[] { "cafe", "station", "home", "shrine", "museum", "bell", "konbini" })
                if (!ids.Contains(need)) Check("places: has " + need, false, "missing");
        }

        // ------------------------------------------------------------------ map transform (build_map.py MapTransform)
        static void CheckTransform(MapTransform m)
        {
            Check("map: transform valid", m.Valid && m.ppm == 4f, "ppm " + m.ppm + ", " + m.width + "x" + m.height);
            float maxErr = 0f;
            var rnd = new System.Random(7);
            for (int i = 0; i < 200; i++)
            {
                var w = new Vector2(Mathf.Lerp(m.x0, m.x1, (float)rnd.NextDouble()), Mathf.Lerp(m.z0, m.z1, (float)rnd.NextDouble()));
                maxErr = Mathf.Max(maxErr, (m.ToWorld(m.ToPixel(w)) - w).magnitude);
            }
            Check("map: world -> pixel -> world round trip", maxErr < 1e-3f, maxErr.ToString("0.000000") + " m");
            var p7 = m.ToPixel(new Vector2(229f, -43f));
            var want = new Vector2((229f - m.x0) * m.ppm, (m.z1 + 43f) * m.ppm);
            Check("map: P7 pixel = ((229 - x0) * 4, (z1 + 43) * 4)", (p7 - want).magnitude < 1e-3f, p7 + " vs " + want);
            var uv = m.ToUv(new Vector2(m.x0, m.z1)); var corner = m.ToPixel(new Vector2(m.x0, m.z1));
            Check("map: top-left corner = pixel (0, 0), uv (0, 1)", corner.magnitude < 1e-3f && Mathf.Abs(uv.x) < 1e-5f && Mathf.Abs(uv.y - 1f) < 1e-5f, corner + " " + uv);
            Check("map: picture size = extent * ppm", Mathf.Abs((m.x1 - m.x0) * m.ppm - m.width) < 1f && Mathf.Abs((m.z1 - m.z0) * m.ppm - m.height) < 1f, m.width + "x" + m.height);
        }

        // ------------------------------------------------------------------ route
        static void CheckRoute(PlacesFile f, WalkGraph g)
        {
            PlaceDef cafe = null; foreach (var p in f.places) if (p.id == "cafe") cafe = p;
            if (cafe == null) { Check("route: café place present", false, "no 'cafe' in places.json"); return; }
            Vector2 p0 = Vector2.zero, v1 = new Vector2(0.45f, 2.37f), p7 = new Vector2(229f, -43f);   // fallback = layout values 2026-12-11
            try
            {
                var lay = IwLayout.Load();
                foreach (var r in lay.roads) if (r.id == "r122" && r.polyline != null && r.polyline.Count >= 3) { v1 = r.polyline[1]; p7 = r.polyline[2]; }
            }
            catch (Exception e) { Debug.LogWarning("FTF-CHECK WARN phone layout not readable, fallback reference points: " + e.Message); }
            float reference = (v1 - p0).magnitude + (p7 - v1).magnitude + (cafe.RouteTarget - p7).magnitude;
            var path = new List<Vector2>(); var kinds = new List<string>();
            float len = g.FindRoute(p0, cafe.RouteTarget, path, kinds);
            Check("route: A* P0 -> café found", len > 0f && path.Count >= 2, len.ToString("0.0") + " m, " + path.Count + " points");
            Check("route: within 10 % of the walk along Route 122", len > 0f && Mathf.Abs(len - reference) / reference < 0.10f, len.ToString("0.0") + " m vs " + reference.ToString("0.0") + " m");
            Check("route: polyline length matches", len > 0f && Mathf.Abs(RouteGuide.Length(path) - len) < 0.5f, RouteGuide.Length(path).ToString("0.0"));
            Check("route: remaining text", RouteGuide.RemainingText(240f) == "240 m · 3 min walk", RouteGuide.RemainingText(240f));
            string turn = RouteGuide.NextTurn(path, kinds, 0f, cafe.Label);
            Check("route: next-turn text in English", !string.IsNullOrEmpty(turn), turn);
            // a second call reuses the buffers and gives the same answer
            float len2 = g.FindRoute(p0, cafe.RouteTarget, path, kinds);
            Check("route: repeatable", Mathf.Abs(len2 - len) < 1e-3f, len2.ToString("0.0"));
        }

        // ------------------------------------------------------------------ messenger
        static void CheckMessenger(MessagesFile f)
        {
            var oldData = GameState.Data;
            try
            {
                GameState.Adopt(new SaveData());
                var save = new PhoneSave();
                var model = new MessengerModel(f, save);
                int delivered = 0, silent = 0, answered = 0;
                model.Delivered += (t, m, s) => { if (s) silent++; else delivered++; };
                model.Answered += (t, m, c) => answered++;
                model.StartIfFresh();
                int history = 0; foreach (var t in f.threads) foreach (var m in t.messages) if (m.history) history++;
                Check("messenger: history delivered silently at start", silent == history && model.TotalUnread() == 0, silent + "/" + history + ", unread " + model.TotalUnread());
                Check("messenger: start messages scheduled", save.pending.Count > 0, save.pending.Count + " pending");

                // scripted delivery: tencho_04 (back-door code) now
                MsgThread th = null; Msg target = null;
                foreach (var t in f.threads) foreach (var m in t.messages) if (target == null && m.Incoming && !m.history && !string.IsNullOrEmpty(m.deliverFlag)) { th = t; target = m; }
                if (target == null) foreach (var t in f.threads) foreach (var m in t.messages) if (target == null && m.Incoming && !m.history) { th = t; target = m; }
                if (target == null) { Check("messenger: a deliverable message exists", false, "none"); return; }
                int before = model.UnreadCount(th.id);
                bool ok = model.Deliver(th.id, target.id);
                Check("messenger: Deliver updates the thread", ok && model.IsDelivered(target.id) && model.UnreadCount(th.id) == before + 1 && delivered >= 1,
                    target.id + " delivered=" + model.IsDelivered(target.id) + ", unread " + before + " -> " + model.UnreadCount(th.id));
                if (!string.IsNullOrEmpty(target.deliverFlag)) Check("messenger: deliverFlag set", GameState.Flag(target.deliverFlag) == 1, target.deliverFlag);
                Check("messenger: Deliver twice is refused", !model.Deliver(th.id, target.id), "second call false");
                model.MarkThreadRead(th.id);
                Check("messenger: MarkThreadRead clears unread", model.UnreadCount(th.id) == 0, model.UnreadCount(th.id));

                // Schedule + Tick: arrives after delay + typing time
                Msg later = null; MsgThread lth = null;
                foreach (var t in f.threads) foreach (var m in t.messages) if (later == null && m.Incoming && !m.history && !model.IsDelivered(m.id) && !model.IsPending(m.id)) { later = m; lth = t; }
                if (later != null)
                {
                    float typing = MessengerModel.TypingSeconds(later.text);
                    model.Schedule(lth.id, later.id, 1f);
                    model.Tick(1f + typing - 0.05f);
                    bool notYet = !model.IsDelivered(later.id) && model.TypingIn(lth.id);
                    model.Tick(0.1f);
                    Check("messenger: Schedule + Tick delivers after delay + typing (" + typing.ToString("0.00") + " s)", notYet && model.IsDelivered(later.id), later.id);
                }

                // answer a message with choices
                Msg q = null; MsgThread qt = null;
                foreach (var t in f.threads) foreach (var m in t.messages) if (q == null && m.HasChoices) { q = m; qt = t; }
                if (q != null)
                {
                    model.Deliver(qt.id, q.id);
                    var c = q.choices[0];
                    int pendingBefore = save.pending.Count;
                    bool a = model.Answer(qt.id, q.id, c.id);
                    Check("messenger: Answer records the choice", a && model.AnswerOf(q.id) == c.id && answered == 1, q.id + " -> " + model.AnswerOf(q.id));
                    if (!string.IsNullOrEmpty(c.setFlag)) Check("messenger: choice flag set", GameState.Flag(c.setFlag) == 1, c.setFlag);
                    Check("messenger: 既読 timer / follow-ups scheduled", !qt.readsReplies || save.pending.Count > pendingBefore, pendingBefore + " -> " + save.pending.Count);
                    model.Tick(Mathf.Max(0f, qt.readDelay) + 0.1f);
                    Check("messenger: 既読 after readDelay", !qt.readsReplies || model.SeenByContact(qt.id, q.id), qt.readDelay + " s");
                    Check("messenger: second answer refused", !model.Answer(qt.id, q.id, c.id), "false");
                }
                // save round trip of the phone section
                var json = JsonUtility.ToJson(save);
                var back = JsonUtility.FromJson<PhoneSave>(json);
                Check("messenger: phone save JSON round trip", JsonUtility.ToJson(back) == json, json.Length + " chars");
            }
            finally { GameState.Adopt(oldData); }
        }

        // ------------------------------------------------------------------ Town life M1 (Design/TownLife/BUILD_PROMPT.md 5.4)
        static void CheckTownLife(FeedFile feed)
        {
            var oldData = GameState.Data;
            try
            {
                GameState.Adopt(new SaveData());
                // a synthetic thread: w (prefer walking, max 10 s), q (choices, expires after 5 s), e (follow-up to the silence)
                var f = new MessagesFile { threads = new[] { new MsgThread { id = "t", contact = "T", messages = new[] {
                    new Msg { id = "w", text = "hi", delivery = new MsgDelivery { after = "start", delaySeconds = 1f, prefer = "walking", maxWaitSeconds = 10f } },
                    new Msg { id = "q", text = "ok?", expiresAfter = 5f, choices = new[] { new MsgChoice { id = "y", text = "Yes", replyText = "Yes" } } },
                    new Msg { id = "e", text = "never mind", delivery = new MsgDelivery { after = "q", choice = MessengerModel.ExpiredChoice, delaySeconds = 0.5f } } } } } };
                var save = new PhoneSave();
                var m = new MessengerModel(f, save);
                m.StartIfFresh();
                float typing = MessengerModel.TypingSeconds("hi");
                m.WalkingOutdoors = false;
                for (int i = 0; i < 40; i++) m.Tick(0.1f);                                   // 4 s standing still
                Check("TL walking delivery: held while the player stands (4 s)", !m.IsDelivered("w") && !m.TypingIn("t"), "pending " + save.pending.Count + ", held " + (save.pending.Count > 0 ? save.pending[0].heldSeconds.ToString("0.0") : "-"));
                m.WalkingOutdoors = true;
                for (int i = 0; i < Mathf.CeilToInt((typing + 0.2f) / 0.1f); i++) m.Tick(0.1f);
                Check("TL walking delivery: arrives after the typing time once walking", m.IsDelivered("w"), "typing " + typing.ToString("0.00") + " s");
                var save2 = new PhoneSave(); var m2 = new MessengerModel(f, save2); m2.StartIfFresh(); m2.WalkingOutdoors = false;
                for (int i = 0; i < 130; i++) m2.Tick(0.1f);                                  // 13 s > 1 + maxWait 10 + typing
                Check("TL walking delivery: maxWaitSeconds ends the hold", m2.IsDelivered("w"), "13 s standing");

                m.Deliver("t", "q");
                Check("TL expiry: choice open after delivery", m.OpenChoice("t") != null, "q");
                m.Tick(5.1f);
                Check("TL expiry: the reply clock waits until the question was seen (review M5)", m.OpenChoice("t") != null && !m.IsExpired("q"), "answer " + m.AnswerOf("q"));
                m.MarkThreadRead("t");
                m.Tick(5.1f);
                Check("TL expiry: choices lapse after expiresAfter", m.OpenChoice("t") == null && m.IsExpired("q") && !m.Answer("t", "q", "y"), "answer " + m.AnswerOf("q"));
                m.Tick(0.5f + MessengerModel.TypingSeconds("never mind") + 0.1f);
                Check("TL expiry: the 'expired' follow-up arrives", m.IsDelivered("e"), "e");

                // place triggers
                var ta = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Game/Resources/place_triggers.json");
                var pf = PhoneContent.Parse<PlaceTriggerFile>(ta);
                var want = new[] { "crossing_p6", "cafe", "mound", "konbini", "plaza_p8" };
                var have = new HashSet<string>(); foreach (var p in pf.places) if (p != null) have.Add(p.id);
                var missing = new List<string>(); foreach (var w in want) if (!have.Contains(w)) missing.Add(w);
                Check("TL place triggers: file has the seeded real places", ta != null && missing.Count == 0, ta == null ? "no file" : missing.Count == 0 ? pf.places.Length + " places" : "missing " + string.Join(",", missing));
                var pt = new PlaceTriggers(pf); string entered = null; int enters = 0;
                pt.Entered += id => { entered = id; enters++; };
                var cafe = pt.Find("cafe");
                if (cafe != null)
                {
                    pt.Check(new Vector2(cafe.x + 200f, cafe.z), 0f, null);
                    pt.Check(new Vector2(cafe.x, cafe.z), 0f, null);
                    Check("TL place triggers: entry sets visited.cafe and raises Entered", GameState.Flag("visited.cafe") == 1 && entered == "cafe", "flag " + GameState.Flag("visited.cafe") + ", " + entered);
                    pt.Check(new Vector2(cafe.x + 1f, cafe.z), 0f, null);
                    Check("TL place triggers: staying inside is one entry", enters == 1, enters + " entries");
                }
                var badNear = new List<string>();
                foreach (var c in feed.clips) if (c != null && !string.IsNullOrEmpty(c.nearPlace) && !have.Contains(c.nearPlace)) badNear.Add(c.id + "->" + c.nearPlace);
                Check("TL feed: nearPlace ids are place triggers", badNear.Count == 0, badNear.Count == 0 ? "ok" : string.Join(", ", badNear));

                // PhoneSave section migration: an old file (no version, no heldSeconds) lifts to the current version
                var old = JsonUtility.FromJson<SaveData>("{\"saveVersion\":1,\"phone\":{\"battery\":50,\"pending\":[{\"threadId\":\"t\",\"messageId\":\"w\",\"delaySeconds\":2.0}]}}");
                var lifted = SaveSystem.Migrate(old);
                Check("TL save: old phone section migrates (version " + PhoneSave.CurrentVersion + ", heldSeconds 0)", lifted != null && lifted.phone.version == PhoneSave.CurrentVersion && lifted.phone.pending.Count == 1 && lifted.phone.pending[0].heldSeconds == 0f && lifted.phone.battery == 50,
                    lifted != null ? "v" + lifted.phone.version : "null");
                save.pending.Add(new PendingMessage { threadId = "t", messageId = "x", delaySeconds = 1f, heldSeconds = 3.5f });
                var back = JsonUtility.FromJson<PhoneSave>(JsonUtility.ToJson(save));
                Check("TL save: held time round-trips", back.pending.Count > 0 && Mathf.Approximately(back.pending[back.pending.Count - 1].heldSeconds, 3.5f), back.pending.Count);
            }
            finally { GameState.Adopt(oldData); }
        }
    }
}
