using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Linq;
using static PKHeX.Core.ShinyHelperText;

namespace PKHeX.Core;

/// PKHaX: the two draw orders the sources disagree on.
public enum Gen7EggOrder
{
    PicksFirst,
    IvsFirst,
}

/// PKHaX: how the egg's gender is drawn.
public enum Gen7EggGenderDraw
{
    None,
    Ratio,
    Pair,
}

public sealed record Gen7EggParent(ushort Species, byte Gender, int Nature, int[] Ivs, bool Everstone, int PowerStat, bool DestinyKnot, int Language, int AbilitySlot);

public sealed record Gen7EggParents(Gen7EggParent Male, Gen7EggParent Female, ushort EggSpecies, Gen7EggGenderDraw GenderDraw, byte GenderRatio, int AbilitySlot)
{
    public bool BothEverstone => Male.Everstone && Female.Everstone;
    public bool AnyPower => Male.PowerStat >= 0 || Female.PowerStat >= 0;
    public bool BothPower => Male.PowerStat >= 0 && Female.PowerStat >= 0;
    public int Inherit => Male.DestinyKnot || Female.DestinyKnot ? 5 : 3;
    public bool Masuda => Male.Language != Female.Language;
}

public sealed record Gen7EggResult(uint Ec, uint Pid, int Nature, int[] Ivs, int Ability, bool Shiny, int Gender, int Rolled, string Inherited, int[] Drawn, Gen7EggOrder Order);

public sealed record Gen7EggFind(UInt128 Seed, Gen7EggResult Picks, Gen7EggResult IvsFirst, int Tries);

public sealed record EggSeedDetail(UInt128 OldSeed, UInt128 NewSeed, Gen7EggFind Find, int Rolls, uint Id32);

/// PKHaX: TinyMT32 with the 3DS parameters (mat1 8F7011EE, mat2 FC78FF1F, tmat 3793FDFF).
public static class TinyMt3DS
{
    public const uint Mat1 = 0x8F7011EE;
    public const uint Mat2 = 0xFC78FF1F;
    public const uint Tmat = 0x3793FDFF;

    public static void Next(Span<uint> s)
    {
        uint y = s[3];
        uint x = (s[0] & 0x7FFFFFFF) ^ s[1] ^ s[2];
        x ^= x << 1;
        y ^= (y >> 1) ^ x;
        s[0] = s[1];
        s[1] = s[2];
        s[2] = x ^ (y << 10);
        s[3] = y;
        if ((y & 1) != 0)
        {
            s[1] ^= Mat1;
            s[2] ^= Mat2;
        }
    }

    public static uint Temper(ReadOnlySpan<uint> s)
    {
        uint t0 = s[3];
        uint t1 = s[0] + (s[2] >> 8);
        t0 ^= t1;
        if ((t1 & 1) != 0)
            t0 ^= Tmat;
        return t0;
    }

    public static void FromSeed(UInt128 seed, Span<uint> s)
    {
        for (int i = 0; i < 4; i++)
            s[i] = (uint)(seed >> (32 * i));
    }

    public static bool Valid(UInt128 seed) => ((uint)seed & 0x7FFFFFFFu) != 0 || (seed >> 32) != UInt128.Zero;
}

/// PKHaX: Sun/Moon/Ultra Sun/Ultra Moon "Shiny egg next": picks a Day Care egg seed whose next accepted egg is shiny for the player (port of is2l Gen7EggSim + ShinyHelpers.Gen7).
public static class Gen7EggSeedHelper
{
    public const int Stats = 6;
    public const int SearchLimit = 4_000_000;
    public const char NotInherited = '-';
    public const char FromMale = 'M';
    public const char FromFemale = 'F';
    public const ushort Everstone = 229;
    public const ushort DestinyKnot = 280;

    private static readonly ushort[] PowerItems = [294, 289, 290, 291, 292, 293];
    private static readonly ushort[] PairSpecies = [(ushort)Species.NidoranF, (ushort)Species.NidoranM, (ushort)Species.Volbeat, (ushort)Species.Illumise];

