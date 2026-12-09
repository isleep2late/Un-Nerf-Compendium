using PKHeX.Core;
if (args[0] == "check")
{
    int okc = 0, badc = 0;
    foreach (var f in Directory.GetFiles(args[1], "*.pb7").OrderBy(x => x))
    {
        var pk = new PB7(File.ReadAllBytes(f));
        var la = new LegalityAnalysis(pk);
        if (la.Valid) okc++; else { badc++; Console.WriteLine($"{Path.GetFileName(f)} {GameInfo.Strings.Species[pk.Species]} " + string.Join("; ", la.Results.Where(r => !r.Valid).Select(r => r.Identifier + ":" + r.Result).Take(3))); }
    }
    Console.WriteLine($"check: {okc} legal, {badc} not legal");
    return badc == 0 ? 0 : 1;
}
var outDir = args[0];
Directory.CreateDirectory(outDir);
var rnd = new Random(20261209);
SaveFile Mk(GameVersion v, string name, ushort tid, ushort sid, byte gender, LanguageID lang)
{
    var s = BlankSaveFile.Get(v, name, lang);
    s.TID16 = tid; s.SID16 = sid; s.Gender = gender; s.Language = (int)lang; s.OT = name;
    return s;
}
void Name(byte[] d, int off, string n) { for (int i = 0; i < 26; i++) d[off + i] = 0; for (int i = 0; i < n.Length && i < 12; i++) { d[off + 2 * i] = (byte)n[i]; d[off + 2 * i + 1] = (byte)(n[i] >> 8); } }
PB7 Apply(byte[] tmpl, int flags, ITrainerInfo p)
{
    var d = (byte[])tmpl.Clone();
    if ((flags & 1) != 0)
    {
        Name(d, 0xB0, p.OT);
        BitConverter.GetBytes((uint)(p.TID16 | (p.SID16 << 16))).CopyTo(d, 0x0C);
        d[0xDD] = (byte)((d[0xDD] & 0x7F) | ((p.Gender & 1) << 7));
        int mode = (flags >> 4) & 7;
        uint pid = BitConverter.ToUInt32(d, 0x18);
        uint x = (uint)(p.TID16 ^ p.SID16);
        if (mode == 0) { if (((pid >> 16) ^ (pid & 0xFFFF) ^ x) < 16) pid ^= 0x10000000; }
        else if (mode == 2) { uint lo = pid & 0xFFFF; pid = ((x ^ lo) << 16) | lo; }
        BitConverter.GetBytes(pid).CopyTo(d, 0x18);
    }
    else
    {
        Name(d, 0x78, p.OT);
        d[0x92] = (byte)(p.Gender & 1);
        d[0x93] = 1;
    }
    var pk = new PB7(d);
    pk.RefreshChecksum();
    return pk;
}
var langs = new[] { LanguageID.English, LanguageID.Japanese, LanguageID.French, LanguageID.German, LanguageID.Italian, LanguageID.Spanish, LanguageID.Korean, LanguageID.ChineseS, LanguageID.ChineseT };
var S = GameInfo.Strings;
foreach (var gv in new[] { GameVersion.GP, GameVersion.GE })
{
    var recs = new List<byte[]>(); var tsv = new List<string>(); var seen = new HashSet<string>(); int idx = 0;
    foreach (var w in EncounterEvent.MGDB_G7GG)
    {
        if (!w.IsEntity) { tsv.Add($"-\t{w.CardID}\t(item card)\tSKIP not a Pokemon"); continue; }
        string key = $"{w.CardID}/{w.Species}/{w.Form}/{w.Level}/{w.OriginalTrainerName}";
        if (!seen.Add(key)) continue;
        if (!w.CanBeReceivedByVersion(gv)) { tsv.Add($"-\t{w.CardID}\t{S.Species[w.Species]}\tSKIP not for {gv}"); continue; }
        PB7 good = null; int gflags = 0; LanguageID glang = 0; string why = "";
        foreach (var lang in langs)
        {
            var a = Mk(gv, "isltwo", 12345, 54321, 0, lang);
            var b = Mk(gv, "Tester", 4242, 777, 1, lang);
            PB7 pa, pb;
            try { pa = (PB7)w.ConvertToPKM(a); pb = (PB7)w.ConvertToPKM(b); } catch (Exception e) { why = e.Message; continue; }
            bool pot = pa.OriginalTrainerName == a.OT && pb.OriginalTrainerName == b.OT;
            int mode = w.PIDType switch { ShinyType6.Never => 0, ShinyType6.Random => 1, ShinyType6.Always => 2, _ => 3 };
            int flags = (pot ? 1 : 0) | (mode << 4);
            pa.ResetPartyStats(); pa.RefreshChecksum();
            var tm = pa.Data.ToArray();
            bool ok = true;
            foreach (var t in new ITrainerInfo[] { a, b, Mk(gv, "サトシ", 60001, 11, 0, LanguageID.Japanese), Mk(gv, "ABCDEFGHIJKL", 1, 65535, 1, LanguageID.German) })
            {
                if (!ok) break;
                var pk = Apply(tm, flags, t);
                var la = new LegalityAnalysis(pk);
                if (!la.Valid) { ok = false; why = string.Join("; ", la.Results.Where(r => !r.Valid).Select(r => r.Identifier + ":" + r.Result).Take(3)) + " enc=" + la.EncounterMatch?.GetType().Name; }
            }
            if (ok) { good = pa; gflags = flags; glang = lang; break; }
        }
        if (good == null) { tsv.Add($"-\t{w.CardID}\t{S.Species[w.Species]}\tSKIP {why}"); continue; }
        var rec = new byte[0x1A0];
        var dsav = new SAV7b();
        var z0 = dsav.Zukan.Data.ToArray();
        dsav.Zukan.SetDex(good);
        var z1 = dsav.Zukan.Data.ToArray();
        var dex = new List<(int off, byte mask)>();
        for (int o = 0; o < z0.Length; o++)
            if (z0[o] != z1[o] && (z1[o] & z0[o]) == z0[o]) dex.Add((o, (byte)(z1[o] & ~z0[o])));
        if (dex.Count > 36) throw new Exception($"dex bits {dex.Count} for card {w.CardID}");
        BitConverter.GetBytes((ushort)dex.Count).CopyTo(rec, 0x110);
        for (int k = 0; k < dex.Count; k++) { BitConverter.GetBytes((ushort)dex[k].off).CopyTo(rec, 0x112 + 4 * k); rec[0x114 + 4 * k] = dex[k].mask; }
        BitConverter.GetBytes((ushort)gflags).CopyTo(rec, 0);
        BitConverter.GetBytes((ushort)good.Species).CopyTo(rec, 2);
        BitConverter.GetBytes((ushort)w.CardID).CopyTo(rec, 4);
        rec[6] = good.Form; rec[7] = (byte)glang;
        good.Data.ToArray().CopyTo(rec, 8);
        recs.Add(rec);
        tsv.Add($"{idx}\t{w.CardID}\tdex {BitConverter.ToUInt16(rec, 0x110)}\t{S.Species[good.Species]}\tLv {good.CurrentLevel}\tOT {((gflags & 1) != 0 ? "(player)" : good.OriginalTrainerName)}\tshiny {w.PIDType}\tflags 0x{gflags:X2}\tlang {glang}\t{w.CardTitle}");
        idx++;
    }
    var name = gv == GameVersion.GP ? "lgp" : "lge";
    using (var f = File.Create(Path.Combine(outDir, $"events_{name}.bin")))
    {
        f.Write(System.Text.Encoding.ASCII.GetBytes("IS2LWB7\0"));
        f.Write(BitConverter.GetBytes(recs.Count)); f.Write(BitConverter.GetBytes(0x1A0));
        foreach (var r in recs) f.Write(r);
    }
    File.WriteAllLines(Path.Combine(outDir, $"events_{name}.tsv"), tsv);
    var chk = new List<string>();
    var ts = new ITrainerInfo[] { Mk(gv, "Crypt", 31337, 4, 1, LanguageID.English), Mk(gv, "サトシ", 60001, 11, 0, LanguageID.Japanese), Mk(gv, "ABCDEFGHIJKL", 1, 65535, 1, LanguageID.German) };
    for (int k = 0; k < recs.Count; k++)
    {
        var r = recs[k]; var t = ts[k % 3];
        var pk = Apply(r.AsSpan(8, 0x104).ToArray(), BitConverter.ToUInt16(r, 0), t);
        var enc = pk.Data.ToArray(); PokeCrypto.Encrypt67(enc);
        var nm = new byte[26]; System.Text.Encoding.Unicode.GetBytes(t.OT).CopyTo(nm, 0);
        chk.Add($"{k} {Convert.ToHexString(nm)} {(uint)(t.TID16 | (t.SID16 << 16))} {t.Gender} {Convert.ToHexString(enc)}");
    }
    File.WriteAllLines(Path.Combine(outDir, $"vectors_{name}.txt"), chk);
    Console.WriteLine($"{gv}: {recs.Count} events");
}
return 0;
