using System;
using System.Collections.Generic;
using System.Linq;
using static PKHeX.Core.ShinyHelperText;

namespace PKHeX.Core;

/// PKHaX: which lead gender a Cute Charm group needs.
public enum CuteCharmLead
{
    Male,
    Female,
}

/// PKHaX: one band of Trainer ID xor Secret ID values that lines up with the Cute Charm personality values.
public sealed record CuteCharmGroup(string Key, CuteCharmLead Lead, int Tsv, IReadOnlyList<byte> Ratios, IReadOnlyList<int> Natures)
{
    public int Low => Tsv << 3;
    public int High => (Tsv << 3) + 7;
    public bool MaleLead => Lead == CuteCharmLead.Male;
    public string TargetGender => MaleLead ? "female" : "male";
    public string LeadGender => MaleLead ? "male" : "female";
    public string Label { get; init; } = string.Empty;
    public override string ToString() => Label;
}

/// PKHaX: what Cute Charm start will write.
public sealed record CuteCharmStartDetail(CuteCharmGroup Group, ushort Tid, ushort OldSid, ushort NewSid, PKM Lead, int PartyIndex, int BoxIndex, int Moved, IReadOnlyList<string> Flipped);

/// PKHaX: Gen 4 "Shiny start (Cute Charm)": a Cute Charm Trainer ID / Secret ID pair plus a Cute Charm lead, added to the party or the PC (never replacing anything).
public static class CuteCharmStart4
{
    public const int NatureCount = 25;
    public const string DefaultKey = "M1";
    public const int CuteCharmAbility = (int)Ability.CuteCharm;

    public static IReadOnlyList<byte> MixedRatios { get; } = [31, 63, 127, 191];

    public static IReadOnlyList<ushort> LeadSpecies { get; } =
    [
        (ushort)Species.Jigglypuff,
        (ushort)Species.Igglybuff,
        (ushort)Species.Clefairy,
        (ushort)Species.Cleffa,
        (ushort)Species.Skitty,
        (ushort)Species.Wigglytuff,
        (ushort)Species.Clefable,
        (ushort)Species.Delcatty,
    ];

    public static IReadOnlyList<CuteCharmGroup> All { get; } = Build();

    public static CuteCharmGroup Default => ByKey(DefaultKey)!;

    public static CuteCharmGroup? ByKey(string? key) => All.FirstOrDefault(g => string.Equals(g.Key, key, StringComparison.Ordinal));

    public static uint CharmPid(CuteCharmLead lead, byte ratio, int nature) => lead == CuteCharmLead.Male
        ? (uint)nature
        : (uint)((NatureCount * ((ratio / NatureCount) + 1)) + nature);

    public static int Tsv(ushort tid, ushort sid) => (tid ^ sid) >> 3;

    public static CuteCharmGroup? Matching(ushort tid, ushort sid)
    {
        var tsv = Tsv(tid, sid);
        return All.FirstOrDefault(g => g.Tsv == tsv);
    }

    public static IReadOnlyList<int> NaturesFor(CuteCharmGroup g, byte ratio)
    {
        if (!g.Ratios.Contains(ratio))
            return [];
        var list = new List<int>();
        for (int n = 0; n < NatureCount; n++)
        {
            if ((CharmPid(g.Lead, ratio, n) >> 3) == (uint)g.Tsv)
                list.Add(n);
        }
        return list;
    }

    public static int OneIn(CuteCharmGroup g, byte ratio)
    {
        var k = NaturesFor(g, ratio).Count;
        return k == 0 ? 0 : (int)Math.Round(3.0 * NatureCount / (2.0 * k), MidpointRounding.AwayFromZero);
    }

    public static (ushort Tid, ushort Sid) Pair(ushort tid, CuteCharmGroup g)
    {
        (ushort Tid, ushort Sid)? first = null;
        for (int x = g.Low; x <= g.High; x++)
        {
            var sid = (ushort)(tid ^ x);
            first ??= (tid, sid);
            if (Fishy(tid, sid, x))
                continue;
            return (tid, sid);
        }
        return first!.Value;
    }

    private static bool Fishy(ushort tid, ushort sid, int x) => x == 0 || sid == 0 || (tid, sid) is (12345, 54321) or (15040, 18831);

    private static string RatioWords(byte ratio) => ratio switch
    {
        31 => "species that are 7 in 8 male",
        63 => "species that are 3 in 4 male",
        127 => "half-male species",
        191 => "species that are 1 in 4 male",
        _ => "species with gender value " + Num(ratio),
    };

