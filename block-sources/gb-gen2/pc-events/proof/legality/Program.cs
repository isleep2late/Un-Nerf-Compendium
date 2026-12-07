using PKHeX.Core;

int bad = 0;
foreach (var path in args)
{
    var sav = SaveUtil.GetSaveFile(path);
    if (sav is null)
    {
        Console.WriteLine($"FAIL {path}: PKHeX does not open the save");
        bad++;
        continue;
    }
    ParseSettings.InitFromSaveFileData(sav);
    Console.WriteLine($"OPEN {path}: {sav.GetType().Name} {sav.Version} OT {sav.OT} party {sav.PartyCount}");
    for (int i = 0; i < sav.PartyCount; i++)
    {
        var pk = sav.GetPartySlotAtIndex(i);
        var la = new LegalityAnalysis(pk);
        var enc = la.EncounterMatch;
        var tag = la.Valid ? "LEGAL" : "ILLEGAL";
        if (!la.Valid && pk.OriginalTrainerName.StartsWith("PCNY"))
            bad++;
        Console.WriteLine($"{tag} slot {i} species {pk.Species} level {pk.CurrentLevel} egg {pk.IsEgg} shiny {pk.IsShiny} OT {pk.OriginalTrainerName} encounter {enc?.GetType().Name} {enc?.LongName}");
        if (!la.Valid)
            foreach (var line in la.Report().Split('\n'))
                Console.WriteLine("    " + line.Trim());
    }
}
Console.WriteLine($"RESULT legality: {bad} FAIL");
return bad == 0 ? 0 : 1;
