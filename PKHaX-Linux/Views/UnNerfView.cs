using System;
using System.Globalization;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Layout;
using Avalonia.Media;
using PKHaX.Hacks.UnNerf;
using PKHaX.Linux.Session;
using PKHeX.Core;

namespace PKHaX.Linux.Views;

public sealed class UnNerfView : UserControl
{
	private readonly LinuxSaveSession session;
	private readonly Action changed;
	private readonly TextBlock heading = new() { Foreground = DropPanel.Ink, FontWeight = FontWeight.Bold, TextWrapping = TextWrapping.Wrap };
	private readonly TextBlock rules = new() { Foreground = DropPanel.Ink, FontSize = 12, TextWrapping = TextWrapping.Wrap };
	private readonly TextBlock why = new() { Foreground = DropPanel.Muted, FontSize = 12, TextWrapping = TextWrapping.Wrap };
	private readonly TextBlock asked = new() { Foreground = DropPanel.Lit, FontSize = 12, TextWrapping = TextWrapping.Wrap };
	private readonly Button yes = DropPanel.MakeButton("Yes, turn on", DropPanel.Blue);
	private readonly Button no = DropPanel.MakeButton("No, keep retail", DropPanel.Blue);
	private readonly CheckBox level255 = new() { Content = "Level 255", Foreground = DropPanel.Ink };
	private readonly CheckBox evTotal = new() { Content = "EV total lifted", Foreground = DropPanel.Ink };
	private readonly CheckBox events = new() { Content = "Un-Nerf events", Foreground = DropPanel.Ink };
	private readonly Button auto = DropPanel.MakeButton("Back to automatic", DropPanel.Blue);
	private readonly StackPanel flags = new() { Spacing = 4 };
	private readonly TextBlock status = new() { Foreground = DropPanel.Muted, FontSize = 12, TextWrapping = TextWrapping.Wrap };
	private bool loading;

	public UnNerfView(LinuxSaveSession session, Action changed)
	{
		this.session = session;
		this.changed = changed;
		level255.IsCheckedChanged += (_, _) => SwitchChanged();
		evTotal.IsCheckedChanged += (_, _) => SwitchChanged();
		events.IsCheckedChanged += (_, _) => SwitchChanged();
		auto.Click += (_, _) => Apply(LinuxUnNerf.Automatic());
		yes.Click += (_, _) => Apply(LinuxUnNerf.Accept());
		no.Click += (_, _) => Apply(LinuxUnNerf.Decline());
		var panel = new StackPanel { Spacing = 6 };
		panel.Children.Add(DropPanel.Title("Un-Nerf rules and flags"));
		panel.Children.Add(heading);
		panel.Children.Add(rules);
		panel.Children.Add(why);
		panel.Children.Add(asked);
		panel.Children.Add(new StackPanel { Orientation = Orientation.Horizontal, Spacing = 6, Children = { yes, no } });
		panel.Children.Add(new WrapPanel { Orientation = Orientation.Horizontal, Children = { level255, evTotal, events, auto } });
		panel.Children.Add(new TextBlock { Text = LinuxUnNerf.SwitchNote, Foreground = DropPanel.Muted, FontSize = 11, TextWrapping = TextWrapping.Wrap });
		panel.Children.Add(status);
		panel.Children.Add(flags);
		Content = new Border { Background = DropPanel.Card, CornerRadius = new CornerRadius(8), Padding = new Thickness(10), Child = panel };
		Apply(LinuxUnNerf.State ?? LinuxUnNerf.Refresh(), false);
	}

	private void Apply(UnNerfSaveRulesState? state, bool notify = true)
	{
		loading = true;
		var sav = LinuxUnNerf.Bound;
		heading.Text = LinuxUnNerf.Heading(sav);
		var on = state is not null;
		level255.IsEnabled = evTotal.IsEnabled = events.IsEnabled = auto.IsEnabled = on;
		if (state is null)
		{
			rules.Text = why.Text = asked.Text = "";
			yes.IsVisible = no.IsVisible = false;
			level255.IsChecked = evTotal.IsChecked = events.IsChecked = false;
		}
		else
		{
			rules.Text = state.Describe();
			why.Text = state.Why();
			asked.Text = state.Question();
			asked.IsVisible = yes.IsVisible = no.IsVisible = state.Asking;
			level255.IsChecked = state.Rules.Level255;
			evTotal.IsChecked = state.Rules.EvTotalLifted;
			evTotal.IsEnabled = sav is { Generation: >= 3 };
			events.IsChecked = state.Rules.Events;
		}
		loading = false;
		FillFlags();
		if (notify)
			changed();
	}

