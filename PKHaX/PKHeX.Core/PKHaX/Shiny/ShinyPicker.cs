using System;
using System.Collections.Generic;
using static PKHeX.Core.ShinyHelperText;

namespace PKHeX.Core;

/// PKHaX: one Pokemon the Make-shiny picker can show.
public sealed record ShinyPickerSlot(bool Party, int Index, string Where, PKM Entity)
{
    public override string ToString()
    {
        var name = SpeciesName.GetSpeciesName(Entity.Species, 2);
        var tag = Entity.IsShiny ? " (shiny)" : string.Empty;
        var egg = Entity.IsEgg ? " egg" : string.Empty;
        return Where + ": " + name + egg + " Lv" + Num(Entity.CurrentLevel) + tag;
    }
}

/// PKHaX: how the picker made it shiny.
public enum ShinyPickerWay
{
    None,
    NewPid,
    Regenerated,
    Forced,
}

public sealed record ShinyPickerOutcome(bool Ok, ShinyPickerWay Way, PKM? Result, string Sentence);

/// PKHaX: the Make-shiny picker. It makes a chosen party or PC Pokemon shiny, legally when PKHeX can, and says when the game never lets it be shiny.
public static class ShinyPicker
{
    public static IReadOnlyList<ShinyPickerSlot> Slots(SaveFile sav)
    {
        var list = new List<ShinyPickerSlot>();
        for (int i = 0; i < sav.PartyCount; i++)
        {
            var pk = sav.GetPartySlotAtIndex(i);
            if (pk.Species != 0)
                list.Add(new ShinyPickerSlot(true, i, "Party " + Num(i + 1), pk));
        }
        for (int i = 0; i < sav.SlotCount; i++)
        {
            var pk = sav.GetBoxSlotAtIndex(i);
            if (pk.Species != 0)
                list.Add(new ShinyPickerSlot(false, i, "Box " + Num((i / sav.BoxSlotCount) + 1) + " slot " + Num((i % sav.BoxSlotCount) + 1), pk));
        }
        return list;
    }

    public static ShinyPickerOutcome Make(SaveFile sav, PKM original, Shiny type, bool allowIllegal)
    {
        if (original.IsShiny && type.IsValid(original))
            return new ShinyPickerOutcome(false, ShinyPickerWay.None, null, "It is already shiny; " + NothingChanged + ".");
        bool wasLegal = new LegalityAnalysis(original).Valid;

        var quick = original.Clone();
        quick.SetShiny(type);
        quick.RefreshChecksum();
        if (quick.IsShiny && new LegalityAnalysis(quick).Valid)
            return new ShinyPickerOutcome(true, ShinyPickerWay.NewPid, quick, "Made shiny with a new personality value; PKHeX still finds it legal.");

        if (wasLegal && Regenerate(sav, original, type) is { } again)
            return new ShinyPickerOutcome(true, ShinyPickerWay.Regenerated, again, "Made shiny by rebuilding it from the same encounter (nature, gender, ability, level, moves, item and names kept; IVs may change). PKHeX finds it legal.");

        if (allowIllegal && quick.IsShiny)
            return new ShinyPickerOutcome(true, ShinyPickerWay.Forced, quick, "Made shiny, but PKHeX finds the result not legal (the game never makes this one shiny this way). It is a hack.");

        var why = wasLegal
            ? "PKHeX found no legal shiny version of this Pokemon; the game may never let it be shiny (a shiny lock), so " + NothingChanged + ". Tick \"Allow not legal\" to force it anyway."
            : "This Pokemon is already not legal, so PKHeX cannot rebuild it from its encounter; " + NothingChanged + ". Tick \"Allow not legal\" to force it anyway.";
        return new ShinyPickerOutcome(false, ShinyPickerWay.None, null, why);
    }

    private static PKM? Regenerate(SaveFile sav, PKM original, Shiny type)
    {
        var la = new LegalityAnalysis(original);
        if (la.EncounterOriginal is not IEncounterConvertible conv)
            return null;
        var criteria = new EncounterCriteria
        {
            Shiny = type == Shiny.Random ? Shiny.Always : type,
            Nature = original.Nature,
            Gender = (Gender)original.Gender,
        };
        for (int attempt = 0; attempt < 8; attempt++)
        {
            PKM made;
            try
            {
                made = conv.ConvertToPKM(sav, criteria);
            }
            catch (ArgumentException)
            {
                return null;
            }
            if (made.GetType() != original.GetType() || !made.IsShiny)
                continue;
            CopyKept(original, made);
            made.RefreshChecksum();
            if (new LegalityAnalysis(made).Valid)
                return made;
        }
        return null;
    }

    private static void CopyKept(PKM from, PKM to)
    {
        if (to.CurrentLevel < from.CurrentLevel)
            to.CurrentLevel = from.CurrentLevel;
        to.HeldItem = from.HeldItem;
        to.Move1 = from.Move1;
        to.Move2 = from.Move2;
        to.Move3 = from.Move3;
        to.Move4 = from.Move4;
        to.Move1_PPUps = from.Move1_PPUps;
        to.Move2_PPUps = from.Move2_PPUps;
        to.Move3_PPUps = from.Move3_PPUps;
        to.Move4_PPUps = from.Move4_PPUps;
        to.HealPP();
        if (from.IsNicknamed)
        {
            to.IsNicknamed = true;
            to.Nickname = from.Nickname;
        }
        to.EV_HP = from.EV_HP;
        to.EV_ATK = from.EV_ATK;
        to.EV_DEF = from.EV_DEF;
        to.EV_SPA = from.EV_SPA;
        to.EV_SPD = from.EV_SPD;
        to.EV_SPE = from.EV_SPE;
        to.CurrentFriendship = from.CurrentFriendship;
        to.Ball = from.Ball;
        to.ResetPartyStats();
    }

    public static ShinyHelperResult Write(SaveFile sav, ShinyPickerSlot slot, PKM made)
    {
        if (ReadOnlyReason(sav) is { } ro)
            return ShinyHelperResult.Refused(ro);
        var now = slot.Party ? sav.GetPartySlotAtIndex(slot.Index) : sav.GetBoxSlotAtIndex(slot.Index);
        if (now.Species != slot.Entity.Species || now.PID != slot.Entity.PID)
            return ShinyHelperResult.Refused(Changed);
        if (slot.Party)
            sav.SetPartySlotAtIndex(made, slot.Index, EntityImportSettings.SlotTransition);
        else
            sav.SetBoxSlotAtIndex(made, slot.Index, EntityImportSettings.SlotTransition);
        return new ShinyHelperResult(true, slot.Where + " is now shiny.", []);
    }
}
