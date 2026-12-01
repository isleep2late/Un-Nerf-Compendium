using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq; // PKHaX
using System.Windows.Forms;
using PKHeX.Core;

namespace PKHeX.WinForms;

/// PKHaX: party editor for Space World '97 emulator save states and battery files.
public sealed class SAV_SpaceWorld : Form
{
    private readonly SW97Save Save;
    private int CurrentSlot = -1;
    private bool Loading;

    private readonly ListBox LB_Party = new();
    private readonly ComboBox CB_Species = new();
    private readonly CheckBox CHK_Disguise = new();
    private readonly NumericUpDown NUD_Level = new();
    private readonly TextBox TB_DVs = new();
    private readonly TextBox TB_Nickname = new();
    private readonly TextBox TB_OT = new();
    private readonly NumericUpDown NUD_PPUps = new();
    private readonly ComboBox[] CB_Moves = [new(), new(), new(), new()];
    private readonly Label L_Stats = new();
    private readonly Label L_Info = new();
    private readonly GroupBox GB_Battle = new();
    private readonly ComboBox CB_Type1 = new();
    private readonly ComboBox CB_Type2 = new();
    private readonly ComboBox CB_EnemyType1 = new();
    private readonly ComboBox CB_EnemyType2 = new();
    private readonly ComboBox CB_Language = new(); // PKHaX: name language, detected at load and switchable
    private readonly SW97LanguageMemory LanguageMemory = new(System.IO.Path.Combine(Program.WorkingDirectory, "sw97-languages.txt")); // PKHaX
    private readonly ComboBox CB_HeldItem = new(); // PKHaX: held item, legality guide, Demo cleared and the box / bag / Pokedex window (untested)
    private readonly ComboBox CB_Build = new(); // PKHaX
    private readonly Label L_Legality = new(); // PKHaX
    private readonly CheckBox CHK_DemoCleared = new(); // PKHaX
    private readonly GroupBox GB_Extras = new(); // PKHaX
    private bool ExtrasUsed; // PKHaX: a timestamped backup is written before a save that carries the untested additions

    public SAV_SpaceWorld(SW97Save save)
    {
        Save = save;
        LanguageMemory.Apply(Save); // PKHaX: a language chosen by hand for this file is kept
        BuildLayout();
        PopulateSources();
        RefreshPartyList();
        if (Save.PartyCount != 0)
            LB_Party.SelectedIndex = 0;
    }

