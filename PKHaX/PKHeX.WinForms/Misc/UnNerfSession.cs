using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using PKHaX.Hacks.Intake;
using PKHaX.Hacks.UnNerf;
using PKHeX.Core;

namespace PKHeX.WinForms;

public static class UnNerfSession
{
    private static readonly object Gate = new();
    private static UnNerfSaveFlags? catalog;
    private static UnNerfRulesStore? store;

    public static SaveFile? Bound { get; private set; }

    public static string? Variant { get; private set; }

    public static UnNerfSaveRulesState? State { get; private set; }

    public static UnNerfSaveFlags Catalog
    {
        get
        {
            lock (Gate)
                return catalog ??= LoadCatalog();
        }
    }

    public static UnNerfRulesStore Store
    {
        get
        {
            lock (Gate)
                return store ??= new UnNerfRulesStore(Path.Combine(Program.WorkingDirectory, UnNerfRulesStore.FileName));
        }
    }

    private static UnNerfSaveFlags LoadCatalog()
    {
        try
        {
            return UnNerfSaveFlags.Embedded() ?? UnNerfSaveFlags.Empty;
        }
        catch (Exception ex) when (ex is IOException or InvalidOperationException)
        {
            return UnNerfSaveFlags.Empty;
        }
    }

    public static string? VariantOf(SaveFile? sav)
    {
        var path = sav?.Metadata.FilePath;
        if (string.IsNullOrWhiteSpace(path))
            path = sav?.Metadata.FileName;
        if (string.IsNullOrWhiteSpace(path))
            return null;
        var dir = Path.GetFileName(Path.GetDirectoryName(path)) ?? "";
        var kit = HackOpen.Current is { } open && ReferenceEquals(open.Stock, sav) && open.Kit is { } stored ? $"{stored.Kit.Key} {stored.Kit.Name} " : "";
        return (kit + dir + " " + Path.GetFileNameWithoutExtension(path)).Trim().ToLowerInvariant();
    }

    public static UnNerfSaveRulesState? Bind(SaveFile? sav)
    {
        Bound = sav;
        Variant = VariantOf(sav);
        if (sav is null)
        {
            State = null;
            UnNerfRules.Set(null);
            return null;
        }
        return Refresh();
    }

    public static UnNerfSaveRulesState? Refresh()
    {
        if (Bound is not { } sav)
            return null;
        UnNerfSaveRulesState state;
        try
        {
            var evidence = UnNerfSaveScan.Scan(sav, Catalog, Variant);
            state = UnNerfSaveRules.Resolve(sav, Store.Get(UnNerfSaveRules.KeyOf(sav)), evidence);
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException or NotSupportedException)
        {
            state = UnNerfSaveRules.Resolve(sav, null, UnNerfEvidence.None);
        }
        State = state;
        UnNerfRules.Set(sav.Generation == 3 ? UnNerfHackCurves.Apply(state.Rules, Variant) : state.Rules);
        return state;
    }

    public static UnNerfSaveRulesState? SetManual(bool level255, bool evTotal, bool events)
    {
        if (Bound is not { } sav)
            return null;
        Store.Set(UnNerfSaveRules.KeyOf(sav), new UnNerfManualRules(level255, evTotal, events));
        return Refresh();
    }

    public static UnNerfSaveRulesState? Accept()
    {
        if (Bound is null || State?.Offer is not { } offer)
            return State;
        return SetManual(offer.Level255, offer.EvTotalLifted, offer.Events);
    }

    public static UnNerfSaveRulesState? Decline()
    {
        if (Bound is not { } sav)
            return null;
        Store.Set(UnNerfSaveRules.KeyOf(sav), UnNerfManualRules.KeepRetail);
        return Refresh();
    }

    public static UnNerfSaveRulesState? Automatic()
    {
        if (Bound is not { } sav)
            return null;
        Store.Set(UnNerfSaveRules.KeyOf(sav), null);
        return Refresh();
    }

    public static IReadOnlyList<UnNerfFlagRow> Rows() => Bound is { } sav ? Catalog.For(sav, Variant) : [];

    public static string ValueText(UnNerfFlagRow row)
    {
        if (Bound is not { } sav)
            return "";
        if (UnNerfFlagAccess.Unavailable(sav, row) is not null)
            return "-";
        var value = UnNerfFlagAccess.Value(sav, row);
        return row.IsFlag ? (value is > 0 ? "SET" : "CLEAR") : (value ?? 0).ToString(System.Globalization.CultureInfo.InvariantCulture);
    }

    public static string Detail(UnNerfFlagRow row)
    {
        var parts = new List<string> { row.Number };
        if (!row.Verified)
            parts.Add("unverified");
        parts.Add($"{row.Block}, lane {row.Lane}");
        if (Bound is { } sav && UnNerfFlagAccess.Unavailable(sav, row) is { } why)
            parts.Add(why);
        if (row.Note is { Length: > 0 } note)
            parts.Add(note);
        return string.Join(" - ", parts);
    }

    public static bool Write(UnNerfFlagRow row, long value, out string? why)
    {
        if (Bound is not { } sav)
        {
            why = "No save is open.";
            return false;
        }
        if (!UnNerfFlagAccess.Write(sav, row, value, out why))
            return false;
        sav.State.Edited = true;
        Refresh();
        return true;
    }

    public static string Heading(SaveFile? sav) => sav is null
        ? "Open a save and its Un-Nerf rules and flags appear here."
        : $"Un-Nerf rules for this save ({sav.Version}, Gen {sav.Generation})";

    public const string SwitchNote =
        "Level 255 lets levels go past 100 with the patched game's experience table; EV total lifted lets EVs pass 510 in total "
        + "(each stat to 255 in Gens 3-5, 252 in Gens 6-9); Un-Nerf events shows the flags and counters the Un-Nerf blocks write. "
        + "These switches are kept in PKHaX's own folder (unnerf-save-rules.json), never inside the save. With all three off the editor behaves exactly as for a retail game.";

    public static string GroupName(UnNerfFlagRow row) => string.IsNullOrWhiteSpace(row.Group) ? "Un-Nerf" : row.Group;

    public static IEnumerable<IGrouping<string, UnNerfFlagRow>> Groups() => Rows().GroupBy(GroupName);
}
