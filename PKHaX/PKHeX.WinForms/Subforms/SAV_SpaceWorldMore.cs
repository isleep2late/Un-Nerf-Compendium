using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;
using PKHeX.Core;

namespace PKHeX.WinForms;

/// PKHaX: Space World '97 box, bag, money, badges and Pokedex (SPACEWORLD-UNNERF-PLAN.md 4.2). Edits stay in memory until the main Space World window saves.
public sealed class SAV_SpaceWorldMore : Form
{
    private readonly SW97Save Save;
    private bool Loading;

    private readonly ListBox LB_Box = new();
    private readonly ComboBox CB_BoxSpecies = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly NumericUpDown NUD_BoxLevel = new() { Minimum = 1, Maximum = 100, Value = 5 };
    private readonly ComboBox CB_BoxItem = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly Label L_Box = new() { AutoSize = false };

    private readonly ListBox LB_Bag = new();
    private readonly ComboBox CB_BagItem = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly NumericUpDown NUD_BagCount = new() { Minimum = 1, Maximum = 99, Value = 1 };
    private readonly NumericUpDown NUD_Money = new() { Minimum = 0, Maximum = SW97Save.MaxMoney };
    private readonly CheckBox[] CHK_Badges = new CheckBox[16];
    private readonly Label L_Dex = new() { AutoSize = false };
    private readonly Label L_Bag = new() { AutoSize = false };

    public SAV_SpaceWorldMore(SW97Save save)
    {
        Save = save;
        Text = "Space World '97: box, bag, Pokedex (untested)"; // PKHaX: not yet tried on a real save
        FormBorderStyle = FormBorderStyle.FixedDialog;
        MaximizeBox = false;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterParent;
        ClientSize = new Size(760, 520);
        BuildBox();
        BuildBag();
        BuildDex();
        var close = new Button { Text = "Close", DialogResult = DialogResult.OK };
        close.SetBounds(664, 482, 84, 30);
        Controls.Add(close);
        AcceptButton = close;
        RefreshAll();
    }

    private static List<ComboItem> SpeciesItems()
    {
        var list = new List<ComboItem>();
        for (int i = 1; i <= SW97Data.MaxSpeciesID; i++)
        {
            var flags = SW97Legality.WarningFlags(i);
            list.Add(new ComboItem($"{i:000} {SW97Data.GetSpeciesName(i)}" + (flags.Count == 0 ? string.Empty : " [" + string.Join(" ", flags.Select(f => f[..2])) + "]"), i));
        }
        return list;
    }

    private List<ComboItem> ItemItems(bool workingOnly)
    {
        var list = new List<ComboItem>();
        if (!workingOnly)
            list.Add(new ComboItem("00 (none)", 0));
        for (int i = 1; i <= 0xFF; i++)
        {
            if (workingOnly && !SW97Items.HasWorkingEffect(i))
                continue;
            list.Add(new ComboItem($"{i:X2} {SW97Items.GetName(i, Save.IsEnglish)}", i));
        }
        return list;
    }

    private void BuildBox()
    {
        var gb = new GroupBox { Text = "Box" };
        gb.SetBounds(8, 8, 370, 466);
        Controls.Add(gb);
        LB_Box.SetBounds(10, 20, 350, 250);
        LB_Box.SelectedIndexChanged += (_, _) => LoadBoxSlot();
        gb.Controls.Add(LB_Box);

        CB_BoxSpecies.SetBounds(10, 278, 230, 22);
        CB_BoxSpecies.DisplayMember = nameof(ComboItem.Text);
        CB_BoxSpecies.ValueMember = nameof(ComboItem.Value);
        CB_BoxSpecies.DataSource = SpeciesItems();
        gb.Controls.Add(CB_BoxSpecies);
        NUD_BoxLevel.SetBounds(250, 278, 60, 22);
        gb.Controls.Add(NUD_BoxLevel);

        CB_BoxItem.SetBounds(10, 306, 230, 22);
        CB_BoxItem.DisplayMember = nameof(ComboItem.Text);
        CB_BoxItem.ValueMember = nameof(ComboItem.Value);
        CB_BoxItem.DataSource = ItemItems(false);
        gb.Controls.Add(CB_BoxItem);

        var add = new Button { Text = "Add to box" };
        add.SetBounds(10, 336, 110, 26);
        add.Click += (_, _) => AddBoxMon();
        gb.Controls.Add(add);

        var store = new Button { Text = "Apply to selected" };
        store.SetBounds(126, 336, 120, 26);
        store.Click += (_, _) => StoreBoxSlot(false);
        gb.Controls.Add(store);

        var shiny = new Button { Text = "Max DVs (shiny)" };
        shiny.SetBounds(252, 336, 108, 26);
        shiny.Click += (_, _) => StoreBoxSlot(true);
        gb.Controls.Add(shiny);

        L_Box.SetBounds(10, 368, 350, 90);
        gb.Controls.Add(L_Box);
    }