    private static IReadOnlyList<CuteCharmGroup> Build()
    {
        var list = new List<CuteCharmGroup>();
        var male = new SortedDictionary<int, List<int>>();
        for (int n = 0; n < NatureCount; n++)
        {
            var tsv = (int)(CharmPid(CuteCharmLead.Male, MixedRatios[0], n) >> 3);
            if (!male.TryGetValue(tsv, out var natures))
                male[tsv] = natures = [];
            natures.Add(n);
        }
        foreach (var (tsv, natures) in male)
            list.Add(Make("M" + Num(tsv), CuteCharmLead.Male, tsv, MixedRatios, natures));

        var female = new SortedDictionary<int, (List<byte> Ratios, List<int> Natures)>();
        foreach (var ratio in MixedRatios)
        {
            for (int n = 0; n < NatureCount; n++)
            {
                var tsv = (int)(CharmPid(CuteCharmLead.Female, ratio, n) >> 3);
                if (!female.TryGetValue(tsv, out var entry))
                    female[tsv] = entry = ([], []);
                if (!entry.Ratios.Contains(ratio))
                    entry.Ratios.Add(ratio);
                entry.Natures.Add(n);
            }
        }
        foreach (var (tsv, entry) in female)
            list.Add(Make("F" + tsv.ToString("X2"), CuteCharmLead.Female, tsv, entry.Ratios, entry.Natures));
        return list;
    }

    private static CuteCharmGroup Make(string key, CuteCharmLead lead, int tsv, IReadOnlyList<byte> ratios, IReadOnlyList<int> natures)
    {
        var g = new CuteCharmGroup(key, lead, tsv, ratios, natures);
        return g with { Label = Label(g) };
    }

    private static string Label(CuteCharmGroup g)
    {
        var band = "TID xor SID " + Num(g.Low) + "-" + Num(g.High) + ", group " + g.Key;
        if (g.MaleLead)
        {
            var rec = g.Key == DefaultKey ? " Recommended." : string.Empty;
            return "Female wild Pokemon of any species that can be either gender (lead: male Cute Charm). Shiny natures: "
                + NatureList(g.Natures) + ". About 1 in " + Num(OneIn(g, g.Ratios[0])) + " of them (" + band + ")." + rec;
        }
        var who = string.Join(" or ", g.Ratios.Select(RatioWords));
        var natures = g.Ratios.Count == 1
            ? NatureList(NaturesFor(g, g.Ratios[0]))
            : string.Join("; ", g.Ratios.Select(r => NatureList(NaturesFor(g, r)) + " (" + RatioWords(r) + ")"));
        var rates = string.Join(" and ", g.Ratios.Select(r => "1 in " + Num(OneIn(g, r))));
        return "Male wild Pokemon of " + who + " (lead: female Cute Charm). Shiny natures: " + natures + ". About " + rates + " of them (" + band + ").";
    }

    public static string? GameRefusal(SaveFile? sav)
    {
        if (ReadOnlyReason(sav) is { } ro)
            return ro;
        if (sav is not SAV4)
        {
            return sav switch
            {
                SAV5 or SAV6 or SAV7 => "Cute Charm only makes shinies common in Diamond, Pearl, Platinum, HeartGold and SoulSilver; for this game use the Shiny Charm helper. Nothing was changed.",
                _ => "Shiny start (Cute Charm) works on Diamond, Pearl, Platinum, HeartGold and SoulSilver saves only; " + NothingChanged + ".",
            };
        }
        return null;
    }

    private static GameVersion[] Versions(SaveFile sav) => sav.Version switch
    {
        GameVersion.DP => [GameVersion.D, GameVersion.P],
        GameVersion.HGSS => [GameVersion.HG, GameVersion.SS],
        GameVersion.DPPt => [GameVersion.Pt, GameVersion.D, GameVersion.P],
        GameVersion.D or GameVersion.P or GameVersion.Pt or GameVersion.HG or GameVersion.SS => [sav.Version],
        _ => [GameVersion.Pt, GameVersion.D, GameVersion.P, GameVersion.HG, GameVersion.SS],
    };

    public static int LeadLevel(SaveFile sav)
    {
        int low = 100;
        bool any = false;
        for (int i = 0; i < sav.PartyCount; i++)
        {
            var pk = sav.GetPartySlotAtIndex(i);
            if (pk.Species == 0 || pk.IsEgg)
                continue;
            any = true;
            low = Math.Min(low, pk.CurrentLevel);
        }
        return any ? Math.Clamp(low, 5, 100) : 5;
    }

