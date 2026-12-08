using System.Reflection;
using System.Text;
using System.Text.Json;
using PKHeX.Core;

static class GiftGen
{
    static readonly string[] Order = { "Common", "International", "Japan", "Eggs", "PCNY" };

    static Array Arr(string name)
    {
        var f = typeof(PK3).Assembly.GetType("PKHeX.Core.EncountersWC3").GetField(name, BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic);
        return (Array)f.GetValue(null);
    }

    static dynamic Template(string reference)
    {
        var parts = reference.Split('#');
        var arrName = parts[0].Split('.')[1].Trim();
        var idx = int.Parse(parts[1]);
        foreach (var n in Order)
        {
            if (n == arrName) return Arr(n).GetValue(idx);
            idx -= Arr(n).Length;
        }
        throw new ArgumentException("unknown template array " + reference);
    }

    static SimpleTrainerInfo Trainer(GameVersion v, int lang)
    {
        return new SimpleTrainerInfo(v) { OT = "EMERALD", TID16 = 12345, SID16 = 54321, Gender = 0, Language = lang };
    }

    static string Hex(ReadOnlySpan<byte> b) => Convert.ToHexString(b).ToLowerInvariant();

    static List<string> Report(LegalityAnalysis la)
    {
        var o = new List<string>();
        foreach (var line in la.Report(true).Split('\n'))
        {
            var t = line.Trim();
            if (t.Length > 0) o.Add(t);
        }
        return o;
    }

    static object Describe(PK3 pk, LegalityAnalysis la)
    {
        var s = GameInfo.Strings;
        return new
        {
            species = pk.Species,
            speciesName = s.Species[pk.Species],
            isEgg = pk.IsEgg,
            level = pk.CurrentLevel,
            pid = pk.PID.ToString("X8"),
            ot = pk.OriginalTrainerName,
            otGender = pk.OriginalTrainerGender,
            tid = pk.TID16,
            sid = pk.SID16,
            language = pk.Language,
            version = (int)pk.Version,
            metLocation = pk.MetLocation,
            metLevel = pk.MetLevel,
            ball = pk.Ball,
            fatefulEncounter = pk.FatefulEncounter,
            heldItem = pk.HeldItem,
            moves = new[] { pk.Move1, pk.Move2, pk.Move3, pk.Move4 },
            moveNames = new[] { pk.Move1, pk.Move2, pk.Move3, pk.Move4 }.Where(m => m != 0).Select(m => m < s.Move.Count ? s.Move[m] : "#" + m).ToArray(),
            ivs = new[] { pk.IV_HP, pk.IV_ATK, pk.IV_DEF, pk.IV_SPE, pk.IV_SPA, pk.IV_SPD },
            ribbons = Ribbons(pk),
            shiny = pk.IsShiny,
            nickname = pk.Nickname,
            valid = la.Valid,
            encounter = la.EncounterMatch?.LongName ?? "",
            pidiv = la.Info.PIDIV.Type.ToString(),
            report = Report(la),
        };
    }

    static string[] Ribbons(PK3 pk)
    {
        var o = new List<string>();
        foreach (var p in typeof(PK3).GetProperties())
        {
            if (!p.Name.StartsWith("Ribbon") || p.PropertyType != typeof(bool)) continue;
            if ((bool)p.GetValue(pk)) o.Add(p.Name);
        }
        return o.ToArray();
    }

    static int Gen(string selected, string outPath, int lang, int tries, GameVersion version, string game)
    {
        var lines = File.ReadAllLines(selected);
        var head = lines[0].Split('\t');
        int col(string n) => Array.IndexOf(head, n);
        var gifts = new List<object>();
        int bad = 0;
        foreach (var line in lines.Skip(1))
        {
            var c = line.Split('\t');
            var refs = c[col("pkhex_ref")].Split(';');
            dynamic pick = null;
            string pickRef = null;
            foreach (var r in refs)
            {
                var t = Template(r);
                if (refs.Length == 1 || t is not EncounterGift3 || (int)t.Language == lang)
                {
                    pick = t;
                    pickRef = r;
                    break;
                }
            }
            if (pick == null)
            {
                Console.Error.WriteLine($"slot {c[0]} {c[1]}: no template for language {lang}");
                bad++;
                continue;
            }
            PK3 pk = null;
            LegalityAnalysis la = null;
            for (int i = 0; i < tries; i++)
            {
                pk = (PK3)((IEncounterConvertible)pick).ConvertToPKM(Trainer(version, lang), EncounterCriteria.Unrestricted);
                pk.RefreshChecksum();
                la = new LegalityAnalysis(pk);
                if (la.Valid) break;
            }
            if (!la.Valid) bad++;
            pk.ForcePartyData();
            var enc = new byte[100];
            pk.WriteEncryptedDataParty(enc);
            var dec = new byte[100];
            pk.WriteDecryptedDataParty(dec);
            Console.WriteLine($"slot {c[0]} {c[1]} {pickRef} {GameInfo.Strings.Species[pk.Species]} egg={pk.IsEgg} OT={pk.OriginalTrainerName} {pk.TID16}/{pk.SID16} valid={la.Valid}");
            gifts.Add(new
            {
                slot = int.Parse(c[0]),
                eventKey = c[1],
                pkhexRef = pickRef,
                recipientOT = pick is EncounterGift3 g3 ? !g3.IsFixedTrainer : false,
                recipientID = pick is EncounterGift3 g4 ? g4.TID16 == ushort.MaxValue : false,
                orderByLanguage = c[col("order_by_language")],
                pk3Encrypted = Hex(enc),
                pk3Decrypted = Hex(dec),
                checkedBy = "PKHeX.Core " + typeof(PK3).Assembly.GetName().Version,
                pkm = Describe(pk, la),
            });
        }
        var doc = new { schema = "is2l/gen3-pc-events@1", game, language = lang, source = Path.GetFileName(selected), gifts };
        File.WriteAllText(outPath, JsonSerializer.Serialize(doc, new JsonSerializerOptions { WriteIndented = true, Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
        Console.WriteLine($"gifts={gifts.Count} invalid={bad}");
        return bad == 0 ? 0 : 1;
    }

    static int Check(string[] hexes)
    {
        int bad = 0;
        foreach (var h in hexes)
        {
            var data = Convert.FromHexString(h);
            var pk = new PK3(data);
            var la = new LegalityAnalysis(pk);
            if (!la.Valid) bad++;
            Console.WriteLine(JsonSerializer.Serialize(Describe(pk, la), new JsonSerializerOptions { Encoder = System.Text.Encodings.Web.JavaScriptEncoder.UnsafeRelaxedJsonEscaping }));
        }
        return bad == 0 ? 0 : 1;
    }

    static int Main(string[] args)
    {
        if (args.Length >= 3 && args[0] == "gen")
            return Gen(args[1], args[2], args.Length > 3 ? int.Parse(args[3]) : 2, 50,
                args.Length > 4 ? Enum.Parse<GameVersion>(args[4]) : GameVersion.E, args.Length > 5 ? args[5] : "emerald");
        if (args.Length >= 2 && args[0] == "check")
            return Check(args.Skip(1).ToArray());
        if (args.Length >= 2 && args[0] == "checkfile")
            return Check(File.ReadAllLines(args[1]).Where(l => l.Trim().Length > 0).ToArray());
        Console.Error.WriteLine("usage: gen <selected.tsv> <out.json> [language] [version] [game] | check <hex...> | checkfile <file>");
        return 2;
    }
}
