using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Linq;
using PKHaX.Hacks.Analysis;
using PKHeX.Core;

namespace PKHaX.Hacks.Saves.Boundless;

public sealed class BoundlessTables
{
    public const string GameCode = "IMWE";
    public const int RawSpeciesCount = 1086;
    public const ushort MaxSpecies = 1025;
    public const int FirstNewRaw = 710;
    public const byte NoPocket = 0xFF;
    public const byte NoType = byte.MaxValue;

    private readonly ushort[] natToRaw;

    public ushort[] RawToNational { get; }
    public byte[] Personal { get; }
    public string[] Abilities { get; }
    public string[] Items { get; }
    public byte[] Pockets { get; }
    public byte[] MoveTypes { get; }
    public byte[] MovePP { get; }
    public string[] Moves { get; }
    public string RomSha1 { get; }

    public ushort MaxMove => (ushort)(MovePP.Length - 1);
    public int MaxItem => Items.Length - 1;
    public int MaxAbility => Abilities.Length - 1;

    private BoundlessTables(ushort[] rawToNational, byte[] personal, string[] abilities, string[] items, byte[] pockets, byte[] moveTypes, byte[] movePP, string[] moves, string romSha1)
    {
        Moves = moves;
        RawToNational = rawToNational;
        Personal = personal;
        Abilities = abilities;
        Items = items;
        Pockets = pockets;
        MoveTypes = moveTypes;
        MovePP = movePP;
        RomSha1 = romSha1;
        natToRaw = new ushort[MaxSpecies + 1];
        for (ushort raw = 1; raw < rawToNational.Length; raw++)
        {
            var nat = rawToNational[raw];
            if (nat != 0 && nat <= MaxSpecies)
                natToRaw[nat] = raw;
        }
    }

    internal static BoundlessTables Create(ushort[] rawToNational, byte[] personal, string[] abilities, string[] items, byte[] pockets, byte[] moveTypes, byte[] movePP, string[]? moves = null) =>
        new(rawToNational, personal, abilities, items, pockets, moveTypes, movePP, moves ?? new string[movePP.Length], string.Empty);

    public ushort ToNational(ushort raw)
    {
        if (raw == 0 || raw >= RawToNational.Length || RawToNational[raw] == 0)
            return raw == 0 ? (ushort)0 : (ushort)(BoundlessSave.UnknownRaw | raw);
        return RawToNational[raw];
    }

    public bool TryToRaw(ushort national, out ushort raw)
    {
        raw = 0;
        if (national == 0)
            return true;
        if ((national & BoundlessSave.UnknownRaw) != 0)
        {
            raw = (ushort)(national & ~BoundlessSave.UnknownRaw);
            return true;
        }
        if (national > MaxSpecies || natToRaw[national] == 0)
            return false;
        raw = natToRaw[national];
        return true;
    }

    public PersonalTable5B2W2 CreatePersonal() => new(Personal.ToArray(), MaxSpecies);

    public IEnumerable<ushort> PocketItems(int pocket)
    {
        for (var i = 1; i < Pockets.Length; i++)
        {
            if (Pockets[i] == pocket)
                yield return (ushort)i;
        }
    }

    public static bool IsBoundlessRom(ReadOnlySpan<byte> rom) => rom.Length > 0x10 && rom[0xC] == 'I' && rom[0xD] == 'M' && rom[0xE] == 'W' && rom[0xF] == 'E';

    public static BoundlessTables Read(ReadOnlyMemory<byte> rom, string romSha1)
    {
        if (!IsBoundlessRom(rom.Span))
            throw new ArgumentException($"the game code is not {GameCode}, so this is not a Boundless Black 2 ROM.", nameof(rom));
        var fs = new NitroFs(rom);
        var text = Need(Narc.Read(fs, "a/0/0/2"), "a/0/0/2");
        var personalRows = Need(Narc.Read(fs, "a/0/1/6"), "a/0/1/6");
        var itemRows = Need(Narc.Read(fs, "a/0/2/4"), "a/0/2/4");
        var moveRows = Need(Narc.Read(fs, "a/0/2/1"), "a/0/2/1");
        var speciesNames = Bank(text, 90);
        var abilities = Bank(text, 374);
        var items = Bank(text, 64);
        var moveNames = Bank(text, 403);
        if (speciesNames.Length != RawSpeciesCount)
            throw new ArgumentException($"the species name bank has {speciesNames.Length} names, not {RawSpeciesCount}.", nameof(rom));
        if (items.Length != itemRows.Count || moveNames.Length != moveRows.Count)
            throw new ArgumentException("the item or move names do not match their data files.", nameof(rom));
        var map = SpeciesMap(speciesNames, GameInfo.GetStrings("en").specieslist);
        var personal = BuildPersonal(personalRows, map);
        var pockets = new byte[itemRows.Count];
        for (var i = 0; i < itemRows.Count; i++)
        {
            pockets[i] = NoPocket;
            if (i == 0 || items[i].Length == 0 || items[i] == "???" || itemRows[i].Length < 10)
                continue;
            var pocket = (BinaryPrimitives.ReadUInt16LittleEndian(itemRows[i].Span[8..]) >> 7) & 0xF;
            if (pocket <= 4)
                pockets[i] = (byte)pocket;
        }
        var types = new byte[moveRows.Count];
        var pp = new byte[moveRows.Count];
        for (var i = 0; i < moveRows.Count; i++)
        {
            types[i] = NoType;
            var row = moveRows[i].Span;
            if (i == 0 || row.Length < 6 || row[5] == 0 || moveNames[i].Length == 0 || moveNames[i].Trim('-').Length == 0)
                continue;
            types[i] = row[0];
            pp[i] = row[5];
        }
        return new BoundlessTables(map, personal, abilities, items, pockets, types, pp, moveNames, romSha1);
    }