    public const string Caption = "Sets the Day Care's hidden egg numbers so the next egg you accept is shiny for you. Needs the Shiny Charm, or two parents from games of different languages.";

    public static int AbilityFrom(int slot, uint roll) => slot switch
    {
        2 => roll < 20 ? 0 : roll < 40 ? 1 : 2,
        1 => roll < 20 ? 0 : 1,
        _ => roll < 80 ? 0 : 1,
    };

    public static Gen7EggResult Generate(UInt128 seed, Gen7EggParents parents, int rolls, uint id32, Gen7EggOrder order)
    {
        Span<uint> s = stackalloc uint[4];
        TinyMt3DS.FromSeed(seed, s);
        var state = s.ToArray();
        uint Draw()
        {
            TinyMt3DS.Next(state);
            return TinyMt3DS.Temper(state);
        }

        int gender = parents.GenderDraw switch
        {
            Gen7EggGenderDraw.Ratio => (Draw() % 252) + 1 < parents.GenderRatio ? 1 : 0,
            Gen7EggGenderDraw.Pair => (int)(Draw() & 1),
            _ => parents.GenderRatio switch { 255 => 2, 254 => 1, _ => 0 },
        };

        int nature = (int)(Draw() % 25);
        if (parents.BothEverstone)
            nature = Draw() % 2 == 0 ? parents.Male.Nature : parents.Female.Nature;
        else if (parents.Male.Everstone)
            nature = parents.Male.Nature;
        else if (parents.Female.Everstone)
            nature = parents.Female.Nature;

        int ability = AbilityFrom(parents.AbilitySlot, Draw() % 100);

        var from = Enumerable.Repeat(NotInherited, Stats).ToArray();
        if (parents.BothPower)
        {
            if (Draw() % 2 == 0)
                from[parents.Male.PowerStat] = FromMale;
            else
                from[parents.Female.PowerStat] = FromFemale;
        }
        else if (parents.Male.PowerStat >= 0)
        {
            from[parents.Male.PowerStat] = FromMale;
        }
        else if (parents.Female.PowerStat >= 0)
        {
            from[parents.Female.PowerStat] = FromFemale;
        }

        var drawn = new int[Stats];
        void Picks()
        {
            for (int i = parents.AnyPower ? 1 : 0; i < parents.Inherit; i++)
            {
                int stat;
                do stat = (int)(Draw() % Stats);
                while (from[stat] != NotInherited);
                from[stat] = Draw() % 2 == 0 ? FromMale : FromFemale;
            }
        }
        void Ivs()
        {
            for (int j = 0; j < Stats; j++)
                drawn[j] = (int)(Draw() & 0x1F);
        }

        if (order == Gen7EggOrder.PicksFirst)
        {
            Picks();
            Ivs();
        }
        else
        {
            Ivs();
            Picks();
        }

        var ivs = new int[Stats];
        for (int j = 0; j < Stats; j++)
            ivs[j] = from[j] == FromMale ? parents.Male.Ivs[j] : from[j] == FromFemale ? parents.Female.Ivs[j] : drawn[j];

        uint ec = Draw();
        uint pid = 0;
        bool shiny = false;
        int rolled = 0;
        for (int i = 0; i < rolls; i++)
        {
            pid = Draw();
            rolled++;
            if (Gen6Shiny(pid, id32))
            {
                shiny = true;
                break;
            }
        }
        return new Gen7EggResult(ec, pid, nature, ivs, ability, shiny, gender, rolled, new string(from), drawn, order);
    }

    public static UInt128 RandomSeed(Random random)
    {
        Span<byte> bytes = stackalloc byte[16];
        random.NextBytes(bytes);
        return BinaryPrimitives.ReadUInt128LittleEndian(bytes);
    }