    private void BuildLayout()
    {
        Text = $"SpaceWorld '97 Editor — {System.IO.Path.GetFileName(Save.FilePath)}";
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterParent;
        ClientSize = new Size(620, 600); // PKHaX: room for the extras group

        LB_Party.SetBounds(12, 12, 170, 120);
        LB_Party.SelectedIndexChanged += (_, _) => ChangeSlot(LB_Party.SelectedIndex);
        Controls.Add(LB_Party);

        L_Info.SetBounds(12, 138, 170, 90);
        L_Info.AutoSize = false;
        Controls.Add(L_Info);

        var addSlot = new Button { Text = "Add slot" };
        addSlot.SetBounds(12, 232, 80, 26);
        addSlot.Click += (_, _) => AddSlot();
        Controls.Add(addSlot);

        var recalc = new Button { Text = "Recalc stats" };
        recalc.SetBounds(98, 232, 84, 26);
        recalc.Click += (_, _) => RecalculateStats();
        Controls.Add(recalc);

        Controls.Add(MakeLabel("Names", 12, 270)); // PKHaX
        CB_Language.SetBounds(60, 266, 122, 22);
        CB_Language.DropDownStyle = ComboBoxStyle.DropDownList;
        CB_Language.Items.AddRange([$"Auto: {Save.DetectedLanguage}", "Japanese", "English"]);
        CB_Language.SelectedIndex = (int)Save.Language;
        CB_Language.SelectedIndexChanged += (_, _) => LanguageChanged();
        Controls.Add(CB_Language);

        int x = 200, y = 12;
        Controls.Add(MakeLabel("Species", x, y + 4));
        CB_Species.SetBounds(x + 70, y, 180, 22);
        CB_Species.DropDownStyle = ComboBoxStyle.DropDownList;
        CB_Species.SelectedIndexChanged += (_, _) => SpeciesChanged();
        Controls.Add(CB_Species);

        CHK_Disguise.Text = "Disguise (keep stored stats)";
        CHK_Disguise.SetBounds(x + 70, y + 26, 220, 20);
        CHK_Disguise.Checked = true;
        Controls.Add(CHK_Disguise);

        y += 54;
        Controls.Add(MakeLabel("Level", x, y + 4));
        NUD_Level.SetBounds(x + 70, y, 60, 22);
        NUD_Level.Minimum = 1;
        NUD_Level.Maximum = 255;
        Controls.Add(NUD_Level);

        Controls.Add(MakeLabel("DVs", x + 145, y + 4));
        TB_DVs.SetBounds(x + 185, y, 60, 22);
        TB_DVs.MaxLength = 4;
        Controls.Add(TB_DVs);

        var maxAll = new Button { Text = "Max DVs (shiny) + stat exp" }; // PKHaX: all DVs 10+ is shiny in Gen 2
        maxAll.SetBounds(x + 250, y - 1, 130, 24);
        maxAll.Click += (_, _) => MaxOut();
        Controls.Add(maxAll);

        y += 30;
        Controls.Add(MakeLabel("Nickname", x, y + 4));
        TB_Nickname.SetBounds(x + 70, y, 100, 22);
        Controls.Add(TB_Nickname);
        Controls.Add(MakeLabel("OT", x + 180, y + 4));
        TB_OT.SetBounds(x + 210, y, 100, 22);
        Controls.Add(TB_OT);

        y += 32;
        Controls.Add(MakeLabel("Moves", x, y + 4));
        for (int i = 0; i < CB_Moves.Length; i++)
        {
            CB_Moves[i].SetBounds(x + 70, y + (i * 26), 180, 22);
            CB_Moves[i].DropDownStyle = ComboBoxStyle.DropDownList;
            Controls.Add(CB_Moves[i]);
        }
        Controls.Add(MakeLabel("PP Ups", x + 260, y + 4));
        NUD_PPUps.SetBounds(x + 320, y, 50, 22);
        NUD_PPUps.Maximum = 3;
        Controls.Add(NUD_PPUps);

        y += 4 * 26 + 8;
        L_Stats.SetBounds(x, y, 400, 20);
        Controls.Add(L_Stats);

        GB_Battle.Text = "Battle types (volatile — re-derived on every send-out)";
        GB_Battle.SetBounds(12, 300, 596, 90);
        Controls.Add(GB_Battle);

        GB_Battle.Controls.Add(MakeLabel("Your active", 12, 26));
        CB_Type1.SetBounds(90, 22, 120, 22);
        CB_Type2.SetBounds(216, 22, 120, 22);
        GB_Battle.Controls.Add(MakeLabel("Opponent", 12, 56));
        CB_EnemyType1.SetBounds(90, 52, 120, 22);
        CB_EnemyType2.SetBounds(216, 52, 120, 22);
        foreach (var cb in new[] { CB_Type1, CB_Type2, CB_EnemyType1, CB_EnemyType2 })
        {
            cb.DropDownStyle = ComboBoxStyle.DropDownList;
            GB_Battle.Controls.Add(cb);
        }

        BuildExtras(); // PKHaX

        var save = new Button { Text = "Save", DialogResult = DialogResult.OK };
        save.SetBounds(430, 560, 84, 30); // PKHaX: moved below the extras
        save.Click += (_, _) => Persist();
        Controls.Add(save);

        var cancel = new Button { Text = "Cancel", DialogResult = DialogResult.Cancel };
        cancel.SetBounds(524, 560, 84, 30); // PKHaX
        Controls.Add(cancel);
        CancelButton = cancel;
    }

