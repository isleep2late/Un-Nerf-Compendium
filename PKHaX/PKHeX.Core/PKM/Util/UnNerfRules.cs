using System;
using System.Threading;

namespace PKHeX.Core;

public enum UnNerfExpCurve : byte
{
    Formula,
    Scaled21,
    Scaled21Slow,
    Linear100, // PKHaX
    JohtoRocket, // PKHaX
}

public sealed record UnNerfRuleSet(bool Level255, bool EvTotalLifted, bool Events, byte Generation = 0)
{
    public static UnNerfRuleSet Off { get; } = new(false, false, false);

    public UnNerfExpCurve Curve { get; init; }

    public bool Any => Level255 || EvTotalLifted || Events;

    public bool AppliesTo(byte generation) => Generation == 0 || generation == 0 || Generation == generation;
}

public static class UnNerfRules
{
    public const byte RetailLevel = 100;
    public const byte UnNerfLevel = 255;
    public const int RetailEvTotal = EffortValues.Max510;

    private static UnNerfRuleSet? current;

    public static UnNerfRuleSet? Current => Volatile.Read(ref current);

    public static void Set(UnNerfRuleSet? rules) => Volatile.Write(ref current, rules);

    public static IDisposable Use(UnNerfRuleSet? rules)
    {
        var before = Current;
        Set(rules);
        return new Scope(before);
    }

    public static byte Generation => Current?.Generation ?? 0;

    public static bool Level255For(byte generation) => Current is { Level255: true } r && r.AppliesTo(generation);

    public static bool EvTotalLiftedFor(byte generation) => generation >= 3 && Current is { EvTotalLifted: true } r && r.AppliesTo(generation);

    public static bool EventsFor(byte generation) => Current is { Events: true } r && r.AppliesTo(generation);

    public static byte MaxLevel(byte generation) => Level255For(generation) ? UnNerfLevel : RetailLevel;

    public static int EvTotal(byte generation) => EvTotalLiftedFor(generation) ? 6 * EvPerStat(generation) : RetailEvTotal;

    public static int EvPerStat(byte generation) => generation switch
    {
        <= 2 => EffortValues.Max12,
        <= 5 => EffortValues.Max255,
        _ => EffortValues.Max252,
    };

    public static int EvPerStatForEdit(byte generation) => EvTotalLiftedFor(generation) ? EvPerStat(generation) : EffortValues.Max252;

    private sealed class Scope(UnNerfRuleSet? before) : IDisposable
    {
        private int disposed;

        public void Dispose()
        {
            if (Interlocked.Exchange(ref disposed, 1) == 0)
                Set(before);
        }
    }
}

public static class UnNerfExperience
{
    public const uint GameBoyCeiling = 0xFFFFFF;
    public const int ErraticPeak = 120;
    public const uint Scaled21Top = 0x1E8000;
    public const uint Scaled21Field = (1u << 21) - 1;
    public const byte SlowGrowth = 5;

    public static UnNerfExpCurve CurveFor(byte generation) =>
        UnNerfRules.Current is { Level255: true } r && r.AppliesTo(generation) && (generation is 0 or 3 || r.Curve == UnNerfExpCurve.Linear100) ? r.Curve : UnNerfExpCurve.Formula; // PKHaX

    public static uint Linear100(int level, byte growth) // PKHaX
    {
        var t = Experience.GetTable(growth);
        if (level <= UnNerfRules.RetailLevel)
            return Experience.GetEXP((byte)Math.Max(1, level), t);
        long top = t[^1];
        long step = top - t[^2];
        return (uint)Math.Min(top + ((Math.Min(level, UnNerfRules.UnNerfLevel) - UnNerfRules.RetailLevel) * step), uint.MaxValue);
    }

    public static uint Scaled21(int level, byte growth, bool slowOnly)
    {
        if (slowOnly)
            growth = SlowGrowth;
        if (level <= UnNerfRules.RetailLevel)
            return Experience.GetEXP((byte)Math.Max(1, level), Experience.GetTable(growth));
        if (level >= UnNerfRules.UnNerfLevel)
            return Scaled21Top;
        long e100 = Experience.GetEXP(UnNerfRules.RetailLevel, Experience.GetTable(growth));
        long f100 = Formula(UnNerfRules.RetailLevel, growth, 3);
        long f255 = Formula(UnNerfRules.UnNerfLevel, growth, 3);
        return (uint)(e100 + ((Scaled21Top - e100) * (Formula(level, growth, 3) - f100) / (f255 - f100)));
    }

    public const byte JohtoRocketKnee = 150; // PKHaX
    public const uint JohtoRocketAtKnee = 924750; // PKHaX

