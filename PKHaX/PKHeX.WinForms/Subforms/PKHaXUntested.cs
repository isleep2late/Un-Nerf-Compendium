using System;
using System.Collections.Generic;
using System.IO;
using PKHeX.Core;

namespace PKHeX.WinForms;

/// PKHaX: features that were written but never tried on a real save say so once, and back the save file up before they change anything.
internal static class PKHaXUntested
{
    private const string SeenFileName = "pkhax-untested-seen.txt"; // PKHaX

    /// PKHaX: the first time a feature is used, one plain sentence; Cancel keeps it closed and asks again next time.
    public static bool ShowFirstUse(string feature)
    {
        var path = Path.Combine(Program.WorkingDirectory, SeenFileName);
        var seen = new List<string>();
        try
        {
            if (File.Exists(path))
                seen.AddRange(File.ReadAllLines(path));
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
        }
        if (seen.Contains(feature))
            return true;

        var answer = WinFormsUtil.Prompt(System.Windows.Forms.MessageBoxButtons.OKCancel,
            "This feature has never been tried on a real save, so a backup of your save file is written before anything is changed.");
        if (answer != System.Windows.Forms.DialogResult.OK)
            return false;
        try
        {
            File.AppendAllLines(path, [feature]);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
        }
        return true;
    }

    /// PKHaX: copies the save file as it is on disk now to "file.bak-yyyyMMdd-HHmmss" next to it; false when there is no file or the copy fails.
    public static bool TryBackup(string? filePath, out string error)
    {
        error = string.Empty;
        if (string.IsNullOrEmpty(filePath) || !File.Exists(filePath))
        {
            error = "This save is not a file on disk. Export it first, then open the tool again.";
            return false;
        }
        try
        {
            var backup = Gen1SaveCorrupter.GetBackupName(filePath, DateTime.Now);
            if (!File.Exists(backup))
                File.Copy(filePath, backup);
            return true;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or NotSupportedException)
        {
            error = ex.Message;
            return false;
        }
    }
}