    private void BuildBag()
    {
        var gb = new GroupBox { Text = "Bag, money, badges" };
        gb.SetBounds(386, 8, 366, 330);
        Controls.Add(gb);
        LB_Bag.SetBounds(10, 20, 346, 130);
        gb.Controls.Add(LB_Bag);
        CB_BagItem.SetBounds(10, 156, 230, 22);
        CB_BagItem.DisplayMember = nameof(ComboItem.Text);
        CB_BagItem.ValueMember = nameof(ComboItem.Value);
        CB_BagItem.DataSource = ItemItems(true);
        gb.Controls.Add(CB_BagItem);
        NUD_BagCount.SetBounds(246, 156, 50, 22);
        gb.Controls.Add(NUD_BagCount);
        var add = new Button { Text = "Add" };
        add.SetBounds(302, 154, 54, 26);
        add.Click += (_, _) => AddBagItem();
        gb.Controls.Add(add);
        L_Bag.SetBounds(10, 184, 346, 34);
        gb.Controls.Add(L_Bag);

        var lm = new Label { Text = "Money", AutoSize = true };
        lm.Location = new Point(10, 226);
        gb.Controls.Add(lm);
        NUD_Money.SetBounds(70, 222, 100, 22);
        NUD_Money.ValueChanged += (_, _) => { if (!Loading) Save.Money = (int)NUD_Money.Value; };
        gb.Controls.Add(NUD_Money);

        for (int i = 0; i < CHK_Badges.Length; i++)
        {
            int bit = i;
            var c = new CheckBox { Text = (i < 8 ? "J" : "K") + ((i % 8) + 1), AutoSize = true };
            c.Location = new Point(10 + ((i % 8) * 43), 254 + ((i / 8) * 24));
            c.CheckedChanged += (_, _) => SetBadge(bit, c.Checked);
            CHK_Badges[i] = c;
            gb.Controls.Add(c);
        }
    }

    private void BuildDex()
    {
        var gb = new GroupBox { Text = "Pokedex" };
        gb.SetBounds(386, 344, 366, 130);
        Controls.Add(gb);
        L_Dex.SetBounds(10, 20, 346, 36);
        gb.Controls.Add(L_Dex);
        var reg = new Button { Text = "Register party + box" };
        reg.SetBounds(10, 60, 150, 26);
        reg.Click += (_, _) => { Save.RegisterOwned(); RefreshDex(); };
        gb.Controls.Add(reg);
        var seen = new Button { Text = "Fill seen" };
        seen.SetBounds(166, 60, 90, 26);
        seen.Click += (_, _) => { Save.FillPokedex(false, false); RefreshDex(); };
        gb.Controls.Add(seen);
        var caught = new Button { Text = "Fill caught" };
        caught.SetBounds(262, 60, 94, 26);
        caught.Click += (_, _) => { Save.FillPokedex(true, false); RefreshDex(); };
        gb.Controls.Add(caught);
    }

    private void RefreshAll()
    {
        Loading = true;
        RefreshBox();
        RefreshBag();
        NUD_Money.Value = Math.Clamp(Save.Money, 0, SW97Save.MaxMoney);
        for (int i = 0; i < 16; i++)
            CHK_Badges[i].Checked = ((i < 8 ? Save.JohtoBadges : Save.KantoBadges) & (1 << (i % 8))) != 0;
        RefreshDex();
        Loading = false;
    }

    private void SetBadge(int index, bool value)
    {
        if (Loading)
            return;
        int mask = 1 << (index % 8);
        if (index < 8)
            Save.JohtoBadges = value ? Save.JohtoBadges | mask : Save.JohtoBadges & ~mask;
        else
            Save.KantoBadges = value ? Save.KantoBadges | mask : Save.KantoBadges & ~mask;
    }

