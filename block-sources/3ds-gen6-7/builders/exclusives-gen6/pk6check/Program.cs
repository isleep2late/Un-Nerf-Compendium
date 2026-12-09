using System.Text.Json;
using PKHeX.Core;

static PK6 Make(int species, int form, int version, int level, int loc, int ball, uint seed)
{
    var r = new Random((int)seed);
    var pk = new PK6();
    pk.Species = (ushort)species;
    pk.Form = (byte)form;
    pk.Version = (GameVersion)version;
    pk.Language = 2;
    pk.OriginalTrainerName = "UNC";
    pk.OriginalTrainerGender = 0;
    pk.TID16 = 12345; pk.SID16 = 54321;
    pk.EncryptionConstant = (uint)r.Next();
    pk.PID = (uint)r.Next();
    if (pk.IsShiny) pk.PID ^= 0x10000000;
    pk.Nature = (Nature)r.Next(25);
    pk.SetRandomIVs();
    pk.Nickname = SpeciesName.GetSpeciesNameGeneration(pk.Species, pk.Language, 6);
    pk.IsNicknamed = false;
    pk.MetLocation = (ushort)loc;
    pk.MetLevel = (byte)level;
    pk.CurrentLevel = (byte)level;
    pk.Ball = (byte)ball;
    pk.MetDate = new DateOnly(2015, 1, 1);
    pk.ConsoleRegion = 1; pk.Country = 49; pk.Region = 7;
    pk.CurrentHandler = 0;
    pk.OriginalTrainerFriendship = pk.PersonalInfo.BaseFriendship;
    pk.Gender = EntityGender.GetFromPIDAndRatio(pk.PID, pk.PersonalInfo.Gender);
    pk.RefreshAbility(r.Next(2));
    pk.SetRandomMemory6();
    var la = new LegalityAnalysis(pk);
    Span<ushort> mv = stackalloc ushort[4];
    la.GetSuggestedCurrentMoves(mv);
    pk.SetMoves(mv);
    pk.HealPP();
    pk.ResetPartyStats();
    pk.RefreshChecksum();
    return pk;
}

var mode = args[0];
if (mode == "legal")
{
    var rows = JsonSerializer.Deserialize<int[][]>(File.ReadAllText(args[1]));
    int ok = 0, bad = 0, negIll = 0, negN = 0;
    foreach (var row in rows)
    {
        int sp = row[0], fo = row[1], ver = row[2], lo = row[3], hi = row[4], own = row[5];
        var locs = new List<int>();
        for (int loc = 2; loc < 400; loc += 2)
            if (new LegalityAnalysis(Make(sp, fo, ver, lo, loc, 4, 1)).Valid) locs.Add(loc);
        bool allok = locs.Count > 0;
        var fails = new List<string>();
        for (int lv = lo; lv <= hi; lv++)
        {
            bool any = false;
            foreach (var loc in locs)
            {
                bool all = true;
                foreach (var ball in new[] { 4, 2, 3 })
                    for (uint s = 1; s <= 3; s++)
                        if (!new LegalityAnalysis(Make(sp, fo, ver, lv, loc, ball, s)).Valid) all = false;
                if (all) { any = true; break; }
            }
            if (!any) { allok = false; fails.Add($"lv{lv}: no location takes it"); }
        }
        foreach (var loc in locs)
        {
            negN++;
            if (!new LegalityAnalysis(Make(sp, fo, own, lo, loc, 4, 1)).Valid) negIll++;
        }
        Console.WriteLine($"{SpeciesName.GetSpeciesName((ushort)sp, 2)} #{sp}-{fo} as {(GameVersion)ver} lv {lo}-{hi}: legal locations [{string.Join(",", locs)}] {(allok ? "LEGAL" : "ILLEGAL")}");
        foreach (var f in fails.Take(3)) Console.WriteLine("  " + f);
        if (allok) ok++; else bad++;
    }
    Console.WriteLine($"rows {ok + bad}: legal {ok}, illegal {bad}; negative control (own version, same species/location/level): {negIll}/{negN} illegal");
}
else if (mode == "make")
{
    var pk = Make(int.Parse(args[1]), int.Parse(args[2]), int.Parse(args[3]), int.Parse(args[4]), int.Parse(args[5]), 4, 7);
    File.WriteAllBytes(args[6], pk.Data.Slice(0, 0xE8).ToArray());
    Console.WriteLine($"made {pk.Species} v{(int)pk.Version} legal={new LegalityAnalysis(pk).Valid}");
}
else if (mode == "read")
{
    var data = File.ReadAllBytes(args[1]);
    var pk = new PK6(data);
    var la = new LegalityAnalysis(pk);
    Console.WriteLine($"read {SpeciesName.GetSpeciesName(pk.Species, 2)} #{pk.Species} version {(int)pk.Version} {pk.Version} checksum {(pk.ChecksumValid ? "ok" : "BAD")} {(la.Valid ? "LEGAL" : "ILLEGAL")} enc={la.EncounterOriginal?.GetType().Name} {la.EncounterOriginal?.Version}");
    if (!la.Valid) Console.WriteLine("  " + la.Report(false).Replace("\n", " | "));
}
