// PhoneTests.cs  -  scene-free checks of the phone (Phase C, PLAN C3 / C7):
//   * the content JSON parses and every id resolves (messages: unique ids, delivery after / choice / cancelOn, attachClip, flags;
//     feed: unique ids, media files exist; places: unique ids, positions inside the map, snapped within 25 m of the walk graph);
//   * A* from P0 to the café (よたか珈琲店) is within 10 % of the walk along Route 122 (P0 -> r122 vertex 1 -> P7 -> café door);
//   * the world <-> map transform round-trips and gives the documented pixel for P7 (same formula as Tools/game/map/build_map.py);
//   * Town life M1: walking delivery (prefer walking, maxWaitSeconds), expiring choices, place triggers (file, ids, entry flag
//     and event), feed nearPlace ids, PhoneSave section migration;
//   * the messenger: a scripted Deliver updates the thread state (delivered, unread, notification event), Schedule + Tick
//     delivers after the typing time, Answer records the choice, sets its flag, schedules the follow-up and the 既読 timer;
//   * のりば (scooter rental app, Design/Scooter/BUILD_PROMPT.md 7, SC2): built by PhoneUiBuilder as the 4th app (index 3, dock of four),
//     key 4 opens it, "Service not available here" without a ShareSystem, sign-up with a wrong then a right quiz (and without the quiz
//     when the option is off), the ports list (3 core ports + the list-only station), Route sends a point destination to the map,
//     Rent only at the port, Reserve, and End ride disabled while the rental is not in a free slot;
//   * the full pass (DECISIONS FR-100 .. FR-109): the walk to the station, the dot in the rail scenes, the bus line, thread order,
//     cancelled and skipped messages, the wheel in an open question, map labels, the feed's ends, text boxes at least one line high.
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
            CheckLayoutReadable();                                               // FR H
            CheckMessenger(msgs);
            CheckTownLife(feed);
            CheckShareApp();
            CheckDock(placesA, graphA, feedA);
            CheckMapTaxi();

            CheckStationRoute(places, graph);
            CheckLocation(places, graph);
            var buses = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Iwatsuki/Layout/iwatsuki_buses.json");
            var poles = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Iwatsuki/Layout/iwatsuki_transit.json");
            Check("bus files present", buses != null && poles != null, (buses != null) + "/" + (poles != null));
            if (buses != null && poles != null) CheckBusLine(Iwatsuki.IwBusTimetable.FromJson(buses.text), JsonUtility.FromJson<PoleFile>(poles.text), places);
            CheckMessengerRules();
            CheckPhoneRules(placesA, graphA, feedA, buses);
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
            catch (Exception) { }                                                    // CheckLayoutReadable fails on it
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

        // ------------------------------------------------------------------ のりば app (Design/Scooter/BUILD_PROMPT.md 7, SC2)
        static bool HasBinding(UnityEngine.InputSystem.InputAction a, string path)
        {
            if (a == null) return false;
            foreach (var b in a.bindings) if (string.Equals(b.path, path, StringComparison.OrdinalIgnoreCase)) return true;
            return false;
        }

        static void CheckShareApp()
        {
            var oldData = GameState.Data;
            bool quiz0 = GameSettings.Current.shareQuiz, req0 = ShareModel.QuizRequired;
            GameObject phoneGo = null, shareGo = null;
            try
            {
                GameState.Adopt(new SaveData());
                GameSettings.Current.shareQuiz = true;
                var ta = AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.ShareJsonPath);
                var content = ShareContent.Load(ta != null ? ta.text : null);
                phoneGo = new GameObject("ShareAppTestPhone");
                var pc = phoneGo.AddComponent<PhoneController>();
                PhoneUiBuilder.Build(pc);
                var app = pc.apps != null && pc.apps.Length > 3 ? pc.apps[3] as ShareApp : null;
                Check("share app: built as the 4th app (index 3, id share, label " + content.appLabel + ")",
                    pc.apps.Length == 4 && app != null && app.appId == ShareApp.AppId && app.displayName == content.appLabel, pc.apps.Length + " apps");
                bool dock = pc.dockButtons.Length == 4 && pc.dockIcons.Length == 4;
                float gap = 0f; bool even = dock;
                for (int i = 0; dock && i < 4; i++)
                {
                    float x = ((RectTransform)pc.dockButtons[i].transform).anchoredPosition.x;
                    if (i == 1) gap = x - ((RectTransform)pc.dockButtons[0].transform).anchoredPosition.x;
                    if (i > 0 && Mathf.Abs(x - ((RectTransform)pc.dockButtons[i - 1].transform).anchoredPosition.x - gap) > 0.01f) even = false;
                }
                var letter = dock ? pc.dockButtons[3].GetComponentInChildren<TMPro.TextMeshProUGUI>(true) : null;
                Check("share app: dock of four icons, evenly spaced, N lettermark", dock && even && gap > 60f && letter != null && letter.text == content.appLetter,
                    "gap " + gap.ToString("0.0") + ", letter " + (letter != null ? letter.text : "-"));
                if (app == null) return;
                var map = pc.FindApp("map") as MapApp;
                if (map != null) map.Init(pc);
                app.Init(pc);

                GameInput.Ensure();
                bool key4 = HasBinding(GameInput.App4, "<Keyboard>/4");
                bool opened = pc.OpenAppAt(3) && pc.CurrentApp == app && GameState.Data.phone.lastApp == ShareApp.AppId;
                Check("share app: key 4 (App4 on <Keyboard>/4) switches to it (OpenAppAt(3))", key4 && opened, key4 + "/" + opened);

                app.Bind(null);
                Check("share app: no ShareSystem -> 'Service not available here'", app.Page == ShareAppPage.Unavailable && app.pageUnavailable.gameObject.activeSelf
                    && app.unavailableText.text == "Service not available here", app.Page);

                shareGo = new GameObject("ShareAppTestService");
                var sys = shareGo.AddComponent<ShareSystem>();
                sys.Init(content);
                var m = sys.Model;
                app.Bind(sys);
                Check("share app: sign-up first (age confirmation)", app.Page == ShareAppPage.SignUp && app.SignUpStep == ShareSignUpStep.Age && app.ageGroup.gameObject.activeSelf, app.Page + "/" + app.SignUpStep);
                app.ConfirmAge();
                int n = content.quiz.Count;
                Check("share app: the age tap starts the " + n + "-question quiz, one question per screen", app.SignUpStep == ShareSignUpStep.Quiz && n == 6
                    && app.quizProgress.text == "Question 1 of " + n && app.quizQuestion.text == content.quiz[0].q && app.answerTexts[2].text == content.quiz[0].a[2], app.quizProgress.text);
                for (int i = 0; i < n; i++) { var q = content.quiz[i]; app.Answer(i == 1 || i == 4 ? (q.correct + 1) % q.a.Length : q.correct); }
                Check("share app: a wrong set shows which were wrong and does not sign up", app.SignUpStep == ShareSignUpStep.Result && app.WrongCount == 2 && !m.SignedUp
                    && app.resultBody.text.Contains("2, 5") && app.retryButton.gameObject.activeInHierarchy, app.resultBody.text);
                app.RetryQuiz();
                Check("share app: retry starts again at question 1", app.SignUpStep == ShareSignUpStep.Quiz && app.QuizIndex == 0, app.QuizIndex);
                for (int i = 0; i < n; i++) app.Answer(content.quiz[i].correct);
                Check("share app: all answers right -> signed up (quiz passed), ports page", m.SignedUp && m.Data.quizPassed && app.Page == ShareAppPage.Ports, app.Page);

                int rows = 0, core = 0; for (int i = 0; i < app.portRows.Length; i++) if (app.portRows[i].gameObject.activeSelf) rows++;
                foreach (var d in content.ports) if (!d.listOnly) core++;
                int si = content.PortIndex("port_station");
                Check("share app: ports list shows the 3 core ports + the station", rows == 4 && core == 3 && si >= 0 && app.portRowName[si].text == content.Port("port_station").label, rows + " rows, " + core + " core");
                Check("share app: the station row is full with 0 scooters", si >= 0 && app.portRowInfo[si].text.Contains("Full") && app.portRowInfo[si].text.Contains("0 scooters"), si >= 0 ? app.portRowInfo[si].text : "-");
                int ai = content.PortIndex("port_a");
                Check("share app: a core row has free scooters, free slots and battery bars", ai >= 0 && app.portRowInfo[ai].text.Contains("3 free") && app.portRowInfo[ai].text.Contains("1 free slot")
                    && app.portRowBars[ai].text.Contains("■"), ai >= 0 ? app.portRowInfo[ai].text + " | " + app.portRowBars[ai].text : "-");

                var pb = content.Port("port_b");
                app.SelectPort("port_b");
                Check("share app: selecting a port opens its page", app.Page == ShareAppPage.Port && app.SelectedPort == "port_b" && app.portName.text.Contains(pb.label), app.portName.text);
                app.RouteTo("port_b");
                Check("share app: Route sends a point destination to the map and switches to it", map != null && map.HasPointDestination && (map.DestinationXZ - new Vector2(pb.x, pb.z)).sqrMagnitude < 1e-4f
                    && map.DestinationLabel.Contains(pb.label) && pc.CurrentApp == map && GameState.Data.phone.destinationId == "", map != null ? map.DestinationLabel : "no map");
                if (map != null) { map.SetDestination(null); Check("map: SetDestination(null) still clears a point destination", !map.HasDestination, map.DestinationLabel); }
                CheckStationRoute(app, map, pc);                                             // ---- FR C
                pc.OpenAppAt(3);
                Check("share app: Rent only within portRadius ('Go to the port' away from it)", !app.AtPort("port_b") && !app.RentEnabled && app.rentLabel.text == "Go to the port", app.rentLabel.text);
                var best = app.BestVehicle("port_b");
                bool reserved = app.ReserveAt("port_b");
                Check("share app: Reserve holds the best-battery free scooter and shows the minutes left", reserved && best != null && m.Data.reservedVehicle == best.id
                    && app.portStatus.text.Contains("min left"), (best != null ? best.id : "-") + ": " + app.portStatus.text);

                var r = sys.RentFromApp(best != null ? best.id : "");
                app.Refresh();
                Check("share app: a rental shows the ride page (minutes, fare, battery)", r == ShareRentResult.Ok && app.Page == ShareAppPage.Ride && app.rideMinutes.text == "0 min"
                    && app.rideFare.text == IcCard.YenEn(content.fareYen) + " so far" && app.rideBattery.text.StartsWith("Battery "), r + " " + app.rideFare.text);
                app.EndRide();
                Check("share app: End ride disabled without a free slot (hint shown)", !sys.CanReturnNow && !app.EndRideEnabled && app.Page == ShareAppPage.Ride
                    && app.rideHint.gameObject.activeSelf && app.rideHint.text == "Park in a free slot at a port", app.rideHint.text);
                // empty battery in the street: every line says that the ride may end here (R2G-2)
                m.SetBattery(m.Data.rentalVehicle, 0f);
                app.Refresh();
                Check("share app: empty battery -> the state says that the ride can end here, End ride is on, the hint says who collects it (R2G-2)", sys.CanReturnNow && app.EndRideEnabled
                    && app.rideState.text == "Battery empty: you can end the ride here" && app.rideHint.gameObject.activeSelf && app.rideHint.text.StartsWith("We collect the scooter"), app.rideState.text + " | " + app.rideHint.text);
                app.EndRide();
                Check("share app: the photo of a scooter in the street is not 'in its slot' (R2G-2)", app.Page == ShareAppPage.Return && app.photoHint.text == "Take a photo of the scooter", app.Page + " " + app.photoHint.text);
                var gone = sys.Return(true);
                typeof(ShareApp).GetProperty("LastReceipt").GetSetMethod(true).Invoke(app, new object[] { gone });
                typeof(ShareApp).GetField("returnStage", System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic).SetValue(app, 2);
                app.Refresh();
                Check("share app: the receipt names the street, not an id, and yen as everywhere (R2G-2, R2P-10)", gone != null && app.receiptText.text.Contains("To  Street (we collect it)")
                    && app.receiptText.text.Contains(IcCard.YenEn(gone.yen)) && !app.receiptText.text.Contains("¥"), app.receiptText.text.Replace("\n", " / "));
                app.CloseReceipt(); app.OpenReceipts();
                Check("share app: the receipts list too", app.receiptRows[0].text.Contains("→ street") && app.receiptRows[0].text.Contains(IcCard.YenEn(gone != null ? gone.yen : 0)), app.receiptRows[0].text.Replace("\n", " / "));

                m.NewGame();
                GameSettings.Current.shareQuiz = false; ShareModel.QuizRequired = false;
                app.Rebind(); app.Refresh();
                bool atAge = app.Page == ShareAppPage.SignUp && app.SignUpStep == ShareSignUpStep.Age;
                app.ConfirmAge();
                Check("share app: quiz option off -> the age tap signs up without the quiz", atAge && m.SignedUp && !m.Data.quizPassed && app.Page == ShareAppPage.Ports, app.Page);
            }
            catch (Exception e) { Check("share app: no exception", false, e.ToString()); }
            finally
            {
                if (shareGo != null) UnityEngine.Object.DestroyImmediate(shareGo);
                if (phoneGo != null) UnityEngine.Object.DestroyImmediate(phoneGo);
                GameSettings.Current.shareQuiz = quiz0; ShareModel.QuizRequired = req0;
                GameState.Adopt(oldData);
            }
        }

        // ---- FR H
        /// <summary>15-12: CheckRoute falls back to fixed points when the layout cannot be read; that is a failure, not a warning.</summary>
        static void CheckLayoutReadable()
        {
            string d = "no road r122"; bool ok = false;
            try { foreach (var r in IwLayout.Load().roads) if (r.id == "r122" && r.polyline != null) { d = r.polyline.Count + " points"; ok = r.polyline.Count >= 3; } }
            catch (Exception e) { d = e.Message; }
            Check("route: the reference walk comes from the layout (Route 122)", ok, d);
        }

        // ---- FR C
        /// <summary>のりば app: Route on the station row names the map's own place; a bare point out there has no walking route (03-6).</summary>
        static void CheckStationRoute(ShareApp app, MapApp map, PhoneController pc)
        {
            if (map == null) return;
            var set = typeof(PhoneController).GetProperty("Places").GetSetMethod(true); var old = pc.Places;
            set.Invoke(pc, new object[] { PhoneContent.Parse<PlacesFile>(AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PlacesJsonPath)) });
            app.RouteTo("port_station");
            Check("share app: Route on the station row goes to the map's station place", !map.HasPointDestination && GameState.Data.phone.destinationId == "station" && pc.CurrentApp == map,
                "'" + GameState.Data.phone.destinationId + "', " + map.DestinationLabel);
            map.SetDestination(null);
            set.Invoke(pc, new object[] { old });
        }
        // ---- end FR C

        // ---- FR D
        // the map's taxi button and the green pin (Design/FullReview 05-4, 05-V1; FR-41, FR-42): the real places and walk graph, the phone as
        // PhoneUiBuilder makes it, a TaxiDirector whose phase is set by hand (the taxi itself: TransitGameTests)
        static void CheckMapTaxi()
        {
            const System.Reflection.BindingFlags Any = System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Static | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public;
            var oldData = GameState.Data;
            GameObject phoneGo = null, taxiGo = null, camGo = null;
            var cur = typeof(TaxiDirector).GetProperty("Current", Any); var oldTaxi = TaxiDirector.Current;
            try
            {
                GameState.Adopt(new SaveData());
                TextAsset Load(string n) { return AssetDatabase.LoadAssetAtPath<TextAsset>(GameAssembler.PhoneContentDir + "/" + n); }
                var places = PhoneContent.Parse<PlacesFile>(Load("places.json"));
                camGo = new GameObject("MapTaxiCamera") { tag = "MainCamera" }; camGo.AddComponent<Camera>();
                camGo.transform.position = new Vector3(278f, 1.6f, -2f);                    // the last bus lets the player out near here
                phoneGo = new GameObject("MapTaxiPhone");
                var pc = phoneGo.AddComponent<PhoneController>();
                PhoneUiBuilder.Build(pc);
                typeof(PhoneController).GetProperty("Graph", Any).SetValue(pc, new WalkGraph(PhoneContent.Parse<WalkGraphFile>(Load("walkgraph.json"))));
                typeof(PhoneController).GetProperty("Places", Any).SetValue(pc, places);
                var map = pc.FindApp("map") as MapApp;
                taxiGo = new GameObject("MapTaxiDirector");
                var taxi = taxiGo.AddComponent<TaxiDirector>();
                taxi.SetPlacesForTests(places); taxi.EnsureInit();
                void Set(string field, object v) { typeof(TaxiDirector).GetField(field, Any).SetValue(taxi, v); }
                if (map == null || map.taxiButton == null) { Check("map taxi: the map app has its button", false, map != null); return; }
                map.busTimetable = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Iwatsuki/Layout/iwatsuki_buses.json");      // the assembler wires it: without it a stop has no strip
                map.Init(pc);
                var b = map.taxiButton;
                bool Offered() { map.Tick(0.02f, true); return b.gameObject.activeSelf; }

                // in the hand the map has no button that does nothing: the card names the key that brings the phone close (R2P-8)
                map.SetDestination(null); map.Tick(0.02f, true); bool near = map.destButton.gameObject.activeSelf && map.remaining.text == "";
                map.Tick(0.02f, false); bool away = !map.destButton.gameObject.activeSelf; string say = map.remaining.text;
                map.SetDestination("home"); map.Tick(0.02f, false); bool route = !map.destButton.gameObject.activeSelf && !map.remaining.text.StartsWith("Hold"); map.SetDestination(null);
                map.OnPhoneState(PhoneState.Use); bool back = map.destButton.gameObject.activeSelf && map.remaining.text == "";
                Check("map: in the hand no dead button, the card says how to choose; both change back close up (R2P-8)", near && away && route && back && say == "Hold " + GameInput.KeyLabel(GameInput.PhoneFocus) + " to choose", near + " / " + away + " / " + route + " / " + back + ", '" + say + "'");
                map.SetDestinationPoint(new Vector2(143f, -30f), "Somewhere"); bool point = Offered();
                map.SetDestination("bell"); bool bell = Offered();
                map.SetDestination(null); bool none = Offered();
                map.SetDestination("bus_museum"); bool busStop = Offered();
                map.SetDestination("station"); taxi.stationEnabled = false; bool noStation = Offered(); taxi.stationEnabled = true; bool station = Offered();
                map.SetDestination("home"); bool home = Offered();
                Check("map taxi: the button is there for a place taxis drive to, the station by its switch, and not for a bare point, the bell, a bus stop (its strip) or nothing",
                      home && station && !noStation && !point && !bell && !none && !busStop && map.taxiText.text == MapApp.TaxiCall && b.interactable,
                      "home " + home + ", station " + station + "/" + noStation + ", point " + point + ", bell " + bell + ", none " + none + ", bus " + busStop + ", \"" + map.taxiText.text + "\"");

                // on its way: the wait in minutes, then no number, and a press calls it off (not the second half of a double press)
                Set("phase", TaxiPhase.Called); Set("called", true); Set("callWait", 1.6f); Set("callElapsed", 0f);
                map.Tick(0.02f, true); string two = map.taxiText.text;
                Set("callElapsed", 0.9f); map.Tick(0.02f, true); string one = map.taxiText.text;
                map.SetDestination(null); bool stays = Offered() && b.interactable;          // the taxi can be called off without a destination
                Set("phase", TaxiPhase.Approaching); map.Tick(0.02f, true); string coming = map.taxiText.text;
                // a bus stop looked at meanwhile: the button stays, under the strip, and goes back up without it
                var br = (RectTransform)b.transform; float top = br.anchoredPosition.y;
                map.SetDestination("bus_museum"); bool withStop = Offered() && b.interactable && map.taxiText.text == MapApp.TaxiComing, strip = map.busStrip.gameObject.activeSelf; float low = br.anchoredPosition.y;
                map.SetDestination("home"); map.Tick(0.02f, true);
                Check("map taxi: a bus stop as the destination leaves the button of a taxi on its way, below the bus times", withStop && strip && low < map.busStrip.offsetMin.y && Mathf.Approximately(br.anchoredPosition.y, top),
                      "button " + withStop + ", strip " + strip + ", " + top + " -> " + low + " -> " + br.anchoredPosition.y);
                map.SetDestination(null);
                Set("phase", TaxiPhase.Called);
                var calledAt = typeof(MapApp).GetField("taxiCalledAt", Any);
                calledAt.SetValue(map, Time.unscaledTime); string twice = map.CallTaxi(); bool kept = taxi.Phase == TaxiPhase.Called;
                calledAt.SetValue(map, Time.unscaledTime - 5f); string off = map.CallTaxi();
                Check("map taxi: \"Taxi in 2 min\", \"in 1 min\", \"coming\", each with Cancel; a press calls it off, a double press does not",
                      two == "Taxi in 2 min · Cancel" && one == "Taxi in 1 min · Cancel" && coming == MapApp.TaxiComing && stays && twice != null && kept && off == null && taxi.Phase == TaxiPhase.Idle,
                      two + " / " + one + " / " + coming + ", stays " + stays + ", twice " + twice + ", off " + (off ?? "ok") + ", " + taxi.Phase);
                bool fits = map.taxiText.GetPreferredValues(two).x <= 196f && map.taxiText.GetPreferredValues(MapApp.TaxiComing).x <= 196f;
                Check("map taxi: both lines fit the wider button (212 less its margins)", fits, map.taxiText.GetPreferredValues(two).x.ToString("0"));

                // where it stops: green pin and route from the moment it is sent until the player sits in it, also with the phone in hand
                var stop = new Vector3(286f, 0f, -4f);
                map.Tick(0.02f, false); bool before = map.TaxiPinShown;
                Set("ride", new Iwatsuki.IwRide()); Set("pickupPoint", stop); Set("phase", TaxiPhase.Approaching);
                map.Tick(0.02f, false); bool shown = map.TaxiPinShown; int corners = map.TaxiPath.Count;
                Set("phase", TaxiPhase.AtPickup); map.Tick(0.02f, true); bool here = map.TaxiPinShown && map.taxiText.text == MapApp.TaxiHere && !b.interactable;
                Set("phase", TaxiPhase.Choosing); map.Tick(0.02f, true); bool after = map.TaxiPinShown || b.gameObject.activeSelf;
                Set("phase", TaxiPhase.Approaching); map.Tick(0.02f, false); bool again = map.TaxiPinShown;
                Set("ride", null); Set("phase", TaxiPhase.Idle); map.Tick(0.02f, false); bool gone = !map.TaxiPinShown;
                Check("map taxi: a green pin and a walking route to the taxi's stop while it comes and waits, gone once the player sits in it or it is off",
                      !before && shown && corners >= 2 && here && !after && again && gone, before + " " + shown + " " + corners + " corners, here " + here + ", after " + after + ", again " + again + ", gone " + gone);
            }
            catch (Exception e) { Check("map taxi: no exception", false, e.ToString()); }
            finally
            {
                cur.GetSetMethod(true).Invoke(null, new object[] { oldTaxi });
                if (taxiGo != null) UnityEngine.Object.DestroyImmediate(taxiGo);
                if (phoneGo != null) UnityEngine.Object.DestroyImmediate(phoneGo);
                if (camGo != null) UnityEngine.Object.DestroyImmediate(camGo);
                GameState.Adopt(oldData);
            }
        }

        // ------------------------------------------------------------------ the full pass (DECISIONS FR-100 .. FR-109)
        static PlaceDef PlaceOf(PlacesFile f, string id) { foreach (var p in f.places) if (p != null && p.id == id) return p; return null; }

        static void CheckStationRoute(PlacesFile f, WalkGraph g)
        {
            var st = PlaceOf(f, "station");
            var path = new List<Vector2>(); var kinds = new List<string>();
            float len = st != null && st.routable ? g.FindRoute(Vector2.zero, st.RouteTarget, path, kinds) : -1f;
            Check("station: walking route from P0 past the hoarding", len > 100f && len < 140f && (path[path.Count - 1] - st.RouteTarget).magnitude < 1f, len.ToString("0.0") + " m");
            // GameAssembler.Rail StationEdge: centre (-58.4, -64), the walk to the station starts there
            Check("station: the route ends in front of the station edge", st != null && (st.RouteTarget - new Vector2(-58.4f, -64f)).magnitude < 3f, st != null ? st.RouteTarget.ToString() : "-");
        }

        static void CheckLocation(PlacesFile f, WalkGraph g)
        {
            var loc = new MapLocation(g, f);
            var st = PlaceOf(f, "station");
            Check("location: railway line and station pin known", loc.Valid && st != null, g.Railway.Length + " points");
            if (!loc.Valid || st == null) return;
            Vector2 a = g.Railway[0], b = g.Railway[g.Railway.Length - 1], d = (b - a).normalized;
            float off = Mathf.Abs((st.Pos.x - a.x) * d.y - (st.Pos.y - a.y) * d.x);
            Check("location: the station pin lies on the railway line", off < 3f, off.ToString("0.00") + " m");
            var e = loc.FromStationScene(new Vector2(70f, 0f)) - st.Pos;
            Check("location: the station scene lies on its pin, +x along the line", (loc.FromStationScene(Vector2.zero) - st.Pos).magnitude < 0.01f && Mathf.Abs(e.magnitude - 70f) < 0.1f && e.x > 40f && e.y > 40f, e);
            Check("location: a view along +x points north-east on the map", Mathf.Abs(loc.FromRailYaw(90f) - 47f) < 0.5f, loc.FromRailYaw(90f).ToString("0.0"));
            // the ride's profile: Accel, one running speed (at most VMax), Brake; 2.4 km in 150 s or more end at 2.4 km, in 40 s the train just brakes
            float worst = 0f, short0 = 0f;
            foreach (float total in new[] { 40f, 150f, 180f })
            {
                float sum = 0f, top = MapLocation.Travelled(total * 0.5f + 0.5f, total, 2400f) - MapLocation.Travelled(total * 0.5f - 0.5f, total, 2400f);
                for (int i = 0; i < Mathf.RoundToInt(total * 50f); i++)
                {
                    float t = (i + 0.5f) / 50f;
                    sum += Mathf.Min(Mathf.Min(RailLayout.Accel * t, total < 60f ? RailLayout.VMax : top), RailLayout.Brake * (total - t)) / 50f;
                    worst = Mathf.Max(worst, Mathf.Abs(sum - MapLocation.Travelled((i + 1) / 50f, total, 2400f)));
                }
                if (total > 60f) short0 = Mathf.Max(short0, Mathf.Abs(sum - 2400f));
            }
            Check("location: metres run = the speed profile of the ride, over the whole leg", worst < 1f && short0 < 2f, worst.ToString("0.000") + " m, end " + short0.ToString("0.0") + " m off");
            float out0 = MapLocation.MetresEast(RailNames.Iwatsuki, RailNames.Higashi, 0f, 150f), out1 = MapLocation.MetresEast(RailNames.Iwatsuki, RailNames.Higashi, 150f, 150f);
            float in0 = MapLocation.MetresEast(RailNames.Higashi, RailNames.Iwatsuki, 0f, 150f), in1 = MapLocation.MetresEast(RailNames.Higashi, RailNames.Iwatsuki, 150f, 150f);
            Check("location: 0 m at Iwatsuki, 2.4 km at Higashi-Iwatsuki, both ways", Mathf.Abs(out0) < 1f && Mathf.Abs(out1 - 2400f) < 2f && Mathf.Abs(in0 - 2400f) < 2f && Mathf.Abs(in1) < 1f, out0 + " / " + out1 + " / " + in0 + " / " + in1);
            Check("location: a westbound train is west of the station", MapLocation.MetresEast(RailNames.Iwatsuki, RailNames.Shichiri, 60f, 200f) < -300f, MapLocation.MetresEast(RailNames.Iwatsuki, RailNames.Shichiri, 60f, 200f));
            Check("location: on the picture 20 s after the departure, off it after 60 s", loc.OnPicture(loc.OnLine(MapLocation.MetresEast(RailNames.Iwatsuki, RailNames.Higashi, 20f, 150f)))
                && !loc.OnPicture(loc.OnLine(MapLocation.MetresEast(RailNames.Iwatsuki, RailNames.Higashi, 60f, 150f))), loc.OnLine(MapLocation.MetresEast(RailNames.Iwatsuki, RailNames.Higashi, 20f, 150f)));
        }

        [Serializable] class PoleFile { public PoleRow[] poles = new PoleRow[0]; }
        [Serializable] class PoleRow { public string stop = ""; public int dir; public float[] pos = new float[0]; }

        static void CheckBusLine(Iwatsuki.IwBusTimetable tt, PoleFile pf, PlacesFile places)
        {
            for (int dir = 0; dir < 2; dir++)
            {
                // the last stop with a pole in this direction: the one the first run reaches last
                string last = null; int lm = -1; int boardable = 0;
                foreach (var p in pf.poles)
                {
                    if (p.dir != dir) continue;
                    var row = tt.Stop(p.stop); if (row == null) continue;
                    if (row.departures[dir].minutes[0] > lm) { lm = row.departures[dir].minutes[0]; last = p.stop; }
                    if (tt.Boardable(p.stop, dir)) boardable++;
                }
                Check("bus: nobody boards at the last town stop of direction " + dir, last != null && !tt.Boardable(last, dir) && boardable == 1, last + ", " + boardable + " stop(s) with boarding");
            }
            string bad = null; int lines = 0;
            foreach (var stop in new[] { "museum", "honcho3" })
                for (int m = 400; m < 1200; m += 7)
                {
                    string l = MapApp.BusLine(tt, stop, m, true); lines++;
                    foreach (char ch in l) if (ch > 0x2FF) bad = l;
                    if (l.Contains("·")) bad = l;
                }
            Check("bus: the line is English and names one direction", bad == null, bad ?? lines + " lines");
            Check("bus: at the start of the game the last bus is still to come", MapApp.BusLine(tt, "museum", SaveData.StartClock, true) == "Next bus 18:17 to Funai 1-chome", MapApp.BusLine(tt, "museum", SaveData.StartClock, true));
            Check("bus: after the last one / at the weekend", MapApp.BusLine(tt, "museum", 1100f, true) == "No more buses today" && MapApp.BusLine(tt, "museum", 600f, false) == "No buses today (weekdays only)", "texts");
            foreach (var p in places.places)
            {
                if (p == null || p.symbol != "bus") continue;
                PoleRow at = null; float best = 1e9f;
                foreach (var q in pf.poles) if (q.pos.Length > 2) { float d = (new Vector2(q.pos[0], q.pos[2]) - p.RouteTarget).magnitude; if (d < best) { best = d; at = q; } }
                Check("bus: " + p.id + " leads to a pole with boarding", at != null && best < 1f && "bus_" + at.stop == p.id && tt.Boardable(at.stop, at.dir), at != null ? at.stop + " dir " + at.dir : "-");
            }
        }

        static MsgDelivery After(string after, float delay, string cancelOn = "") { return new MsgDelivery { after = after, delaySeconds = delay, cancelOn = cancelOn }; }
        static MsgChoice[] YesNo() { return new[] { new MsgChoice { id = "y", text = "Yes", replyText = "Yes" }, new MsgChoice { id = "n", text = "No", replyText = "No" } }; }
        static string Order(MessengerModel m) { var l = new List<string>(); m.VisibleThreads(l); return string.Join(",", l.ToArray()); }

        /// <summary>Thread order, cancelOn at the moment of the answer, and skipped time (FR-104, FR-105). No Unity objects.</summary>
        static void CheckMessengerRules()
        {
            var oldData = GameState.Data;
            try
            {
                GameState.Adopt(new SaveData());
                var f = new MessagesFile { threads = new[] {
                    new MsgThread { id = "a", contact = "A", messages = new[] { new Msg { id = "a1", text = "old", history = true }, new Msg { id = "a2", text = "new" }, new Msg { id = "a3", text = "newer" } } },
                    new MsgThread { id = "b", contact = "B", messages = new[] { new Msg { id = "b1", text = "old", history = true }, new Msg { id = "q", text = "ok?", choices = YesNo() },
                        new Msg { id = "nag", text = "hello?", delivery = After("", 0f, "q") }, new Msg { id = "q2", text = "sure?", expiresAfter = 1f, choices = YesNo() }, new Msg { id = "nag2", text = "well?", delivery = After("", 0f, "q2") } } } } };
                var save = new PhoneSave(); var m = new MessengerModel(f, save); m.StartIfFresh();
                m.Deliver("a", "a2");
                string o1 = Order(m);
                m.Deliver("b", "q"); string o2 = Order(m);
                m.Deliver("a", "a3"); string o3 = Order(m);
                m.Schedule("b", "nag", 0.5f); m.Tick(0.6f);
                bool typing = m.TypingIn("b");
                m.Answer("b", "q", "y"); string o4 = Order(m);
                Check("messenger: the thread with the newest message or reply is on top", o1 == "a,b" && o2 == "b,a" && o3 == "a,b" && o4 == "b,a", o1 + " | " + o2 + " | " + o3 + " | " + o4);
                Check("messenger: an answer stops the typing of a cancelled message at once", typing && !m.TypingIn("b") && !m.IsPending("nag"), "typing before " + typing + ", after " + m.TypingIn("b"));
                Check("messenger: a cancelled message is not scheduled any more", !m.Schedule("b", "nag", 1f) && !m.IsPending("nag"), "refused");
                m.Deliver("b", "q2"); m.MarkThreadRead("b"); m.Schedule("b", "nag2", 100f); m.Tick(1.2f);
                Check("messenger: a lapsed question cancels, too", m.IsExpired("q2") && !m.IsPending("nag2"), m.AnswerOf("q2"));

                // skipped time: three messages fall due, one stays ahead
                var g = new MessagesFile { threads = new[] { new MsgThread { id = "t", contact = "T", messages = new[] {
                    new Msg { id = "s2", text = "two", delivery = After("start", 500f) }, new Msg { id = "s1", text = "one", delivery = After("start", 200f) }, new Msg { id = "s3", text = "three", delivery = After("start", 5000f) },
                    new Msg { id = "w", text = "walk", delivery = new MsgDelivery { after = "start", delaySeconds = 10f, prefer = "walking", maxWaitSeconds = 600f } } } } } };
                var gs = new PhoneSave(); var k = new MessengerModel(g, gs); k.StartIfFresh();
                var came = new List<string>(); var when = new List<float>(); float now = 0f;
                k.Delivered += (t, x, s) => { came.Add(x.id); when.Add(now); };
                k.Skip(3600f);
                for (int i = 0; i < 300; i++) { now += 0.1f; k.Tick(0.1f); }
                bool apart = when.Count == 3 && when[0] > 2.5f; for (int i = 1; i < when.Count; i++) if (when[i] - when[i - 1] < 3.5f) apart = false;
                Check("messenger: after a skipped hour the due messages arrive one after the other, in their order", apart && string.Join(",", came.ToArray()) == "w,s1,s2", string.Join(",", came.ToArray()) + " at " + string.Join(" / ", when.ConvertAll(x => x.ToString("0.0")).ToArray()));
                float left = gs.pending.Count == 1 ? gs.pending[0].delaySeconds : -1f;
                Check("messenger: a message further ahead comes an hour sooner", !k.IsDelivered("s3") && Mathf.Abs(left - (5000f + MessengerModel.TypingSeconds("three") - 3600f - 30f)) < 1f, left.ToString("0.0") + " s left");
                var hs = new PhoneSave(); var h = new MessengerModel(g, hs); h.StartIfFresh();
                h.Skip(60f); for (int i = 0; i < 100; i++) h.Tick(0.1f);
                PendingMessage hw = null; foreach (var p in hs.pending) if (p.messageId == "w") hw = p;
                Check("messenger: a message that waits for a walk still waits after a short skip", hw != null && hw.heldSeconds > 45f && hw.heldSeconds < 70f, hw != null ? hw.heldSeconds.ToString("0.0") + " s held" : "delivered");
            }
            finally { GameState.Adopt(oldData); }
        }

        static object Invoke(object o, string method, params object[] a)
        {
            var mi = o.GetType().GetMethod(method, System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Public);
            if (mi == null) throw new MissingMethodException(o.GetType().Name + "." + method);
            return mi.Invoke(o, a);
        }

        /// <summary>The built phone with a GameRoot, a stand-in player and the real content (the messages are a test file).</summary>
        static void CheckPhoneRules(TextAsset placesA, TextAsset graphA, TextAsset feedA, TextAsset buses)
        {
            if (GameRoot.I != null) { Debug.LogWarning("FTF-CHECK WARN phone: a GameRoot is running, the phone rules are not checked"); return; }
            var oldData = GameState.Data; var oldCam = Camera.main;
            GameObject rootGo = null, eye = null, phoneGo = null, rideGo = null; GameRoot game = null; PhoneController pc = null; RideController ride = null;
            try
            {
                if (oldCam != null) oldCam.enabled = false;
                GameState.Adopt(new SaveData());
                rootGo = new GameObject("PhoneRulesRoot"); game = rootGo.AddComponent<GameRoot>(); game.sceneKey = "evening";
                Invoke(game, "Awake"); game.SetMode(GameMode.Playing);
                eye = new GameObject("PhoneRulesPlayer"); eye.tag = "MainCamera"; eye.AddComponent<Camera>();
                game.Player = eye.AddComponent<GamePersistentId>();
                void Stand(string scene, float x, float z, float yaw) { game.sceneKey = scene; eye.transform.SetPositionAndRotation(new Vector3(x, 1.6f, z), Quaternion.Euler(0f, yaw, 0f)); }

                var talk = new List<Msg>();
                for (int i = 0; i < 24; i++) talk.Add(new Msg { id = "l" + i, text = "Line " + i + " of a long conversation that fills the screen.", history = true });
                talk.Add(new Msg { id = "lq", text = "Which one?", choices = YesNo() });
                var mf = new MessagesFile { threads = new[] {
                    new MsgThread { id = "x", contact = "Xaver", messages = new[] { new Msg { id = "x1", text = "hi", history = true }, new Msg { id = "x2", text = "later" } } },
                    new MsgThread { id = "z", contact = "Zoe", messages = new[] { new Msg { id = "z1", text = "hi", history = true } } },
                    new MsgThread { id = "long", contact = "Long", messages = talk.ToArray() } } };
                phoneGo = new GameObject("PhoneRulesPhone"); pc = phoneGo.AddComponent<PhoneController>();
                pc.skin = GameAssembler.LoadPhoneSkin();
                pc.messagesJson = new TextAsset(JsonUtility.ToJson(mf)); pc.feedJson = feedA; pc.placesJson = placesA; pc.walkGraphJson = graphA;
                PhoneUiBuilder.Build(pc);
                var map = (MapApp)pc.FindApp("map"); var msg = (MessengerApp)pc.FindApp("messages"); var feed = (FeedApp)pc.FindApp("feed");
                map.mapDay = AssetDatabase.LoadAssetAtPath<Texture2D>(GameAssembler.PhoneMapDir + "/map_day.png"); map.busTimetable = buses;
                Invoke(pc, "Awake"); pc.canvas.enabled = true;

                // ---- the built screen
                Check("screen: rounded sprite with a stencil mask", pc.skin.screen != null && pc.skin.screen.border.x >= 44f && pc.screen.GetComponent<UnityEngine.UI.Mask>() != null && pc.screen.GetComponent<UnityEngine.UI.RectMask2D>() == null, pc.skin.screen != null ? pc.skin.screen.border.ToString() : "no ph_screen");
                var low = new List<string>(); int boxes = 0;
                foreach (var t in pc.canvas.GetComponentsInChildren<TMPro.TMP_Text>(true))
                {
                    if (t.font == null || t.overflowMode != TMPro.TextOverflowModes.Ellipsis || t.rectTransform.rect.height <= 0f) continue;
                    var fi = t.font.faceInfo; float line = fi.lineHeight / fi.pointSize * fi.scale * t.fontSize; boxes++;
                    if (t.rectTransform.rect.height < line) low.Add(t.transform.parent.name + "/" + t.name + " " + t.rectTransform.rect.height.ToString("0.0") + " < " + line.ToString("0.0"));
                }
                Check("screen: every text box is at least one line high (a lower one shows nothing)", boxes > 40 && low.Count == 0, low.Count == 0 ? boxes + " boxes" : string.Join(", ", low.ToArray()));

                CheckPhoneSounds(pc, map, msg, game);                                                // FR X

                // ---- map: town, stations, train
                var loc = pc.Location; float z = MapApp.Zooms[map.ZoomLevel];
                bool Centred(Vector2 world) { return (map.content.anchoredPosition + pc.Graph.map.ToLocal(world) * z).magnitude < 0.5f; }
                map.Show();
                Stand("evening", 0f, 0f, 90f); map.SetDestination("cafe"); map.Tick(0.1f, true);
                Check("map: in the town the dot is the player and the route is drawn", map.Spot == MapSpot.Town && map.playerMarker.gameObject.activeSelf && Centred(Vector2.zero) && map.RoutePath.Count > 1, map.Spot + ", " + map.RoutePath.Count + " points");
                Stand("st_iwatsuki_evening", 10f, 0f, 90f); map.Tick(0.1f, true);
                Vector2 me; float yaw; bool pose = MapApp.PlayerPose(out me, out yaw);
                Check("map: in Iwatsuki station the dot stands on the station", map.Spot == MapSpot.Station && map.playerMarker.gameObject.activeSelf && Centred(loc.FromStationScene(new Vector2(10f, 0f)))
                    && pose && (me - loc.Station).magnitude < 11f && Mathf.Abs(yaw - 47f) < 0.5f, map.Spot + ", " + me + ", yaw " + yaw.ToString("0"));
                Check("map: no route in the station, the destination stays", map.RoutePath.Count == 0 && map.HasDestination && GameState.Data.phone.destinationId == "cafe" && map.remaining.text.Contains("Iwatsuki Station"), map.remaining.text + " / " + map.nextTurn.text);
                Stand("st_iwatsuki_evening", 10.8f, -57.5f, 0f);                                      // the town's konbini has these coordinates
                Invoke(pc, "TrackWalking", 0.3f); map.Tick(1.1f, true); map.Tick(1.1f, true); Vector2 xz; bool near = pc.PlayerXZ(out xz);
                Check("places: nothing of the town fires in the station scene", GameState.Flag("visited.konbini") == 0 && GameState.Data.phone.discoveredPlaces.Count == 0 && !near, "flag " + GameState.Flag("visited.konbini") + ", " + GameState.Data.phone.discoveredPlaces.Count + " discovered");
                Stand("evening", 10.8f, -57.5f, 0f); Invoke(pc, "TrackWalking", 0.3f); map.Tick(1.1f, true);
                Check("places: the same spot in the town does", GameState.Flag("visited.konbini") == 1 && GameState.Data.phone.discoveredPlaces.Contains("konbini"), "flag " + GameState.Flag("visited.konbini"));
                Stand("st_higashi_iwatsuki_evening", 28f, 1.5f, 0f); map.Tick(0.1f, true);
                Check("map: Higashi-Iwatsuki is not on the map", map.Spot == MapSpot.Away && !map.playerMarker.gameObject.activeSelf && !MapApp.PlayerPose(out me, out yaw) && map.remaining.text.Contains("Higashi-Iwatsuki") && map.nextTurn.text.Contains("1 stop, 2.4 km"), map.remaining.text + " / " + map.nextTurn.text);
                long a0 = GC.GetAllocatedBytesForCurrentThread(); bool dotAway;
                for (int i = 0; i < 300; i++) { MapApp.Locate("st_iwatsuki_night", loc, out me, out yaw, out dotAway); MapApp.Locate("st_higashi_iwatsuki_evening", loc, out me, out yaw, out dotAway); }
                long a1 = GC.GetAllocatedBytesForCurrentThread();
                Check("map: 0 B allocated per frame in the stations (J-C3)", a1 - a0 == 0, (a1 - a0) + " B in 600 calls");

                rideGo = new GameObject("PhoneRulesRide"); ride = rideGo.AddComponent<RideController>();
                ride.timetableJson = AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Iwatsuki/Layout/iwatsuki_trains.json"); Invoke(ride, "Awake");
                var tt = RailTimetable.From(ride.timetableJson); var run = tt.Next(RailNames.Higashi, 0, RailTimetable.ServiceSeconds(18 * 60));
                var rail = GameState.Data.rail; rail.rideStage = "cruise"; rail.rideFrom = RailNames.Iwatsuki; rail.rideTo = RailNames.Higashi; rail.rideRun = run.run; rail.rideDir = 0;
                double dep = run.valid ? tt.At(run.run, RailNames.Iwatsuki).dep : 0;
                GameState.Data.clockMinutes = (float)((dep + 20.0) / 60.0); Stand("train_evening", 0f, 0f, 90f); map.Tick(0.1f, true); MapApp.PlayerPose(out me, out yaw);
                float m20 = (me - loc.Station).magnitude;
                Check("map: 20 s after the departure the dot runs along the railway", run.valid && map.Spot == MapSpot.Train && map.playerMarker.gameObject.activeSelf && m20 > 90f && m20 < 150f && me.x > loc.Station.x && map.remaining.text.Contains("next stop Higashi-Iwatsuki"), m20.ToString("0") + " m, " + map.remaining.text);
                GameState.Data.clockMinutes = (float)((dep + 90.0) / 60.0); map.Tick(0.1f, true);
                Check("map: further on there is no dot, the card counts the kilometres", !map.playerMarker.gameObject.activeSelf && map.nextTurn.text.EndsWith("km to go"), map.nextTurn.text);
                rail.rideStage = ""; GameState.Data.clockMinutes = SaveData.StartClock;
                Stand("evening", 0f, 0f, 90f); map.Tick(0.1f, true);
                Check("map: back in the town the route to the kept destination is there again", map.Spot == MapSpot.Town && map.playerMarker.gameObject.activeSelf && map.RoutePath.Count > 1 && map.remaining.text.Contains("min walk"), map.remaining.text);

                // ---- map: list, far points, labels
                map.picker.gameObject.SetActive(true); map.Hide(); map.Show();
                Check("map: the destination list is closed when the app comes back", !map.picker.gameObject.activeSelf, "picker");
                map.SetDestinationPoint(loc.Station, "Far"); bool noRoute = map.RouteLength < 0f && map.remaining.text == "No walking route";
                map.SetDestinationPoint(PlaceOf(pc.Places, "cafe").RouteTarget, "Near");
                Check("map: a point far from every street has no route, a near one has", noRoute && map.RouteLength > 200f, "far " + noRoute + ", near " + map.RouteLength.ToString("0") + " m");
                CheckLabels(map, pc, Stand);

                // ---- messenger: the wheel while a question is open
                map.Hide(); game.SetPhone(PhoneState.InHand); msg.Show();
                pc.Messages.Deliver("long", "lq"); msg.OpenThread("long"); msg.Tick(0.02f, false);
                int n = 2; GameObject first = msg.choiceButtons[0].gameObject;
                bool f0 = msg.WalkFocus() == first;
                float bottom = 0f; var wc = new Vector3[4];
                foreach (RectTransform r in msg.threadContent) if (r.gameObject.activeSelf) { r.GetWorldCorners(wc); bottom = Mathf.Min(bottom, msg.threadContent.InverseTransformPoint(wc[0]).y); }
                float room = bottom - msg.threadContent.rect.yMin;
                Check("messenger: the newest message ends above the reply sheet", room >= msg.replySheet.rect.height, room.ToString("0") + " units free, sheet " + msg.replySheet.rect.height.ToString("0"));
                msg.WalkScroll(1); msg.WalkScroll(1); bool f1 = msg.WalkFocus() == null; float v = msg.threadScroll.velocity.y;
                msg.WalkSelect(); msg.Tick(1f, false); msg.Tick(1f, false);
                Check("messenger: up from the first reply scrolls the messages, a press there sends nothing", f0 && f1 && Mathf.Abs(v) > 100f && msg.OpenThreadId == "long" && !pc.Messages.IsAnswered("lq"), "velocity " + v.ToString("0") + ", answered " + pc.Messages.IsAnswered("lq"));
                msg.threadScroll.velocity = Vector2.zero; msg.WalkScroll(-1); bool f2 = msg.WalkFocus() == first;
                for (int i = 0; i < n; i++) msg.WalkScroll(-1);
                bool f3 = msg.WalkFocus() == msg.backButton.gameObject; msg.WalkSelect();
                Check("messenger: down returns to the first reply, past the last one is Back", f2 && f3 && msg.OpenThreadId == null && !pc.Messages.IsAnswered("lq"), f2 + "/" + f3);
                msg.Tick(0.02f, false); msg.WalkScroll(-1);
                string Row() { var go = msg.WalkFocus(); return go == null ? "-" : go.transform.Find("Name").GetComponent<TMPro.TMP_Text>().text; }
                string was = Row(); pc.Messages.Deliver("x", "x2"); msg.Tick(0.02f, false);
                Check("messenger: the highlight stays on its thread when another one moves to the top", was == "Zoe" && Row() == was, was + " -> " + Row());
                msg.OpenThread("long"); msg.Tick(0.02f, false); msg.WalkSelect(); for (int i = 0; i < 20; i++) msg.Tick(0.1f, false);
                Check("messenger: a press on the reply still sends it", pc.Messages.AnswerOf("lq") == "y", pc.Messages.AnswerOf("lq"));
                msg.Hide(); game.SetPhone(PhoneState.Down);

                // ---- skipped time reaches the messenger
                pc.Save.pending.Clear(); pc.Save.pending.Add(new PendingMessage { threadId = "z", messageId = "z1", delaySeconds = 200f });
                GameState.SkipMinutes(60f);
                Check("messenger: GameState.SkipMinutes moves the waiting messages", pc.Save.pending.Count == 1 && pc.Save.pending[0].delaySeconds <= MessengerModel.SkipFirst + 0.01f, pc.Save.pending.Count == 1 ? pc.Save.pending[0].delaySeconds + " s" : "-");
                pc.Save.pending.Clear();
                CheckMessagesWait(pc, game);                                                // ---- J-C1

                // ---- feed: posted time, both ends
                feed.Show();
                for (int i = 0; i < 30 && feed.Index < feed.ClipCount - 1; i++) { feed.Step(1); feed.Tick(0.3f, true); }
                int end = feed.Index; feed.Step(1); bool b1 = feed.Bouncing; feed.Tick(0.13f, true); float up = feed.clipA.rectTransform.anchoredPosition.y; feed.Tick(0.3f, true);
                Check("feed: a step past the last clip bounces and stays", end == feed.ClipCount - 1 && end > 3 && feed.Index == end && b1 && up > 10f && !feed.Bouncing && feed.clipA.rectTransform.anchoredPosition == Vector2.zero, "clip " + (end + 1) + " of " + feed.ClipCount + ", " + up.ToString("0") + " units");
                for (int i = 0; i < 30 && feed.Index > 0; i++) { feed.Step(-1); feed.Tick(0.3f, true); }
                feed.Step(-1); feed.Tick(0.13f, true); float down = feed.clipA.rectTransform.anchoredPosition.y;
                Check("feed: the first clip bounces the other way", feed.Index == 0 && down < -10f, down.ToString("0") + " units");
                // the age goes with the game clock (R2P-7)
                string Shown() { return System.Text.RegularExpressions.Regex.Replace(feed.handle.text, "<[^>]*>", ""); }
                var c0 = pc.Feed.clips[0]; float clock0 = GameState.Data.clockMinutes; int day0 = GameState.Data.dayIndex; double at0; bool read = FeedApp.PostedMinutes(c0.posted, out at0);
                GameState.Data.dayIndex = 0; GameState.Data.clockMinutes = 17 * 60 + 58; feed.Tick(0.02f, true); string start = Shown();
                GameState.Data.clockMinutes = (float)(at0 + 3 * 1440 + 5); feed.Tick(0.02f, true); string later = Shown(); feed.Tick(0.02f, true);
                Check("feed: the time since the post stands beside the handle and goes with the clock (R2P-7)", read && feed.handle.richText && start == c0.handle + "  ·  " + FeedApp.Age((int)(17 * 60 + 58 - at0)) && later == c0.handle + "  ·  3d", start + " / " + later);
                GameState.Data.clockMinutes = clock0; GameState.Data.dayIndex = day0;
                Check("feed: ages in English", FeedApp.Age(0) == "now" && FeedApp.Age(-5) == "now" && FeedApp.Age(12) == "12m" && FeedApp.Age(60) == "1h" && FeedApp.Age(1439) == "23h" && FeedApp.Age(1440) == "1d" && FeedApp.Age(2 * 1440 + 100) == "2d", "ok");
                // no picture is from later than the start of the game; one taken after sunset (18:32) or at night is from an evening before (R2P-7)
                string wrong = "";
                foreach (var cl in pc.Feed.clips)
                {
                    double at; string file = cl.media.path; bool dusk = file.EndsWith("_evening.jpg"), night = file.EndsWith("_night.jpg");
                    if (!FeedApp.PostedMinutes(cl.posted, out at) || at > 17 * 60 + 58) { wrong += cl.id + " posted '" + cl.posted + "'; "; continue; }
                    double hour = ((at % 1440) + 1440) % 1440 / 60;
                    if (dusk && hour < 18.5 || night && hour > 5 && hour < 19.5) wrong += cl.id + " at " + cl.posted + "; ";
                }
                Check("feed: every post has a time that fits its picture and lies before the start of the game (R2P-7)", wrong == "", wrong == "" ? pc.Feed.clips.Length + " clips" : wrong);
                feed.Hide();
            }
            catch (Exception e) { Check("phone rules: no exception", false, e.ToString()); }
            finally
            {
                if (pc != null) Invoke(pc, "OnDestroy");                         // edit mode does not call it for a component whose Awake Unity never ran
                if (ride != null) Invoke(ride, "OnDestroy");
                if (game != null) Invoke(game, "OnDestroy");
                foreach (var go in new[] { phoneGo, rideGo, eye, rootGo }) if (go != null) UnityEngine.Object.DestroyImmediate(go);
                if (oldCam != null) oldCam.enabled = true;
                GameState.Adopt(oldData);
            }
        }

        /// <summary>R4M-1: a phone that comes up with the map open (after a scene change, or with a save) marks the map in the dock, not Messages.
        /// R4M-2: the feed's upper shade lies on the picture, from the top edge of the screen down.</summary>
        static void CheckDock(TextAsset placesA, TextAsset graphA, TextAsset feedA)
        {
            var oldData = GameState.Data; GameObject go = null; PhoneController pc = null; bool awake = false;
            try
            {
                string Marked() { string t = "plate " + pc.dockSelected.anchoredPosition.x.ToString("0") + ", digits"; foreach (var k in pc.dockKeys) t += " " + k.color.a.ToString("0.00"); return t; }
                bool Marks(int app) { for (int i = 0; i < 4; i++) if (Mathf.Abs(pc.dockKeys[i].color.a - (i == app ? 0.95f : 0.5f)) > 0.01f || Mathf.Abs(pc.dockIcons[i].color.a - (i == app ? 1f : 0.72f)) > 0.01f) return false; return Mathf.Abs(pc.dockSelected.anchoredPosition.x - PhoneStyle.DockX(app)) < 0.01f; }
                bool ok = true; string said = "";
                foreach (int first in new[] { 2, 0 })
                {
                    var d = new SaveData(); d.phone.lastApp = first == 2 ? "map" : "messages"; GameState.Adopt(d);
                    go = new GameObject("DockTestPhone"); pc = go.AddComponent<PhoneController>(); pc.skin = GameAssembler.LoadPhoneSkin();
                    pc.messagesJson = new TextAsset("{\"threads\":[]}"); pc.feedJson = feedA; pc.placesJson = placesA; pc.walkGraphJson = graphA;
                    PhoneUiBuilder.Build(pc); Invoke(pc, "Awake"); awake = true;
                    ok &= Marks(first); said += d.phone.lastApp + ": " + Marked() + "; "; pc.OpenAppAt(1); ok &= Marks(1); said += "then feed: " + Marked() + "; ";
                    if (first == 2)
                    {
                        var shade = (RectTransform)pc.FindApp("feed").transform.Find("TopShade"); var root = (RectTransform)shade.parent; var c = new Vector3[4]; shade.GetWorldCorners(c);
                        float a = root.InverseTransformPoint(c[0]).y - root.rect.yMax, b = root.InverseTransformPoint(c[1]).y - root.rect.yMax;   // the lower (dark) edge of the picture first
                        Check("feed: the upper shade is dark at the top edge of the screen and ends 150 units below (R4M-2)", Mathf.Abs(a - PhoneStyle.StatusH) < 0.5f && Mathf.Abs(b - (PhoneStyle.StatusH - 150f)) < 0.5f, "dark edge " + a.ToString("0") + ", clear edge " + b.ToString("0") + " from the top of the app, status bar " + PhoneStyle.StatusH);
                    }
                    else CheckDockKeys(pc);
                    Invoke(pc, "OnDestroy"); awake = false; UnityEngine.Object.DestroyImmediate(go); go = null;
                }
                Check("dock: a phone that comes up with an app of the save marks that app (R4M-1)", ok, said);
            }
            catch (Exception e) { Check("dock: no exception", false, e.ToString()); }
            finally { if (awake) Invoke(pc, "OnDestroy"); if (go != null) UnityEngine.Object.DestroyImmediate(go); GameState.Adopt(oldData); }
        }

        /// <summary>R5U-1: under the icons stand the player's own keys, as the hint "3  Map" names them, and none with a pad.</summary>
        static void CheckDockKeys(PhoneController pc)
        {
            string Keys() { string t = ""; foreach (var k in pc.dockKeys) t += "[" + k.text + "]"; return t; }
            GameInput.SetPadForTests(false);
            string own = Keys(), bound, pad, back; var wrong = new List<string>(); int n = 0;
            try
            {
                GameplayTests.BindKeys("App3", "<Keyboard>/m"); bound = Keys();
                GameInput.SetPadForTests(true); pad = Keys(); GameInput.SetPadForTests(false); back = Keys();
                foreach (string k in new[] { "numpadEnter", "contextMenu", "rightCtrl", "leftCtrl", "rightShift", "leftShift", "rightAlt", "printScreen", "scrollLock", "capsLock", "numLock", "backspace", "pageDown", "pageUp",
                                             "insert", "delete", "pause", "rightArrow", "downArrow", "numpadMultiply", "numpadPeriod", "numpad0", "space", "enter" })
                {
                    string p = "<Keyboard>/" + k; GameplayTests.BindKeys("App1", p, "App2", p, "App3", p, "App4", p);
                    for (int i = 0; i < pc.dockKeys.Length; i++) { n++; string why = KeyCut(pc, i); if (why != "") wrong.Add(k + " under icon " + (i + 1) + ": \"" + pc.dockKeys[i].text + "\" " + why); }
                }
            }
            finally { GameInput.SetPadForTests(false); GameplayTests.OwnKeys(); }
            Check("dock: the keys under the icons follow the player's own, none with a pad (R5U-1)", own == "[1][2][3][4]" && bound == "[1][2][M][4]" && pad == "[][][][]" && back == bound && Keys() == own, own + " " + bound + " pad " + pad + " " + back + " " + Keys());
            Check("dock: every key name is whole under its icon, inside the round corners of the screen, clear of its neighbour (R5U-1, FR-601)", n > 90 && wrong.Count == 0, n + " names" + (wrong.Count > 0 ? ", " + wrong.Count + " not: " + string.Join("; ", wrong.GetRange(0, Mathf.Min(5, wrong.Count))) : ""));
        }

        /// <summary>What cuts the key name under icon i; "" = nothing. The page test does not see the round corners: they are a stencil, not a rectangle.</summary>
        static string KeyCut(PhoneController pc, int i)
        {
            var t = pc.dockKeys[i]; t.ForceMeshUpdate(true, true); var ti = t.textInfo;
            if (ti.characterCount == 0 || t.isTextTruncated || ti.characterCount != t.text.Length || ti.lineCount > 1) return "is cut short";
            if (t.fontSize < PhoneStyle.DockKeyMin - 0.01f) return "is too small, " + t.fontSize;
            var r = pc.screen.rect; const float R = PhoneStyle.ScreenRadius; float left = 999f, right = -999f;
            for (int c = 0; c < ti.characterCount; c++)
            {
                if (!ti.characterInfo[c].isVisible) continue;
                Vector3 a = pc.screen.InverseTransformPoint(t.transform.TransformPoint(ti.characterInfo[c].bottomLeft)), b = pc.screen.InverseTransformPoint(t.transform.TransformPoint(ti.characterInfo[c].topRight));
                left = Mathf.Min(left, a.x); right = Mathf.Max(right, b.x);
                foreach (float x in new[] { a.x, b.x })
                {
                    float dx = Mathf.Max(r.xMin + R - x, x - (r.xMax - R)), dy = r.yMin + R - a.y;
                    if (dx > R || a.y < r.yMin || dx > 0f && dy > 0f && dx * dx + dy * dy > R * R) return "is cut by the corner at '" + ti.characterInfo[c].character + "'";
                }
            }
            float cell = PhoneStyle.DockX(1) - PhoneStyle.DockX(0), mid = r.xMin + PhoneStyle.DockX(i);
            return right - left < 1f ? "is not drawn" : left < mid - cell * 0.5f + 3f || right > mid + cell * 0.5f - 3f ? "touches its neighbour" : "";
        }

        /// <summary>English labels over the picture (FR-103): upright, whole, never over each other, in every direction and zoom.</summary>
        static void CheckLabels(MapApp map, PhoneController pc, Action<string, float, float, float> stand)
        {
            var layer = map.viewport.Find("Labels");
            int names = 0; bool latin = layer != null;
            if (layer != null) foreach (Transform t in layer) { names++; foreach (char ch in t.GetComponentInChildren<TMPro.TMP_Text>(true).text) if (ch > 0x2FF) latin = false; }
            Check("labels: one per place, in English", latin && names == pc.Places.places.Length, names + " labels");
            if (layer == null) return;
            var cafe = PlaceOf(pc.Places, "cafe"); map.SetDestination("cafe");
            int shown = 0, tilted = 0, over = 0, cut = 0, zoom0 = map.ZoomLevel; bool destShown = true;
            var rects = new List<Rect>(); var view = map.viewport.rect; var o = ((RectTransform)layer).anchoredPosition;
            for (int zoom = 0; zoom < MapApp.Zooms.Length; zoom++)
            {
                map.WalkScroll(-1); map.WalkScroll(-1); for (int i = 0; i < zoom; i++) map.WalkScroll(1);
                foreach (var at in new[] { Vector2.zero, cafe.Pos + new Vector2(0f, -20f), new Vector2(25f, 70f), new Vector2(300f, 5f) })
                    for (int yaw = 0; yaw < 360; yaw += 45)
                    {
                        stand("evening", at.x, at.y, yaw); map.Tick(0.02f, false); rects.Clear();
                        foreach (RectTransform t in layer)
                        {
                            if (!t.gameObject.activeSelf) continue;
                            shown++;
                            if (Quaternion.Angle(t.rotation, map.viewport.rotation) > 0.1f) tilted++;
                            var r = new Rect(t.anchoredPosition - t.sizeDelta * 0.5f, t.sizeDelta);
                            foreach (var q in rects) if (q.Overlaps(r)) over++;
                            rects.Add(r);
                            if (r.xMin + o.x < view.xMin || r.xMax + o.x > view.xMax || r.yMin + o.y < view.yMin + 58f || r.yMax + o.y > view.yMax - 112f) cut++;
                        }
                        if (at == cafe.Pos + new Vector2(0f, -20f) && !layer.Find("Label_cafe").gameObject.activeSelf) destShown = false;
                    }
            }
            while (map.ZoomLevel < zoom0) map.WalkScroll(1);
            while (map.ZoomLevel > zoom0) map.WalkScroll(-1);
            Check("labels: upright, whole and apart in every direction and zoom", shown > 60 && tilted == 0 && over == 0 && cut == 0, shown + " shown, " + tilted + " tilted, " + over + " overlaps, " + cut + " cut");
            Check("labels: the destination near the player has its label", destShown, "cafe");
            map.SetDestination(null);
        }

        // ---- fix round 2
        /// <summary>J-C1: no message falls due while the picture is black for a trip. The scene that fades out runs on while the next one
        /// loads from the save made before, so a message it delivered came again there.</summary>
        static void CheckMessagesWait(PhoneController pc, GameRoot game)
        {
            Func<bool> comes = () =>
            {
                pc.Save.pending.Clear(); pc.Save.pending.Add(new PendingMessage { threadId = "z", messageId = "z1", delaySeconds = 0.1f });
                Invoke(pc, "TickMessages", game, 0.2f);
                return pc.Save.pending.Count == 0;
            };
            var loading = typeof(GameSession).GetProperty("IsLoading").GetSetMethod(true);
            var mode = game.Mode; bool ride0 = game.CarTransition;
            try
            {
                game.SetMode(GameMode.Playing); bool play = comes();
                game.SetMode(GameMode.Scripted); bool scripted = comes();
                loading.Invoke(null, new object[] { true }); bool load = comes(); loading.Invoke(null, new object[] { false });
                game.CarTransition = true; bool fade = comes(); game.CarTransition = false;
                game.Blackout = true; bool card = comes();
                game.SetMode(GameMode.Playing); bool after = comes();
                Check("messenger: a message waits while a scene loads, a ride's fade runs or the bench / train card is black, and comes with the picture (J-C1)",
                      play && scripted && !load && !fade && !card && after, "playing " + play + ", scripted " + scripted + ", loading " + load + ", fade " + fade + ", card " + card + ", after " + after);
            }
            finally { loading.Invoke(null, new object[] { false }); game.CarTransition = ride0; game.SetMode(mode); pc.Save.pending.Clear(); }
        }

        // ---- FR X
        /// <summary>11-14: cloth on raise and lower, a tap on a press in the apps, nothing in the messenger (S§6.1) and outside free play.</summary>
        static void CheckPhoneSounds(PhoneController pc, MapApp map, MessengerApp msg, GameRoot game)
        {
            var missing = new List<string>();
            foreach (var n in PhoneAudio.ClipNames) if (Resources.Load<AudioClip>(InteractionAudio.Folder + n) == null) missing.Add(n);
            Check("sounds: the three clips are there", missing.Count == 0, missing.Count == 0 ? "ok" : string.Join(", ", missing.ToArray()));
            Invoke(pc, "StateChanged", PhoneState.InHand);
            var a = pc.GetComponent<PhoneAudio>();
            if (a == null) { Check("sounds: the phone makes its source", false, "no PhoneAudio"); return; }
            bool raise = a.Started == 1 && a.Last == PhoneAudio.Raise && a.Source.spatialBlend == 0f && a.Source.volume == 1f;
            Invoke(pc, "StateChanged", PhoneState.Use); Invoke(pc, "StateChanged", PhoneState.InHand); bool between = a.Started == 1;
            Invoke(pc, "StateChanged", PhoneState.Down); bool lower = a.Started == 2 && a.Last == PhoneAudio.Lower;
            Check("sounds: one 2D sound on raise and one on lower, none between the hand and Focus", raise && between && lower, raise + " / " + between + " / " + lower);
            map.compassButton.onClick.Invoke(); bool tap = a.Started == 3 && a.Last == PhoneAudio.Tap;
            msg.backButton.onClick.Invoke(); bool chat = a.Started == 3;
            game.SetMode(GameMode.Paused); map.compassButton.onClick.Invoke(); bool paused = a.Started == 3; game.SetMode(GameMode.Playing);
            Check("sounds: a button of an app taps once, the messenger and the pause menu are silent", tap && chat && paused, tap + " / " + chat + " / " + paused);
        }
    }
}
