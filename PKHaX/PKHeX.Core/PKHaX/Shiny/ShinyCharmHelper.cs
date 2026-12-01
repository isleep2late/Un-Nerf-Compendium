using System;
using System.Collections.Generic;
using System.Linq;
using static PKHeX.Core.ShinyHelperText;

namespace PKHeX.Core;

/// PKHaX: which Charm Power the B2W2 helper unlocks.
public enum CharmPowerChoice
{
    Plus3,
    S,
}

/// PKHaX: what the Charm Power helper will write.
public sealed record CharmPowerDetail(CharmPowerChoice Choice, ushort White, ushort Black, ushort NewWhite, ushort NewBlack, int Orbs, int NewOrbs);

/// PKHaX: Shiny Charm (B2W2 onward) and B2W2 Charm Power, ported from is2l v1.0.4 ShinyHelpers.
public static class ShinyCharmHelper
{
    public const ushort ShinyCharmItem = 632;
    public const ushort PassOrbItem = 575;
    public const int JuniperCharmFlag = 0x8A;
    public const int OrbGift = 150;
    public const int LevelMax = 999;
    public const int Plus3White = 49;
    public const int Plus3Black = 49;
    public const int Plus3Price = 30;
    public const int Plus3Minutes = 3;
    public const int SBlack = 100;
    public const int SPrice = 50;
    public const int SMinutes = 10;

    public const string CharmCaption = "Adds the Shiny Charm to your Key Items. The game checks only that the charm is in your bag: wild and most standing Pokemon get two extra tries at being shiny, and eggs get more. If you finish the Pokedex later the game may hand you a second charm; that does nothing.";
    public const string PowerCaption = "Unlocks Charm Power +++ in your Entralink power list and adds Pass Orbs to switch it on. While it is on (3 minutes), wild and standing Pokemon get one more try at being shiny.";

    public static bool IsCharmGame(SaveFile sav) => sav is SAV5B2W2 or SAV6 or SAV7;

    public static bool HasCharm(SaveFile sav) => sav.Inventory.Pouches.Any(p => p.HasItem(ShinyCharmItem));

    private static InventoryPouch? KeyPouch(PlayerBag bag) => bag.Pouches.FirstOrDefault(p => p.Type == InventoryType.KeyItems && p.CanContain(ShinyCharmItem))
        ?? bag.Pouches.FirstOrDefault(p => p.CanContain(ShinyCharmItem));

    private static InventoryPouch? OrbPouch(PlayerBag bag) => bag.Pouches.FirstOrDefault(p => p.Type == InventoryType.Items && p.CanContain(PassOrbItem))
        ?? bag.Pouches.FirstOrDefault(p => p.CanContain(PassOrbItem));

    private static int CountOf(InventoryPouch pouch, ushort item) => pouch.Items.FirstOrDefault(i => i.Index == item && i.Count > 0)?.Count ?? 0;

    public static string? CharmRefusal(SaveFile? sav)
    {
        if (ReadOnlyReason(sav) is { } ro)
            return ro;
        if (sav is SAV4)
            return "Gen 4 has no Shiny Charm; use Shiny start (Cute Charm) instead. Nothing was changed.";
        if (!IsCharmGame(sav!))
            return "The Shiny Charm first appears in Black 2 and White 2, so this save's game has none; " + NothingChanged + ".";
        if (HasCharm(sav!))
            return "This save already has the Shiny Charm, so " + NothingChanged + ".";
        var bag = sav!.Inventory;
        if (KeyPouch(bag) is not { } pouch)
            return "PKHeX found no Key Items pouch that holds the Shiny Charm in this save, so " + NothingChanged + ".";
        if (pouch.FindIndexFirstEmptySlot() < 0)
            return "Your Key Items pouch is full, so there is no place for the Shiny Charm; " + NothingChanged + ".";
        return null;
    }

    public static ShinyHelperPlan PlanCharm(SaveFile sav)
    {
        if (CharmRefusal(sav) is { } why)
            return ShinyHelperPlan.Refused(ShinyHelperKind.ShinyCharm, why);
        var changes = new List<string> { "This will add the Shiny Charm to your Key Items." };
        if (sav is SAV5B2W2)
            changes.Add("It also marks it as received from Professor Juniper, so she will not hand you another.");
        changes.Add(ShinyHelperOdds.CharmOddsLine(sav));
        var warnings = new List<string>();
        if (sav is not SAV5B2W2)
            warnings.Add("No received flag is set in Gen 6 and 7; if you finish the Pokedex later, the game may hand you a second charm, which does nothing.");
        warnings.Add(CloseGame);
        return new ShinyHelperPlan(true, ShinyHelperKind.ShinyCharm, changes[0], changes, warnings);
    }

    public static ShinyHelperResult ApplyCharm(SaveFile sav, ShinyHelperPlan plan)
    {
        if (!plan.Ok)
            return ShinyHelperResult.Refused(plan.Sentence);
        if (CharmRefusal(sav) is { } why)
            return ShinyHelperResult.Refused(why);
        var bag = sav.Inventory;
        if (KeyPouch(bag) is not { } pouch || pouch.GiveItem(bag, ShinyCharmItem, 1) < 0)
            return ShinyHelperResult.Refused(BagFull);
        bag.CopyTo(sav);
        var lines = new List<string> { "Shiny Charm added to " + pouch.Type + "." };
        if (sav is SAV5B2W2 b2)
        {
            b2.EventWork.SetEventFlag(JuniperCharmFlag, true);
            lines.Add("Event flag 0x8A (charm received) set.");
        }
        return new ShinyHelperResult(true, "The Shiny Charm is in your bag.", lines);
    }

