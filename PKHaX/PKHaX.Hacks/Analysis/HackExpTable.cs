using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Linq;

namespace PKHaX.Hacks.Analysis;

public sealed record HackExpTable(int Offset, int Spacing, int MaxLevel, IReadOnlyList<IReadOnlyList<uint>> Curves)
{
    public const int CurveCount = 6;
    public const int MinSpacing = 101;
    public const int MaxSpacing = 1024;
    public const int TopLevel = 255;

    private static readonly uint[] MediumFastHead = [0, 1, 8, 27, 64, 125];
    private static readonly (uint Two, uint Three)[] SecondAndThird = [(8, 27), (15, 52), (4, 13), (9, 57), (6, 21), (10, 33)];

    public int GrowthStep { get; init; } = 1;

    public string Describe => $"EXP table at 0x{Offset:X}, curves {Spacing} entries apart, levels 1-{MaxLevel}{(GrowthStep == 1 ? "" : $", growth rates stored as multiples of {GrowthStep}")}";

    public bool Holds(int growth) => growth >= 0 && growth % GrowthStep == 0 && growth / GrowthStep < CurveCount;

    public IReadOnlyList<uint> Curve(int growth) => Holds(growth)
        ? Curves[growth / GrowthStep]
        : throw new ArgumentOutOfRangeException(nameof(growth), growth, $"growth {growth} is not one of this table's curves");

    public byte Level(uint exp, int growth)
    {
        var curve = Curve(growth);
        var level = 1;
        while (level < MaxLevel && curve[level + 1] <= exp)
            level++;
        return (byte)level;
    }

    public uint Exp(int level, int growth)
    {
        if (level < 1 || level > MaxLevel)
            throw new ArgumentOutOfRangeException(nameof(level), level, $"a level is 1 to {MaxLevel}");
        return level == 1 ? 0 : Curve(growth)[level];
    }

    public HackExpTable WithGrowthStep(IEnumerable<int?> growths)
    {
        var seen = growths.OfType<int>().Distinct().ToList();
        if (seen.Count == 0 || seen.All(g => g < CurveCount))
            return this with { GrowthStep = 1 };
        foreach (var step in new[] { 2, 4 })
        {
            if (Spacing % step == 0 && Spacing / step >= MinSpacing && seen.All(g => g % step == 0 && g / step < CurveCount))
                return this with { GrowthStep = step };
        }
        return this with { GrowthStep = 1 };
    }

    public static HackExpTable? Find(ReadOnlySpan<byte> rom)
    {
        Span<byte> head = stackalloc byte[MediumFastHead.Length * 4];
        for (var i = 0; i < MediumFastHead.Length; i++)
            BinaryPrimitives.WriteUInt32LittleEndian(head[(i * 4)..], MediumFastHead[i]);
        HackExpTable? best = null;
        var from = 0;
        while (from < rom.Length)
        {
            var hit = rom[from..].IndexOf(head);
            if (hit < 0)
                break;
            var at = from + hit;
            from = at + 1;
            if (at % 4 != 0)
                continue;
            if (Read(rom, at) is { } table && (best is null || table.MaxLevel > best.MaxLevel))
                best = table;
        }
        return best;
    }

    private static uint U32(ReadOnlySpan<byte> rom, int at, int entry) => BinaryPrimitives.ReadUInt32LittleEndian(rom[(at + (entry * 4))..]);

    private static HackExpTable? Read(ReadOnlySpan<byte> rom, int at)
    {
        var length = rom.Length;
        bool Has(int entry) => at + (entry * 4) + 4 <= length;
        for (var spacing = MinSpacing; spacing <= MaxSpacing; spacing++)
        {
            var ok = true;
            for (var k = 1; k < CurveCount && ok; k++)
            {
                var b = k * spacing;
                ok = Has(b + 3) && U32(rom, at, b) == 0 && U32(rom, at, b + 2) == SecondAndThird[k].Two && U32(rom, at, b + 3) == SecondAndThird[k].Three;
            }
            if (!ok)
                continue;
            var max = Math.Min(TopLevel, spacing - 1);
            var last = (CurveCount - 1) * spacing;
            if (!Has(last + max))
                max = (rom.Length - at) / 4 - last - 1;
            for (var k = 0; k < CurveCount; k++)
            {
                while (max > 1 && U32(rom, at, (k * spacing) + max) == 0)
                    max--;
            }
            if (max < 2)
                return null;
            var curves = new IReadOnlyList<uint>[CurveCount];
            for (var k = 0; k < CurveCount; k++)
            {
                var row = new uint[max + 1];
                for (var l = 0; l <= max; l++)
                    row[l] = U32(rom, at, (k * spacing) + l);
                curves[k] = row;
            }
            return new HackExpTable(at, spacing, max, curves);
        }
        return null;
    }
}
