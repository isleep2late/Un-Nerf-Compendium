using System;
using System.Collections.Generic;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;
using PKHeX.Core;

namespace PKHeX.WinForms;

/// PKHaX: shiny helpers (port of is2l v1.0.4): Shiny start (Cute Charm), Shiny Charm, Charm Power, Shiny egg next, Wormhole shiny and the Make-shiny picker.
/// Every helper edits a copy of the save; Save copies the changes back, Cancel drops them, and Undo last puts the copy back as it was before the last helper.
public sealed class SAV_ShinyHelpers : Form
{
    private readonly SaveFile Origin;
    private SaveFile SAV;
    private SaveFile? BeforeLast;
    private readonly List<string> Done = [];

    private readonly TabControl Tabs = new();
    private readonly TextBox TB_Log = new();
    private readonly Button B_Undo = new() { Text = "Undo last" };
    private readonly Button B_Save = new() { Text = "Save" };
    private readonly Button B_Cancel = new() { Text = "Cancel" };

    private readonly ComboBox CB_Group = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly ComboBox CB_LeadSpecies = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly TextBox TB_TID = new();
    private readonly CheckBox CHK_AllGroups = new() { Text = "Show the female-lead groups too", AutoSize = true };

    private readonly ComboBox CB_PowerChoice = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly CheckBox CHK_Landed = new() { Text = "I saved inside the wormhole world, after landing", AutoSize = true };
    private uint? PredictedPid;
    private uint? PredictedEc;

    private readonly ListBox LB_Slots = new() { SelectionMode = SelectionMode.MultiExtended };
    private readonly ComboBox CB_ShinyType = new() { DropDownStyle = ComboBoxStyle.DropDownList };
    private readonly CheckBox CHK_AllowIllegal = new() { Text = "Allow not legal (hack)", AutoSize = true };

    public SAV_ShinyHelpers(SaveFile sav)
    {
        Origin = sav;
        SAV = sav.Clone();
        BuildLayout();
        BuildTabs();
        Log("Shiny helpers for " + GameInfo.GetVersionName(SAV.Version) + ". Changes are made on a copy until you press Save.");
    }

    private void BuildLayout()
    {
        Text = "Shiny helpers (untested)"; // PKHaX: not yet tried on a real save
        FormBorderStyle = FormBorderStyle.Sizable;
        MinimizeBox = false;
        StartPosition = FormStartPosition.CenterParent;
        ClientSize = new Size(720, 560);

        Tabs.SetBounds(8, 8, 704, 360);
        Tabs.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right | AnchorStyles.Bottom;
        Controls.Add(Tabs);

        TB_Log.Multiline = true;
        TB_Log.ReadOnly = true;
        TB_Log.ScrollBars = ScrollBars.Vertical;
        TB_Log.SetBounds(8, 374, 704, 140);
        TB_Log.Anchor = AnchorStyles.Left | AnchorStyles.Right | AnchorStyles.Bottom;
        Controls.Add(TB_Log);

        B_Undo.SetBounds(8, 522, 100, 30);
        B_Undo.Anchor = AnchorStyles.Left | AnchorStyles.Bottom;
        B_Undo.Enabled = false;
        B_Undo.Click += (_, _) => UndoLast();
        Controls.Add(B_Undo);

        B_Save.SetBounds(520, 522, 92, 30);
        B_Save.Anchor = AnchorStyles.Right | AnchorStyles.Bottom;
        B_Save.Click += (_, _) => SaveAndClose();
        Controls.Add(B_Save);

        B_Cancel.SetBounds(620, 522, 92, 30);
        B_Cancel.Anchor = AnchorStyles.Right | AnchorStyles.Bottom;
        B_Cancel.Click += (_, _) => { DialogResult = DialogResult.Cancel; Close(); };
        Controls.Add(B_Cancel);
        CancelButton = B_Cancel;
    }

    private void Log(string text)
    {
        TB_Log.AppendText(text + Environment.NewLine + Environment.NewLine);
    }

    private static Label Caption(string text, int y, int height = 48)
    {
        var l = new Label { Text = text, AutoSize = false };
        l.SetBounds(8, y, 680, height);
        return l;
    }

    private static Button Action(string text, int x, int y, int width = 200)
    {
        var b = new Button { Text = text };
        b.SetBounds(x, y, width, 28);
        return b;
    }

    private static TabPage Page(string title) => new(title) { AutoScroll = true };

