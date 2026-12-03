using System;
using System.Drawing;
using System.Windows.Forms;
using PKHaX.Hacks.UnNerf;
using PKHeX.Core;

namespace PKHeX.WinForms;

public sealed class SAV_UnNerf : Form
{
    private readonly Label Heading = new() { AutoSize = false, Font = new Font(DefaultFont, FontStyle.Bold) };
    private readonly Label Rules = new() { AutoSize = false };
    private readonly Label Why = new() { AutoSize = false };
    private readonly Label Question = new() { AutoSize = false, ForeColor = Color.DarkRed };
    private readonly Button Yes = new() { Text = "Yes, turn on" };
    private readonly Button No = new() { Text = "No, keep retail" };
    private readonly CheckBox Level255 = new() { Text = "Level 255", AutoSize = true };
    private readonly CheckBox EvTotal = new() { Text = "EV total lifted", AutoSize = true };
    private readonly CheckBox EventsBox = new() { Text = "Un-Nerf events", AutoSize = true };
    private readonly Button Auto = new() { Text = "Back to automatic" };
    private readonly Label Note = new() { AutoSize = false, ForeColor = SystemColors.GrayText };
    private readonly ListView Flags = new() { View = View.Details, FullRowSelect = true, MultiSelect = false, HideSelection = false };
    private readonly NumericUpDown Value = new() { Minimum = 0, Maximum = int.MaxValue };
    private readonly Button Set = new() { Text = "Set value" };
    private readonly Button Toggle = new() { Text = "Set / clear" };
    private readonly Label Status = new() { AutoSize = false };
    private bool Loading;

    public bool Changed { get; private set; }

    public SAV_UnNerf()
    {
        Text = "Un-Nerf rules and flags";
        StartPosition = FormStartPosition.CenterParent;
        MinimizeBox = false;
        ClientSize = new Size(760, 600);
        MinimumSize = new Size(560, 460);

        Heading.SetBounds(12, 10, 736, 20);
        Rules.SetBounds(12, 34, 736, 20);
        Why.SetBounds(12, 56, 736, 34);
        Question.SetBounds(12, 92, 520, 48);
        Yes.SetBounds(540, 96, 100, 26);
        No.SetBounds(648, 96, 100, 26);
        Level255.Location = new Point(12, 148);
        EvTotal.Location = new Point(130, 148);
        EventsBox.Location = new Point(270, 148);
        Auto.SetBounds(620, 144, 128, 26);
        Note.SetBounds(12, 176, 736, 46);
        Flags.SetBounds(12, 226, 736, 300);
        Value.SetBounds(12, 536, 140, 24);
        Set.SetBounds(160, 534, 100, 26);
        Toggle.SetBounds(268, 534, 100, 26);
        Status.SetBounds(12, 568, 736, 24);

        Flags.Columns.Add("Name", 300);
        Flags.Columns.Add("Value", 70);
        Flags.Columns.Add("Where", 360);

        foreach (var c in new Control[] { Flags, Heading, Rules, Why, Note, Status })
            c.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right;
        Flags.Anchor |= AnchorStyles.Bottom;
        foreach (var c in new Control[] { Value, Set, Toggle })
            c.Anchor = AnchorStyles.Bottom | AnchorStyles.Left;
        Status.Anchor = AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right;
        foreach (var c in new Control[] { Yes, No, Auto })
            c.Anchor = AnchorStyles.Top | AnchorStyles.Right;

        Controls.AddRange([Heading, Rules, Why, Question, Yes, No, Level255, EvTotal, EventsBox, Auto, Note, Flags, Value, Set, Toggle, Status]);

        Note.Text = UnNerfSession.SwitchNote;
        Level255.CheckedChanged += (_, _) => SwitchChanged();
        EvTotal.CheckedChanged += (_, _) => SwitchChanged();
        EventsBox.CheckedChanged += (_, _) => SwitchChanged();
        Auto.Click += (_, _) => Apply(UnNerfSession.Automatic());
        Yes.Click += (_, _) => Apply(UnNerfSession.Accept());
        No.Click += (_, _) => Apply(UnNerfSession.Decline());
        Flags.SelectedIndexChanged += (_, _) => SelectRow();
        Flags.DoubleClick += (_, _) => ToggleRow();
        Set.Click += (_, _) => WriteRow();
        Toggle.Click += (_, _) => ToggleRow();

        Apply(UnNerfSession.State ?? UnNerfSession.Refresh(), false);
    }

