using System.Security.Cryptography;
using System.Text.Json;
using FlatSharp;
using LA = pkNX.Structures.FlatBuffers.Arceus;

static class P
{
    static readonly JsonSerializerOptions J = new() { WriteIndented = false };

    static (Func<byte[], object> parse, Func<object, byte[]> write, Type t) Kind(string k) => k switch
    {
        "la-trdata" => (b => LA.TrainerData.Serializer.Parse(b, FlatBufferDeserializationOption.GreedyMutable),
            o => W(LA.TrainerData.Serializer, (LA.TrainerData)o), typeof(LA.TrainerData)),
        "la-eventencount" => (b => LA.EventEncountArchive.Serializer.Parse(b, FlatBufferDeserializationOption.GreedyMutable),
            o => W(LA.EventEncountArchive.Serializer, (LA.EventEncountArchive)o), typeof(LA.EventEncountArchive)),
        "la-pokeadd" => (b => LA.PokeAddArchive.Serializer.Parse(b, FlatBufferDeserializationOption.GreedyMutable),
            o => W(LA.PokeAddArchive.Serializer, (LA.PokeAddArchive)o), typeof(LA.PokeAddArchive)),
        _ => throw new ArgumentException("kind: la-trdata | la-eventencount | la-pokeadd"),
    };

    static byte[] W<T>(ISerializer<T> s, T o) where T : class
    {
        var buf = new byte[s.GetMaxSize(o)];
        var n = s.Write(buf, o);
        return buf[..n];
    }

    static string Sha1(byte[] b) => Convert.ToHexStringLower(SHA1.HashData(b));

    static int Main(string[] a)
    {
        if (a.Length < 4) { Console.Error.WriteLine("latr dump|build|dumpdir|builddir <kind> <in> <out>"); return 2; }
        var (parse, write, t) = Kind(a[1]);
        switch (a[0])
        {
            case "dump":
                File.WriteAllText(a[3], JsonSerializer.Serialize(parse(File.ReadAllBytes(a[2])), t, J));
                return 0;
            case "build":
                return Build(a[2], a[3], parse, write, t);
            case "dumpdir":
                Directory.CreateDirectory(a[3]);
                foreach (var f in Directory.GetFiles(a[2], "*.bin").OrderBy(x => x, StringComparer.Ordinal))
                    File.WriteAllText(Path.Combine(a[3], Path.GetFileNameWithoutExtension(f) + ".json"), JsonSerializer.Serialize(parse(File.ReadAllBytes(f)), t, J));
                return 0;
            case "builddir":
                Directory.CreateDirectory(a[3]);
                foreach (var f in Directory.GetFiles(a[2], "*.json").OrderBy(x => x, StringComparer.Ordinal))
                {
                    var r = Build(f, Path.Combine(a[3], Path.GetFileNameWithoutExtension(f) + ".bin"), parse, write, t);
                    if (r != 0) return r;
                }
                return 0;
        }
        return 2;
    }

    static int Build(string src, string dst, Func<byte[], object> parse, Func<object, byte[]> write, Type t)
    {
        var o = JsonSerializer.Deserialize(File.ReadAllText(src), t, J)!;
        var b = write(o);
        var back = JsonSerializer.Serialize(parse(b), t, J);
        var want = JsonSerializer.Serialize(o, t, J);
        if (back != want) { Console.Error.WriteLine(src + ": re-read differs"); return 1; }
        File.WriteAllBytes(dst, b);
        Console.WriteLine($"{Path.GetFileName(dst)} {b.Length} {Sha1(b)} reread-ok");
        return 0;
    }
}