    private void BuildTabs()
    {
        Tabs.TabPages.Clear();
        if (SAV is SAV4)
            Tabs.TabPages.Add(BuildCuteCharm());
        if (ShinyCharmHelper.IsCharmGame(SAV))
            Tabs.TabPages.Add(BuildCharm());
        if (SAV is SAV5B2W2)
            Tabs.TabPages.Add(BuildPower());
        if (SAV is SAV7)
            Tabs.TabPages.Add(BuildEggSeed());
        if (SAV is SAV7USUM)
            Tabs.TabPages.Add(BuildWormhole());
        if (SAV.HasParty || SAV.HasBox)
            Tabs.TabPages.Add(BuildPicker());
        if (Tabs.TabPages.Count == 0)
        {
            var none = Page("None");
            none.Controls.Add(Caption("No shiny helper applies to this save.", 12));
            Tabs.TabPages.Add(none);
        }
    }

    private bool Confirm(ShinyHelperPlan plan)
    {
        if (!plan.Ok)
        {
            WinFormsUtil.Alert(plan.Sentence);
            Log(plan.Sentence);
            return false;
        }
        return WinFormsUtil.Prompt(MessageBoxButtons.YesNo, plan.ConfirmText()) == DialogResult.Yes;
    }

    private void Run(Func<SaveFile, ShinyHelperPlan> plan, Func<SaveFile, ShinyHelperPlan, ShinyHelperResult> apply)
    {
        ShinyHelperPlan p;
        try
        {
            p = plan(SAV);
        }
        catch (Exception ex)
        {
            WinFormsUtil.Error("The helper could not look at this save; nothing was changed.", ex);
            return;
        }
        if (!Confirm(p))
            return;
        var before = SAV.Clone();
        ShinyHelperResult r;
        try
        {
            r = apply(SAV, p);
        }
        catch (Exception ex)
        {
            SAV = before;
            WinFormsUtil.Error("The helper failed; the copy was put back, so nothing was changed.", ex);
            return;
        }
        if (!r.Ok)
        {
            SAV = before;
            WinFormsUtil.Alert(r.Sentence);
            Log(r.Sentence);
            return;
        }
        BeforeLast = before;
        B_Undo.Enabled = true;
        Done.Add(r.Sentence);
        Log(r.Text());
        RefreshPicker();
    }

    private void UndoLast()
    {
        if (BeforeLast is null)
            return;
        SAV = BeforeLast;
        BeforeLast = null;
        B_Undo.Enabled = false;
        if (Done.Count != 0)
            Done.RemoveAt(Done.Count - 1);
        Log("Undone: the copy is back to how it was before the last helper.");
        RefreshPicker();
    }

    private void SaveAndClose()
    {
        if (Done.Count != 0)
        {
            Origin.CopyChangesFrom(SAV);
            Origin.State.Edited = true;
            DialogResult = DialogResult.OK;
        }
        else
        {
            DialogResult = DialogResult.Cancel;
        }
        Close();
    }

    private TabPage BuildCuteCharm()
    {
        var page = Page("Shiny start (Cute Charm)");
        page.Controls.Add(Caption("Sets a Trainer ID / Secret ID pair that lines up with Cute Charm, and adds a Cute Charm Pokemon of the right gender to your party (first place) or, when the party is full, to the first free PC slot. Nothing is replaced. With it leading, about 1 in 5 wild Pokemon of the chosen kind are shiny.", 8, 60));

        var lg = new Label { Text = "Which wild Pokemon turn shiny", AutoSize = true };
        lg.Location = new Point(8, 74);
        page.Controls.Add(lg);
        CB_Group.SetBounds(8, 94, 680, 24);
        page.Controls.Add(CB_Group);
        CHK_AllGroups.Location = new Point(8, 122);
        CHK_AllGroups.CheckedChanged += (_, _) => FillGroups();
        page.Controls.Add(CHK_AllGroups);
        FillGroups();

        var lt = new Label { Text = "Trainer ID (kept unless you type another)", AutoSize = true };
        lt.Location = new Point(8, 152);
        page.Controls.Add(lt);
        TB_TID.SetBounds(270, 148, 80, 22);
        TB_TID.Text = SAV.TID16.ToString();
        page.Controls.Add(TB_TID);

        var ll = new Label { Text = "Cute Charm Pokemon", AutoSize = true };
        ll.Location = new Point(8, 182);
        page.Controls.Add(ll);
        CB_LeadSpecies.SetBounds(270, 178, 200, 24);
        CB_LeadSpecies.DisplayMember = nameof(ComboItem.Text);
        CB_LeadSpecies.ValueMember = nameof(ComboItem.Value);
        CB_LeadSpecies.DataSource = CuteCharmStart4.LeadSpecies.Take(5).Select(s => new ComboItem(GameInfo.Strings.Species[s], s)).ToList();
        page.Controls.Add(CB_LeadSpecies);

        var current = CuteCharmStart4.Matching(SAV.TID16, SAV.SID16);
        page.Controls.Add(Caption(current is null
            ? "Your IDs now are not in any Cute Charm group."
            : "Your IDs are already in group " + current.Key + ".", 210, 22));

        var go = Action("Shiny start", 8, 240);
        go.Click += (_, _) =>
        {
            if (CB_Group.SelectedItem is not CuteCharmGroup g)
                return;
            ushort? tid = null;
            if (TB_TID.Text.Trim().Length != 0)
            {
                if (!ushort.TryParse(TB_TID.Text.Trim(), out var t))
                {
                    WinFormsUtil.Alert("The Trainer ID must be a number from 0 to 65535; nothing was changed.");
                    return;
                }
                tid = t;
            }
            var lead = (ushort)(int)(CB_LeadSpecies.SelectedValue ?? (int)Species.Jigglypuff);
            Run(s => CuteCharmStart4.Plan(s, g, tid, lead), CuteCharmStart4.Apply);
        };
        page.Controls.Add(go);
        return page;
    }

