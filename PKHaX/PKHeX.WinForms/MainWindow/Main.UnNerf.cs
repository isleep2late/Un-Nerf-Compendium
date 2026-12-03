using System;
using System.Windows.Forms;
using PKHeX.Core;

namespace PKHeX.WinForms;

public partial class Main
{
    private readonly ToolStripMenuItem Menu_UnNerf = new("Un-Nerf rules and flags...") { Name = "Menu_UnNerf", Enabled = false };

    private void AddUnNerfMenu()
    {
        Menu_Tools.DropDownItems.Add(Menu_UnNerf);
        Menu_UnNerf.Click += ClickUnNerf;
        Menu_Tools.DropDownOpening += (_, _) => Menu_UnNerf.Enabled = UnNerfSession.Bound is not null;
    }

    private static void BindUnNerf(SaveFile sav) => UnNerfSession.Bind(sav);

    private void AskUnNerfOnce()
    {
        if (UnNerfSession.State is not { Asking: true } state)
            return;
        var answer = WinFormsUtil.Prompt(MessageBoxButtons.YesNo, state.Question(), state.Why());
        var after = answer == DialogResult.Yes ? UnNerfSession.Accept() : UnNerfSession.Decline();
        if (after is not null)
            RefreshAfterUnNerf();
    }

    private void ClickUnNerf(object? sender, EventArgs e)
    {
        if (UnNerfSession.Bound is null)
            return;
        using var form = new SAV_UnNerf();
        form.ShowDialog(this);
        if (form.Changed)
            RefreshAfterUnNerf();
    }

    private void RefreshAfterUnNerf()
    {
        var pk = PKME_Tabs.CurrentPKM;
        PKME_Tabs.PopulateFields(pk, false);
        C_SAV.ReloadSlots();
    }
}
