using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using PKHaX.Hacks.Intake;
using PKHaX.Hacks.UnNerf;
using PKHeX.Core;

namespace PKHaX.Linux.Session;

public static class LinuxUnNerf
{
	private static readonly object Gate = new();
	private static UnNerfSaveFlags? catalog;
	private static UnNerfRulesStore? store;
	private static string[] curveNames = [];
	private static bool hack;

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
				return store ??= new UnNerfRulesStore(Path.Combine(HackKitStore.DefaultRoot(), "pkhax", UnNerfRulesStore.FileName));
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

	public static string? VariantOf(string? path)
	{
		if (string.IsNullOrWhiteSpace(path))
			return null;
		var dir = Path.GetFileName(Path.GetDirectoryName(path)) ?? "";
		return (dir + " " + Path.GetFileNameWithoutExtension(path)).Trim().ToLowerInvariant();
	}

	public static UnNerfSaveRulesState? Bind(LinuxSaveSession? session)
	{
		var sav = session?.Result.Stock;
		Bound = sav;
		if (sav is null || session is null)
		{
			Variant = null;
			curveNames = [];
			hack = false;
			State = null;
			UnNerfRules.Set(null);
			return null;
		}
		var fromFile = VariantOf(session.SavePath);
		var kit = session.Result.Kit?.Kit;
		Variant = kit is { } k ? $"{k.Key} {k.Name} {fromFile}".Trim().ToLowerInvariant() : fromFile;
		curveNames = new[] { kit?.Key, kit?.Name, fromFile }.OfType<string>().ToArray();
		hack = session.Result.Kit is { IsHack: true };
		return Refresh();
	}

	public static UnNerfSaveRulesState? Refresh()
	{
		if (Bound is not { } sav)
			return null;
		var manual = Store.Get(UnNerfSaveRules.KeyOf(sav));
		UnNerfEvidence evidence;
		try
		{
			evidence = UnNerfSaveScan.Scan(sav, Catalog, Variant, hack);
		}
		catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException or NotSupportedException)
		{
			evidence = UnNerfEvidence.None;
		}
		var state = UnNerfSaveRules.Resolve(sav, manual, evidence);
		State = state;
		UnNerfRules.Set(sav.Generation == 3 ? UnNerfHackCurves.Apply(state.Rules, curveNames) : state.Rules);
		return state;
	}

	public static UnNerfSaveRulesState? SetManual(bool level255, bool evTotal, bool events)
	{
		if (Bound is not { } sav)
			return null;
		Store.Set(UnNerfSaveRules.KeyOf(sav), UnNerfSaveRules.ByHand(State, level255, evTotal, events));
		return Refresh();
	}

	public static UnNerfSaveRulesState? Accept()
	{
		if (Bound is not { } sav || State is not { Offer: not null } state)
			return State;
		Store.Set(UnNerfSaveRules.KeyOf(sav), UnNerfSaveRules.Accepted(state));
		return Refresh();
	}

	public static UnNerfSaveRulesState? Decline()
	{
		if (Bound is not { } sav)
			return null;
		Store.Set(UnNerfSaveRules.KeyOf(sav), UnNerfSaveRules.Refused(State));
		return Refresh();
	}

	public static UnNerfSaveRulesState? Automatic()
	{
		if (Bound is not { } sav)
			return null;
		Store.Set(UnNerfSaveRules.KeyOf(sav), null);
		return Refresh();
	}

	public static int TopLevel(PKM pk) => UnNerfRules.Level255For(pk.Format)
		? UnNerfExperience.TopLevel(pk.PersonalInfo.EXPGrowth, pk.Format)
		: Experience.MaxLevel;

	public static bool HeldAt100(PKM pk) => !UnNerfRules.Level255For(pk.Format) && UnNerfSaveScan.ExpPast100(pk);

	public const string HeldAt100Why = "this Pokemon is above level 100; answer the Un-Nerf question or turn on Level 255 under Un-Nerf rules and flags, then edit it";

	public static int EvPerStat(PKM pk) => pk.Format >= 3 ? Math.Max(pk.MaxEV, UnNerfRules.EvPerStatForEdit(pk.Format)) : pk.MaxEV;

	public static string EvLimitLine(PKM pk) => pk.Format >= 3
		? string.Create(CultureInfo.InvariantCulture, $"EVs: up to {UnNerfRules.EvPerStatForEdit(pk.Format)} each, {UnNerfRules.EvTotal(pk.Format)} in total for this save's rules (now {pk.EVTotal}).")
		: string.Create(CultureInfo.InvariantCulture, $"Stat experience: up to {pk.MaxEV} each.");

	public static IReadOnlyList<UnNerfFlagRow> Rows() => Bound is { } sav ? Catalog.For(sav, Variant, hack) : [];

	public static string ValueText(UnNerfFlagRow row)
	{
		if (Bound is not { } sav)
			return "";
		if (UnNerfFlagAccess.Unavailable(sav, row) is not null)
			return "-";
		var value = UnNerfFlagAccess.Value(sav, row);
		return row.IsFlag ? (value is > 0 ? "SET" : "CLEAR") : (value ?? 0).ToString(CultureInfo.InvariantCulture);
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

	public static bool Write(LinuxSaveSession session, UnNerfFlagRow row, long value, out string? why)
	{
		if (Bound is not { } sav || !ReferenceEquals(session.Result.Stock, sav))
		{
			why = "No save is open.";
			return false;
		}
		if (session.WriteRefusal is { } refusal)
		{
			why = refusal;
			return false;
		}
		if (!UnNerfFlagAccess.Write(sav, row, value, out why))
			return false;
		session.MarkChanged();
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