    private void FillGroups()
    {
        var groups = CHK_AllGroups.Checked
            ? CuteCharmStart4.All.ToList()
            : CuteCharmStart4.All.Where(g => g.MaleLead && g.Key != "M3").ToList();
        var def = CuteCharmStart4.Default;
        groups.Remove(def);
        groups.Insert(0, def);
        CB_Group.DataSource = groups;
    }

    private TabPage BuildCharm()
    {
        var page = Page("Shiny Charm");
        page.Controls.Add(Caption(ShinyCharmHelper.CharmCaption, 8, 60));
        page.Controls.Add(Caption(ShinyHelperOdds.CharmOddsLine(SAV), 74, 48));
        var state = ShinyCharmHelper.CharmRefusal(SAV);
        if (state is not null)
            page.Controls.Add(Caption(state, 126, 36));
        var go = Action("Add the Shiny Charm", 8, 166);
        go.Click += (_, _) => Run(ShinyCharmHelper.PlanCharm, ShinyCharmHelper.ApplyCharm);
        page.Controls.Add(go);
        return page;
    }

    private TabPage BuildPower()
    {
        var page = Page("Charm Power");
        page.Controls.Add(Caption(ShinyCharmHelper.PowerCaption, 8, 48));
        var choices = new List<ComboItem> { new("Charm Power +++ (3 minutes, needs both Entralink levels at 49)", (int)CharmPowerChoice.Plus3) };
        if (SAV.Version == GameVersion.B2)
            choices.Add(new ComboItem("Charm Power S (10 minutes, needs Black level 100)", (int)CharmPowerChoice.S));
        CB_PowerChoice.DisplayMember = nameof(ComboItem.Text);
        CB_PowerChoice.ValueMember = nameof(ComboItem.Value);
        CB_PowerChoice.DataSource = choices;
        CB_PowerChoice.SetBounds(8, 62, 480, 24);
        page.Controls.Add(CB_PowerChoice);
        var go = Action("Make Charm Power ready", 8, 96);
        go.Click += (_, _) =>
        {
            var choice = (CharmPowerChoice)(int)(CB_PowerChoice.SelectedValue ?? 0);
            Run(s => ShinyCharmHelper.PlanPower(s, choice), ShinyCharmHelper.ApplyPower);
        };
        page.Controls.Add(go);
        return page;
    }

