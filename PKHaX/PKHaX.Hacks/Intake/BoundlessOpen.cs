using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using PKHaX.Hacks.Saves.Boundless;

namespace PKHaX.Hacks.Intake;

public static class BoundlessOpen
{
    public const string NeedsRom = "This is a Boundless Black 2 save. PKHaX reads Boundless's Pokémon, abilities and items from the game itself: drop your Boundless Black 2 ROM in ROM hacks first, then open the save again.";
    public const string RomMoved = "This is a Boundless Black 2 save, and the Boundless ROM you dropped in ROM hacks is no longer where it was. Drop it again, then open the save again.";

    private static readonly object Gate = new();
    private static readonly Dictionary<string, BoundlessTables> Cache = new(StringComparer.Ordinal);

    public static bool Claims(ReadOnlySpan<byte> save) => BoundlessSave.HasModule(save);

    internal static OpenResult Open(byte[] bytes, HackKitStore store, OpenHint hint, List<string> notes)
    {
        if (BoundlessSave.Problem(bytes) is { } problem)
            return new OpenResult(OpenKind.Refused, $"Boundless Black 2: {problem}.", null, [], notes);
        var kits = store.List().Where(k => k.Usable && string.Equals(k.Kit.GameCode, BoundlessTables.GameCode, StringComparison.Ordinal)).OrderByDescending(k => k.Kit.At).ToList();
        BoundlessTables? tables = null;
        StoredKit? used = null;
        string? why = null;
        if (!hint.Rom.IsEmpty && BoundlessTables.IsBoundlessRom(hint.Rom.Span))
        {
            tables = Load(hint.Rom, IntakeHash.Sha1(hint.Rom.Span), out why);
            used = kits.FirstOrDefault(k => k.Kit.Key == tables?.RomSha1);
        }
        if (tables is null)
        {
            var best = int.MaxValue;
            foreach (var kit in kits)
            {
                if (FromKit(kit, out var kitWhy) is not { } read)
                {
                    why ??= kitWhy;
                    continue;
                }
                var misfit = Misfit(bytes, read);
                if (misfit < best)
                {
                    best = misfit;
                    tables = read;
                    used = kit;
                }
                if (misfit == 0)
                    break;
            }
        }
        if (tables is null)
            return new OpenResult(OpenKind.Refused, kits.Count == 0 ? NeedsRom : why ?? RomMoved, null, kits, notes);
        var save = new BoundlessSave(bytes, tables);
        IDisposable scope;
        try
        {
            scope = BoundlessScope.Use(tables, hint.Language);
        }
        catch (Exception ex) when (ex is ArgumentException or InvalidOperationException)
        {
            return new OpenResult(OpenKind.Refused, $"Boundless Black 2: the game's tables could not be applied ({ex.Message}).", used, [], notes);
        }
        BoundlessScope.Strings(tables, out var unnamed);
        notes.Add($"Boundless Black 2: 40 boxes; species past #649 are translated between the game's numbering and the National Dex; the save is re-sealed on every write");
        if (kits.Count > 1 && used is not null)
            notes.Add($"{kits.Count} Boundless ROMs are imported; the names and data come from {used.Kit.Name}");
        if (unnamed > 0)
            notes.Add($"{unnamed} Boundless abilities lie past PKHeX's ability list and show as their number");
        return new OpenResult(save, used, scope, null, null, [], notes);
    }

    internal static int Misfit(byte[] bytes, BoundlessTables tables)
    {
        try
        {
            var save = new BoundlessSave(bytes.ToArray(), tables);
            var misfit = 0;
            foreach (var pk in save.PartyData.Concat(save.BoxData))
            {
                if (pk.Species == 0)
                    continue;
                ReadOnlySpan<(ushort Move, int PP, int Ups)> slots =
                [
                    (pk.Move1, pk.Move1_PP, pk.Move1_PPUps), (pk.Move2, pk.Move2_PP, pk.Move2_PPUps),
                    (pk.Move3, pk.Move3_PP, pk.Move3_PPUps), (pk.Move4, pk.Move4_PP, pk.Move4_PPUps),
                ];
                foreach (var (move, pp, ups) in slots)
                {
                    if (move == 0)
                        continue;
                    if (move > tables.MaxMove)
                    {
                        misfit += 4;
                        continue;
                    }
                    if (pp > tables.MovePP[move] * (5 + ups) / 5)
                        misfit++;
                }
            }
            return misfit;
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException)
        {
            return int.MaxValue - 1;
        }
    }

    private static BoundlessTables? FromKit(StoredKit kit, out string? why)
    {
        why = null;
        if (kit.Kit.Source.RomPath is not { Length: > 0 } path)
        {
            why = RomMoved;
            return null;
        }
        lock (Gate)
        {
            if (Cache.TryGetValue(kit.Kit.Key, out var cached))
                return cached;
        }
        byte[] rom;
        try
        {
            if (!File.Exists(path))
            {
                why = RomMoved;
                return null;
            }
            rom = File.ReadAllBytes(path);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            why = $"{RomMoved} ({ex.Message})";
            return null;
        }
        var sha1 = IntakeHash.Sha1(rom);
        if (sha1 != kit.Kit.Key)
        {
            why = RomMoved;
            return null;
        }
        return Load(rom, sha1, out why);
    }

    private static BoundlessTables? Load(ReadOnlyMemory<byte> rom, string sha1, out string? why)
    {
        why = null;
        lock (Gate)
        {
            if (Cache.TryGetValue(sha1, out var cached))
                return cached;
        }
        try
        {
            var tables = BoundlessTables.Read(rom, sha1);
            lock (Gate)
                Cache[sha1] = tables;
            return tables;
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException)
        {
            why = $"Boundless Black 2: the ROM's tables could not be read ({ex.Message}).";
            return null;
        }
    }
}
