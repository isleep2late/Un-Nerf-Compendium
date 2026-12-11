using System;

namespace PKHaX.Hacks.Records;

public static class RecordPlausibility
{
    public const string Prefix = "implausible: ";
    public const int CfruSpeciesCap = 0x7FF;
    public const int MaxLevel = 255;
    public const int RetailMaxLevel = 100;
    public const int MaxStat = 999;
    public const int MaxGen3Pp = 64;
    public const uint GbMaxExp = 1_250_000;

    public static string? Gen3Header(int language, byte flags, uint ivWord)
    {
        if (language is < 1 or > 7)
            return $"{Prefix}language {language} is outside 1..7";
        if ((flags & 1) != 0)
            return $"{Prefix}the bad-egg flag is set (flags 0x{flags:X2})";
        if ((flags & 2) == 0)
            return $"{Prefix}the has-species flag is clear (flags 0x{flags:X2})";
        if (((flags >> 2) & 1) != ((ivWord >> 30) & 1))
            return $"{Prefix}the header egg flag (flags 0x{flags:X2}) and the IV-word egg bit disagree";
        return null;
    }

    public const uint Gen3LeastExpPast100 = 600_000;

    public static string? Gen3Party(HackPartyStats party, uint exp)
    {
        if (party.Level is < 1 or > MaxLevel)
            return $"{Prefix}party level {party.Level} is outside 1..{MaxLevel}";
        if (party.Level > RetailMaxLevel && exp < Gen3LeastExpPast100)
            return $"{Prefix}party level {party.Level} with EXP {exp}, below the level-100 EXP of every growth rate ({Gen3LeastExpPast100})";
        return Stats(party);
    }

    public static string? GbParty(HackPartyStats party)
    {
        if (party.Level < 1)
            return $"{Prefix}party level 0";
        return Stats(party);
    }

    public static string? GbLevelAndExp(byte level, uint exp, bool party = true)
    {
        if (level < 1)
            return $"{Prefix}level 0";
        if (party && level > RetailMaxLevel && exp > GbMaxExp)
            return GbCurveHolds(level, exp) ? null : $"{Prefix}EXP {exp} is not on any growth rate's span for level {level}";
        if (exp > GbMaxExp)
            return $"{Prefix}EXP {exp} is above the level-100 EXP of the slowest growth rate ({GbMaxExp})";
        var floor = GbMinExp(Math.Min((int)level, RetailMaxLevel));
        if (exp < floor)
            return $"{Prefix}EXP {exp} is below the least EXP any growth rate needs for level {level} ({floor})";
        return null;
    }

    public static string? GbStatus(byte status)
    {
        if (status is 0 or 8 or 16 or 32 or 64 || status is >= 1 and <= 7)
            return null;
        return $"{Prefix}status 0x{status:X2} is not one condition";
    }

    public static string? Gen2Pokerus(byte pokerus)
    {
        var strain = pokerus >> 4;
        var days = pokerus & 0xF;
        var max = (strain & 3) + 1;
        return days <= max ? null : $"{Prefix}Pokerus 0x{pokerus:X2} has {days} days left, its strain allows {max}";
    }

    public static string? Gen3Pp(ReadOnlySpan<byte> pp, byte mask)
    {
        for (var i = 0; i < pp.Length; i++)
        {
            if ((pp[i] & mask) > MaxGen3Pp)
                return $"{Prefix}move {i + 1} has {pp[i] & mask} PP, above {MaxGen3Pp}";
        }
        return null;
    }

    public static int MaxStatAt(int level) => Math.Max(MaxStat, (604 * level / 100) + level + 10);

    private static readonly int[] GbSpeciesCurves = [0, 3, 4, 5];

    public static bool GbCurveHolds(int level, uint exp)
    {
        foreach (var c in GbSpeciesCurves)
        {
            if (GbCurve(c, level) <= exp && exp < GbCurve(c, level + 1))
                return true;
        }
        return false;
    }

    private static long GbCurve(int curve, long n)
    {
        var cube = n * n * n;
        return curve switch
        {
            0 => cube,
            1 => (3 * cube / 4) + (10 * n * n) - 30,
            2 => (3 * cube / 4) + (20 * n * n) - 70,
            3 => (6 * cube / 5) - (15 * n * n) + (100 * n) - 140,
            4 => 4 * cube / 5,
            _ => 5 * cube / 4,
        };
    }

    public static uint GbMinExp(int level)
    {
        if (level <= 1)
            return 0;
        long n = level;
        long cube = n * n * n;
        long[] curves =
        [
            cube,
            (3 * cube / 4) + (10 * n * n) - 30,
            (3 * cube / 4) + (20 * n * n) - 70,
            (6 * cube / 5) - (15 * n * n) + (100 * n) - 140,
            4 * cube / 5,
            5 * cube / 4,
        ];
        var min = long.MaxValue;
        foreach (var c in curves)
            min = Math.Min(min, c);
        return (uint)Math.Max(0, min);
    }

    private static string? Stats(HackPartyStats party)
    {
        var s = party.Stats;
        if (s.Hp < 1)
            return $"{Prefix}max HP 0";
        if (party.CurrentHp > s.Hp)
            return $"{Prefix}current HP {party.CurrentHp} is above max HP {s.Hp}";
        var max = MaxStatAt(party.Level);
        for (var i = 0; i < 6; i++)
        {
            if (s[i] > max)
                return $"{Prefix}stat {i} is {s[i]}, above {max}";
        }
        return null;
    }
}