    private static Label MakeLabel(string text, int x, int y)
    {
        var label = new Label { Text = text, AutoSize = true };
        label.SetBounds(x, y, 60, 18);
        return label;
    }

    private void BuildExtras() // PKHaX: SPACEWORLD-UNNERF-PLAN.md 4.2
    {
        GB_Extras.Text = "Held item, legality guide, box / bag / Pokedex (untested)";
        GB_Extras.SetBounds(12, 396, 596, 158);
        Controls.Add(GB_Extras);

        GB_Extras.Controls.Add(MakeLabel("Held item", 12, 24));
        CB_HeldItem.SetBounds(90, 20, 200, 22);
        CB_HeldItem.DropDownStyle = ComboBoxStyle.DropDownList;
        CB_HeldItem.DisplayMember = nameof(ComboItem.Text);
        CB_HeldItem.ValueMember = nameof(ComboItem.Value);
        CB_HeldItem.SelectedIndexChanged += (_, _) => { if (!Loading) ShowLegality(); };
        GB_Extras.Controls.Add(CB_HeldItem);

        GB_Extras.Controls.Add(MakeLabel("Judge as", 12, 54));
        CB_Build.SetBounds(90, 50, 200, 22);
        CB_Build.DropDownStyle = ComboBoxStyle.DropDownList;
        CB_Build.DataSource = Enum.GetValues<SW97Build>();
        CB_Build.SelectedIndexChanged += (_, _) => ShowLegality();
        GB_Extras.Controls.Add(CB_Build);

        CHK_DemoCleared.Text = "Demo cleared (Route 23 open, Un-Nerf build)";
        CHK_DemoCleared.SetBounds(300, 52, 290, 20);
        CHK_DemoCleared.Enabled = Save.CanMarkDemoCleared;
        CHK_DemoCleared.Checked = Save.IsDemoCleared;
        GB_Extras.Controls.Add(CHK_DemoCleared);

        L_Legality.SetBounds(12, 78, 470, 74);
        L_Legality.AutoSize = false;
        GB_Extras.Controls.Add(L_Legality);

        var more = new Button { Text = "Box, bag, Pokedex..." };
        more.SetBounds(488, 110, 100, 40);
        more.Click += (_, _) => OpenMore();
        GB_Extras.Controls.Add(more);
    }

    private void FillHeldItems() // PKHaX: SW97 item names, (!) marks items with no jump-table entry
    {
        var items = new List<ComboItem>();
        for (int i = 0; i <= 0xFF; i++)
        {
            var name = SW97Items.GetName(i, Save.IsEnglish);
            var mark = i == 0 || SW97Items.IsNativeHeld(i) ? string.Empty : SW97Items.HasNoJumpEntry(i) ? " (!)" : string.Empty;
            items.Add(new ComboItem($"{i:X2} {name}{mark}", i));
        }
        bool wasLoading = Loading;
        Loading = true;
        CB_HeldItem.DataSource = items;
        Loading = wasLoading;
    }

    private void ShowLegality() // PKHaX: Space World legality guide
    {
        if (CurrentSlot < 0 || CurrentSlot >= Save.PartyCount)
        {
            L_Legality.Text = string.Empty;
            return;
        }
        var mon = Save.GetMon(CurrentSlot);
        int species = (int)(CB_Species.SelectedValue ?? mon.Species);
        int item = (int)(CB_HeldItem.SelectedValue ?? mon.HeldItem);
        int[] moves = [.. CB_Moves.Select(c => (int)(c.SelectedValue ?? 0))];
        var build = CB_Build.SelectedItem is SW97Build b ? b : SW97Build.Gold;
        var verdict = SW97Legality.Judge(build, species, (int)NUD_Level.Value, moves, item, TB_OT.Text);
        var itemNote = SW97Items.Describe(item);
        L_Legality.Text = verdict.Text() + (itemNote.Length == 0 ? string.Empty : Environment.NewLine + itemNote);
        L_Legality.ForeColor = verdict.Badge switch
        {
            SW97Badge.Blocked => WinFormsUtil.ColorWarn,
            SW97Badge.Hacked => Color.DarkOrange,
            _ => SystemColors.ControlText,
        };
    }

