// FtfWavWriter.cs  -  streaming WAV writer for the offline renders (S§11.1: 48 kHz float stereo WAV, frame-locked). IEEE float 32-bit,
// interleaved; the header sizes are patched on Close(). No UnityEngine dependency.
using System;
using System.IO;

public sealed class FtfWavWriter : IDisposable
{
    readonly BinaryWriter w;
    readonly int channels, sampleRate;
    long dataBytes;
    public long FramesWritten { get { return dataBytes / (4L * channels); } }
    public int Channels { get { return channels; } }
    public int SampleRate { get { return sampleRate; } }
    public string Path { get; private set; }

    public FtfWavWriter(string path, int sampleRate, int channels)
    {
        if (channels < 1) throw new ArgumentException("channels");
        var dir = System.IO.Path.GetDirectoryName(path);
        if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
        Path = path; this.sampleRate = sampleRate; this.channels = channels;
        w = new BinaryWriter(new FileStream(path, FileMode.Create, FileAccess.Write, FileShare.Read));
        WriteHeader();
    }

    void WriteHeader()
    {
        w.Seek(0, SeekOrigin.Begin);
        w.Write(new[] { (byte)'R', (byte)'I', (byte)'F', (byte)'F' });
        w.Write((uint)Math.Min(uint.MaxValue, 4 + (8 + 18) + (8 + dataBytes)));
        w.Write(new[] { (byte)'W', (byte)'A', (byte)'V', (byte)'E' });
        w.Write(new[] { (byte)'f', (byte)'m', (byte)'t', (byte)' ' });
        w.Write(18u);                       // fmt chunk size
        w.Write((ushort)3);                 // WAVE_FORMAT_IEEE_FLOAT
        w.Write((ushort)channels);
        w.Write((uint)sampleRate);
        w.Write((uint)(sampleRate * channels * 4));
        w.Write((ushort)(channels * 4));
        w.Write((ushort)32);
        w.Write((ushort)0);                 // cbSize
        w.Write(new[] { (byte)'d', (byte)'a', (byte)'t', (byte)'a' });
        w.Write((uint)Math.Min(uint.MaxValue, dataBytes));
    }

    /// <summary>Appends interleaved samples (count = number of floats, a multiple of channels).</summary>
    public void Write(float[] interleaved, int count)
    {
        for (int i = 0; i < count; i++) w.Write(interleaved[i]);
        dataBytes += 4L * count;
    }

    public void Close()
    {
        if (w.BaseStream == null || !w.BaseStream.CanWrite) return;
        long end = w.BaseStream.Position;
        WriteHeader();
        w.Seek((int)end, SeekOrigin.Begin);
        w.Flush(); w.Close();
    }

    public void Dispose() { Close(); }
}