    public static Gen7EggFind? Search(Gen7EggParents parents, int rolls, uint id32, Random random, int limit = SearchLimit)
    {
        if (rolls <= 0)
            return null;
        for (int tries = 1; tries <= limit; tries++)
        {
            var seed = RandomSeed(random);
            if (!TinyMt3DS.Valid(seed))
                continue;
            var picks = Generate(seed, parents, rolls, id32, Gen7EggOrder.PicksFirst);
            if (!picks.Shiny)
                continue;
            var ivs = Generate(seed, parents, rolls, id32, Gen7EggOrder.IvsFirst);
            if (!ivs.Shiny || ivs.Pid != picks.Pid || ivs.Ec != picks.Ec)
                continue;
            return new Gen7EggFind(seed, picks, ivs, tries);
        }
        return null;
    }

    private static int AbilitySlot(PKM pk) => pk.AbilityNumber switch
    {
        4 => 2,
        2 => 1,
        _ => 0,
    };

    private static Gen7EggParent Parent(PKM pk)
    {
        int power = Array.IndexOf(PowerItems, (ushort)pk.HeldItem);
        int[] ivs = [pk.IV_HP, pk.IV_ATK, pk.IV_DEF, pk.IV_SPA, pk.IV_SPD, pk.IV_SPE];
        return new Gen7EggParent(pk.Species, pk.Gender, (int)pk.Nature, ivs, pk.HeldItem == Everstone, power, pk.HeldItem == DestinyKnot, pk.Language, AbilitySlot(pk));
    }

    private static bool Undiscovered(IPersonalEgg p) => p.EggGroup1 == (int)EggGroup.Undiscovered || p.EggGroup2 == (int)EggGroup.Undiscovered;

    public static Gen7EggParents? ReadParents(SAV7 sav, out string why)
    {
        why = "The Day Care does not hold two Pokemon that can make an egg together, so " + NothingChanged + ".";
        var care = sav.Daycare;
        if (!care.IsDaycareOccupied(0) || !care.IsDaycareOccupied(1))
            return null;
        var a = sav.GetStoredSlot(care.GetDaycareSlot(0).Span);
        var b = sav.GetStoredSlot(care.GetDaycareSlot(1).Span);
        if (a.Species == 0 || b.Species == 0 || a.IsEgg || b.IsEgg)
            return null;
        var pa = sav.Personal.GetFormEntry(a.Species, a.Form);
        var pb = sav.Personal.GetFormEntry(b.Species, b.Form);
        if (Undiscovered(pa) || Undiscovered(pb))
            return null;
        var ditto = (ushort)Species.Ditto;
        bool aDitto = a.Species == ditto;
        bool bDitto = b.Species == ditto;
        if (aDitto && bDitto)
            return null;
        PKM male;
        PKM female;
        PKM mother;
        if (aDitto || bDitto)
        {
            var other = aDitto ? b : a;
            var d = aDitto ? a : b;
            mother = other;
            (male, female) = other.Gender == 1 ? (d, other) : (other, d);
        }
        else
        {
            if (a.Gender + b.Gender != 1 || a.Gender > 1 || b.Gender > 1 || !pa.SharesCommonEggGroup(pb))
                return null;
            (male, female) = a.Gender == 0 ? (a, b) : (b, a);
            mother = female;
        }
        var (eggSpecies, eggForm) = EvolutionTree.Evolves7.GetBaseSpeciesForm(mother.Species, mother.Form);
        var info = sav.Personal.GetFormEntry(eggSpecies, eggForm);
        var draw = PairSpecies.Contains(eggSpecies) ? Gen7EggGenderDraw.Pair : info.IsDualGender ? Gen7EggGenderDraw.Ratio : Gen7EggGenderDraw.None;
        why = string.Empty;
        return new Gen7EggParents(Parent(male), Parent(female), eggSpecies, draw, info.Gender, AbilitySlot(mother));
    }