    private void OpenMore() // PKHaX: box, bag, Pokedex window (untested)
    {
        if (!PKHaXUntested.ShowFirstUse("spaceworld-more")) // PKHaX: one plain sentence the first time
            return;
        StoreCurrentSlot();
        ExtrasUsed = true; // PKHaX
        using var form = new SAV_SpaceWorldMore(Save);
        form.ShowDialog();
        RefreshPartyList();
    }

    private void PopulateSources()
    {
        FillHeldItems(); // PKHaX
        var species = new List<ComboItem>();
        for (int i = 1; i <= SW97Data.MaxSpeciesID; i++)
            species.Add(new ComboItem($"{i:000} {SW97Data.GetSpeciesName(i)}", i));
        CB_Species.DisplayMember = nameof(ComboItem.Text);
        CB_Species.ValueMember = nameof(ComboItem.Value);
        CB_Species.DataSource = species;

        for (int i = 0; i < CB_Moves.Length; i++)
        {
            var moves = new List<ComboItem> { new("(none)", 0) };
            for (int m = 1; m <= SW97Data.MaxMoveID; m++)
                moves.Add(new ComboItem(SW97Data.GetMoveName(m), m));
            CB_Moves[i].DisplayMember = nameof(ComboItem.Text);
            CB_Moves[i].ValueMember = nameof(ComboItem.Value);
            CB_Moves[i].DataSource = moves;
        }

        foreach (var cb in new[] { CB_Type1, CB_Type2, CB_EnemyType1, CB_EnemyType2 })
        {
            var types = new List<ComboItem>();
            for (int t = 0; t < SW97Data.TypeNames.Length; t++)
                types.Add(new ComboItem($"{t:X2} {SW97Data.GetTypeName(t)}", t));
            cb.DisplayMember = nameof(ComboItem.Text);
            cb.ValueMember = nameof(ComboItem.Value);
            cb.DataSource = types;
        }

        GB_Battle.Enabled = Save.IsBattleActive;
        if (Save.IsBattleActive)
        {
            var player = Save.GetBattleMon(false);
            var enemy = Save.GetBattleMon(true);
            CB_Type1.SelectedValue = (int)player[SW97Save.BattleType1];
            CB_Type2.SelectedValue = (int)player[SW97Save.BattleType2];
            CB_EnemyType1.SelectedValue = (int)enemy[SW97Save.BattleType1];
            CB_EnemyType2.SelectedValue = (int)enemy[SW97Save.BattleType2];
        }
        else
        {
            GB_Battle.Text = "Battle types — take the state during a battle to edit these";
        }
    }

    private void RefreshPartyList()
    {
        int selected = LB_Party.SelectedIndex;
        LB_Party.BeginUpdate();
        LB_Party.Items.Clear();
        for (int i = 0; i < Save.PartyCount; i++)
        {
            var mon = Save.GetMon(i);
            LB_Party.Items.Add($"{i + 1}. {SW97Data.GetSpeciesName(mon.Species)} L{mon.Level}");
        }
        LB_Party.EndUpdate();
        if (selected >= 0 && selected < LB_Party.Items.Count)
            LB_Party.SelectedIndex = selected;

        L_Info.Text = Save.IsBattery
            ? $"Battery file\nParty at 0x{Save.PartyOffset:X}\nChecksums rewritten on save.\nThe unpatched ROM cannot\nContinue; a save patch can." // PKHaX
            : $"Save state\nParty at 0x{Save.PartyOffset:X}\nWRAM $C000 at 0x{Save.WramBase:X}\nPlayer: {Save.PlayerName}";
    }

