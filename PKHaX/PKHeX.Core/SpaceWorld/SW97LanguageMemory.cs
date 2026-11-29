using System;
using System.Collections.Generic;
using System.IO;

namespace PKHeX.Core;

/// PKHaX: keeps a manual Space World '97 name language per file, so a wrong guess is corrected once and not on every open.
public sealed class SW97LanguageMemory(string storePath)
{
    private const int MaxEntries = 256;

    /// Sets <see cref="SW97Save.Language"/> from the stored choice when the file still detects as it did when the choice was made.
    public bool Apply(SW97Save save)
    {
        if (save.FilePath.Length == 0)
            return false;
        foreach (var (key, detected, language) in Read())
        {
            if (key != save.FilePath)
                continue;
            if (detected != save.DetectedLanguage)
                return false;
            save.Language = language;
            return true;
        }
        return false;
    }

    /// Stores the save's current choice; Auto forgets the file.
    public void Remember(SW97Save save)
    {
        if (save.FilePath.Length == 0)
            return;
        var entries = Read();
        entries.RemoveAll(z => z.Key == save.FilePath);
        if (save.Language != SW97Language.Auto)
            entries.Add((save.FilePath, save.DetectedLanguage, save.Language));
        if (entries.Count > MaxEntries)
            entries.RemoveRange(0, entries.Count - MaxEntries);
        var lines = new string[entries.Count];
        for (int i = 0; i < lines.Length; i++)
            lines[i] = $"{entries[i].Language}\t{entries[i].Detected}\t{entries[i].Key}";
        try
        {
            File.WriteAllLines(storePath, lines);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
        }
    }

    private List<(string Key, SW97Language Detected, SW97Language Language)> Read()
    {
        var result = new List<(string, SW97Language, SW97Language)>();
        string[] lines;
        try
        {
            if (!File.Exists(storePath))
                return result;
            lines = File.ReadAllLines(storePath);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            return result;
        }
        foreach (var line in lines)
        {
            var parts = line.Split('\t', 3);
            if (parts.Length != 3 || parts[2].Length == 0)
                continue;
            if (!Enum.TryParse<SW97Language>(parts[0], out var language) || language == SW97Language.Auto)
                continue;
            if (!Enum.TryParse<SW97Language>(parts[1], out var detected) || detected == SW97Language.Auto)
                continue;
            result.Add((parts[2], detected, language));
        }
        return result;
    }
}
