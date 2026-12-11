using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using System.Threading;
using PKHeX.Core;

namespace PKHaX.Hacks.UnNerf;

public sealed record UnNerfEvidence(string? OverLevel, string? OverEvTotal, string? Events)
{
    public static UnNerfEvidence None { get; } = new(null, null, null);

    public bool Any => OverLevel is not null || OverEvTotal is not null || Events is not null;
}

public sealed record UnNerfManualRules(bool Level255, bool EvTotalLifted, bool Events, bool Declined = false, bool AskedLevel = false, bool AskedEv = false, bool AskedEvents = false)
{
    public static UnNerfManualRules KeepRetail { get; } = new(false, false, false, true);
}

public sealed record UnNerfSaveRulesState(
    string Key,
    UnNerfRuleSet Rules,
    UnNerfManualRules? Manual,
    UnNerfEvidence Evidence,
    bool RunningLevel,
    bool RunningEv,
    bool RunningEvents,
    bool KnownPatched = false,
    UnNerfRuleSet? Offer = null)
{
    public bool IsManual => Manual is { Declined: false };

    public bool Declined => Manual is { Declined: true };

    public bool Asking => Offer is not null;

    public string Question()
    {
        if (Offer is not { } o)
            return "";
        var what = new List<string>();
        if (o.Level255 && !Rules.Level255)
            what.Add("level 255");
        if (o.EvTotalLifted && !Rules.EvTotalLifted)
            what.Add("the lifted EV total");
        if (o.Events && !Rules.Events)
            what.Add("the Un-Nerf events");
        return "This save looks like it comes from an Un-Nerf patched game, but a hacked retail save can look the same. Turn on "
            + string.Join(", ", what) + " for this save? The answer is remembered for this save.";
    }

    public string Describe()
    {
        var parts = new List<string>();
        parts.Add(Rules.Level255 ? "level 255: on" : "level 255: off");
        if (Rules.Generation is 1 or 2)
            parts.Add("EV total: no total in Gens 1-2");
        else
            parts.Add(Rules.EvTotalLifted ? $"EV total lifted: on (each stat to {UnNerfRules.EvPerStat(Rules.Generation)})" : "EV total lifted: off (510)");
        parts.Add(Rules.Events ? "Un-Nerf events: on" : "Un-Nerf events: off");
        return string.Join("; ", parts) + ".";
    }

    public string Why()
    {
        var why = new List<string>();
        if (Evidence.OverLevel is { } l)
            why.Add(l);
        if (Evidence.OverEvTotal is { } e)
            why.Add(e);
        if (Evidence.Events is { } v)
            why.Add(v);
        var running = RunningLevel || RunningEv || RunningEvents;
        if (running)
            why.Add("the running game carries the Un-Nerf blocks (signature rows)");
        if (KnownPatched && why.Count > 0)
            why.Add("the save's game profile is an Un-Nerf patched game");
        if (Asking)
            return "Found: " + string.Join("; ", why) + ". The retail limits stay until you answer.";
        if (IsManual)
            return "Set by hand for this save (stored in the app's own data, never inside the save).";
        if (Declined)
            return running
                ? "You chose to keep the retail limits for what this save holds; the running game still lifts its own limits ('Back to automatic' asks again)."
                : "You chose to keep the retail limits for this save (stored in the app's own data). 'Back to automatic' asks again.";
        return why.Count == 0
            ? "Automatic: nothing in this save needs a patched game, so the retail limits apply."
            : "Automatic: " + string.Join("; ", why) + ".";
    }
}

