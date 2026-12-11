using System;
using System.Collections.Generic;
using PKHaX.Hacks.Analysis;
using PKHaX.Hacks.Overlay;
using PKHeX.Core;

namespace PKHaX.Hacks.Saves.Boundless;

public static class BoundlessScope
{
    public const int PkhexLastType = 17;
    public const int LastBlack2Item = 638;

    public static IDisposable Use(BoundlessTables tables, string language = "en")
    {
        ArgumentNullException.ThrowIfNull(tables);
        var scopes = new List<IDisposable>();
        try
        {
            scopes.Add(PersonalOverride.Use(EntityContext.Gen5, tables.CreatePersonal()));
            var types = new byte[tables.MoveTypes.Length];
            for (var i = 0; i < types.Length; i++)
                types[i] = tables.MoveTypes[i] <= PkhexLastType ? tables.MoveTypes[i] : MoveOverrideLayer.NoType;
            scopes.Add(MoveOverride.Use(EntityContext.Gen5, types, tables.MovePP));
            scopes.Add(StringsOverlay.Use(language, EntityContext.Gen5, GameVersion.B2, Strings(tables, out _)));
            return new All(scopes);
        }
        catch
        {
            for (var i = scopes.Count - 1; i >= 0; i--)
                scopes[i].Dispose();
            throw;
        }
    }

    public static StringsPatch Strings(BoundlessTables tables, out int unnamedAbilities)
    {
        ArgumentNullException.ThrowIfNull(tables);
        var en = GameInfo.GetStrings("en");
        unnamedAbilities = 0;
        var abilities = new Dictionary<int, string>();
        for (var i = 1; i < tables.Abilities.Length; i++)
        {
            var name = tables.Abilities[i];
            if (name.Length == 0 || name.Trim('-').Length == 0)
                continue;
            if (i >= en.abilitylist.Length)
            {
                unnamedAbilities++;
                continue;
            }
            if (IdMapper.Normalise(en.abilitylist[i]) != IdMapper.Normalise(name))
                abilities[i] = name;
        }
        var items = new Dictionary<int, string>();
        for (var i = LastBlack2Item + 1; i < tables.Items.Length && i < en.itemlist.Length; i++)
        {
            var name = tables.Items[i];
            if (name.Length != 0 && name != "???" && IdMapper.Normalise(en.itemlist[i]) != IdMapper.Normalise(name))
                items[i] = name;
        }
        var moves = new Dictionary<int, string>();
        for (var i = 1; i < tables.Moves.Length && i < en.movelist.Length; i++)
        {
            var name = tables.Moves[i];
            if (!string.IsNullOrEmpty(name) && name.Trim('-').Length != 0 && IdMapper.Normalise(en.movelist[i]) != IdMapper.Normalise(name))
                moves[i] = name;
        }
        return new StringsPatch { Abilities = abilities, Items = items, Moves = moves };
    }

    private sealed class All(List<IDisposable> scopes) : IDisposable
    {
        public void Dispose()
        {
            for (var i = scopes.Count - 1; i >= 0; i--)
                scopes[i].Dispose();
            scopes.Clear();
        }
    }
}
