using System;
using System.Collections.Generic;
using System.Globalization;

namespace PKHeX.Core;

/// PKHaX: the shiny helpers ported from is2l v1.0.4 (Cute Charm start, Shiny Charm, Charm Power, Gen 7 egg seed, wormhole, make-shiny picker).
public enum ShinyHelperKind
{
    CuteCharmStart,
    ShinyCharm,
    CharmPower,
    EggSeed,
    Wormhole,
    MakeShiny,
}

/// PKHaX: what a helper would do, worked out on a copy of the save; nothing is written until Apply.
public sealed record ShinyHelperPlan(bool Ok, ShinyHelperKind Kind, string Sentence, IReadOnlyList<string> Changes, IReadOnlyList<string> Warnings, object? Detail = null)
{
    public static ShinyHelperPlan Refused(ShinyHelperKind kind, string why) => new(false, kind, why, [], []);

    public string ConfirmText()
    {
        var parts = new List<string>(Changes);
        parts.AddRange(Warnings);
        return string.Join(Environment.NewLine + Environment.NewLine, parts);
    }
}

/// PKHaX: the outcome of a helper; Ok is false when nothing was changed.
public sealed record ShinyHelperResult(bool Ok, string Sentence, IReadOnlyList<string> Lines)
{
    public static ShinyHelperResult Refused(string why) => new(false, why, []);

    public string Text() => Lines.Count == 0 ? Sentence : Sentence + Environment.NewLine + Environment.NewLine + string.Join(Environment.NewLine, Lines);
}

/// PKHaX: shared words and small checks for the shiny helpers.
public static class ShinyHelperText
{
    public const string NothingChanged = "nothing was changed";
    public const string NoSave = "Open a save file first; nothing was changed.";
    public const string Unconfirmed = "Unconfirmed: this helper has not yet been tested on a real game. The first use is the test; keep a backup of the save.";
    public const string CloseGame = "If the game is running in an emulator, close it before you write the save, and start it again afterwards so it reads the new save.";
    public const string Changed = "This save changed after the helper looked at it; press the button again. Nothing was changed.";
    public const string BagFull = "Your bag has no room for it (the pouch is full), so nothing was changed; make room in the game and try again.";

    public static string Num(int value) => value.ToString(CultureInfo.InvariantCulture);
    public static string Num(uint value) => value.ToString(CultureInfo.InvariantCulture);

    public static string Hex(uint value) => value.ToString("X8", CultureInfo.InvariantCulture);

    public static readonly string[] NatureNames =
    [
        "Hardy", "Lonely", "Brave", "Adamant", "Naughty",
        "Bold", "Docile", "Relaxed", "Impish", "Lax",
        "Timid", "Hasty", "Serious", "Jolly", "Naive",
        "Modest", "Mild", "Quiet", "Bashful", "Rash",
        "Calm", "Gentle", "Sassy", "Careful", "Quirky",
    ];

    public static string NatureName(int nature) => (uint)nature < NatureNames.Length ? NatureNames[nature] : "#" + Num(nature);

    public static string NatureList(IReadOnlyList<int> natures)
    {
        var names = new List<string>();
        foreach (var n in natures)
            names.Add(NatureName(n));
        return names.Count switch
        {
            0 => string.Empty,
            1 => names[0],
            _ => string.Join(", ", names.GetRange(0, names.Count - 1)) + " or " + names[^1],
        };
    }

    public static bool Gen6Shiny(uint pid, uint id32) => (((pid >> 16) ^ (pid & 0xFFFF) ^ (id32 >> 16) ^ (id32 & 0xFFFF)) & 0xFFFF) < 16;

    public static bool Gen3To5Shiny(uint pid, uint id32) => (((pid >> 16) ^ (pid & 0xFFFF) ^ (id32 >> 16) ^ (id32 & 0xFFFF)) & 0xFFFF) < 8;

    public static string? ReadOnlyReason(SaveFile? sav)
    {
        if (sav is null)
            return NoSave;
        if (!sav.State.Exportable)
            return "This save cannot be written back (PKHeX opened it read-only), so " + NothingChanged + ".";
        return null;
    }
}

/// PKHaX: shiny odds as the games roll them (port of is2l ShinyOdds).
public static class ShinyHelperOdds
{
    public static double Chance(int rolls, int baseDenominator)
    {
        if (rolls <= 0 || baseDenominator <= 0)
            return 0;
        return 1 - Math.Pow(1 - (1.0 / baseDenominator), rolls);
    }

    public static string OneIn(double chance)
    {
        if (chance <= 0)
            return "never";
        var d = 1 / chance;
        return d >= 1000
            ? "1 in " + Math.Round(d).ToString("0", CultureInfo.InvariantCulture)
            : "1 in " + d.ToString("0.#", CultureInfo.InvariantCulture);
    }

    public static int Gen5WildRolls(bool b2w2, bool charm, bool charmPower) => 1 + (b2w2 && charm ? 2 : 0) + (b2w2 && charmPower ? 1 : 0);

    public static int Gen5EggRolls(bool b2w2, bool charm, bool masuda) => 1 + (b2w2 && charm ? 2 : 0) + (masuda ? 5 : 0);

    public static int Gen6Rolls(bool charm, bool safari, int fishingChain) => 1 + (charm ? 2 : 0) + (safari ? 4 : 0) + (2 * Math.Min(Math.Max(fishingChain, 0), 20));

    public static int SosBonus(int chain) => chain <= 0 ? 0 : Math.Min(12, (chain - 1) / 10 * 4);

    public static int Gen7Rolls(bool charm, int sosChain) => 1 + (charm ? 2 : 0) + SosBonus(sosChain);

    public static int Gen7EggRolls(bool charm, bool masuda) => (charm ? 2 : 0) + (masuda ? 6 : 0);

    public static string CharmOddsLine(SaveFile sav) => sav switch
    {
        SAV5B2W2 => "Wild and most standing Pokemon: " + OneIn(Chance(1, 8192)) + " becomes " + OneIn(Chance(3, 8192)) + ". Eggs: up to " + OneIn(Chance(8, 8192)) + " with parents from two languages. Gifts like the starter are not affected.",
        SAV6 => OneIn(Chance(1, 4096)) + " becomes " + OneIn(Chance(3, 4096)) + "; chain fishing at 20 or more becomes " + OneIn(Chance(Gen6Rolls(true, false, 20), 4096)) + ".",
        SAV7 => OneIn(Chance(1, 4096)) + " becomes " + OneIn(Chance(3, 4096)) + "; an SOS chain of 31 or more becomes " + OneIn(Chance(Gen7Rolls(true, 31), 4096)) + "; Day Care eggs get 2 tries (" + OneIn(Chance(2, 4096)) + "), 8 with parents from two languages (" + OneIn(Chance(8, 4096)) + ").",
        _ => string.Empty,
    };
}