public static class UnNerfSaveScan
{
    public static UnNerfEvidence Scan(SaveFile sav, UnNerfSaveFlags? flags = null, string? variant = null, bool hack = false)
    {
        ArgumentNullException.ThrowIfNull(sav);
        string? level = null;
        string? ev = null;
        foreach (var (pk, where) in All(sav))
        {
            if (pk.Species == 0 || pk.IsEgg)
                continue;
            if (level is null && ExpPast100(pk))
                level = $"{Name(pk)} ({where}) has experience past level 100";
            if (ev is null && pk.Format >= 3 && pk.EVTotal > EffortValues.Max510)
                ev = $"{Name(pk)} ({where}) has an EV total of {pk.EVTotal}";
            if (level is not null && ev is not null)
                break;
        }
        string? events = null;
        if (flags is not null)
        {
            foreach (var row in flags.For(sav, variant, hack))
            {
                if (row.Retail || row.Group == "Rematch state")
                    continue;
                if (UnNerfFlagAccess.Value(sav, row) is > 0)
                {
                    events = $"{row.Name} is set";
                    break;
                }
            }
        }
        return new UnNerfEvidence(level, ev, events);
    }

    public static bool ExpPast100(PKM pk)
    {
        var growth = pk.PersonalInfo.EXPGrowth;
        if (growth > 5)
            return false;
        return pk.EXP > Experience.GetTable(growth)[^1];
    }

    private static string Name(PKM pk)
    {
        var strings = GameInfo.Strings;
        var species = pk.Species < strings.specieslist.Length ? strings.specieslist[pk.Species] : $"#{pk.Species}";
        return species;
    }

    private static IEnumerable<(PKM, string)> All(SaveFile sav)
    {
        IList<PKM> party;
        try
        {
            party = sav.PartyData;
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException)
        {
            party = [];
        }
        for (var i = 0; i < party.Count; i++)
            yield return (party[i], $"party {i + 1}");
        if (!sav.HasBox)
            yield break;
        for (var b = 0; b < sav.BoxCount; b++)
        {
            PKM[] box;
            try
            {
                box = sav.GetBoxData(b);
            }
            catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException)
            {
                continue;
            }
            for (var s = 0; s < box.Length; s++)
                yield return (box[s], $"box {b + 1} slot {s + 1}");
        }
    }
}

public static class UnNerfSaveRules
{
    public static string KeyOf(SaveFile sav)
    {
        ArgumentNullException.ThrowIfNull(sav);
        string ot;
        try
        {
            ot = sav.OT ?? "";
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException)
        {
            ot = "";
        }
        return $"{sav.Version}|{sav.Generation}|{sav.TID16}|{sav.SID16}|{ot}";
    }

    public static UnNerfSaveRulesState Resolve(SaveFile sav, UnNerfManualRules? manual, UnNerfEvidence evidence, bool runningLevel = false, bool runningEv = false, bool runningEvents = false, bool knownPatched = false)
    {
        ArgumentNullException.ThrowIfNull(sav);
        ArgumentNullException.ThrowIfNull(evidence);
        var generation = sav.Generation;
        if (manual is { Declined: false } m)
        {
            var set = new UnNerfRuleSet(m.Level255, m.EvTotalLifted && generation >= 3, m.Events, generation);
            return new UnNerfSaveRulesState(KeyOf(sav), set, manual, evidence, runningLevel, runningEv, runningEvents, knownPatched, More(set, m, evidence, generation));
        }
        var trust = knownPatched && manual is null;
        var rules = new UnNerfRuleSet(runningLevel || (trust && evidence.OverLevel is not null),
            generation >= 3 && (runningEv || (trust && evidence.OverEvTotal is not null)),
            runningEvents || (trust && evidence.Events is not null), generation);
        UnNerfRuleSet? offer = null;
        if (manual is null && !trust)
        {
            var found = new UnNerfRuleSet(rules.Level255 || evidence.OverLevel is not null,
                rules.EvTotalLifted || (generation >= 3 && evidence.OverEvTotal is not null),
                rules.Events || evidence.Events is not null, generation);
            if (found != rules)
                offer = found;
        }
        else if (manual is not null)
        {
            offer = More(rules, manual, evidence, generation);
        }
        return new UnNerfSaveRulesState(KeyOf(sav), rules, manual, evidence, runningLevel, runningEv, runningEvents, knownPatched, offer);
    }

