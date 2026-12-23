// IwCaptureMemory.cs  -  gives back what a capture run no longer needs, and says how much memory it holds (FR-424). An Editor with a town scene and
// all its pictures needs about 3 GB, and the kernel ends it (exit code 137) when too much runs beside it. Nothing in here touches the picture.
using System;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;
using UnityEngine;

namespace Iwatsuki.EditorTools
{
    public static class IwCaptureMemory
    {
        [DllImport("libc.so.6")] static extern int malloc_trim(IntPtr keep);
        internal static bool off;

        /// <summary>After a scene was opened and after its first picture. glibc keeps memory that was freed (import buffers, texture data that the graphics
        /// driver has copied); malloc_trim hands it back to the system. The C# compiler that this Editor started waits ten minutes with up to 0.7 GB for
        /// more work, and a capture has none: Unity starts a new one when it needs it. No UnloadUnusedAssets here: it found nothing to free, but it destroys
        /// what only a local variable holds, such as the render target of the pictures.</summary>
        public static void Free(string when)
        {
            if (off || Application.platform != RuntimePlatform.LinuxEditor) return;
            int before = Megabytes("VmRSS"); string ended = "";
            GC.Collect();
            try { malloc_trim(IntPtr.Zero); ended = EndCompiler(); } catch (Exception e) { UnityEngine.Debug.LogWarning("FTF-CAPTURE memory: " + e.Message); }
            UnityEngine.Debug.Log("FTF-CAPTURE memory " + when + ": " + before + " -> " + Megabytes("VmRSS") + " MB, most so far " + Megabytes("VmHWM") + " MB" + ended);
        }

        static string EndCompiler()
        {
            string me = Process.GetCurrentProcess().Id.ToString();
            foreach (var dir in Directory.GetDirectories("/proc").Where(d => char.IsDigit(d[6])))
                try
                {
                    if (Megabytes("PPid", dir, 1).ToString() != me || !File.ReadAllText(dir + "/cmdline").Contains("VBCSCompiler")) continue;
                    int mb = Megabytes("VmRSS", dir); using (var p = Process.GetProcessById(int.Parse(dir.Substring(6)))) p.Kill();
                    return ", idle C# compiler ended (" + mb + " MB)";
                }
                catch (IOException) { }                                                          // a process that ended while we looked
            return "";
        }

        /// <summary>-iwSince (seconds since 1970; Tools/rebuild_all.sh): a run that was killed goes on. Its pictures of after that moment stay; the text beside a picture
        /// is written last, so where it stands the picture is whole.</summary>
        public static bool Made(string json)
        {
            var a = Environment.GetCommandLineArgs(); int i = Array.IndexOf(a, "-iwSince"); long since;
            return i >= 0 && i + 1 < a.Length && long.TryParse(a[i + 1], out since) && File.Exists(json) && new DateTimeOffset(File.GetLastWriteTimeUtc(json)).ToUnixTimeSeconds() >= since;
        }

        /// <summary>A bad picture is taken again.</summary>
        public static void Unmake(string json) { File.SetLastWriteTimeUtc(json, new DateTime(1980, 1, 1, 0, 0, 0, DateTimeKind.Utc)); }

        /// <summary>A line of /proc/.../status, sizes in MB; 0 elsewhere than on Linux.</summary>
        public static int Megabytes(string what, string process = "/proc/self", int unit = 1024)
        {
            if (!File.Exists(process + "/status")) return 0;
            var l = File.ReadAllLines(process + "/status").FirstOrDefault(s => s.StartsWith(what + ":", StringComparison.Ordinal));
            return l == null ? 0 : int.Parse(new string(l.Where(char.IsDigit).ToArray())) / unit;
        }
    }
}