    private void ChangeSlot(int slot)
    {
        if (slot < 0 || slot >= Save.PartyCount)
            return;
        StoreCurrentSlot();
        CurrentSlot = slot;
        Loading = true;
        var mon = Save.GetMon(slot);
        CB_Species.SelectedValue = mon.Species;
        NUD_Level.Value = Math.Clamp(mon.Level, 1, 255);
        TB_DVs.Text = mon.DVs.ToString("X4");
        TB_Nickname.Text = mon.Nickname;
        TB_OT.Text = mon.OTName;
        NUD_PPUps.Value = mon.GetPPUps(0);
        for (int i = 0; i < CB_Moves.Length; i++)
            CB_Moves[i].SelectedValue = mon.GetMove(i);
        CB_HeldItem.SelectedValue = mon.HeldItem; // PKHaX
        Loading = false;
        ShowStats(mon);
        ShowLegality(); // PKHaX
    }

    private void LanguageChanged() // PKHaX
    {
        if (CB_Language.SelectedIndex < 0 || (SW97Language)CB_Language.SelectedIndex == Save.Language)
            return;
        StoreCurrentSlot();
        Save.Language = (SW97Language)CB_Language.SelectedIndex;
        LanguageMemory.Remember(Save);
        FillHeldItems(); // PKHaX: item names follow the language
        if (CurrentSlot >= 0 && CurrentSlot < Save.PartyCount)
            CB_HeldItem.SelectedValue = Save.GetMon(CurrentSlot).HeldItem; // PKHaX
        if (CurrentSlot >= 0 && CurrentSlot < Save.PartyCount)
        {
            var mon = Save.GetMon(CurrentSlot);
            TB_Nickname.Text = mon.Nickname;
            TB_OT.Text = mon.OTName;
        }
        RefreshPartyList();
    }

    private static void ReportName(string field, string text, SW97NameWrite result) // PKHaX
    {
        if (result == SW97NameWrite.Failed)
            WinFormsUtil.Alert($"{field} has characters this save's charset does not contain: {text}", "The stored name was kept. Check the Names language.");
        else if (result == SW97NameWrite.TooLong)
            WinFormsUtil.Alert($"{field} is longer than {SW97Save.NameLength - 1} characters: {text}", "The stored name was kept.");
    }

    private void ShowStats(SW97Mon mon)
    {
        L_Stats.Text = $"HP {mon.MaxHP}   Atk {mon.GetStat(0)}   Def {mon.GetStat(1)}   " +
                       $"Spd {mon.GetStat(2)}   SpA {mon.GetStat(3)}   SpD {mon.GetStat(4)}   " +
                       $"[{SW97Data.GetTypeName(mon.Type1)}" +
                       (mon.Type1 == mon.Type2 ? "]" : $"/{SW97Data.GetTypeName(mon.Type2)}]") +
                       (mon.IsShiny ? "   SHINY (all DVs 10+)" : string.Empty); // PKHaX
    }

    private void SpeciesChanged()
    {
        if (Loading || CurrentSlot < 0)
            return;
        var mon = Save.GetMon(CurrentSlot);
        int species = (int)(CB_Species.SelectedValue ?? mon.Species);
        if (CHK_Disguise.Checked)
        {
            mon.ApplyDisguise(species, string.IsNullOrEmpty(TB_Nickname.Text) || TB_Nickname.Text == mon.Nickname);
            TB_Nickname.Text = mon.Nickname;
        }
        else
        {
            mon.Species = species;
            mon.ApplyCalculatedStats();
        }
        Save.SyncSpeciesList();
        RefreshPartyList();
        ShowStats(mon);
    }

