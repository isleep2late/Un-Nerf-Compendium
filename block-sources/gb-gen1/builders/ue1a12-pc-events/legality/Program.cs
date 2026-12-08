using PKHeX.Core;

var sav = SaveUtil.GetSaveFile(File.ReadAllBytes(args[1]));
ParseSettings.InitFromSaveFileData(sav);
Console.WriteLine($"save {sav.Version} VC={ParseSettings.AllowGBVirtualConsole3DS} party={sav.PartyCount}");
var jp = args.Length > 2 && args[2] == "jp";
var lines = File.ReadAllLines(args[0]);
int bad = 0;
foreach (var line in lines)
{
    var p = line.Split('\t');
    var raw = Convert.FromHexString(p[1]);
    var ot = Convert.FromHexString(p[2]);
    var pk = new PK1(raw.ToArray(), jp);
    ot.AsSpan().CopyTo(pk.OriginalTrainerTrash);
    pk.ClearNickname();
    var la = new LegalityAnalysis(pk);
    var ok = la.Valid;
    if (!ok) bad++;
    Console.WriteLine($"{p[0]}\t{(GameInfo.Strings.specieslist[pk.Species])}\tOT={pk.OriginalTrainerName}\tID={pk.TID16}\tLv{pk.CurrentLevel}\t{(ok ? "LEGAL" : "ILLEGAL")}\t{(la.EncounterMatch?.Name ?? "")}");
    if (!ok) Console.WriteLine(la.Report(true).Replace("\n", " | "));
}
Console.WriteLine($"ILLEGAL {bad}");
return bad == 0 ? 0 : 1;
