using PKHeX.Core;
int bad = 0, n = 0;
var outl = new List<string>();
foreach (var line in File.ReadAllLines(args[0]))
{
    var p = line.Split('\t');
    var ver = p[0] == "X" ? GameVersion.X : GameVersion.Y;
    var wc = new WC6(Convert.FromHexString(p[2]));
    string err = ""; bool valid = false; string ex = "";
    try
    {
        var sav = BlankSaveFile.Get(ver, "UNC", LanguageID.English);
        if (sav is IRegionOrigin ro) { ro.ConsoleRegion = 1; ro.Country = 49; ro.Region = 7; }
        var pk = wc.ConvertToPKM(sav);
        if (pk.IsEgg) ex = $" met={pk.MetYear}-{pk.MetMonth}-{pk.MetDay} egg={pk.EggYear}-{pk.EggMonth}-{pk.EggDay} ml={pk.MetLocation} el={pk.EggLocation}";
        if (pk.IsEgg && args.Length > 2) { pk.MetYear = 0; pk.MetMonth = 0; pk.MetDay = 0; pk.RefreshChecksum(); }
        var la = new LegalityAnalysis(pk);
        valid = la.Valid;
        if (!valid) err = string.Join("|", la.Results.Where(r => !r.Valid).Select(r => r.Identifier.ToString() + ":" + r.Result.ToString()));
    }
    catch (Exception e) { err = "exc " + e.GetType().Name + " " + e.Message; }
    n++; if (!valid) bad++;
    outl.Add($"{p[0]}\t{p[1]}\t{wc.CardID}\t{wc.Species}\t{wc.Form}\t{wc.Level}\t{wc.IsEgg}\t{valid}\t{err}{ex}");
}
File.WriteAllLines(args[1], outl);
Console.WriteLine($"{n} checked, {bad} not legal");
