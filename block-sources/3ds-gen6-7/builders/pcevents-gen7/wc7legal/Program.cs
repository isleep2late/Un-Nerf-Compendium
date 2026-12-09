using System.Text.Json;
using PKHeX.Core;
var rows = new List<object>();
var db = EncounterEvent.MGDB_G7;
for (int i = 0; i < db.Length; i++)
{
    var wc = db[i];
    if (!wc.IsEntity) continue;
    foreach (var ver in new[] { GameVersion.US, GameVersion.UM })
    {
        string err = ""; bool valid = false; int lang = 0;
        try
        {
            if (!wc.CanBeReceivedByVersion(ver)) { err = "version"; }
            else
            {
                var sav = BlankSaveFile.Get(ver, "UNC", LanguageID.English);
                if (sav is IRegionOrigin ro) { ro.ConsoleRegion = 1; ro.Country = 49; ro.Region = 7; }
                var pk = wc.ConvertToPKM(sav);
                lang = pk.Language;
                var la = new LegalityAnalysis(pk);
                valid = la.Valid;
                if (!valid) err = string.Join("|", la.Results.Where(r => !r.Valid).Select(r => r.Identifier.ToString())) ;
            }
        }
        catch (Exception e) { err = "exc " + e.GetType().Name; }
        rows.Add(new { index = i, ver = ver.ToString(), card = wc.CardID, species = wc.Species, form = wc.Form, level = wc.Level, egg = wc.IsEgg, title = wc.CardTitle, ot = wc.OriginalTrainerName, rlang = wc.RestrictLanguage, rver = wc.RestrictVersion, valid, lang, err, data = Convert.ToHexString(wc.Data.ToArray()) });
    }
}
File.WriteAllText(args[0], JsonSerializer.Serialize(rows, new JsonSerializerOptions { WriteIndented = false }));
Console.WriteLine(rows.Count);