	private void SwitchChanged()
	{
		if (loading || LinuxUnNerf.Bound is null)
			return;
		Apply(LinuxUnNerf.SetManual(level255.IsChecked == true, evTotal.IsChecked == true, events.IsChecked == true));
	}

	private void FillFlags()
	{
		flags.Children.Clear();
		var sav = LinuxUnNerf.Bound;
		var count = 0;
		foreach (var group in LinuxUnNerf.Groups())
		{
			flags.Children.Add(DropPanel.Title(group.Key));
			foreach (var row in group)
			{
				flags.Children.Add(RowView(sav, row));
				count++;
			}
		}
		var shown = LinuxUnNerf.State?.Rules.Events == true;
		status.Text = sav is null
			? "No save is open."
			: count == 0
				? "The Un-Nerf blocks write no flags or counters this save's game keeps."
				: shown
					? $"{count} Un-Nerf flags and counters for this save. Rows marked unverified come from the patch sources and have not been read back from a real game."
					: $"{count} Un-Nerf flags and counters for this save (Un-Nerf events is off; the rows can still be read and set).";
	}

	private Control RowView(SaveFile? sav, UnNerfFlagRow row)
	{
		var name = row.Label is { Length: > 0 } label ? $"{row.Name} ({label})" : row.Name;
		var top = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 6 };
		top.Children.Add(new TextBlock { Text = name, Foreground = DropPanel.Ink, VerticalAlignment = VerticalAlignment.Center, TextWrapping = TextWrapping.Wrap, MaxWidth = 420 });
		top.Children.Add(new TextBlock { Text = LinuxUnNerf.ValueText(row), Foreground = DropPanel.Lit, VerticalAlignment = VerticalAlignment.Center });
		var usable = sav is not null && UnNerfFlagAccess.Unavailable(sav, row) is null;
		if (usable && row.IsFlag)
		{
			var toggle = DropPanel.MakeButton("Set / clear", DropPanel.Blue);
			toggle.Click += (_, _) =>
			{
				var now = UnNerfFlagAccess.Value(sav!, row) is > 0;
				Write(row, now ? 0 : 1);
			};
			top.Children.Add(toggle);
		}
		else if (usable)
		{
			var max = UnNerfFlagAccess.MaxOf(row);
			var entry = new TextBox { Text = (UnNerfFlagAccess.Value(sav!, row) ?? 0).ToString(CultureInfo.InvariantCulture), Width = 110, Foreground = DropPanel.Ink, Background = DropPanel.Well };
			var set = DropPanel.MakeButton("Set", DropPanel.Blue);
			set.Click += (_, _) =>
			{
				if (!long.TryParse((entry.Text ?? "").Trim(), NumberStyles.None, CultureInfo.InvariantCulture, out var value))
				{
					status.Text = $"{row.Name}: \"{entry.Text}\" is not a number of zero or more";
					return;
				}
				Write(row, Math.Clamp(value, 0, max));
			};
			top.Children.Add(entry);
			top.Children.Add(set);
		}
		var box = new StackPanel { Spacing = 2 };
		box.Children.Add(top);
		box.Children.Add(new TextBlock { Text = LinuxUnNerf.Detail(row), Foreground = DropPanel.Muted, FontSize = 11, TextWrapping = TextWrapping.Wrap });
		return box;
	}

	private void Write(UnNerfFlagRow row, long value)
	{
		if (!LinuxUnNerf.Write(session, row, value, out var refusal))
		{
			status.Text = refusal ?? "Not written.";
			return;
		}
		Apply(LinuxUnNerf.State);
		status.Text = $"{row.Name} written. Use Save Changes Back to write the file.";
	}
}