    public static uint JohtoRocketErratic(int level) // PKHaX
    {
        if (level <= UnNerfRules.RetailLevel) // PKHaX
            return Experience.GetEXP((byte)Math.Max(1, level), Experience.GetTable(1)); // PKHaX
        long n = Math.Min(level, (int)UnNerfRules.UnNerfLevel); // PKHaX
        if (n <= JohtoRocketKnee) // PKHaX
            return (uint)(n * n * n * ((1911 - (10 * n)) / 3) / 500); // PKHaX
        long knee = 3L * JohtoRocketKnee * JohtoRocketKnee * JohtoRocketKnee / 5; // PKHaX
        long prev = JohtoRocketAtKnee; // PKHaX
        for (long k = JohtoRocketKnee + 1; k <= n; k++) // PKHaX
            prev = Math.Max(prev + 1, JohtoRocketAtKnee * (3 * k * k * k / 5) / knee); // PKHaX
        return (uint)prev; // PKHaX
    }

    public static bool ErraticHoldsAtPeak(byte generation) => generation >= 6;

    public static long Formula(int level, byte growth, byte generation)
    {
        long n = level;
        if (n <= 1)
            return 0;
        return growth switch
        {
            0 => n * n * n,
            1 => Erratic(n, generation),
            2 => Fluctuating(n),
            3 => (6 * n * n * n / 5) - (15 * n * n) + (100 * n) - 140,
            4 => 4 * n * n * n / 5,
            5 => 5 * n * n * n / 4,
            _ => throw new ArgumentOutOfRangeException(nameof(growth)),
        };
    }

    private static long Erratic(long n, byte generation) => n switch
    {
        <= 50 => n * n * n * (100 - n) / 50,
        <= 68 => n * n * n * (150 - n) / 100,
        <= 98 => n * n * n * ((1911 - (10 * n)) / 3) / 500,
        <= 100 => n * n * n * (160 - n) / 100,
        <= ErraticPeak when ErraticHoldsAtPeak(generation) => n * n * n * (160 - n) / 100,
        _ when ErraticHoldsAtPeak(generation) => n * n * n * 40 / 100,
        _ => 3 * n * n * n / 5,
    };

    private static long Fluctuating(long n) => n switch
    {
        <= 15 => n * n * n * (((n + 1) / 3) + 24) / 50,
        <= 36 => n * n * n * (n + 14) / 50,
        _ => n * n * n * ((n / 2) + 32) / 50,
    };

    public static byte TopLevel(byte growth, byte generation)
    {
        if (generation is 0 or > 2)
            return UnNerfRules.UnNerfLevel;
        byte top = UnNerfRules.RetailLevel;
        for (int n = UnNerfRules.RetailLevel + 1; n <= UnNerfRules.UnNerfLevel; n++)
        {
            if (Formula(n, growth, generation) > GameBoyCeiling)
                break;
            top = (byte)n;
        }
        return top;
    }

    public static uint GetEXP(byte level, byte growth, byte generation)
    {
        var curve = CurveFor(generation);
        if (curve == UnNerfExpCurve.Linear100) // PKHaX
            return Linear100(level, growth);
        if (curve == UnNerfExpCurve.JohtoRocket && growth == 1) // PKHaX
            return JohtoRocketErratic(level); // PKHaX
        if (curve is not (UnNerfExpCurve.Formula or UnNerfExpCurve.JohtoRocket)) // PKHaX
            return Scaled21(level, growth, curve == UnNerfExpCurve.Scaled21Slow);
        var top = TopLevel(growth, generation);
        if (level > top)
            level = top;
        if (level <= UnNerfRules.RetailLevel)
            return Experience.GetEXP(level, Experience.GetTable(growth));
        return (uint)Math.Min(Formula(level, growth, generation), uint.MaxValue);
    }

    public static byte GetLevel(uint exp, byte growth, byte generation)
    {
        var curve = CurveFor(generation);
        if (curve == UnNerfExpCurve.Linear100) // PKHaX
        {
            var lt = Experience.GetTable(growth);
            if (exp < lt[^1])
                return Experience.GetLevel(exp, lt);
            var steps = (exp - lt[^1]) / (lt[^1] - lt[^2]);
            return (byte)Math.Min(UnNerfRules.UnNerfLevel, UnNerfRules.RetailLevel + steps);
        }
        if (curve == UnNerfExpCurve.JohtoRocket && growth == 1) // PKHaX
        {
            byte at = 1; // PKHaX
            while (at < UnNerfRules.UnNerfLevel && JohtoRocketErratic(at + 1) <= exp) // PKHaX
                at++; // PKHaX
            return at; // PKHaX
        }
        if (curve is not (UnNerfExpCurve.Formula or UnNerfExpCurve.JohtoRocket)) // PKHaX
        {
            var slow = curve == UnNerfExpCurve.Scaled21Slow;
            var g = slow ? SlowGrowth : growth;
            var t = Experience.GetTable(g);
            if (exp < t[^1])
                return Experience.GetLevel(exp, t);
            byte at = UnNerfRules.RetailLevel;
            while (at < UnNerfRules.UnNerfLevel && exp >= Scaled21(at + 1, g, slow))
                at++;
            return at;
        }
        var table = Experience.GetTable(growth);
        if (exp < table[^1])
            return Experience.GetLevel(exp, table);
        var top = TopLevel(growth, generation);
        byte level = UnNerfRules.RetailLevel;
        while (level < top && exp >= Formula(level + 1, growth, generation))
            level++;
        return level;
    }
}