    private void Apply(UnNerfSaveRulesState? state, bool changed = true)
    {
        if (changed)
            Changed = true;
        Loading = true;
        var sav = UnNerfSession.Bound;
        Heading.Text = UnNerfSession.Heading(sav);
        var on = state is not null;
        Level255.Enabled = EvTotal.Enabled = EventsBox.Enabled = Auto.Enabled = on;
        if (state is null)
        {
            Rules.Text = Why.Text = Question.Text = "";
            Yes.Visible = No.Visible = false;
            Level255.Checked = EvTotal.Checked = EventsBox.Checked = false;
        }
        else
        {
            Rules.Text = state.Describe();
            Why.Text = state.Why();
            Question.Text = state.Question();
            Yes.Visible = No.Visible = state.Asking;
            Level255.Checked = state.Rules.Level255;
            EvTotal.Checked = state.Rules.EvTotalLifted;
            EvTotal.Enabled = sav is { Generation: >= 3 };
            EventsBox.Checked = state.Rules.Events;
        }
        Loading = false;
        FillFlags();
    }

    private void SwitchChanged()
    {
        if (Loading || UnNerfSession.Bound is null)
            return;
        Apply(UnNerfSession.SetManual(Level255.Checked, EvTotal.Checked, EventsBox.Checked));
    }

    private void FillFlags()
    {
        var selected = Flags.SelectedItems.Count > 0 ? Flags.SelectedItems[0].Tag as UnNerfFlagRow : null;
        Flags.BeginUpdate();
        Flags.Items.Clear();
        Flags.Groups.Clear();
        var count = 0;
        foreach (var group in UnNerfSession.Groups())
        {
            var g = new ListViewGroup(group.Key, group.Key);
            Flags.Groups.Add(g);
            foreach (var row in group)
            {
                var name = row.Label is { Length: > 0 } label ? $"{row.Name} ({label})" : row.Name;
                var item = new ListViewItem([name, UnNerfSession.ValueText(row), UnNerfSession.Detail(row)], g) { Tag = row };
                Flags.Items.Add(item);
                if (ReferenceEquals(row, selected))
                    item.Selected = true;
                count++;
            }
        }
        Flags.EndUpdate();
        var shown = UnNerfSession.State?.Rules.Events == true;
        Status.Text = UnNerfSession.Bound is null
            ? "No save is open."
            : count == 0
                ? "The Un-Nerf blocks write no flags or counters this save's game keeps."
                : shown
                    ? $"{count} Un-Nerf flags and counters for this save. Rows marked unverified come from the patch sources and have not been read back from a real game."
                    : $"{count} Un-Nerf flags and counters for this save (Un-Nerf events is off; the rows can still be read and set).";
        SelectRow();
    }

    private UnNerfFlagRow? Current => Flags.SelectedItems.Count > 0 ? Flags.SelectedItems[0].Tag as UnNerfFlagRow : null;

    private void SelectRow()
    {
        var row = Current;
        var sav = UnNerfSession.Bound;
        var ok = row is not null && sav is not null && UnNerfFlagAccess.Unavailable(sav, row) is null;
        Set.Enabled = Value.Enabled = ok && !row!.IsFlag;
        Toggle.Enabled = ok && row!.IsFlag;
        if (!ok)
            return;
        var max = UnNerfFlagAccess.MaxOf(row!);
        Value.Maximum = Math.Min(max, int.MaxValue);
        var v = UnNerfFlagAccess.Value(sav!, row!) ?? 0;
        Value.Value = Math.Clamp(v, 0, (long)Value.Maximum);
    }

    private void ToggleRow()
    {
        if (Current is not { IsFlag: true } row || UnNerfSession.Bound is not { } sav)
            return;
        var now = UnNerfFlagAccess.Value(sav, row) is > 0;
        Write(row, now ? 0 : 1);
    }

    private void WriteRow()
    {
        if (Current is not { IsFlag: false } row)
            return;
        Write(row, (long)Value.Value);
    }

    private void Write(UnNerfFlagRow row, long value)
    {
        if (!UnNerfSession.Write(row, value, out var why))
        {
            Status.Text = why ?? "Not written.";
            return;
        }
        Changed = true;
        Apply(UnNerfSession.State, true);
        Status.Text = $"{row.Name} written. Save the file to keep it.";
    }
}