    private static UnNerfRuleSet? More(UnNerfRuleSet set, UnNerfManualRules m, UnNerfEvidence e, byte generation)
    {
        var more = new UnNerfRuleSet(set.Level255 || (e.OverLevel is not null && !m.AskedLevel),
            set.EvTotalLifted || (generation >= 3 && e.OverEvTotal is not null && !m.AskedEv),
            set.Events || (e.Events is not null && !m.AskedEvents), generation);
        return more != set ? more : null;
    }

    private static UnNerfManualRules Stamp(UnNerfSaveRulesState? state, bool level255, bool evTotal, bool events, bool declined) => new(level255, evTotal, events, declined,
        (state?.Manual?.AskedLevel ?? false) || state?.Evidence.OverLevel is not null,
        (state?.Manual?.AskedEv ?? false) || state?.Evidence.OverEvTotal is not null,
        (state?.Manual?.AskedEvents ?? false) || state?.Evidence.Events is not null);

    public static UnNerfManualRules Accepted(UnNerfSaveRulesState state)
    {
        ArgumentNullException.ThrowIfNull(state);
        var r = state.Offer ?? state.Rules;
        return Stamp(state, r.Level255, r.EvTotalLifted, r.Events, false);
    }

    public static UnNerfManualRules Refused(UnNerfSaveRulesState? state) => state?.Manual is { Declined: false } m
        ? Stamp(state, m.Level255, m.EvTotalLifted, m.Events, false)
        : Stamp(state, false, false, false, true);

    public static UnNerfManualRules ByHand(UnNerfSaveRulesState? state, bool level255, bool evTotal, bool events) => Stamp(state, level255, evTotal, events, false);
}

public sealed class UnNerfRulesStore
{
    private readonly string? path;
    private readonly Dictionary<string, UnNerfManualRules> entries;
    private readonly object gate = new();

    public UnNerfRulesStore(string? path)
    {
        this.path = path;
        entries = Load(path);
    }

    public static string FileName => "unnerf-save-rules.json";

    public string? Path => path;

    public UnNerfManualRules? Get(string key)
    {
        lock (gate)
            return entries.TryGetValue(key, out var m) ? m : null;
    }

    public void Set(string key, UnNerfManualRules? manual)
    {
        lock (gate)
        {
            using var held = Hold(path);
            if (held is not null)
            {
                var fresh = Load(path);
                entries.Clear();
                foreach (var (k, v) in fresh)
                    entries[k] = v;
            }
            if (manual is null)
                entries.Remove(key);
            else
                entries[key] = manual;
            Save();
        }
    }

    public const int HoldTries = 100;

    private static FileStream? Hold(string? path)
    {
        if (path is null)
            return null;
        var dir = System.IO.Path.GetDirectoryName(path);
        for (var i = 0; i < HoldTries; i++)
        {
            try
            {
                if (!string.IsNullOrEmpty(dir))
                    Directory.CreateDirectory(dir);
                return new FileStream(path + ".lock", FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None, 1, FileOptions.None);
            }
            catch (IOException)
            {
                Thread.Sleep(20);
            }
            catch (UnauthorizedAccessException)
            {
                return null;
            }
        }
        return null;
    }

    public int Count
    {
        get
        {
            lock (gate)
                return entries.Count;
        }
    }

    private static Dictionary<string, UnNerfManualRules> Load(string? path)
    {
        var map = new Dictionary<string, UnNerfManualRules>(StringComparer.Ordinal);
        if (path is null || !File.Exists(path))
            return map;
        try
        {
            using var doc = JsonDocument.Parse(File.ReadAllText(path));
            if (doc.RootElement.ValueKind != JsonValueKind.Object)
                return map;
            foreach (var p in doc.RootElement.EnumerateObject())
            {
                if (p.Value.ValueKind != JsonValueKind.Object)
                    continue;
                map[p.Name] = new UnNerfManualRules(Bool(p.Value, "level255"), Bool(p.Value, "evTotal"), Bool(p.Value, "events"), Bool(p.Value, "declined"),
                    Bool(p.Value, "askedLevel"), Bool(p.Value, "askedEv"), Bool(p.Value, "askedEvents"));
            }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or JsonException)
        {
            map.Clear();
        }
        return map;
    }