    public static string? Refusal(SaveFile? sav)
    {
        if (ReadOnlyReason(sav) is { } ro)
            return ro;
        if (sav is not SAV7 s7)
            return "Shiny egg next works on Sun, Moon, Ultra Sun and Ultra Moon saves only; " + NothingChanged + ".";
        if (ReadParents(s7, out var why) is not { } parents)
            return why;
        if (ShinyHelperOdds.Gen7EggRolls(ShinyCharmHelper.HasCharm(sav), parents.Masuda) <= 0)
            return "Without the Shiny Charm or two parents from different-language games the egg's personality comes from numbers that are not in the save, so this cannot work; the Shiny Charm helper fixes that. Nothing was changed.";
        return null;
    }

    public static ShinyHelperPlan Plan(SaveFile sav, Random? random = null)
    {
        if (Refusal(sav) is { } why)
            return ShinyHelperPlan.Refused(ShinyHelperKind.EggSeed, why);
        var s7 = (SAV7)sav;
        var parents = ReadParents(s7, out _)!;
        int rolls = ShinyHelperOdds.Gen7EggRolls(ShinyCharmHelper.HasCharm(sav), parents.Masuda);
        var find = Search(parents, rolls, sav.ID32, random ?? new Random());
        if (find is null)
            return ShinyHelperPlan.Refused(ShinyHelperKind.EggSeed, "No egg seed was found within the search limit, so " + NothingChanged + ".");
        var p = find.Picks;
        var changes = new List<string>
        {
            "This changes 16 bytes of the Day Care in your save (the egg seed). Accept the next egg the Day Care offers you (do not refuse it, which moves the numbers on), hatch it yourself, and it will be shiny.",
            "Egg: " + SpeciesName.GetSpeciesName(parents.EggSpecies, 2) + ", nature " + NatureName(p.Nature) + ", PID " + Hex(p.Pid) + ", EC " + Hex(p.Ec) + ".",
            "Its nature, ability and IVs are also new, set by the same numbers.",
            "Next accepted egg: shiny. Without this: " + ShinyHelperOdds.OneIn(ShinyHelperOdds.Chance(rolls, 4096)) + ".",
        };
        var warnings = new List<string>
        {
            Unconfirmed,
            "Eggs are shiny for the trainer who hatches them; a traded egg is judged against its hatcher.",
            CloseGame,
        };
        var detail = new EggSeedDetail(s7.Daycare.Seed, find.Seed, find, rolls, sav.ID32);
        return new ShinyHelperPlan(true, ShinyHelperKind.EggSeed, changes[0], changes, warnings, detail);
    }

    public static ShinyHelperResult Apply(SaveFile sav, ShinyHelperPlan plan)
    {
        if (!plan.Ok || plan.Detail is not EggSeedDetail d)
            return ShinyHelperResult.Refused(plan.Sentence);
        if (Refusal(sav) is { } why)
            return ShinyHelperResult.Refused(why);
        var s7 = (SAV7)sav;
        if (s7.Daycare.Seed != d.OldSeed || sav.ID32 != d.Id32)
            return ShinyHelperResult.Refused(Changed);
        s7.Daycare.Seed = d.NewSeed;
        return new ShinyHelperResult(true, "Egg seed written; the next accepted egg should be shiny.",
        [
            "Predicted PID " + Hex(d.Find.Picks.Pid) + ", EC " + Hex(d.Find.Picks.Ec) + ", nature " + NatureName(d.Find.Picks.Nature) + ".",
            "After you accept and save, open the save again and use Check my egg.",
        ]);
    }

