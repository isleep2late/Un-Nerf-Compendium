using System;
using System.Buffers.Binary;
using System.Linq;
using PKHaX.Hacks.Analysis;
using PKHaX.Hacks.Records;
using PKHeX.Core;
using Xunit;

namespace PKHaX.Hacks.Tests.Records;

public sealed class HackExpTableTests
{
    private static long Formula(int curve, long n)
    {
        var cube = n * n * n;
        return curve switch
        {
            0 => cube,
            1 => n <= 50 ? cube * (100 - n) / 50 : n <= 68 ? cube * (150 - n) / 100 : n <= 98 ? cube * ((1911 - (10 * n)) / 3) / 500 : 3 * cube / 5,
            2 => n <= 15 ? cube * ((((n + 1) / 3) + 24)) / 50 : n <= 36 ? cube * (n + 14) / 50 : cube * ((n / 2) + 32) / 50,
            3 => (6 * cube / 5) - (15 * n * n) + (100 * n) - 140,
            4 => 4 * cube / 5,
            _ => 5 * cube / 4,
        };
    }

    private static uint Default(int curve, int level) => level <= 100 ? Experience.GetEXP((byte)level, (byte)curve) : (uint)Formula(curve, level);

    private static byte[] Rom(int at, int spacing, int top, Func<int, int, uint>? value = null)
    {
        var rom = new byte[at + (spacing * 6 * 4) + 64];
        new Random(7).NextBytes(rom);
        for (var c = 0; c < 6; c++)
        {
            for (var l = 0; l < spacing; l++)
            {
                uint v = l == 0 ? 0 : l == 1 ? 1u : l <= top ? value?.Invoke(c, l) ?? Default(c, l) : 0;
                BinaryPrimitives.WriteUInt32LittleEndian(rom.AsSpan(at + (((c * spacing) + l) * 4)), v);
            }
        }
        return rom;
    }

    [Fact]
    public void AStride256TableIsFoundWithEveryLevelTo255()
    {
        var rom = Rom(0x1000, 256, 255);
        var t = HackExpTable.Find(rom);
        Assert.NotNull(t);
        Assert.Equal(0x1000, t.Offset);
        Assert.Equal(256, t.Spacing);
        Assert.Equal(255, t.MaxLevel);
        Assert.Equal(8_000_000u, t.Exp(200, 0));
        Assert.Equal((byte)200, t.Level(8_000_000, 0));
        Assert.Equal((byte)199, t.Level(7_999_999, 0));
        Assert.Equal((byte)255, t.Level(uint.MaxValue, 5));
        Assert.Equal((byte)1, t.Level(0, 3));
    }

    [Fact]
    public void ATableEndingInZeroStopsBeforeIt()
    {
        var rom = Rom(0x800, 256, 254);
        var t = HackExpTable.Find(rom);
        Assert.NotNull(t);
        Assert.Equal(254, t.MaxLevel);
        Assert.Throws<ArgumentOutOfRangeException>(() => t.Exp(255, 0));
    }

    [Fact]
    public void TheLongestTableWinsOverARetailOne()
    {
        var retail = Rom(0x400, 101, 100);
        var big = Rom(0, 256, 255);
        var rom = new byte[retail.Length + big.Length];
        retail.CopyTo(rom, 0);
        big.CopyTo(rom, retail.Length);
        var t = HackExpTable.Find(rom);
        Assert.NotNull(t);
        Assert.Equal(retail.Length, t.Offset);
        Assert.Equal(255, t.MaxLevel);
    }

    [Fact]
    public void ARetailTableStopsAt100()
    {
        var t = HackExpTable.Find(Rom(0x200, 101, 100));
        Assert.NotNull(t);
        Assert.Equal(100, t.MaxLevel);
        for (var c = 0; c < 6; c++)
        {
            for (var l = 2; l <= 100; l++)
                Assert.Equal(Experience.GetEXP((byte)l, (byte)c), t.Exp(l, c));
        }
    }

    [Fact]
    public void AnExpansionTableReadsGrowthStoredAsMultiplesOfFour()
    {
        var t = HackExpTable.Find(Rom(0x100, 404, 255));
        Assert.NotNull(t);
        Assert.Equal(404, t.Spacing);
        var mapped = t.WithGrowthStep([0, 4, 8, 12, 16, 20, null]);
        Assert.Equal(4, mapped.GrowthStep);
        Assert.True(mapped.Holds(20));
        Assert.False(mapped.Holds(5));
        Assert.Equal(Default(5, 200), mapped.Exp(200, 20));
        Assert.Equal(1, t.WithGrowthStep([0, 1, 2, 3, 4, 5]).GrowthStep);
    }

    [Fact]
    public void ADipInTheCurveIsReadTheWayTheGameReadsIt()
    {
        var rom = Rom(0, 256, 255, (c, l) => c == 1 && l is >= 139 and <= 150 ? Default(1, 138) - 1000 - (uint)((l - 139) * 100) : Default(c, l));
        var t = HackExpTable.Find(rom)!;
        Assert.True(t.Exp(139, 1) < t.Exp(138, 1));
        Assert.Equal((byte)150, t.Level(t.Exp(138, 1), 1));
        Assert.Equal((byte)137, t.Level(t.Exp(137, 1), 1));
        Assert.Equal((byte)137, t.Level(t.Exp(145, 1), 1));
        Assert.Equal((byte)151, t.Level(t.Exp(151, 1), 1));
    }