    private static bool Bool(JsonElement e, string name) => e.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.True;

    private void Save()
    {
        if (path is null)
            return;
        try
        {
            var dir = System.IO.Path.GetDirectoryName(path);
            if (!string.IsNullOrEmpty(dir))
                Directory.CreateDirectory(dir);
            using var stream = new MemoryStream();
            using (var w = new Utf8JsonWriter(stream, new JsonWriterOptions { Indented = true }))
            {
                w.WriteStartObject();
                foreach (var (key, m) in entries.OrderBy(e => e.Key, StringComparer.Ordinal))
                {
                    w.WriteStartObject(key);
                    w.WriteBoolean("level255", m.Level255);
                    w.WriteBoolean("evTotal", m.EvTotalLifted);
                    w.WriteBoolean("events", m.Events);
                    if (m.Declined)
                        w.WriteBoolean("declined", true);
                    if (m.AskedLevel)
                        w.WriteBoolean("askedLevel", true);
                    if (m.AskedEv)
                        w.WriteBoolean("askedEv", true);
                    if (m.AskedEvents)
                        w.WriteBoolean("askedEvents", true);
                    w.WriteEndObject();
                }
                w.WriteEndObject();
            }
            var tmp = path + ".tmp";
            File.WriteAllBytes(tmp, stream.ToArray());
            File.Move(tmp, path, true);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
        }
    }
}

public static class UnNerfHackCurves
{
    private static readonly (string Key, UnNerfExpCurve Curve)[] Hacks =
    [
        ("heart-and-soul", UnNerfExpCurve.Scaled21),
        ("heartandsoul", UnNerfExpCurve.Scaled21),
        ("lazarus", UnNerfExpCurve.Scaled21),
        ("seaglass", UnNerfExpCurve.Scaled21),
        ("soulgold-gba", UnNerfExpCurve.Scaled21),
        ("soulgoldgba", UnNerfExpCurve.Scaled21),
        ("elite-redux", UnNerfExpCurve.Scaled21Slow),
        ("eliteredux", UnNerfExpCurve.Scaled21Slow),
        ("team-rocket-edition", UnNerfExpCurve.JohtoRocket),
        ("teamrocketedition", UnNerfExpCurve.JohtoRocket),
    ];

    public static UnNerfExpCurve Of(string? name)
    {
        if (string.IsNullOrWhiteSpace(name))
            return UnNerfExpCurve.Formula;
        var plain = new string(name.ToLowerInvariant().Replace("&", "and").Select(c => char.IsLetterOrDigit(c) ? c : '-').ToArray());
        var squeezed = plain.Replace("-", "");
        foreach (var (key, curve) in Hacks)
            if (plain.Contains(key, StringComparison.Ordinal) || squeezed.Contains(key.Replace("-", ""), StringComparison.Ordinal))
                return curve;
        return UnNerfExpCurve.Formula;
    }

    public static UnNerfRuleSet For(SaveFile sav, UnNerfRuleSet rules, params string?[] names)
    {
        ArgumentNullException.ThrowIfNull(sav);
        ArgumentNullException.ThrowIfNull(rules);
        if (sav is PKHaX.Hacks.Saves.Boundless.BoundlessSave)
            return rules.Level255 ? rules with { Curve = UnNerfExpCurve.Linear100 } : rules;
        return sav.Generation == 3 ? Apply(rules, names) : rules;
    }

    public static UnNerfRuleSet Apply(UnNerfRuleSet rules, params string?[] names)
    {
        ArgumentNullException.ThrowIfNull(rules);
        if (!rules.Level255 || rules.Generation is not (0 or 3))
            return rules;
        foreach (var n in names)
            if (Of(n) is var c and not UnNerfExpCurve.Formula)
                return rules with { Curve = c };
        return rules;
    }
}