    public static string? PowerRefusal(SaveFile? sav, CharmPowerChoice choice)
    {
        if (ReadOnlyReason(sav) is { } ro)
            return ro;
        if (sav is SAV5BW)
            return "Black and White have no Charm Power that adds a shiny try; " + NothingChanged + ".";
        if (sav is not SAV5B2W2 b2)
            return "Charm Power is an Entralink power of Black 2 and White 2, so this save's game has none; " + NothingChanged + ".";
        if (choice == CharmPowerChoice.S && b2.Version != GameVersion.B2)
            return "Charm Power S can be unlocked only in Black 2, so " + NothingChanged + "; pick Charm Power +++ instead.";
        var bag = b2.Inventory;
        if (OrbPouch(bag) is not { } pouch)
            return "PKHeX found no pouch for Pass Orbs in this save, so " + NothingChanged + ".";
        var have = CountOf(pouch, PassOrbItem);
        var (needWhite, needBlack, _, _) = Needs(choice);
        if (b2.Entralink.WhiteForestLevel >= needWhite && b2.Entralink.BlackCityLevel >= needBlack && have >= OrbGift)
            return "That Charm Power is already unlocked and you hold at least " + Num(OrbGift) + " Pass Orbs, so " + NothingChanged + ".";
        if (have == 0 && pouch.FindIndexFirstEmptySlot() < 0)
            return BagFull;
        return null;
    }

    private static (int White, int Black, int Price, int Minutes) Needs(CharmPowerChoice c) => c == CharmPowerChoice.S
        ? (0, SBlack, SPrice, SMinutes)
        : (Plus3White, Plus3Black, Plus3Price, Plus3Minutes);

    public static ShinyHelperPlan PlanPower(SaveFile sav, CharmPowerChoice choice)
    {
        if (PowerRefusal(sav, choice) is { } why)
            return ShinyHelperPlan.Refused(ShinyHelperKind.CharmPower, why);
        var b2 = (SAV5B2W2)sav;
        var (needWhite, needBlack, price, minutes) = Needs(choice);
        var white = b2.Entralink.WhiteForestLevel;
        var black = b2.Entralink.BlackCityLevel;
        var newWhite = (ushort)Math.Min(LevelMax, Math.Max((int)white, needWhite));
        var newBlack = (ushort)Math.Min(LevelMax, Math.Max((int)black, needBlack));
        var bag = b2.Inventory;
        var pouch = OrbPouch(bag)!;
        var have = CountOf(pouch, PassOrbItem);
        var newOrbs = Math.Max(have, Math.Min(bag.GetMaxCount(pouch.Type, PassOrbItem), have + OrbGift));
        var name = choice == CharmPowerChoice.S ? "Charm Power S" : "Charm Power +++";
        var changes = new List<string>
        {
            name + " is unlocked: Entralink White level " + Num(white) + " becomes " + Num(newWhite) + ", Black level " + Num(black) + " becomes " + Num(newBlack) + ".",
            "Pass Orbs " + Num(have) + " becomes " + Num(newOrbs) + " (added, nothing taken away).",
            "Raising these levels also unlocks every other power at or below them.",
            "Then switch " + name + " on in the game from the Entralink's power list; each use costs " + Num(price) + " Pass Orbs and lasts " + Num(minutes) + " minutes.",
            "With the Shiny Charm: " + ShinyHelperOdds.OneIn(ShinyHelperOdds.Chance(3, 8192)) + " becomes " + ShinyHelperOdds.OneIn(ShinyHelperOdds.Chance(4, 8192)) + " while it is on. Without it: " + ShinyHelperOdds.OneIn(ShinyHelperOdds.Chance(2, 8192)) + ".",
        };
        var warnings = new List<string> { "The three power slots in the save are left as they are; pick the power in the game.", CloseGame };
        var detail = new CharmPowerDetail(choice, white, black, newWhite, newBlack, have, newOrbs);
        return new ShinyHelperPlan(true, ShinyHelperKind.CharmPower, changes[0], changes, warnings, detail);
    }

    public static ShinyHelperResult ApplyPower(SaveFile sav, ShinyHelperPlan plan)
    {
        if (!plan.Ok || plan.Detail is not CharmPowerDetail d)
            return ShinyHelperResult.Refused(plan.Sentence);
        if (PowerRefusal(sav, d.Choice) is { } why)
            return ShinyHelperResult.Refused(why);
        var b2 = (SAV5B2W2)sav;
        if (b2.Entralink.WhiteForestLevel != d.White || b2.Entralink.BlackCityLevel != d.Black)
            return ShinyHelperResult.Refused(Changed);
        var bag = b2.Inventory;
        var pouch = OrbPouch(bag)!;
        var have = CountOf(pouch, PassOrbItem);
        if (have != d.Orbs)
            return ShinyHelperResult.Refused(Changed);
        if (d.NewOrbs > have && pouch.GiveItem(bag, PassOrbItem, d.NewOrbs - have) < 0)
            return ShinyHelperResult.Refused(BagFull);
        bag.CopyTo(b2);
        b2.Entralink.WhiteForestLevel = d.NewWhite;
        b2.Entralink.BlackCityLevel = d.NewBlack;
        return new ShinyHelperResult(true, plan.Sentence, plan.Changes);
    }
}
