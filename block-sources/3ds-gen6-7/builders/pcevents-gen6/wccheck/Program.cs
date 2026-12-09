using PKHeX.Core;
var data = File.ReadAllBytes(args[0]);
int game = int.Parse(args[1]); int other = game == 26 ? 27 : 26;
var gains = args[2].Split(',').Select(int.Parse).ToHashSet();
int ok=0,bad=0;
for (int i = 0; i < data.Length / 0x108; i++)
{
    var wc = new WC6(data.AsSpan(i*0x108,0x108).ToArray());
    if (wc.IsItem) continue;
    var tr = new SimpleTrainerInfo((GameVersion)game) { OT = "UNC", TID16 = 12345, SID16 = 54321, Language = 2, Context = EntityContext.Gen6, Generation = 6 };
    foreach (int v in gains.Contains(wc.Species) && wc.OriginGame == 0 ? new[]{game,other} : new[]{game})
    {
        var t2 = new SimpleTrainerInfo((GameVersion)v) { OT = "UNC", TID16 = 12345, SID16 = 54321, Language = 2, Context = EntityContext.Gen6, Generation = 6 };
        var pk = (PK6)wc.ConvertToPKM(t2);
        var la = new LegalityAnalysis(pk);
        if (la.Valid) ok++; else { bad++; Console.WriteLine($"#{i} card {wc.CardID} {SpeciesName.GetSpeciesName(wc.Species,2)} v{v} egg={wc.IsEgg}: " + la.Report(false).Replace("\n"," | ") + $" egg={pk.EggMetDate} met={pk.MetDate}"); }
    }
}
Console.WriteLine($"game {game}: legal {ok}, illegal {bad}");
