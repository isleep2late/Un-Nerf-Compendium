using System;
using System.Collections.Generic;

namespace PKHeX.Core;

/// PKHaX: which Space World '97 build the badges are judged against.
public enum SW97Build
{
    Gold,
    Silver,
    GoldDebug,
    SilverDebug,
    GoldUnNerf,
    SilverUnNerf,
}

/// PKHaX: a guide, never a block (except the "never safe" row).
public enum SW97Badge
{
    Native,
    Debug,
    Hacked,
    Blocked,
}

public sealed record SW97Verdict(SW97Badge Badge, IReadOnlyList<string> Flags, IReadOnlyList<string> Reasons)
{
    public string Text()
    {
        var head = Badge switch
        {
            SW97Badge.Native => "Native: obtainable in normal play of this build",
            SW97Badge.Debug => "Debug: obtainable in a debug build",
            SW97Badge.Hacked => "Hacked (safe to own)",
            _ => "Blocked: never safe",
        };
        var parts = new List<string> { head };
        if (Flags.Count != 0)
            parts.Add("Warnings: " + string.Join(", ", Flags));
        parts.AddRange(Reasons);
        return string.Join(Environment.NewLine, parts);
    }
}

/// PKHaX: Space World '97 legality badges and warning flags (SPACEWORLD-UNNERF-PLAN.md 3.2 and 4.2, unobtainable.md, verified.md).
public static class SW97Legality
{
    public static bool IsShinyDVs(int dvs)
    {
        int atk = (dvs >> 12) & 0xF;
        int def = (dvs >> 8) & 0xF;
        int spe = (dvs >> 4) & 0xF;
        int spc = dvs & 0xF;
        return atk >= 10 && def >= 10 && spe >= 10 && spc >= 10;
    }

    public static bool IsBlockedSpecies(int species) => species is 0 or >= 252;

    public static bool IsBlockedMove(int move) => move is >= 252 and <= 255;

    private static readonly HashSet<int> NativeGold = [10, 11, 12, 16, 19, 23, 25, 152, 155, 158, 187, 190, 194, 202, 214];
    private static readonly HashSet<int> NativeSilver = [10, 11, 12, 16, 19, 23, 25, 152, 155, 158, 161, 179, 187, 194, 202];
    private static readonly HashSet<int> Route23Gold = [172, 43, 44, 195, 52, 53, 20, 24, 161];
    private static readonly HashSet<int> Route23Silver = [172, 43, 44, 195, 52, 53, 20, 24];

    private static readonly HashSet<int> E1 = [64, 67, 75, 93, 133];
    private static readonly HashSet<int> E2 = [44, 61, 70, 133, 176];
    private static readonly HashSet<int> E3 = [80, 117, 132, 137];
    private static readonly HashSet<int> C0 =
    [
        212, 213, 214, 215, 216, 217, 218, 220, 221, 223, 225, 226, 229, 230, 231, 233, 234, 235,
        236, 237, 238, 239, 240, 241, 242, 243, 244, 245, 246, 247, 248, 249, 250,
    ];
    private const int LeafyNoCry = 251;

    public const string GoldPlayer = "サトシ";
    public const string SilverPlayer = "シゲル";

    public static IReadOnlyList<string> WarningFlags(int species)
    {
        var flags = new List<string>();
        if (E1.Contains(species))
            flags.Add("E1 misread evolution (changes species on level-up unless the trade-evolution fix is in)");
        if (E2.Contains(species))
            flags.Add("E2 its stone evolution can never happen");
        if (E3.Contains(species))
            flags.Add("E3 evolves only by link trade with an item");
        if (C0.Contains(species))
            flags.Add("C0 length-0 placeholder cry (needs an emulator proof in every cry context)");
        if (species == LeafyNoCry)
            flags.Add("CL no cry slot (plays Nidorina's cry)");
        return flags;
    }

    private static bool IsGold(SW97Build b) => b is SW97Build.Gold or SW97Build.GoldDebug or SW97Build.GoldUnNerf;
    private static bool IsDebug(SW97Build b) => b is SW97Build.GoldDebug or SW97Build.SilverDebug;
    private static bool IsUnNerf(SW97Build b) => b is SW97Build.GoldUnNerf or SW97Build.SilverUnNerf;

    public static SW97Verdict Judge(SW97Build build, int species, int level, ReadOnlySpan<int> moves, int heldItem, string otName)
    {
        var reasons = new List<string>();
        var flags = WarningFlags(species);
        if (IsBlockedSpecies(species))
            return new SW97Verdict(SW97Badge.Blocked, flags, ["Species " + species + " has no base data (or is the Egg placeholder); it is not safe to own."]);
        foreach (var m in moves)
        {
            if (IsBlockedMove(m))
                return new SW97Verdict(SW97Badge.Blocked, flags, ["Move " + m + " is past the move table; it is not safe."]);
        }

        bool gold = IsGold(build);
        var native = gold ? NativeGold : NativeSilver;
        bool speciesNative = native.Contains(species) || (IsUnNerf(build) && (gold ? Route23Gold : Route23Silver).Contains(species));
        bool itemNative = SW97Items.IsNativeHeld(heldItem);
        var demoName = gold ? GoldPlayer : SilverPlayer;
        bool otNative = otName == demoName;

        if (speciesNative && itemNative && otNative && level is >= 2 and <= 100)
            return new SW97Verdict(SW97Badge.Native, flags, ["Moves are not checked against the learnset yet."]);

        if (!speciesNative)
            reasons.Add("This species is not found in normal play of this build.");
        if (!itemNative)
            reasons.Add("Held items in normal play are none, Berry or Apple.");
        if (!otNative)
            reasons.Add("The original trainer in normal play is the build's fixed name, " + demoName + ".");

        bool debugSpecies = species <= (IsUnNerf(build) ? 251 : 245);
        if (IsDebug(build) && debugSpecies)
            return new SW97Verdict(SW97Badge.Debug, flags, reasons);

        return new SW97Verdict(SW97Badge.Hacked, flags, reasons);
    }
}