    private static IReadOnlyList<ReadOnlyMemory<byte>> Need(IReadOnlyList<ReadOnlyMemory<byte>>? narc, string path) =>
        narc ?? throw new ArgumentException($"{path} is missing or is not a NARC.");

    private static string[] Bank(IReadOnlyList<ReadOnlyMemory<byte>> text, int index)
    {
        if (index >= text.Count || GameText.ReadGen5(text[index].Span) is not { } lines)
            throw new ArgumentException($"text bank {index} cannot be read.");
        return [.. lines];
    }

    private static ushort[] SpeciesMap(string[] rom, IReadOnlyList<string> national)
    {
        var map = new ushort[RawSpeciesCount];
        for (ushort r = 1; r <= 649; r++)
        {
            if (IdMapper.Normalise(rom[r]) != IdMapper.Normalise(national[r]))
                throw new ArgumentException($"hack species {r} is {rom[r]}, not {national[r]}.");
            map[r] = r;
        }
        var free = new SortedSet<int>(Enumerable.Range(650, MaxSpecies - 649));
        var pending = new List<int>();
        for (var r = FirstNewRaw; r < RawSpeciesCount; r++)
        {
            var key = IdMapper.Normalise(rom[r]);
            var hits = free.Where(n => IdMapper.Normalise(national[n]) == key).ToList();
            if (hits.Count == 1)
            {
                map[r] = (ushort)hits[0];
                free.Remove(hits[0]);
            }
            else
            {
                pending.Add(r);
            }
        }
        foreach (var r in pending)
        {
            var key = IdMapper.Normalise(rom[r]);
            var hits = free.Where(n => IdMapper.Normalise(national[n]) is var full && key.Length >= 3 && full.StartsWith(key[..3], StringComparison.Ordinal) && Subsequence(key, full)).ToList();
            if (hits.Count != 1)
                throw new ArgumentException($"hack species {r} ({rom[r]}) matches {hits.Count} species.");
            map[r] = (ushort)hits[0];
            free.Remove(hits[0]);
        }
        if (free.Count != 0)
            throw new ArgumentException($"{free.Count} species have no hack id, starting with {national[free.Min]}.");
        return map;
    }

    private static bool Subsequence(string small, string big)
    {
        var at = 0;
        foreach (var c in small)
        {
            at = big.IndexOf(c, at);
            if (at < 0)
                return false;
            at++;
        }
        return true;
    }

    private static byte[] BuildPersonal(IReadOnlyList<ReadOnlyMemory<byte>> rows, ushort[] map)
    {
        const int size = PersonalInfo5B2W2.SIZE;
        var rawOf = new int[MaxSpecies + 1];
        for (var r = 1; r < map.Length; r++)
        {
            if (map[r] != 0)
                rawOf[map[r]] = r;
        }
        var output = new List<byte[]> { Row(rows, 0) };
        for (var n = 1; n <= MaxSpecies; n++)
            output.Add(Row(rows, rawOf[n]));
        for (var n = 1; n <= MaxSpecies; n++)
        {
            var row = output[n];
            var first = BinaryPrimitives.ReadUInt16LittleEndian(row.AsSpan(0x1C));
            var count = row[0x20];
            if (first == 0 || count < 2)
            {
                BinaryPrimitives.WriteUInt16LittleEndian(row.AsSpan(0x1C), 0);
                continue;
            }
            var at = (ushort)output.Count;
            for (var f = 0; f < count - 1; f++)
            {
                var form = Row(rows, first + f);
                BinaryPrimitives.WriteUInt16LittleEndian(form.AsSpan(0x1C), at);
                output.Add(form);
            }
            BinaryPrimitives.WriteUInt16LittleEndian(row.AsSpan(0x1C), at);
        }
        var result = new byte[output.Count * size];
        for (var i = 0; i < output.Count; i++)
            output[i].CopyTo(result, i * size);
        return result;
    }

    private static byte[] Row(IReadOnlyList<ReadOnlyMemory<byte>> rows, int index)
    {
        var row = new byte[PersonalInfo5B2W2.SIZE];
        if (index < rows.Count)
            rows[index].Span[..Math.Min(row.Length, rows[index].Length)].CopyTo(row);
        return row;
    }
}