    public static PKM? MakeLead(SaveFile sav, CuteCharmLead gender, ushort preferred, int level, out string note)
    {
        note = string.Empty;
        var order = new List<ushort> { preferred };
        order.AddRange(LeadSpecies.Where(s => s != preferred));
        var versions = Versions(sav);
        foreach (var species in order)
        {
            var template = EntityBlank.GetBlank(sav);
            template.Species = species;
            template.Gender = (byte)(gender == CuteCharmLead.Male ? 0 : 1);
            IEnumerable<IEncounterable> encounters;
            try
            {
                encounters = EncounterMovesetGenerator.GenerateEncounters(template, sav, ReadOnlyMemory<ushort>.Empty, versions);
            }
            catch (ArgumentException)
            {
                continue;
            }
            foreach (var enc in encounters)
            {
                if (enc.IsEgg || enc is not IEncounterConvertible conv)
                    continue;
                var criteria = new EncounterCriteria
                {
                    Gender = gender == CuteCharmLead.Male ? Gender.Male : Gender.Female,
                    Ability = AbilityPermission.OnlyFirst,
                };
                PKM pk;
                try
                {
                    pk = conv.ConvertToPKM(sav, criteria);
                }
                catch (ArgumentException)
                {
                    continue;
                }
                if (pk.Species != species || pk.Ability != CuteCharmAbility || pk.IsEgg)
                    continue;
                if (pk.Gender != (gender == CuteCharmLead.Male ? 0 : 1))
                    continue;
                var made = pk.CurrentLevel;
                if (level > made)
                {
                    var raised = pk.Clone();
                    raised.CurrentLevel = (byte)level;
                    raised.ResetPartyStats();
                    raised.RefreshChecksum();
                    if (new LegalityAnalysis(raised).Valid)
                        pk = raised;
                }
                pk.ResetPartyStats();
                pk.RefreshChecksum();
                if (!new LegalityAnalysis(pk).Valid)
                    continue;
                if (species != preferred)
                    note = "PKHeX could not make a legal " + SpeciesName.GetSpeciesName(preferred, 2) + " with Cute Charm for this game, so it made a " + SpeciesName.GetSpeciesName(species, 2) + " instead.";
                if (pk.CurrentLevel != level)
                    note = (note.Length == 0 ? string.Empty : note + " ") + "It was made at level " + Num(pk.CurrentLevel) + ", the level PKHeX accepts for this encounter.";
                return pk;
            }
        }
        return null;
    }

    public static ShinyHelperPlan Plan(SaveFile origin, CuteCharmGroup group, ushort? typedTid, ushort preferredLead)
    {
        if (GameRefusal(origin) is { } why)
            return ShinyHelperPlan.Refused(ShinyHelperKind.CuteCharmStart, why);
        var sav = origin.Clone();
        var oldId = sav.ID32;
        var tid = typedTid ?? sav.TID16;
        var oldSid = sav.SID16;
        var (_, sid) = Pair(tid, group);

        int partyIndex = -1;
        int boxIndex = -1;
        if (sav.PartyCount < 6)
            partyIndex = 0;
        else
            boxIndex = sav.NextOpenBoxSlot();
        if (partyIndex < 0 && boxIndex < 0)
            return ShinyHelperPlan.Refused(ShinyHelperKind.CuteCharmStart, "Your party and every PC box are full, so there is no place for the Cute Charm Pokemon; " + NothingChanged + ".");

        var flipped = new List<string>();
        int moved = MoveOwned(sav, oldId, (uint)(tid | (sid << 16)), flipped);
        sav.TID16 = tid;
        sav.SID16 = sid;

        var lead = MakeLead(sav, group.MaleLead ? CuteCharmLead.Male : CuteCharmLead.Female, preferredLead, LeadLevel(sav), out var note);
        if (lead is null)
            return ShinyHelperPlan.Refused(ShinyHelperKind.CuteCharmStart, "PKHeX could not make a legal " + group.LeadGender + " Cute Charm Pokemon for this game, so " + NothingChanged + ".");

        var changes = new List<string>
        {
            "Trainer ID " + Num(tid) + (typedTid is { } t && t != origin.TID16 ? " (was " + Num(origin.TID16) + ")" : " (kept)") + ", Secret ID " + Num(oldSid) + " becomes " + Num(sid) + ".",
            "Your own Pokemon (" + Num(moved) + ") move to the new ID, so they stay yours.",
            partyIndex >= 0
                ? "A " + group.LeadGender + " " + SpeciesName.GetSpeciesName(lead.Species, 2) + " with Cute Charm (level " + Num(lead.CurrentLevel) + ") goes first in your party; the others move down one place."
                : "Your party is full, so a " + group.LeadGender + " " + SpeciesName.GetSpeciesName(lead.Species, 2) + " with Cute Charm goes to the first free PC slot (box " + Num((boxIndex / sav.BoxSlotCount) + 1) + ", slot " + Num((boxIndex % sav.BoxSlotCount) + 1) + "); move it to the front of your party.",
            "How to use it: keep the Cute Charm Pokemon first in your party (it can faint; it still works). About 2 in 3 wild Pokemon of a species that can be either gender are then " + group.TargetGender + ", and those with the natures " + NatureList(group.MaleLead ? group.Natures : NaturesFor(group, group.Ratios[0])) + " are shiny.",
            "Genderless and single-gender species, most legendaries among them, keep the normal 1 in 8192.",
        };
        var warnings = new List<string>();
        if (note.Length != 0)
            warnings.Add(note);
        if (flipped.Count != 0)
            warnings.Add("Gen 4 works out shininess from the IDs, so these change: " + string.Join(", ", flipped) + ".");
        if (tid == 0)
            warnings.Add("A Trainer ID of 0 looks odd to some tools.");
        warnings.Add(CloseGame);
        var detail = new CuteCharmStartDetail(group, tid, oldSid, sid, lead, partyIndex, boxIndex, moved, flipped);
        return new ShinyHelperPlan(true, ShinyHelperKind.CuteCharmStart, changes[0], changes, warnings, detail);
    }

