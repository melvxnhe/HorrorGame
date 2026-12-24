// MenuSaveBridge.cs  -  the menus' only door to the save system (Phase C menus, PLAN C5; TEAM_BRIEF: "wrap your calls in a small adapter").
// Game.SaveSystem is written in parallel by the gameplay worker (Assets/Game/Runtime/Save/). The agreed API is
//   bool HasAnySave, SaveData NewestSave(), IList<SaveData> ListSaves(), void Load(SaveData), void DeleteSlot(SaveKind, int),
//   void NewGame(), string LastSavedLabel()
// It is reached by REFLECTION on the object registered as GameRoot.Saves, so this file compiles with or without the class and the
// menu works as soon as the class exists with those member names; a missing member is logged once and treated as "no saves".
// Calls happen only on menu events (never per frame); the member lookups are cached per type.
// When the API is final, replace the reflection with direct calls in THIS file only.
// Load(SaveData) is expected to apply the save in the CURRENT scene (player, objects, state); the scene switch itself is done by
// MenuController (loading card, async load) before it calls Load.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using UnityEngine;

namespace Game
{
    public static class MenuSaveBridge
    {
        static Type cachedType;
        static PropertyInfo pHasAny;
        static MethodInfo mNewest, mList, mLoad, mDelete, mNewGame, mLastLabel;
        static readonly HashSet<string> warned = new HashSet<string>();

        static object Target()
        {
            var r = GameRoot.I;
            object s = r != null ? r.Saves : null;
            if (s == null)
            {
                var t = FindType();
                if (t != null && typeof(UnityEngine.Object).IsAssignableFrom(t)) s = UnityEngine.Object.FindFirstObjectByType(t);
            }
            if (s != null && s.GetType() != cachedType) Cache(s.GetType());
            return s;
        }

        static Type FindType()
        {
            var t = Type.GetType("Game.SaveSystem");
            if (t != null) return t;
            foreach (var a in AppDomain.CurrentDomain.GetAssemblies()) { t = a.GetType("Game.SaveSystem"); if (t != null) return t; }
            return null;
        }

        static void Cache(Type t)
        {
            cachedType = t;
            const BindingFlags F = BindingFlags.Instance | BindingFlags.Public;
            pHasAny = t.GetProperty("HasAnySave", F);
            mNewest = t.GetMethod("NewestSave", F, null, Type.EmptyTypes, null);
            mList = t.GetMethod("ListSaves", F, null, Type.EmptyTypes, null);
            mLoad = t.GetMethod("Load", F, null, new[] { typeof(SaveData) }, null);
            mDelete = t.GetMethod("DeleteSlot", F, null, new[] { typeof(SaveKind), typeof(int) }, null);
            mNewGame = t.GetMethod("NewGame", F, null, Type.EmptyTypes, null);
            mLastLabel = t.GetMethod("LastSavedLabel", F, null, Type.EmptyTypes, null);
        }

        static void Warn(string what)
        {
            if (warned.Add(what)) Debug.LogWarning("MenuSaveBridge: SaveSystem." + what + " not found (API mismatch or no SaveSystem in the scene); treated as no saves.");
        }

        static object Call(MethodInfo m, string name, object target, params object[] args)
        {
            if (target == null || m == null) { Warn(name); return null; }
            try { return m.Invoke(target, args); }
            catch (TargetInvocationException e) { Debug.LogException(e.InnerException ?? e); return null; }
        }

        /// <summary>True when a SaveSystem is registered (else the menus run without saves: New Game only).</summary>
        public static bool Available { get { return Target() != null; } }

        public static bool HasAnySave
        {
            get
            {
                var t = Target(); if (t == null) return false;
                if (pHasAny == null) { Warn("HasAnySave"); return false; }
                try { return (bool)pHasAny.GetValue(t); } catch (Exception e) { Debug.LogException(e); return false; }
            }
        }

        public static SaveData NewestSave() { var t = Target(); return t == null ? null : Call(mNewest, "NewestSave()", t) as SaveData; }

        /// <summary>Saves for the load page, newest first (headers). Never null.</summary>
        public static List<SaveData> ListSaves()
        {
            var l = new List<SaveData>();
            var t = Target(); if (t == null) return l;
            var r = Call(mList, "ListSaves()", t) as IEnumerable;
            if (r != null) foreach (var o in r) { var d = o as SaveData; if (d != null) l.Add(d); }
            l.Sort((a, b) => string.CompareOrdinal(b.savedUtc ?? "", a.savedUtc ?? ""));
            return l;
        }

        public static int SaveCount { get { return ListSaves().Count; } }

        /// <summary>Applies `d` in the current scene. False when there is no SaveSystem (the caller then only adopts the state).</summary>
        public static bool Load(SaveData d)
        {
            if (d == null) return false;
            var t = Target();
            if (t == null || mLoad == null) { Warn("Load(SaveData)"); GameState.Adopt(d); return false; }
            Call(mLoad, "Load(SaveData)", t, d);
            return true;
        }

        public static void DeleteSlot(SaveKind kind, int slot) { var t = Target(); if (t != null) Call(mDelete, "DeleteSlot(SaveKind, int)", t, kind, slot); }

        /// <summary>Starts a new game in the current scene. Without a SaveSystem: GameState.NewGame at the evening start (SaveData.StartClock).</summary>
        public static void NewGame(string sceneKey)
        {
            var t = Target();
            if (t != null && mNewGame != null) { Call(mNewGame, "NewGame()", t); return; }
            GameState.NewGame(sceneKey, SaveData.StartClock);
        }

        // direct calls: the class is final
        static SaveSystem Saves { get { var s = GameRoot.I != null ? GameRoot.I.Saves as SaveSystem : null; return s != null ? s : SaveSystem.Instance; } }

        /// <summary>Asks the scene's SaveSystem for an autosave (written now, or at the next allowed frame).</summary>
        public static void RequestAutosave(string place) { var s = Saves; if (s != null) s.RequestAutosave(place ?? ""); }

        /// <summary>Leaving the game from the pause menu (R2P-3): why it cannot be saved now (null: it can), and the save itself.</summary>
        public static string LeaveBlocked { get { var s = Saves; return s != null ? s.LeaveBlocked : "The game cannot be saved at this moment."; } }
        public static bool SaveOnLeave() { var s = Saves; return s != null && s.SaveOnLeave(); }

        /// <summary>"4 min ago (Autosave)"; empty when nothing was saved.</summary>
        public static string LastSavedLabel()
        {
            var t = Target(); if (t == null) return "";
            return Call(mLastLabel, "LastSavedLabel()", t) as string ?? "";
        }
    }
}
