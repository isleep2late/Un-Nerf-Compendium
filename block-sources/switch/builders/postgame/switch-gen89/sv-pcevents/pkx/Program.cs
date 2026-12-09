using System.Buffers.Binary;
using PKHeX.Core;
var mode = args[0];
GameVersion V(string g) => g == "scarlet" ? GameVersion.SL : GameVersion.VL;
SAV9SV Sav(GameVersion v, string ot, ushort tid, ushort sid, byte gender, int lang)
{
    var s = (SAV9SV)BlankSaveFile.Get(v, ot);
    s.Language = lang; s.TID16 = tid; s.SID16 = sid; s.Gender = gender; s.OT = ot;
    return s;
}
if (mode == "gen")
{
    var v = V(args[1]);
    var rows = new List<byte[]>();
    var tsv = new List<string> { "index\tcard_id\tspecies_id\tspecies\tform\tlevel\tshiny\tflags\tlanguage\tot\tec\ttitle" };
    var seen = new HashSet<string>();
    var skipped = new List<string>();
    var S = GameInfo.Strings;
    int[] langs = [2, 1, 3, 4, 5, 7, 8, 9, 10];
    foreach (var wc in EncounterEvent.MGDB_G9)
    {
        if (!wc.IsEntity) continue;
        var key = $"{wc.CardID}|{wc.Species}|{wc.Form}|{wc.Level}|{wc.Shiny}";
        if (seen.Contains(key)) continue;
        PK9 best = null; int bl = 0; string why = "";
        foreach (var lang in langs)
        {
            var sav = Sav(v, "IS2L", 12345, 54321, 0, lang);
            ParseSettings.InitFromSaveFileData(sav);
            PK9 pk;
            try { pk = wc.ConvertToPKM(sav, EncounterCriteria.Unrestricted); } catch { continue; }
            if (pk.Version != v) continue;
            pk.ResetPartyStats(); pk.RefreshChecksum();
            var la = new LegalityAnalysis(pk);
            if (!la.Valid || la.EncounterMatch is not WC9) { if (why.Length == 0) why = la.Report().Replace('\n', '|').Replace('\r', ' '); continue; }
            best = pk; bl = lang; break;
        }
        if (best == null) { skipped.Add($"{key}\t{S.Species[wc.Species]}\t{wc.CardTitle}\t{why}"); continue; }
        seen.Add(key);
        byte flags = 0;
        if (wc.OTGender >= 2) flags |= 1;
        if (best.CurrentHandler == 0) flags |= 2; else flags |= 4;
        ushort xv = (ushort)best.ShinyXor;
        if ((flags & 1) != 0)
        {
            if (best.IsShiny) flags |= 8;
            else if (wc.Shiny == Shiny.Never) flags |= 16;
        }
        var row = new byte[8 + 0x158];
        row[0] = flags; row[1] = (byte)bl;
        BinaryPrimitives.WriteUInt16LittleEndian(row.AsSpan(2), xv);
        BinaryPrimitives.WriteUInt16LittleEndian(row.AsSpan(4), (ushort)wc.CardID);
        var raw = best.Data.ToArray(); if (raw.Length != 0x158) throw new Exception("size"); raw.CopyTo(row, 8);
        tsv.Add($"{rows.Count}\t{wc.CardID}\t{wc.Species}\t{S.Species[wc.Species]}\t{wc.Form}\t{best.CurrentLevel}\t{wc.Shiny}\t{flags}\t{bl}\t{best.OriginalTrainerName}\t{best.EncryptionConstant:X8}\t{wc.CardTitle}");
        rows.Add(row);
    }
    var ecs = new HashSet<uint>();
    foreach (var r in rows) if (!ecs.Add(BinaryPrimitives.ReadUInt32LittleEndian(r.AsSpan(8)))) throw new Exception("EC clash");
    using var f = File.Create(args[2]);
    var h = new byte[16];
    "PCEV"u8.CopyTo(h);
    BinaryPrimitives.WriteUInt16LittleEndian(h.AsSpan(4), (ushort)rows.Count);
    BinaryPrimitives.WriteUInt16LittleEndian(h.AsSpan(6), 8 + 0x158);
    f.Write(h);
    foreach (var r in rows) f.Write(r);
    File.WriteAllLines(args[3], tsv);
    File.WriteAllLines(args[3] + ".skipped", skipped.Where(x => !seen.Contains(x.Split('\t')[0])).Distinct());
    Console.WriteLine($"{args[1]} cards={rows.Count} skipped={skipped.Count}");
}
if (mode == "check")
{
    var v = V(args[1]);
    var box = File.ReadAllBytes(args[2]);
    var sav = Sav(v, args[3], ushort.Parse(args[4]), ushort.Parse(args[5]), byte.Parse(args[6]), int.Parse(args[7]));
    ParseSettings.InitFromSaveFileData(sav);
    int n = 0, ok = 0, own = 0;
    for (int i = 0; i + 0x158 <= box.Length; i += 0x158)
    {
        var pk = new PK9(box.AsSpan(i, 0x158).ToArray());
        if (pk.Species == 0) continue;
        n++;
        if (!pk.ChecksumValid) { Console.WriteLine($"BADSUM slot {i / 0x158}"); continue; }
        var la = new LegalityAnalysis(pk, sav.Personal);
        bool mine = pk.OriginalTrainerName == sav.OT && pk.TID16 == sav.TID16 && pk.SID16 == sav.SID16;
        if (mine) own++;
        if (la.Valid && la.EncounterMatch is WC9) ok++;
        else Console.WriteLine($"INVALID slot {i / 0x158} {(Species)pk.Species} OT={pk.OriginalTrainerName} {la.Report()}".Replace('\n', '|'));
    }
    Console.WriteLine($"SUMMARY {args[1]} delivered={n} legal={ok} player_ot={own}");
}