    [Fact]
    public void TheCacheKeepsTheTable()
    {
        var t = HackExpTable.Find(Rom(0x100, 404, 255))!.WithGrowthStep([0, 4, 20]);
        var data = new HackData { RomSha1 = new string('a', 40), Reader = "synthetic", Exp = t };
        var back = HackDataCache.FromJson(HackDataCache.ToJson(data), data.RomSha1);
        Assert.NotNull(back?.Exp);
        Assert.Equal(t.Offset, back.Exp.Offset);
        Assert.Equal(t.Spacing, back.Exp.Spacing);
        Assert.Equal(4, back.Exp.GrowthStep);
        Assert.Equal(t.Exp(255, 20), back.Exp.Exp(255, 20));
    }

    [Fact]
    public void PartyStatsUseTheRomTableForLevelsPast100()
    {
        var t = HackExpTable.Find(Rom(0, 256, 255))!;
        var data = new HackData
        {
            RomSha1 = new string('b', 40),
            Reader = "synthetic",
            Species = [new HackSpecies(25, "Pikachu", 25, 0, [12, 12], [35, 55, 40, 90, 50, 50], [], 0, 0, 190, 82)],
            Exp = t,
        };
        var row = PartyStats.Row(data, 25, out var why);
        Assert.Null(why);
        Assert.NotNull(row);
        Assert.Equal((byte)255, row.MaxLevel);
        Assert.Equal(8_000_000u, PartyStats.MinExp(200, row));
        Assert.Equal((byte)200, PartyStats.LevelOf(8_000_000, row));
        Assert.Null(PartyStats.LevelProblem(row, 255));
        var stats = PartyStats.Compute(row, 200, new StatSet(31, 31, 31, 31, 31, 31), new StatSet(0, 0, 0, 0, 0, 0), 0);
        Assert.Equal(((((2 * 35) + 31) * 200) / 100) + 200 + 10, stats.Hp);
        var retail = PartyStats.Row(data with { Exp = null }, 25, out _)!;
        Assert.NotNull(PartyStats.LevelProblem(retail, 101));
        Assert.Throws<ArgumentOutOfRangeException>(() => PartyStats.Compute(retail, 101, new StatSet(0, 0, 0, 0, 0, 0), new StatSet(0, 0, 0, 0, 0, 0), 0));
    }

    [Fact]
    public void PlausibilityTakesLevel255RecordsAndStillRefusesNonsense()
    {
        var hp = RecordPlausibility.MaxStatAt(255);
        Assert.Null(RecordPlausibility.Gen3Party(new HackPartyStats(0, 200, 500, new StatSet(500, 400, 300, 300, 300, 300)), 8_000_000));
        Assert.NotNull(RecordPlausibility.Gen3Party(new HackPartyStats(0, 200, 500, new StatSet(500, 400, 300, 300, 300, 300)), 135));
        Assert.NotNull(RecordPlausibility.Gen3Party(new HackPartyStats(0, 0, 5, new StatSet(5, 5, 5, 5, 5, 5)), 0));
        Assert.Null(RecordPlausibility.Gen3Party(new HackPartyStats(0, 255, hp, new StatSet(hp, 5, 5, 5, 5, 5)), 16_000_000));
        Assert.NotNull(RecordPlausibility.Gen3Party(new HackPartyStats(0, 255, 5, new StatSet(hp + 1, 5, 5, 5, 5, 5)), 16_000_000));
        Assert.Equal(RecordPlausibility.MaxStat, RecordPlausibility.MaxStatAt(100));
        Assert.Null(RecordPlausibility.GbLevelAndExp(200, 8_000_000));
        Assert.NotNull(RecordPlausibility.GbLevelAndExp(200, 8_000_000, party: false));
        Assert.NotNull(RecordPlausibility.GbLevelAndExp(200, 3_000_000));
        Assert.Null(RecordPlausibility.GbLevelAndExp(255, 1_000_000));
        Assert.Null(RecordPlausibility.GbLevelAndExp(150, (uint)(5L * 150 * 150 * 150 / 4)));
    }

    [Fact]
    public void TeamRocketEditionUsesItsOwnErraticCurve()
    {
        Assert.Equal(UnNerfExpCurve.JohtoRocket, PKHaX.Hacks.UnNerf.UnNerfHackCurves.Of("Pokemon Team Rocket Edition Johto Release (2025-04) [Emerald] [LEVEL255+EVTOTAL]"));
        using var scope = UnNerfRules.Use(new UnNerfRuleSet(true, true, false, 3) { Curve = UnNerfExpCurve.JohtoRocket });
        Assert.Equal(UnNerfExperience.JohtoRocketAtKnee, Experience.GetEXP(150, 1, 3));
        Assert.Equal(4_543_296u, Experience.GetEXP(255, 1, 3));
        Assert.Equal(8_000_000u, Experience.GetEXP(200, 0, 3));
        Assert.Equal(Experience.GetEXP(100, 1, 3), UnNerfExperience.JohtoRocketErratic(100));
        Assert.True(Experience.GetEXP(139, 1, 3) < Experience.GetEXP(138, 1, 3));
        Assert.Equal((byte)139, Experience.GetLevel(Experience.GetEXP(138, 1, 3), 1, 3));
        Assert.Equal((byte)140, Experience.GetLevel(Experience.GetEXP(140, 1, 3), 1, 3));
        Assert.Equal((byte)255, Experience.GetLevel(4_543_296, 1, 3));
        Assert.Equal((byte)200, Experience.GetLevel(8_000_000, 0, 3));
    }
}