    private void StoreCurrentSlot()
    {
        if (CurrentSlot < 0 || CurrentSlot >= Save.PartyCount)
            return;
        var mon = Save.GetMon(CurrentSlot);
        mon.Level = (int)NUD_Level.Value;
        if (int.TryParse(TB_DVs.Text, System.Globalization.NumberStyles.HexNumber, null, out int dv))
            mon.DVs = dv;
        int ppUps = (int)NUD_PPUps.Value;
        for (int i = 0; i < CB_Moves.Length; i++)
            mon.SetMove(i, (int)(CB_Moves[i].SelectedValue ?? 0), ppUps);
        if (CB_HeldItem.SelectedValue is int heldItem && heldItem != mon.HeldItem) // PKHaX: held item picker (untested)
        {
            mon.HeldItem = heldItem;
            ExtrasUsed = true;
        }
        if (TB_Nickname.Text.Length != 0) // PKHaX: the save's language, untouched when unchanged, kept when it cannot be stored
        {
            var result = mon.SetNickname(TB_Nickname.Text);
            ReportName("Nickname", TB_Nickname.Text, result);
            if (result is SW97NameWrite.Failed or SW97NameWrite.TooLong)
                TB_Nickname.Text = mon.Nickname;
        }
        if (TB_OT.Text.Length != 0) // PKHaX
        {
            var result = mon.SetOTName(TB_OT.Text);
            ReportName("OT name", TB_OT.Text, result);
            if (result is SW97NameWrite.Failed or SW97NameWrite.TooLong)
                TB_OT.Text = mon.OTName;
        }
    }

    private void RecalculateStats()
    {
        if (CurrentSlot < 0)
            return;
        StoreCurrentSlot();
        var mon = Save.GetMon(CurrentSlot);
        mon.ApplyCalculatedStats();
        ShowStats(mon);
        RefreshPartyList();
    }

    private void MaxOut()
    {
        if (CurrentSlot < 0)
            return;
        StoreCurrentSlot();
        var mon = Save.GetMon(CurrentSlot);
        mon.DVs = 0xFFFF;
        for (int i = 0; i < 5; i++)
            mon.SetStatExp(i, 0xFFFF);
        mon.ApplyCalculatedStats();
        TB_DVs.Text = "FFFF";
        ShowStats(mon);
        RefreshPartyList();
    }

    private void AddSlot()
    {
        if (Save.PartyCount >= SW97Save.PartyLength)
            return;
        StoreCurrentSlot();
        int slot = Save.PartyCount;
        Save.PartyCount = slot + 1;
        Save.InitializeSlot(slot);
        var mon = Save.GetMon(slot);
        mon.ApplyDisguise(mon.Species, true);
        mon.ApplyCalculatedStats();
        Save.SyncSpeciesList();
        RefreshPartyList();
        LB_Party.SelectedIndex = slot;
    }

    private void Persist()
    {
        StoreCurrentSlot();
        Save.SyncSpeciesList();
        if (Save.CanMarkDemoCleared && CHK_DemoCleared.Checked != Save.IsDemoCleared) // PKHaX: Demo cleared marker (untested)
        {
            Save.IsDemoCleared = CHK_DemoCleared.Checked;
            ExtrasUsed = true;
        }
        if (GB_Battle.Enabled)
        {
            var player = Save.GetBattleMon(false);
            var enemy = Save.GetBattleMon(true);
            player[SW97Save.BattleType1] = (byte)(int)(CB_Type1.SelectedValue ?? 0);
            player[SW97Save.BattleType2] = (byte)(int)(CB_Type2.SelectedValue ?? 0);
            enemy[SW97Save.BattleType1] = (byte)(int)(CB_EnemyType1.SelectedValue ?? 0);
            enemy[SW97Save.BattleType2] = (byte)(int)(CB_EnemyType2.SelectedValue ?? 0);
        }
        if (ExtrasUsed && !PKHaXUntested.TryBackup(Save.FilePath, out var backupError)) // PKHaX: backup before the untested additions are written
        {
            WinFormsUtil.Error("No backup of the file could be written, so nothing was saved.", backupError);
            return;
        }
        try
        {
            Save.Export(Save.FilePath);
            WinFormsUtil.Alert($"Saved {System.IO.Path.GetFileName(Save.FilePath)}." +
                               (System.IO.File.Exists(Save.FilePath + ".bak") ? " Original kept as .bak." : string.Empty));
        }
        catch (Exception ex)
        {
            WinFormsUtil.Error("Could not write the file.", ex.Message);
        }
    }
}
