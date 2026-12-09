using PKHeX.Core;
var outDir = args[0];
Directory.CreateDirectory(outDir);
var rnd = new Random(20261209);
uint R32() => (uint)rnd.NextInt64(0, 0x100000000L);
SaveFile Mk(GameVersion v, string name, ushort tid, ushort sid, byte gender, LanguageID lang)
{
    var s = BlankSaveFile.Get(v, name, lang);
    s.TID16 = tid; s.SID16 = sid; s.Gender = gender; s.Language = (int)lang; s.OT = name;
    return s;
}
PK8 Apply(byte[] tmpl, int flags, ITrainerInfo p, uint ec, uint pid)
{
    var pk = new PK8((byte[])tmpl.Clone());
    void Name(int off) { var d = pk.Data; for (int i = 0; i < 26; i++) d[off + i] = 0; for (int i = 0; i < p.OT.Length && i < 12; i++) { d[off + 2 * i] = (byte)p.OT[i]; d[off + 2 * i + 1] = (byte)(p.OT[i] >> 8); } }
    if ((flags & 1) != 0) { Name(0xF8); pk.TID16 = p.TID16; pk.SID16 = p.SID16; pk.OriginalTrainerGender = p.Gender; }
    else { Name(0xA8); pk.HandlingTrainerGender = p.Gender; pk.HandlingTrainerLanguage = (byte)p.Language; }
    if ((flags & 2) != 0) pk.EncryptionConstant = ec;
    int mode = (flags >> 4) & 7;
    uint x = (uint)(pk.TID16 ^ pk.SID16);
    if (mode == 0) { if (((pid >> 16) ^ (pid & 0xFFFF) ^ x) < 16) pid ^= 0x10000000; pk.PID = pid; }
    else if (mode == 1) pk.PID = pid;
    else if (mode == 2 || mode == 3) { uint lo = pk.PID & 0xFFFF; pk.PID = ((x ^ lo ^ (mode == 2 ? 1u : 0u)) << 16) | lo; }
    pk.RefreshChecksum();
    return pk;
}
byte[] Enc(byte[] d) { var o = (byte[])d.Clone(); PokeCrypto.Encrypt8(o); return o; }
var langs = new[] { LanguageID.English, LanguageID.Japanese, LanguageID.Korean, LanguageID.ChineseT, LanguageID.ChineseS, LanguageID.French, LanguageID.German, LanguageID.Italian, LanguageID.Spanish };
var S = GameInfo.Strings;
foreach (var gv in new[] { GameVersion.SW, GameVersion.SH })
{
    var recs = new List<byte[]>();
    var tsv = new List<string>();
    var seen = new HashSet<string>();
    int idx = 0, skipped = 0;
    foreach (var wc in EncounterEvent.MGDB_G8)
    {
        if (wc is not WC8 w || !w.IsEntity) continue;
        string key = $"{w.CardID}/{w.Species}/{w.Form}/{w.Level}/{w.PIDType}/{w.GetOT(2)}/{w.RestrictVersion}";
        string why = "";
        if (!seen.Add(key)) continue;
        if (w.RestrictVersion != 0 && !w.CanBeReceivedByVersion(gv)) { tsv.Add($"-\t{w.CardID}\t{S.Species[w.Species]}\tSKIP not for {gv}"); continue; }
        PK8 good = null; int gflags = 0; LanguageID glang = 0;
        foreach (var lang in langs)
        {
            var a = Mk(gv, "isltwo", 12345, 54321, 0, lang);
            var b = Mk(gv, "Tester", 4242, 777, 1, lang);
            PK8 pa, pb;
            try { pa = (PK8)w.ConvertToPKM(a); pb = (PK8)w.ConvertToPKM(b); } catch (Exception e) { why = e.Message; continue; }
            if (pa == null) { why = "null"; continue; }
            bool pot = pa.OriginalTrainerName == a.OT && pb.OriginalTrainerName == b.OT;
            int mode = w.PIDType switch { ShinyType8.Never => 0, ShinyType8.Random => 1, ShinyType8.AlwaysStar => 2, ShinyType8.AlwaysSquare => 3, _ => 4 };
            int flags = (pot ? 1 : 0) | (w.EncryptionConstant == 0 ? 2 : 0) | (mode << 4);
            pa.ResetPartyStats(); pa.Stat_HPCurrent = pa.Stat_HPMax; pa.RefreshChecksum();
            var tm = pa.Data.ToArray();
            bool ok = true;
            foreach (var t in new ITrainerInfo[] { b, Mk(gv, "サトシ", 60001, 11, 0, LanguageID.Japanese), Mk(gv, "ABCDEFGHIJKL", 1, 65535, 1, LanguageID.German) })
                for (int k = 0; k < 4 && ok; k++)
                {
                    var pk = Apply(tm, flags, t, R32(), R32());
                    var la = new LegalityAnalysis(pk);
                    if (!la.Valid) { ok = false; why = string.Join("; ", la.Results.Where(r => !r.Valid).Select(r => r.Identifier + ":" + r.Result).Take(3)) + " enc=" + la.EncounterMatch?.GetType().Name; }
                }
            if (ok) { good = pa; gflags = flags; glang = lang; break; }
        }
        if (good == null) { skipped++; tsv.Add($"-\t{w.CardID}\t{S.Species[w.Species]}\tSKIP {why}"); continue; }
        var rec = new byte[0x160];
        BitConverter.GetBytes((ushort)gflags).CopyTo(rec, 0);
        BitConverter.GetBytes((ushort)good.Species).CopyTo(rec, 2);
        BitConverter.GetBytes((ushort)w.CardID).CopyTo(rec, 4);
        rec[6] = good.Form; rec[7] = (byte)glang;
        good.Data.ToArray().CopyTo(rec, 8);
        recs.Add(rec);
        tsv.Add($"{idx}\t{w.CardID}\t{S.Species[good.Species]}\tform {good.Form}\tLv {good.CurrentLevel}\tOT {((gflags & 1) != 0 ? "(player)" : good.OriginalTrainerName)}\tshiny {w.PIDType}\tflags 0x{gflags:X2}\tlang {glang}\t{w.CardTitle}");
        idx++;
    }
    foreach (var (sp, fm) in new (ushort, byte)[] { (83, 0), (222, 0), (252, 0), (255, 0), (258, 0), (263, 0), (422, 0) })
    {
        var enc = new EncounterEgg8(sp, fm, gv);
        var a = Mk(gv, "isltwo", 12345, 54321, 0, LanguageID.English);
        var pa = enc.ConvertToPKM(a);
        pa.ResetPartyStats(); pa.Stat_HPCurrent = pa.Stat_HPMax; pa.RefreshChecksum();
        int flags = 1 | 2 | (1 << 4);
        var tm = pa.Data.ToArray();
        bool ok = true; string why = "";
        foreach (var t in new ITrainerInfo[] { Mk(gv, "Tester", 4242, 777, 1, LanguageID.English), Mk(gv, "サトシ", 60001, 11, 0, LanguageID.Japanese), Mk(gv, "ABCDEFGHIJKL", 1, 65535, 1, LanguageID.German) })
            for (int k = 0; k < 4 && ok; k++)
            {
                var pk = Apply(tm, flags, t, R32(), R32());
                var la = new LegalityAnalysis(pk);
                if (!la.Valid) { ok = false; why = string.Join("; ", la.Results.Where(r => !r.Valid).Select(r => r.Identifier + ":" + r.Result).Take(3)); }
            }
        if (!ok) { skipped++; tsv.Add($"-\tegg\t{S.Species[sp]}\tSKIP {why}"); continue; }
        var rec = new byte[0x160];
        BitConverter.GetBytes((ushort)flags).CopyTo(rec, 0);
        BitConverter.GetBytes(sp).CopyTo(rec, 2);
        rec[6] = fm; rec[7] = (byte)LanguageID.English;
        tm.CopyTo(rec, 8);
        recs.Add(rec);
        tsv.Add($"{idx}\tegg\t{S.Species[sp]}\tform {fm}\tLv 1\tOT (player)\tshiny Random\tflags 0x{flags:X2}\tlang English\tbred in this game (HOME-only species)");
        idx++;
    }
    var name = gv == GameVersion.SW ? "sword" : "shield";
    using (var f = File.Create(Path.Combine(outDir, $"events_{name}.bin")))
    {
        f.Write(System.Text.Encoding.ASCII.GetBytes("IS2LWC8\0"));
        f.Write(BitConverter.GetBytes(recs.Count)); f.Write(BitConverter.GetBytes(0x160));
        foreach (var r in recs) f.Write(r);
    }
    File.WriteAllLines(Path.Combine(outDir, $"events_{name}.tsv"), tsv);
    var chk = new List<string>();
    var ts = new ITrainerInfo[] { Mk(gv, "Crypt", 31337, 4, 1, LanguageID.English), Mk(gv, "サトシ", 60001, 11, 0, LanguageID.Japanese), Mk(gv, "ABCDEFGHIJKL", 1, 65535, 1, LanguageID.German) };
    for (int k = 0; k < recs.Count; k++)
    {
        var r = recs[k]; var t = ts[k % 3]; uint ec = R32(), pid = R32();
        var pk = Apply(r.AsSpan(8, 0x158).ToArray(), BitConverter.ToUInt16(r, 0), t, ec, pid);
        var nm = new byte[26]; System.Text.Encoding.Unicode.GetBytes(t.OT).CopyTo(nm, 0);
        chk.Add($"{k} {Convert.ToHexString(nm)} {(uint)(t.TID16 | (t.SID16 << 16))} {t.Gender} {t.Language} {ec} {pid} {Convert.ToHexString(Enc(pk.Data.ToArray()))}");
    }
    File.WriteAllLines(Path.Combine(outDir, $"vectors_{name}.txt"), chk);
    Console.WriteLine($"{gv}: {recs.Count} events, {skipped} skipped");
}
