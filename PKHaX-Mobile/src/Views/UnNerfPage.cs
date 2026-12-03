using System.Globalization;
using PKHaX.Hacks.UnNerf;
using PKHaX.Mobile.Services;
using PKHeX.Core;

namespace PKHaX.Mobile.Views;

public sealed class UnNerfPage : ContentPage
{
	private readonly SaveManager saves;
	private readonly VerticalStackLayout root = new() { Padding = 16, Spacing = 2 };
	private readonly Label status = Ui.Caption("");
	private bool loading;

	public UnNerfPage(SaveManager saves)
	{
		this.saves = saves;
		Title = "Un-Nerf rules";
		BackgroundColor = Ui.Bg;
		Content = new ScrollView { Content = root };
	}

	protected override void OnAppearing()
	{
		base.OnAppearing();
		Build(UnNerfSession.State ?? UnNerfSession.Refresh());
	}

	private void Build(UnNerfSaveRulesState? state)
	{
		loading = true;
		root.Clear();
		var sav = UnNerfSession.Bound;
		root.Add(Ui.SectionHeader("Un-Nerf rules"));
		var v = new VerticalStackLayout { Spacing = 4 };
		v.Add(new Label { Text = UnNerfSession.Heading(sav), FontSize = 14, FontAttributes = FontAttributes.Bold, TextColor = Ui.Text });
		if (sav is null || state is null)
		{
			root.Add(Ui.Card(v));
			loading = false;
			return;
		}
		v.Add(Ui.ReadOnlyRow("Rules", state.Describe()));
		v.Add(Ui.Caption(state.Why()));

		if (state.Asking)
		{
			v.Add(new Label { Text = state.Question(), FontSize = 14, TextColor = Ui.Accent });
			var answers = new HorizontalStackLayout { Spacing = 8 };
			var yes = Ui.Action("Yes, turn on", Ui.Accent);
			yes.Clicked += (_, _) => Changed(UnNerfSession.Accept());
			var no = Ui.Action("No, keep retail");
			no.Clicked += (_, _) => Changed(UnNerfSession.Decline());
			answers.Add(yes);
			answers.Add(no);
			v.Add(answers);
		}

		var (lvRow, lvSw) = Ui.SwitchRow("Level 255", state.Rules.Level255);
		var (evRow, evSw) = Ui.SwitchRow("EV total lifted", state.Rules.EvTotalLifted);
		var (eventRow, eventSw) = Ui.SwitchRow("Un-Nerf events", state.Rules.Events);
		evSw.IsEnabled = sav.Generation >= 3;
		void Switched(object? sender, ToggledEventArgs e)
		{
			if (loading)
				return;
			Changed(UnNerfSession.SetManual(lvSw.IsToggled, evSw.IsToggled, eventSw.IsToggled));
		}
		lvSw.Toggled += Switched;
		evSw.Toggled += Switched;
		eventSw.Toggled += Switched;
		v.Add(lvRow);
		v.Add(evRow);
		v.Add(eventRow);

		var auto = Ui.Action("Back to automatic");
		auto.IsEnabled = state.IsManual || state.Declined;
		auto.Clicked += (_, _) => Changed(UnNerfSession.Automatic());
		v.Add(auto);
		v.Add(Ui.Caption(UnNerfSession.SwitchNote));
		root.Add(Ui.Card(v));

		var count = 0;
		foreach (var group in UnNerfSession.Groups())
		{
			root.Add(Ui.SectionHeader(group.Key));
			var g = new VerticalStackLayout { Spacing = 0 };
			foreach (var row in group)
			{
				g.Add(FlagRow(sav, row));
				count++;
			}
			root.Add(Ui.Card(g));
		}
		status.Text = count == 0
			? "The Un-Nerf blocks write no flags or counters this save's game keeps."
			: state.Rules.Events
				? $"{count} Un-Nerf flags and counters for this save. Rows marked unverified come from the patch sources and have not been read back from a real game."
				: $"{count} Un-Nerf flags and counters for this save (Un-Nerf events is off; the rows can still be read and set).";
		root.Add(status);
		loading = false;
	}

	private View FlagRow(SaveFile sav, UnNerfFlagRow row)
	{
		var name = row.Label is { Length: > 0 } label ? $"{row.Name} ({label})" : row.Name;
		var box = new VerticalStackLayout { Spacing = 0, Margin = new Thickness(0, 4) };
		var line = new Grid
		{
			ColumnDefinitions = [new(GridLength.Star), new(new GridLength(90)), new(GridLength.Auto)],
			ColumnSpacing = 8,
		};
		line.Add(new Label { Text = name, FontSize = 14, TextColor = Ui.Text, VerticalOptions = LayoutOptions.Center }, 0);
		var usable = UnNerfFlagAccess.Unavailable(sav, row) is null;
		if (row.IsFlag)
		{
			line.Add(new Label { Text = UnNerfSession.ValueText(row), FontSize = 14, TextColor = Ui.Text, VerticalOptions = LayoutOptions.Center, HorizontalTextAlignment = TextAlignment.Center }, 1);
			var toggle = Ui.Action("Set / clear");
			toggle.IsEnabled = usable;
			toggle.Clicked += (_, _) => Write(row, UnNerfFlagAccess.Value(sav, row) is > 0 ? 0 : 1);
			line.Add(toggle, 2);
		}
		else
		{
			var entry = new Entry
			{
				Text = UnNerfSession.ValueText(row), FontSize = 14, TextColor = Ui.Text, BackgroundColor = Ui.SurfaceAlt,
				Keyboard = Keyboard.Numeric, HeightRequest = 42, HorizontalTextAlignment = TextAlignment.Center, IsEnabled = usable,
			};
			line.Add(entry, 1);
			var set = Ui.Action("Set");
			set.IsEnabled = usable;
			set.Clicked += (_, _) =>
			{
				if (!long.TryParse(entry.Text?.Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out var value))
				{
					status.Text = $"{row.Name}: type a number from 0 to {UnNerfFlagAccess.MaxOf(row)}.";
					return;
				}
				Write(row, Math.Clamp(value, 0, UnNerfFlagAccess.MaxOf(row)));
			};
			line.Add(set, 2);
		}
		box.Add(line);
		box.Add(Ui.Caption(UnNerfSession.Detail(row)));
		return box;
	}

	private void Write(UnNerfFlagRow row, long value)
	{
		if (!UnNerfSession.Write(row, value, out var why))
		{
			status.Text = why ?? "Not written.";
			return;
		}
		saves.MarkEdited();
		Build(UnNerfSession.State);
		status.Text = $"{row.Name} written. Save the file to keep it.";
	}

	private void Changed(UnNerfSaveRulesState? state) => Build(state);
}
