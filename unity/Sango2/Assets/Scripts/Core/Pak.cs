using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Sango2
{
    /// <summary>
    /// Reads the original game's <c>Sango2.PAK</c> archive at runtime.
    ///
    /// The archive layout was recovered with REA/Ghidra from SANGO2.EXE:
    /// <list type="bullet">
    /// <item>offset 0x18 - the INI-style data blob (scenario files, fonts, ...)
    ///   which runs up to the first Shape / Sound / Script member</item>
    /// <item>offset <outerStart> - index of 64-byte records, one per member:
    ///   +0x00 u32 size, +0x04 u32 offset, +0x18 char[32] path</item>
    /// <item>offset <innerStart = outerStart - 0x40*15> - index of the data blob:
    ///   15 records of 0x40 bytes, +0x00 u32 size, +0x04 u32 absolute file offset,
    ///   +0x18 char[32] path</item>
    /// </list>
    ///
    /// Note that 0x40 is the *record stride* of the inner index, not an offset
    /// base: every stored offset is already absolute inside the archive, so
    /// <c>dataBase</c> is 0.
    ///
    /// The index itself lives in <c>sango2.index.json</c> next to the archive, so
    /// the game never has to scan for it.
    /// </summary>
    public sealed class Pak : IDisposable
    {
        public sealed class Entry
        {
            public long Offset;
            public int Size;
        }

        [Serializable]
        private sealed class Manifest
        {
            public string file;
            public int size;
            public int outerStart;
            public int innerStart;
            public int dataBase;
            public List<Record> members;
            public List<Record> data;
        }

        [Serializable]
        private struct Record
        {
            public string path;
            public long offset;
            public int size;
        }

        private static Pak _instance;

        public static Pak Instance => _instance;

        private readonly FileStream _stream;
        private readonly Manifest _manifest;
        private readonly Dictionary<string, Entry> _members = new Dictionary<string, Entry>();
        private readonly Dictionary<string, Entry> _data = new Dictionary<string, Entry>();

        public static bool TryOpen(out Pak pak)
        {
            pak = _instance;
            return pak != null;
        }

        private Pak(FileStream stream, Manifest manifest)
        {
            _stream = stream;
            _manifest = manifest;
        }

        public static Pak Open()
        {
            if (_instance != null)
            {
                return _instance;
            }

            string root = Application.streamingAssetsPath;
            // On iOS and on the desktop the streaming assets are a plain
            // directory, but some platforms hand out a URL instead - the
            // file system APIs of .NET do not understand those.
            if (root.StartsWith("file://", StringComparison.OrdinalIgnoreCase))
            {
                root = root.Substring("file://".Length);
            }
            if (root.StartsWith("jar:", StringComparison.OrdinalIgnoreCase) ||
                root.StartsWith("http", StringComparison.OrdinalIgnoreCase))
            {
                Debug.LogError("Sango2: the archive has to be read through " +
                               "UnityWebRequest on this platform");
                return null;
            }
            string pakPath = Path.Combine(root, "Sango2.pak");
            string indexPath = Path.Combine(root, "sango2.index.json");

            if (!File.Exists(pakPath) || !File.Exists(indexPath))
            {
                Debug.LogError($"Sango2: archive not found in {root}");
                return null;
            }

            Manifest manifest;
            try
            {
                manifest = JsonUtility.FromJson<Manifest>(File.ReadAllText(indexPath));
            }
            catch (Exception e)
            {
                Debug.LogError($"Sango2: index could not be read: {e.Message}");
                return null;
            }

            var stream = new FileStream(pakPath, FileMode.Open, FileAccess.Read, FileShare.Read);
            _instance = new Pak(stream, manifest);
            Debug.Log($"Sango2: opened {pakPath} ({manifest.members?.Count ?? 0} members)");
            return _instance;
        }

        /// <summary>Normalises a game path: <c>Shape\Map\ChinaMap.SHP</c> -> upper case.</summary>
        public static string Normalise(string path)
        {
            return path.Replace('/', '\\').TrimStart('\\').ToUpperInvariant();
        }

        private Entry Member(string path)
        {
            string key = Normalise(path);
            if (_members.TryGetValue(key, out Entry cached))
            {
                return cached;
            }
            Entry entry = Find(_manifest.members, key, 0);
            if (entry != null)
            {
                _members[key] = entry;
            }
            return entry;
        }

        private Entry DataFile(string path)
        {
            string key = Normalise(path);
            if (_data.TryGetValue(key, out Entry cached))
            {
                return cached;
            }
            Entry entry = Find(_manifest.data, key, _manifest.dataBase);
            if (entry != null)
            {
                _data[key] = entry;
            }
            return entry;
        }

        private static Entry Find(List<Record> records, string key, long baseOffset)
        {
            if (records == null)
            {
                return null;
            }
            for (int i = 0; i < records.Count; i++)
            {
                if (Normalise(records[i].path) == key)
                {
                    return new Entry { Offset = records[i].offset + baseOffset, Size = records[i].size };
                }
            }
            return null;
        }

        public bool Contains(string path)
        {
            return Member(path) != null;
        }

        /// <summary>Raw bytes of a Shape / Sound / Script member.</summary>
        public byte[] Read(string path)
        {
            Entry entry = Member(path);
            return entry == null ? null : ReadAt(entry.Offset, entry.Size);
        }

        /// <summary>Raw bytes of one of the INI-style data files (TIMES1.INI, SANGO.20 ...).</summary>
        public byte[] ReadData(string path)
        {
            Entry entry = DataFile(path);
            return entry == null ? null : ReadAt(entry.Offset, entry.Size);
        }

        private byte[] ReadAt(long offset, int size)
        {
            if (size <= 0)
            {
                return Array.Empty<byte>();
            }
            var buffer = new byte[size];
            lock (_stream)
            {
                _stream.Position = offset;
                int read = 0;
                while (read < size)
                {
                    int got = _stream.Read(buffer, read, size - read);
                    if (got <= 0)
                    {
                        break;
                    }
                    read += got;
                }
                if (read < size)
                {
                    Array.Resize(ref buffer, read);
                }
            }
            return buffer;
        }

        public void Dispose()
        {
            _stream?.Dispose();
            _instance = null;
        }
    }
}
