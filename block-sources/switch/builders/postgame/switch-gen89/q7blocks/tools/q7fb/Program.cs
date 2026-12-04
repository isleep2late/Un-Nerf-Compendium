using System.Security.Cryptography;
using System.Text.Json;
using FlatSharp;
using SW = pkNX.Structures.FlatBuffers.SWSH;
using LA = pkNX.Structures.FlatBuffers.Arceus;
using SV = pkNX.Structures.FlatBuffers.SV;

static class P
{
    static readonly JsonSerializerOptions J = new() { WriteIndented = false };

    static (Func<byte[], object> parse, Func<object, byte[]> write, Type t) Kind(string k) => k switch
    {
        "swsh-tower-poke" => (b => SW.BattleTowerPokeArchive.Serializer.Parse(b, FlatBufferDeserializationOption.GreedyMutable),
            o => W(SW.BattleTowerPokeArchive.Serializer, (SW.BattleTowerPokeArchive)o), typeof(SW.BattleTowerPokeArchive)),
        "swsh-tower-trainer" => (b => SW.BattleTowerTrainerArchive.Serializer.Parse(b, FlatBufferDeserializationOption.GreedyMutable),
            o => W(SW.BattleTowerTrainerArchive.Serializer, (SW.BattleTowerTrainerArchive)o), typeof(SW.BattleTowerTrainerArchive)),
        "la-eventencount" => (b => LA.EventEncountArchive.Serializer.Parse(b, FlatBufferDeserializationOption.GreedyMutable),
            o => W(LA.EventEncountArchive.Serializer, (LA.EventEncountArchive)o), typeof(LA.EventEncountArchive)),
        "sv-trdata" => (b => SV.TrDataMainArray.Serializer.Parse(b, FlatBufferDeserializationOption.GreedyMutable),
            o => W(SV.TrDataMainArray.Serializer, (SV.TrDataMainArray)o), typeof(SV.TrDataMainArray)),
        _ => throw new ArgumentException("kind: swsh-tower-poke | swsh-tower-trainer | la-eventencount | sv-trdata"),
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
        if (a.Length < 3) { Console.Error.WriteLine("q7fb dump|build|rt <kind> <in> [out]"); return 2; }
        var (parse, write, t) = Kind(a[1]);
        switch (a[0])
        {
            case "dump":
            {
                var o = parse(File.ReadAllBytes(a[2]));
                File.WriteAllText(a[3], JsonSerializer.Serialize(o, t, J));
                return 0;
            }
            case "build":
            {
                var o = JsonSerializer.Deserialize(File.ReadAllText(a[2]), t, J)!;
                var b = write(o);
                var back = JsonSerializer.Serialize(parse(b), t, J);
                var want = JsonSerializer.Serialize(o, t, J);
                if (back != want) { Console.Error.WriteLine("re-read differs"); return 1; }
                File.WriteAllBytes(a[3], b);
                Console.WriteLine($"{a[3]} {b.Length} {Sha1(b)} reread-ok");
                return 0;
            }
            case "rt":
            {
                var src = File.ReadAllBytes(a[2]);
                var j1 = JsonSerializer.Serialize(parse(src), t, J);
                var o = JsonSerializer.Deserialize(j1, t, J)!;
                var b = write(o);
                var j2 = JsonSerializer.Serialize(parse(b), t, J);
                Console.WriteLine($"{a[2]} retail {src.Length} {Sha1(src)} rebuilt {b.Length} {Sha1(b)} same-bytes={src.AsSpan().SequenceEqual(b)} same-content={j1 == j2}");
                return j1 == j2 ? 0 : 1;
            }
        }
        return 2;
    }
}