    private static bool IsOwn(PKM pk, SaveFile sav, uint oldId) => pk.Species != 0 && pk.ID32 == oldId
        && pk.OriginalTrainerName == sav.OT && pk.OriginalTrainerGender == sav.Gender;

    private static int MoveOwned(SaveFile sav, uint oldId, uint newId, List<string> flipped)
    {
        int moved = 0;
        for (int i = 0; i < sav.PartyCount; i++)
        {
            var pk = sav.GetPartySlotAtIndex(i);
            if (!IsOwn(pk, sav, oldId))
                continue;
            Retag(pk, newId, flipped, "party " + Num(i + 1));
            sav.SetPartySlotAtIndex(pk, i, EntityImportSettings.SlotTransition);
            moved++;
        }
        for (int i = 0; i < sav.SlotCount; i++)
        {
            var pk = sav.GetBoxSlotAtIndex(i);
            if (!IsOwn(pk, sav, oldId))
                continue;
            Retag(pk, newId, flipped, "box " + Num((i / sav.BoxSlotCount) + 1) + " slot " + Num((i % sav.BoxSlotCount) + 1));
            var kept = pk.Clone();
            var changes = sav.SetBoxSlotAtIndex(pk, i, EntityImportSettings.SlotTransition);
            if ((changes & (EntityWriteChanges.PPHealed | EntityWriteChanges.FormOrMoodReset)) != 0)
                sav.SetBoxSlotAtIndex(kept, i, EntityImportSettings.FromFlags(EntityImportFlags.Checksum));
            moved++;
        }
        return moved;
    }

    private static void Retag(PKM pk, uint newId, List<string> flipped, string where)
    {
        var was = pk.IsShiny;
        pk.ID32 = newId;
        pk.RefreshChecksum();
        if (pk.IsShiny != was)
            flipped.Add(SpeciesName.GetSpeciesName(pk.Species, 2) + " in " + where + (was ? " stops being shiny" : " becomes shiny"));
    }

    public static ShinyHelperResult Apply(SaveFile sav, ShinyHelperPlan plan)
    {
        if (!plan.Ok || plan.Detail is not CuteCharmStartDetail d)
            return ShinyHelperResult.Refused(plan.Sentence);
        if (GameRefusal(sav) is { } why)
            return ShinyHelperResult.Refused(why);
        if (d.PartyIndex >= 0 && sav.PartyCount >= 6)
            return ShinyHelperResult.Refused(Changed);
        if (d.BoxIndex >= 0 && sav.GetBoxSlotAtIndex(d.BoxIndex).Species != 0)
            return ShinyHelperResult.Refused(Changed);

        var oldId = sav.ID32;
        var newId = (uint)(d.Tid | (d.NewSid << 16));
        var flipped = new List<string>();
        MoveOwned(sav, oldId, newId, flipped);
        sav.TID16 = d.Tid;
        sav.SID16 = d.NewSid;

        var lead = d.Lead.Clone();
        if (d.PartyIndex >= 0)
        {
            int count = sav.PartyCount;
            for (int i = count; i > 0; i--)
                sav.SetPartySlotAtIndex(sav.GetPartySlotAtIndex(i - 1), i, EntityImportSettings.SlotTransition);
            sav.SetPartySlotAtIndex(lead, 0);
        }
        else
        {
            sav.SetBoxSlotAtIndex(lead, d.BoxIndex);
        }
        var lines = new List<string>(plan.Changes);
        return new ShinyHelperResult(true, "Shiny start set: Secret ID " + Num(d.NewSid) + ", group " + d.Group.Key + ".", lines);
    }
}
