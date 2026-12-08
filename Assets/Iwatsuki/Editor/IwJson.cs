// IwJson.cs  -  a tiny JSON reader for the world tools (layout JSON, material registries). Returns Dictionary<string, object>,
// List<object>, double, string, bool or null. Strict enough for files written by Python's json module; no writer.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwJson
    {
        public static object Parse(string text)
        {
            int i = 0;
            var v = Value(text, ref i);
            Ws(text, ref i);
            if (i != text.Length) throw new FormatException("trailing characters at " + i);
            return v;
        }

        static void Ws(string s, ref int i) { while (i < s.Length && (s[i] == ' ' || s[i] == '\t' || s[i] == '\n' || s[i] == '\r' || s[i] == '﻿')) i++; }

        static object Value(string s, ref int i)
        {
            Ws(s, ref i);
            if (i >= s.Length) throw new FormatException("unexpected end");
            char c = s[i];
            if (c == '{') return Obj(s, ref i);
            if (c == '[') return Arr(s, ref i);
            if (c == '"') return Str(s, ref i);
            if (c == 't' && string.CompareOrdinal(s, i, "true", 0, 4) == 0) { i += 4; return true; }
            if (c == 'f' && string.CompareOrdinal(s, i, "false", 0, 5) == 0) { i += 5; return false; }
            if (c == 'n' && string.CompareOrdinal(s, i, "null", 0, 4) == 0) { i += 4; return null; }
            if (c == 'N' && string.CompareOrdinal(s, i, "NaN", 0, 3) == 0) { i += 3; return double.NaN; }
            return Num(s, ref i);
        }

        static Dictionary<string, object> Obj(string s, ref int i)
        {
            var d = new Dictionary<string, object>();
            i++; Ws(s, ref i);
            if (i < s.Length && s[i] == '}') { i++; return d; }
            while (true)
            {
                Ws(s, ref i);
                string k = Str(s, ref i);
                Ws(s, ref i);
                if (i >= s.Length || s[i] != ':') throw new FormatException("':' expected at " + i);
                i++;
                d[k] = Value(s, ref i);
                Ws(s, ref i);
                if (i < s.Length && s[i] == ',') { i++; continue; }
                if (i < s.Length && s[i] == '}') { i++; return d; }
                throw new FormatException("',' or '}' expected at " + i);
            }
        }

        static List<object> Arr(string s, ref int i)
        {
            var l = new List<object>();
            i++; Ws(s, ref i);
            if (i < s.Length && s[i] == ']') { i++; return l; }
            while (true)
            {
                l.Add(Value(s, ref i));
                Ws(s, ref i);
                if (i < s.Length && s[i] == ',') { i++; continue; }
                if (i < s.Length && s[i] == ']') { i++; return l; }
                throw new FormatException("',' or ']' expected at " + i);
            }
        }

        static string Str(string s, ref int i)
        {
            if (s[i] != '"') throw new FormatException("string expected at " + i);
            i++;
            var sb = new StringBuilder();
            while (i < s.Length)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\') { sb.Append(c); continue; }
                char e = s[i++];
                switch (e)
                {
                    case '"': sb.Append('"'); break;
                    case '\\': sb.Append('\\'); break;
                    case '/': sb.Append('/'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'u': sb.Append((char)int.Parse(s.Substring(i, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture)); i += 4; break;
                    default: throw new FormatException("bad escape at " + i);
                }
            }
            throw new FormatException("unterminated string");
        }

        static double Num(string s, ref int i)
        {
            int start = i;
            while (i < s.Length && ("+-0123456789.eE".IndexOf(s[i]) >= 0)) i++;
            if (i == start) throw new FormatException("value expected at " + i);
            return double.Parse(s.Substring(start, i - start), NumberStyles.Float, CultureInfo.InvariantCulture);
        }

        // ---------------------------------------------------------------- typed access helpers (missing or wrong type -> default)

        public static Dictionary<string, object> O(object o) { return o as Dictionary<string, object>; }
        public static List<object> A(object o) { return o as List<object>; }
        public static object Get(Dictionary<string, object> d, string key) { object v; return d != null && d.TryGetValue(key, out v) ? v : null; }
        public static Dictionary<string, object> O(Dictionary<string, object> d, string key) { return Get(d, key) as Dictionary<string, object>; }
        public static List<object> A(Dictionary<string, object> d, string key) { return Get(d, key) as List<object>; }
        public static string S(Dictionary<string, object> d, string key, string def = null) { var v = Get(d, key); return v is string ? (string)v : def; }
        public static float F(object v, float def = 0f) { return v is double ? (float)(double)v : v is bool ? ((bool)v ? 1f : 0f) : def; }
        public static float F(Dictionary<string, object> d, string key, float def = 0f) { return F(Get(d, key), def); }
        public static int I(Dictionary<string, object> d, string key, int def = 0) { var v = Get(d, key); return v is double ? (int)Math.Round((double)v) : def; }
        public static bool B(Dictionary<string, object> d, string key, bool def = false) { var v = Get(d, key); return v is bool ? (bool)v : def; }
        public static bool Has(Dictionary<string, object> d, string key) { return d != null && d.ContainsKey(key) && d[key] != null; }

        /// <summary>[x, z] -> Vector2(x, z). Null when missing.</summary>
        public static Vector2? V2(object o)
        {
            var l = o as List<object>;
            if (l == null || l.Count < 2) return null;
            return new Vector2(F(l[0]), F(l[1]));
        }
        /// <summary>[x, y, z] -> Vector3; [x, z] -> (x, 0, z). Null when missing.</summary>
        public static Vector3? V3(object o)
        {
            var l = o as List<object>;
            if (l == null || l.Count < 2) return null;
            if (l.Count == 2) return new Vector3(F(l[0]), 0f, F(l[1]));
            return new Vector3(F(l[0]), F(l[1]), F(l[2]));
        }
        /// <summary>[r, g, b] or [r, g, b, a] (0-1) -> Color. Null when missing or JSON null.</summary>
        public static Color? Col(object o)
        {
            var l = o as List<object>;
            if (l == null || l.Count < 3) return null;
            return new Color(F(l[0]), F(l[1]), F(l[2]), l.Count > 3 ? F(l[3]) : 1f);
        }
        public static List<Vector2> Polyline(object o)
        {
            var r = new List<Vector2>();
            var l = o as List<object>;
            if (l != null) foreach (var p in l) { var v = V2(p); if (v.HasValue) r.Add(v.Value); }
            return r;
        }
    }
}
