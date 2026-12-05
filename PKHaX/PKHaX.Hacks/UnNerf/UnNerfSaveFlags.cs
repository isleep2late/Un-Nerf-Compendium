using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using PKHeX.Core;

namespace PKHaX.Hacks.UnNerf;

public sealed record UnNerfFlagRow
{
    public IReadOnlyList<string> Versions { get; init; } = [];
    public string Group { get; init; } = "";
    public string Name { get; init; } = "";
    public string Kind { get; init; } = "";
    public string Block { get; init; } = "";
    public string Lane { get; init; } = "";
    public string Source { get; init; } = "";
    public bool Verified { get; init; }
    public int? Index { get; init; }
    public int? Shift { get; init; }
    public int? Width { get; init; }
    public long? Max { get; init; }
    public uint? Key { get; init; }
    public bool? Japanese { get; init; }
    public string? Variant { get; init; }
    public string? Label { get; init; }
    public string? Note { get; init; }

    public bool IsFlag => Kind is UnNerfFlagKinds.Flag or UnNerfFlagKinds.BlockFlag;

    public bool Retail => Block == "RETURNS";

    public string Number => Kind switch
    {
        UnNerfFlagKinds.Work8 => $"byte {Index}",
        UnNerfFlagKinds.Work16 => $"work {Index + 0x4000} (0x{Index + 0x4000:X4})",
        UnNerfFlagKinds.Work16Bits => $"work 0x{Index + 0x4000:X4} bits {Shift}-{Shift + Width - 1}",
        UnNerfFlagKinds.Work32 => $"work {Index}",
        UnNerfFlagKinds.Flag => $"flag {Index}",
        UnNerfFlagKinds.BlockInt or UnNerfFlagKinds.BlockFlag => $"block 0x{Key:X8}",
        _ => Label ?? "not known",
    };

    public string Mark => Verified ? "" : "unverified";
}

public static class UnNerfFlagKinds
{
    public const string Work8 = "work8";
    public const string Work16 = "work16";
    public const string Work16Bits = "work16bits";
    public const string Work32 = "work32";
    public const string Flag = "flag";
    public const string BlockInt = "blockint";
    public const string BlockFlag = "blockflag";
    public const string Named = "named";
}

public sealed class UnNerfSaveFlags
{
    public const string ResourceName = "PKHaX.Hacks.UnNerf.save-flags.json";

    public UnNerfSaveFlags(IReadOnlyList<UnNerfFlagRow> rows) => Rows = rows;

    public IReadOnlyList<UnNerfFlagRow> Rows { get; }

    public static UnNerfSaveFlags Empty { get; } = new([]);

    public static UnNerfSaveFlags? Embedded()
    {
        using var stream = typeof(UnNerfSaveFlags).Assembly.GetManifestResourceStream(ResourceName);
        if (stream is null)
            return null;
        using var reader = new StreamReader(stream);
        return Parse(reader.ReadToEnd());
    }

    public static UnNerfSaveFlags Parse(string? json)
    {
        if (string.IsNullOrWhiteSpace(json))
            return Empty;
        try
        {
            using var doc = JsonDocument.Parse(json);
            if (!doc.RootElement.TryGetProperty("rows", out var rows) || rows.ValueKind != JsonValueKind.Array)
                return Empty;
            var list = new List<UnNerfFlagRow>();
            foreach (var r in rows.EnumerateArray())
            {
                if (ReadRow(r) is { } row)
                    list.Add(row);
            }
            return new UnNerfSaveFlags(list);
        }
        catch (JsonException)
        {
            return Empty;
        }
    }

    private static UnNerfFlagRow? ReadRow(JsonElement r)
    {
        if (r.ValueKind != JsonValueKind.Object)
            return null;
        var kind = Str(r, "kind");
        var name = Str(r, "name");
        if (kind is null || name is null)
            return null;
        var versions = r.TryGetProperty("versions", out var v) && v.ValueKind == JsonValueKind.Array
            ? v.EnumerateArray().Where(x => x.ValueKind == JsonValueKind.String).Select(x => x.GetString()!).ToArray()
            : [];
        if (versions.Length == 0)
            return null;
        return new UnNerfFlagRow
        {
            Versions = versions,
            Group = Str(r, "group") ?? "Un-Nerf",
            Name = name,
            Kind = kind,
            Block = Str(r, "block") ?? "",
            Lane = Str(r, "lane") ?? "",
            Source = Str(r, "source") ?? "",
            Verified = r.TryGetProperty("verified", out var ok) && ok.ValueKind == JsonValueKind.True,
            Index = Int(r, "index"),
            Shift = Int(r, "shift"),
            Width = Int(r, "width"),
            Max = r.TryGetProperty("max", out var m) && m.TryGetInt64(out var mv) ? mv : null,
            Key = Key(Str(r, "key")),
            Japanese = r.TryGetProperty("japanese", out var j) && j.ValueKind is JsonValueKind.True or JsonValueKind.False ? j.GetBoolean() : null,
            Variant = Str(r, "variant"),
            Label = Str(r, "label"),
            Note = Str(r, "note"),
        };
    }

