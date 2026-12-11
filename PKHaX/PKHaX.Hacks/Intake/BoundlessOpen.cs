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
        foreach (var kit in kits)
        {
            if (tables is not null)
                break;
            if (FromKit(kit, out why) is { } read)
            {
                tables = read;
                used = kit;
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
