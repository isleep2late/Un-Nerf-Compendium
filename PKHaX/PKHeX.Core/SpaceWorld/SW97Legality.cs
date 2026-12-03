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
        bool route23 = IsUnNerf(build) && (gold ? Route23Gold : Route23Silver).Contains(species); // PKHaX
        bool speciesNative = native.Contains(species) || route23;
        bool itemNative = SW97Items.IsNativeHeld(heldItem);
        var demoName = gold ? GoldPlayer : SilverPlayer;
        bool otNative = otName == demoName || otName == SW97Tables.EnglishPlayer; // PKHaX: the English translation's demo name
        int floor = NativeLevelFloor(gold, species, native.Contains(species), route23); // PKHaX
        bool levelNative = level >= Math.Max(2, floor) && level <= 100; // PKHaX
        var levelUpOnly = MovesOutside(species, level, moves, false); // PKHaX
        bool movesNative = levelUpOnly.Count == 0; // PKHaX

        if (speciesNative && itemNative && otNative && levelNative && movesNative) // PKHaX
            return new SW97Verdict(SW97Badge.Native, flags, ["Moves are judged against the level-up learnset the demo engine reads (" + SW97Tables.Source + ")."]); // PKHaX

        if (!speciesNative)
            reasons.Add("This species is not found in normal play of this build.");
        if (!itemNative)
            reasons.Add("Held items in normal play are none, Berry or Apple.");
        if (!otNative)
            reasons.Add("The original trainer in normal play is the build's fixed name, " + demoName + " (" + SW97Tables.EnglishPlayer + " in the English translation)."); // PKHaX
        if (speciesNative && !levelNative) // PKHaX
            reasons.Add("Level " + level + " is below the lowest level this species is met at in this build (" + floor + ")."); // PKHaX
        if (!movesNative) // PKHaX
            reasons.Add("Not in its level-up learnset at level " + level + ": " + string.Join(", ", levelUpOnly) + "."); // PKHaX

        bool debugSpecies = species <= (IsUnNerf(build) ? 251 : 245);
        bool debugMoves = MovesOutside(species, level, moves, true).Count == 0; // PKHaX: debug field mode teaches any machine
        bool debugItem = itemNative || SW97Tables.IsDebugBagItem(heldItem); // PKHaX
        if (IsDebug(build) && debugSpecies && debugMoves && debugItem) // PKHaX
            return new SW97Verdict(SW97Badge.Debug, flags, reasons);
        if (IsDebug(build) && debugSpecies && !debugMoves) // PKHaX
            reasons.Add("A move is neither in its level-up learnset nor a TM/HM move, so not even the debug build teaches it."); // PKHaX
        if (IsDebug(build) && debugSpecies && !debugItem) // PKHaX
            reasons.Add("The held item is not in the debug bag or the debug mart."); // PKHaX

        return new SW97Verdict(SW97Badge.Hacked, flags, reasons);
    }

    public static bool IsNativeSpecies(SW97Build build, int species) => (IsGold(build) ? NativeGold : NativeSilver).Contains(species) // PKHaX
        || (IsUnNerf(build) && (IsGold(build) ? Route23Gold : Route23Silver).Contains(species));

    public const int Route23LevelFloor = 27; // PKHaX: the Un-Nerf Route 23 table's lowest level, used when the base data has no row

    public static int NativeLevelFloor(bool gold, int species, bool nativeSpecies, bool route23) // PKHaX
    {
        int floor = 0;
        if (nativeSpecies)
            floor = SW97Tables.WildMinLevel(gold, species);
        if (route23)
        {
            int r = SW97Tables.Route23MinLevel(gold, species);
            if (r == 0)
                r = Route23LevelFloor;
            floor = floor == 0 ? r : Math.Min(floor, r);
        }
        return floor;
    }

    public static List<int> MovesOutside(int species, int level, ReadOnlySpan<int> moves, bool allowMachines) // PKHaX
    {
        var outside = new List<int>();
        foreach (var m in moves)
        {
            if (m == 0 || SW97Tables.CanLearnByLevel(species, m, level))
                continue;
            if (allowMachines && SW97Tables.IsTmHmMove(m))
                continue;
            outside.Add(m);
        }
        return outside;
    }
}