    private static string? Str(JsonElement r, string name) => r.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() : null;

    private static int? Int(JsonElement r, string name) => r.TryGetProperty(name, out var v) && v.TryGetInt32(out var i) ? i : null;

    private static uint? Key(string? text)
    {
        if (string.IsNullOrWhiteSpace(text))
            return null;
        var t = text.Trim();
        if (t.StartsWith("0x", StringComparison.OrdinalIgnoreCase))
            return uint.TryParse(t[2..], NumberStyles.HexNumber, CultureInfo.InvariantCulture, out var h) ? h : null;
        return uint.TryParse(t, NumberStyles.Integer, CultureInfo.InvariantCulture, out var d) ? d : null;
    }

    public IReadOnlyList<UnNerfFlagRow> For(SaveFile sav, string? variant = null, bool hack = false)
    {
        ArgumentNullException.ThrowIfNull(sav);
        var japanese = sav is ILangDeviantSave lang ? lang.Japanese : (bool?)null;
        var picked = new List<UnNerfFlagRow>();
        var seen = new HashSet<string>(StringComparer.Ordinal);
        var squeezed = variant is null ? "" : Squeeze(variant);
        foreach (var exact in new[] { true, false })
        {
            var specific = new List<UnNerfFlagRow>();
            var generic = new List<UnNerfFlagRow>();
            foreach (var row in Rows)
            {
                if (!Matches(row, sav.Version, exact))
                    continue;
                if (row.Japanese is { } jp && japanese is { } sj && jp != sj)
                    continue;
                if (row.Variant is not { } rv || rv == "form A")
                    generic.Add(row);
                else if (variant is not null && Named(variant, squeezed, rv))
                    specific.Add(row);
            }
            var use = specific.Count > 0 ? specific : hack ? new List<UnNerfFlagRow>() : generic;
            foreach (var row in use)
            {
                var id = $"{row.Kind}|{row.Index}|{row.Shift}|{row.Key}|{row.Label}";
                if (seen.Add(id))
                    picked.Add(row);
            }
            if (picked.Count > 0 || (hack && generic.Count > 0))
                break;
        }
        return picked;
    }

    public bool NamesHack(string? text)
    {
        if (string.IsNullOrWhiteSpace(text))
            return false;
        var squeezed = Squeeze(text);
        foreach (var variant in Rows.Select(r => r.Variant).OfType<string>().Distinct(StringComparer.Ordinal))
        {
            if (variant == "form A" || variant.StartsWith('-'))
                continue;
            var parts = variant.Split('-').ToList();
            while (parts.Count > 1 && parts[^1].Any(char.IsDigit))
                parts.RemoveAt(parts.Count - 1);
            var lead = Squeeze(string.Join('-', parts));
            if (lead.Length >= 4 && squeezed.Contains(lead, StringComparison.Ordinal))
                return true;
        }
        return false;
    }

    private static bool Named(string variant, string squeezed, string rowVariant)
    {
        if (variant.Contains(rowVariant, StringComparison.OrdinalIgnoreCase))
            return true;
        var key = Squeeze(rowVariant);
        return key.Length >= 5 && squeezed.Contains(key, StringComparison.Ordinal);
    }

    private static string Squeeze(string text)
    {
        var sb = new StringBuilder(text.Length);
        for (var i = 0; i < text.Length; i++)
        {
            var c = char.ToLowerInvariant(text[i]);
            if (!char.IsLetterOrDigit(c))
                continue;
            if (c == 'v' && i + 1 < text.Length && char.IsDigit(text[i + 1]) && (i == 0 || !char.IsLetter(text[i - 1])))
                continue;
            sb.Append(c);
        }
        return sb.ToString();
    }

    private static bool Matches(UnNerfFlagRow row, GameVersion version, bool exact)
    {
        foreach (var name in row.Versions)
        {
            if (!Enum.TryParse<GameVersion>(name, out var v))
                continue;
            if (v == version)
                return true;
            if (!exact && (v.Contains(version) || version.Contains(v)))
                return true;
        }
        return false;
    }
}