    public static ShinyHelperResult Check(SaveFile sav, uint pid, uint ec)
    {
        if (sav is not SAV7)
            return ShinyHelperResult.Refused("Check my egg works on Sun, Moon, Ultra Sun and Ultra Moon saves only.");
        for (int i = 0; i < sav.PartyCount; i++)
        {
            var pk = sav.GetPartySlotAtIndex(i);
            if (pk.Species != 0 && pk.PID == pid && pk.EncryptionConstant == ec)
                return new ShinyHelperResult(true, "Landed: the predicted egg is in party slot " + Num(i + 1) + (pk.IsShiny ? " and it is shiny." : ", but PKHeX does not see it as shiny for this save."), []);
        }
        for (int i = 0; i < sav.SlotCount; i++)
        {
            var pk = sav.GetBoxSlotAtIndex(i);
            if (pk.Species != 0 && pk.PID == pid && pk.EncryptionConstant == ec)
                return new ShinyHelperResult(true, "Landed: the predicted egg is in box " + Num((i / sav.BoxSlotCount) + 1) + " slot " + Num((i % sav.BoxSlotCount) + 1) + ".", []);
        }
        for (int i = 0; i < sav.PartyCount; i++)
        {
            var pk = sav.GetPartySlotAtIndex(i);
            if (pk.IsEgg && pk.EggLocation == Locations.Daycare5)
                return new ShinyHelperResult(false, "Missed: the Day Care egg in party slot " + Num(i + 1) + " is not the predicted one (PID " + Hex(pk.PID) + ", EC " + Hex(pk.EncryptionConstant) + "). Please report these numbers; the egg draw order needs fixing.", []);
        }
        return new ShinyHelperResult(false, "Waiting: no egg with the predicted numbers is in this save yet.", []);
    }
}

/// PKHaX: Ultra Sun / Ultra Moon "Wormhole shiny": marks the waiting Ultra Space Wilds Pokemon shiny (Misc + 0x135).
public static class WormholeShinyHelper
{
    public const int FirstOrdinarySlot = 11;
    public const string Caption = "After you land in Ultra Space Wilds through a wormhole to an ordinary Pokemon, save there; this marks that Pokemon shiny.";

    public static string? Refusal(SaveFile? sav, bool landed)
    {
        if (ReadOnlyReason(sav) is { } ro)
            return ro;
        if (sav is SAV7SM)
            return "Sun and Moon have no Ultra Wormholes, so there is nothing to mark; " + NothingChanged + ".";
        if (sav is not SAV7USUM us)
            return "Wormhole shiny works on Ultra Sun and Ultra Moon saves only; " + NothingChanged + ".";
        if (!landed)
            return "Save inside the wormhole world, after landing, then try again; " + NothingChanged + ".";
        if (us.Misc.IsWormholeShiny)
            return "The wormhole Pokemon is already marked shiny in this save, so " + NothingChanged + ".";
        var slot = new WormholeInfoReader(us).WormholeSlot;
        if (slot < 1)
            return "This save has no wormhole world waiting, so " + NothingChanged + ".";
        if (slot < FirstOrdinarySlot)
            return "The wormhole you saved in leads to a legendary Pokemon, whose shininess is not kept in your save, so nothing can be marked; " + NothingChanged + ".";
        return null;
    }

    public static ShinyHelperPlan Plan(SaveFile sav, bool landed)
    {
        if (Refusal(sav, landed) is { } why)
            return ShinyHelperPlan.Refused(ShinyHelperKind.Wormhole, why);
        var us = (SAV7USUM)sav;
        var slot = new WormholeInfoReader(us).WormholeSlot;
        var changes = new List<string>
        {
            "This sets one byte in your save (wormhole slot " + Num(slot) + "). Start the game again; the Pokemon waiting in this wormhole world should be shiny.",
            "That Pokemon: shiny. Without this: up to 36 % in a far red wormhole, 1 % in a white one.",
        };
        var warnings = new List<string>
        {
            Unconfirmed,
            "One player reported a black screen after saving inside a wormhole; keep a backup of the save.",
            CloseGame,
        };
        return new ShinyHelperPlan(true, ShinyHelperKind.Wormhole, changes[0], changes, warnings, slot);
    }

    public static ShinyHelperResult Apply(SaveFile sav, ShinyHelperPlan plan)
    {
        if (!plan.Ok)
            return ShinyHelperResult.Refused(plan.Sentence);
        if (Refusal(sav, true) is { } why)
            return ShinyHelperResult.Refused(why);
        ((SAV7USUM)sav).Misc.IsWormholeShiny = true;
        return new ShinyHelperResult(true, "The wormhole Pokemon is marked shiny.", []);
    }
}
