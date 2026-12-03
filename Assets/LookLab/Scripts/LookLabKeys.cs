// LookLabKeys.cs  -  demo only. Unity side of the key table: turns the key names of LookLabKeyMap (LookLabPure.cs) into Input System
// Keys so that the overlay, the viewer, the rig input and the UI showcase read their keys from the table and nothing else.
// An unknown key name logs one error and maps to Key.None.
using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace LookLab
{
    public static class LookLabKeys
    {
        static readonly Dictionary<LookLabAction, Key> cache = new Dictionary<LookLabAction, Key>();

        public static Key Of(LookLabAction action)
        {
            Key k;
            if (cache.TryGetValue(action, out k)) return k;
            var b = LookLabKeyMap.Find(action);
            if (!b.HasValue || !Enum.TryParse(b.Value.Key, out k))
            {
                Debug.LogError("LookLabKeys: no valid key for action " + action + (b.HasValue ? " (name '" + b.Value.Key + "')" : " (not in LookLabKeyMap)"));
                k = Key.None;
            }
            cache[action] = k;
            return k;
        }

        public static KeyControl Control(Keyboard kb, LookLabAction action)
        {
            Key k = Of(action);
            return kb == null || k == Key.None ? null : kb[k];
        }

        public static bool Pressed(Keyboard kb, LookLabAction a) { var c = Control(kb, a); return c != null && c.wasPressedThisFrame; }
        public static bool Held(Keyboard kb, LookLabAction a) { var c = Control(kb, a); return c != null && c.isPressed; }

        public static readonly LookLabAction[] RigActions =
            { LookLabAction.RigWalking, LookLabAction.RigSofa, LookLabAction.RigDesk, LookLabAction.RigBed, LookLabAction.RigMenu };
    }
}