    private TabPage BuildEggSeed()
    {
        var page = Page("Shiny egg next");
        page.Controls.Add(Caption(Gen7EggSeedHelper.Caption, 8, 40));
        page.Controls.Add(Caption(ShinyHelperText.Unconfirmed, 50, 36));
        var go = Action("Set up a shiny egg", 8, 92);
        go.Click += (_, _) =>
        {
            Run(s => Gen7EggSeedHelper.Plan(s), (s, p) =>
            {
                var r = Gen7EggSeedHelper.Apply(s, p);
                if (r.Ok && p.Detail is EggSeedDetail d)
                {
                    PredictedPid = d.Find.Picks.Pid;
                    PredictedEc = d.Find.Picks.Ec;
                }
                return r;
            });
        };
        page.Controls.Add(go);

        page.Controls.Add(Caption("After accepting the egg in the game and saving, open the save here again and check it. Type the predicted PID and EC (hex) if this window was closed in between.", 130, 36));
        var pid = new TextBox();
        pid.SetBounds(8, 170, 100, 22);
        var ec = new TextBox();
        ec.SetBounds(116, 170, 100, 22);
        page.Controls.Add(pid);
        page.Controls.Add(ec);
        var check = Action("Check my egg", 224, 168, 140);
        check.Click += (_, _) =>
        {
            uint p = PredictedPid ?? 0;
            uint e = PredictedEc ?? 0;
            if (pid.Text.Length != 0 && !uint.TryParse(pid.Text, System.Globalization.NumberStyles.HexNumber, null, out p))
                return;
            if (ec.Text.Length != 0 && !uint.TryParse(ec.Text, System.Globalization.NumberStyles.HexNumber, null, out e))
                return;
            var r = Gen7EggSeedHelper.Check(SAV, p, e);
            Log(r.Sentence);
            WinFormsUtil.Alert(r.Sentence);
        };
        page.Controls.Add(check);
        return page;
    }

    private TabPage BuildWormhole()
    {
        var page = Page("Wormhole shiny");
        page.Controls.Add(Caption(WormholeShinyHelper.Caption, 8, 40));
        page.Controls.Add(Caption(ShinyHelperText.Unconfirmed, 50, 36));
        CHK_Landed.Location = new Point(8, 92);
        page.Controls.Add(CHK_Landed);
        var go = Action("Mark the wormhole Pokemon shiny", 8, 120, 260);
        go.Click += (_, _) => Run(s => WormholeShinyHelper.Plan(s, CHK_Landed.Checked), WormholeShinyHelper.Apply);
        page.Controls.Add(go);
        return page;
    }

    private TabPage BuildPicker()
    {
        var page = Page("Make shiny");
        page.Controls.Add(Caption("Pick party or PC Pokemon to make shiny. PKHaX first tries a new personality value, then rebuilds it from its own encounter; if neither is legal, the game never lets it be shiny and nothing is changed unless you allow a hack.", 8, 48));
        LB_Slots.SetBounds(8, 60, 420, 260);
        page.Controls.Add(LB_Slots);
        var types = new List<ComboItem>
        {
            new("Any shiny", (int)Shiny.Always),
            new("Star", (int)Shiny.AlwaysStar),
            new("Square", (int)Shiny.AlwaysSquare),
        };
        CB_ShinyType.DisplayMember = nameof(ComboItem.Text);
        CB_ShinyType.ValueMember = nameof(ComboItem.Value);
        CB_ShinyType.DataSource = types;
        CB_ShinyType.SetBounds(440, 60, 200, 24);
        page.Controls.Add(CB_ShinyType);
        CHK_AllowIllegal.Location = new Point(440, 92);
        page.Controls.Add(CHK_AllowIllegal);
        var go = Action("Make shiny", 440, 120);
        go.Click += (_, _) => MakeShiny();
        page.Controls.Add(go);
        RefreshPicker();
        return page;
    }

    private void RefreshPicker()
    {
        LB_Slots.BeginUpdate();
        LB_Slots.Items.Clear();
        foreach (var slot in ShinyPicker.Slots(SAV))
            LB_Slots.Items.Add(slot);
        LB_Slots.EndUpdate();
    }

    private void MakeShiny()
    {
        var picked = LB_Slots.SelectedItems.OfType<ShinyPickerSlot>().ToList();
        if (picked.Count == 0)
            return;
        var type = (Shiny)(int)(CB_ShinyType.SelectedValue ?? (int)Shiny.Always);
        if (SAV.Generation < 6 && type == Shiny.AlwaysSquare)
            type = Shiny.Always;
        var before = SAV.Clone();
        var lines = new List<string>();
        int made = 0;
        foreach (var slot in picked)
        {
            var outcome = ShinyPicker.Make(SAV, slot.Entity, type, CHK_AllowIllegal.Checked);
            if (!outcome.Ok || outcome.Result is null)
            {
                lines.Add(slot.Where + ": " + outcome.Sentence);
                continue;
            }
            var r = ShinyPicker.Write(SAV, slot, outcome.Result);
            lines.Add(slot.Where + ": " + (r.Ok ? outcome.Sentence : r.Sentence));
            if (r.Ok)
                made++;
        }
        if (made != 0)
        {
            BeforeLast = before;
            B_Undo.Enabled = true;
            Done.Add("Made " + made + " shiny.");
        }
        Log(string.Join(Environment.NewLine, lines));
        RefreshPicker();
    }
}