    private void RefreshBox()
    {
        LB_Box.BeginUpdate();
        LB_Box.Items.Clear();
        if (Save.IsBoxReadable)
        {
            for (int i = 0; i < Save.BoxCount; i++)
            {
                var m = Save.GetBoxMon(i);
                LB_Box.Items.Add($"{i + 1:00}. {SW97Data.GetSpeciesName(m.Species)} L{m.Level}" + (m.IsShiny ? " (shiny)" : string.Empty));
            }
        }
        LB_Box.EndUpdate();
        L_Box.Text = Save.BoxNote + Environment.NewLine + (Save.IsBoxEditable ? $"{Save.BoxCount}/{SW97Save.BoxCapacity} used." : "Read-only.");
    }

    private void LoadBoxSlot()
    {
        int i = LB_Box.SelectedIndex;
        if (i < 0 || !Save.IsBoxReadable || i >= Save.BoxCount)
            return;
        var m = Save.GetBoxMon(i);
        CB_BoxSpecies.SelectedValue = m.Species;
        NUD_BoxLevel.Value = Math.Clamp(m.Level, 1, 100);
        CB_BoxItem.SelectedValue = m.HeldItem;
    }

    private void StoreBoxSlot(bool maxDvs)
    {
        int i = LB_Box.SelectedIndex;
        if (i < 0 || !Save.IsBoxEditable || i >= Save.BoxCount)
            return;
        var m = Save.GetBoxMon(i);
        m.Species = (int)(CB_BoxSpecies.SelectedValue ?? m.Species);
        m.Level = (int)NUD_BoxLevel.Value;
        m.HeldItem = (int)(CB_BoxItem.SelectedValue ?? m.HeldItem);
        if (maxDvs)
            m.DVs = 0xFFFF;
        Save.SyncBoxSpeciesList();
        Save.SetCaught(m.Species, true);
        RefreshBox();
        RefreshDex();
        LB_Box.SelectedIndex = i;
    }

    private void AddBoxMon()
    {
        int species = (int)(CB_BoxSpecies.SelectedValue ?? 1);
        if (SW97Legality.IsBlockedSpecies(species))
        {
            WinFormsUtil.Alert("That species is never safe to own; nothing was changed.");
            return;
        }
        if (!Save.TryAddBoxMon(species, (int)NUD_BoxLevel.Value, out var why))
        {
            WinFormsUtil.Alert(why);
            return;
        }
        var m = Save.GetBoxMon(Save.BoxCount - 1);
        m.HeldItem = (int)(CB_BoxItem.SelectedValue ?? 0);
        Save.SetCaught(species, true);
        RefreshBox();
        RefreshDex();
    }

    private void RefreshBag()
    {
        LB_Bag.BeginUpdate();
        LB_Bag.Items.Clear();
        foreach (var (item, count) in Save.GetBagItems())
            LB_Bag.Items.Add($"{SW97Items.GetName(item, Save.IsEnglish)} x{count}");
        foreach (var key in Save.GetKeyItems())
            LB_Bag.Items.Add($"{SW97Items.GetName(key, Save.IsEnglish)} (key item)");
        LB_Bag.EndUpdate();
        L_Bag.Text = Save.HasBag ? "Only items with a working effect are offered. Adding never replaces an item." : "No bag found in this file.";
    }

    private void AddBagItem()
    {
        int item = (int)(CB_BagItem.SelectedValue ?? 0);
        if (item == 0)
            return;
        bool ok;
        string why;
        if (SW97Items.IsKeyItem(item))
            ok = Save.TryAddKeyItem(item, out why);
        else
            ok = Save.TryAddBagItem(item, (int)NUD_BagCount.Value, out why);
        if (!ok)
            WinFormsUtil.Alert(why);
        RefreshBag();
    }

    private void RefreshDex()
    {
        if (!Save.HasPokedex)
        {
            L_Dex.Text = "No Pokedex found in this file.";
            return;
        }
        int seen = 0, caught = 0;
        for (int s = 1; s <= SW97Data.MaxSpeciesID; s++)
        {
            if (Save.GetSeen(s))
                seen++;
            if (Save.GetCaught(s))
                caught++;
        }
        L_Dex.Text = $"Seen {seen}, caught {caught} of {SW97Data.MaxSpeciesID}. Adding a Pokemon marks it seen and caught.";
    }
}
