using System;
using System.Buffers.Binary;
using PKHaX.Hacks.Saves.Boundless;
using PKHaX.Hacks.UnNerf;
using PKHeX.Core;
using Xunit;

namespace PKHaX.Hacks.Tests.Saves;

public class BoundlessSaveTests
{
    private const ushort RawCorviknight = 757;
    private const ushort RawIronValiant = 1000;
    private const byte MediumFast = 0;
    private const uint MediumFastStep = 1_000_000 - 970_299;
    private const int Stored = 0x88;

    private static BoundlessTables Tables() => Tables(new byte[920]);

    private static BoundlessTables Tables(byte[] pp)
    {
        var map = new ushort[BoundlessTables.RawSpeciesCount];
        for (ushort i = 1; i <= 649; i++)
            map[i] = i;
        map[RawCorviknight] = (ushort)Species.Corviknight;
        map[RawIronValiant] = (ushort)Species.IronValiant;
        var personal = new byte[(BoundlessTables.MaxSpecies + 1) * PersonalInfo5B2W2.SIZE];
        var abilities = new string[415];
        var items = new string[1179];
        Array.Fill(abilities, "x");
        Array.Fill(items, "x");
        var pockets = new byte[1179];
        var types = new byte[920];
        return BoundlessTables.Create(map, personal, abilities, items, pockets, types, pp);
    }

    private static byte[] Blank()
    {
        var data = new byte[BoundlessSave.FileSize];
        data[0x19400 + 0x1F] = (byte)GameVersion.B2;
        var header = data.AsSpan(BoundlessSave.ModuleOffsetA, 0x80);
        "B2DEXEXT"u8.CopyTo(header);
        BinaryPrimitives.WriteUInt16LittleEndian(header[8..], 1);
        BinaryPrimitives.WriteUInt16LittleEndian(header[0xA..], 0x80);
        BinaryPrimitives.WriteUInt32LittleEndian(header[0x14..], 1);
        return new BoundlessSave(data, Tables()).Write().ToArray();
    }

    private static PK5 Mon(Species species)
    {
        var pk = new PK5 { Species = (ushort)species, Version = GameVersion.B2, CurrentLevel = 50, OriginalTrainerName = "PKHAX" };
        pk.SetMove(0, 33);
        pk.RefreshChecksum();
        return pk;
    }

    private static ushort RawSpeciesAt(byte[] file, int offset)
    {
        var stored = file.AsSpan(offset, Stored).ToArray();
        PokeCrypto.Decrypt45(stored);
        return BinaryPrimitives.ReadUInt16LittleEndian(stored.AsSpan(8));
    }

    [Fact]
    public void A_written_blank_save_is_recognised_sealed_and_mirrored()
    {
        var file = Blank();
        Assert.True(BoundlessSave.IsBoundless(file));
        Assert.Null(BoundlessSave.Problem(file));
        var sav = new BoundlessSave(file, Tables());
        Assert.True(sav.ChecksumsValid);
        Assert.True(sav.IsBindingValid);
        Assert.Equal(BoundlessSave.ModuleOffsetA, sav.ActiveModule);
        Assert.Equal(40, sav.BoxCount);
        Assert.True(file.AsSpan(0, BoundlessSave.CopyLength).SequenceEqual(file.AsSpan(BoundlessSave.BackupOffset, BoundlessSave.CopyLength)));
    }

    [Fact]
    public void An_edit_without_rebinding_breaks_the_seal()
    {
        var file = Blank();
        file[0x25F00 + 0x10]++;
        var sav = new BoundlessSave(file, Tables());
        Assert.False(sav.IsBindingValid);
        Assert.False(sav.ChecksumsValid);
        Assert.False(BoundlessSave.IsValidCopy(file, 0) && new BoundlessSave(file, Tables()).IsBindingValid);
    }

    [Fact]
    public void A_damaged_main_copy_is_refused_not_restored()
    {
        var file = Blank();
        file[0x10]++;
        Assert.False(BoundlessSave.IsBoundless(file));
        Assert.True(BoundlessSave.HasModule(file));
        Assert.Contains("backup", BoundlessSave.Problem(file));
    }

    [Fact]
    public void New_species_are_stored_as_hack_ids_and_read_back_as_national()
    {
        var sav = new BoundlessSave(Blank(), Tables());
        sav.SetBoxSlotAtIndex(Mon(Species.Corviknight), 0, 0);
        sav.SetBoxSlotAtIndex(Mon(Species.IronValiant), 30, 5);
        var file = sav.Write().ToArray();

        Assert.Equal(RawCorviknight, RawSpeciesAt(file, sav.GetBoxSlotOffset(0, 0)));
        Assert.Equal(RawIronValiant, RawSpeciesAt(file, 0x25F00 + ((30 - 24) * 0x1000) + (5 * Stored)));

        var back = new BoundlessSave(file, Tables());
        Assert.True(back.ChecksumsValid);
        Assert.Equal((ushort)Species.Corviknight, back.GetBoxSlotAtIndex(0, 0).Species);
        Assert.Equal((ushort)Species.IronValiant, back.GetBoxSlotAtIndex(30, 5).Species);
        Assert.True(back.GetBoxSlotAtIndex(30, 5).ChecksumValid);
    }

    [Fact]
    public void A_species_the_hack_lacks_is_refused()
    {
        var sav = new BoundlessSave(Blank(), Tables());
        Assert.Throws<ArgumentException>(() => sav.SetBoxSlotAtIndex(Mon(Species.Gholdengo), 0, 0));
    }

    [Fact]
    public void Extra_box_names_live_in_the_extension_block()
    {
        var sav = new BoundlessSave(Blank(), Tables());
        sav.SetBoxName(35, "Extra");
        sav.SetBoxWallpaper(35, 7);
        var back = new BoundlessSave(sav.Write().ToArray(), Tables());
        Assert.Equal("Extra", back.GetBoxName(35));
        Assert.Equal(7, back.GetBoxWallpaper(35));
        Assert.True(back.ChecksumsValid);
    }

    [Fact]
    public void Wide_abilities_round_trip_and_keep_the_pk5_format()
    {
        var pk = Mon(Species.Corviknight);
        pk.Ability = 300;
        Assert.Equal(300 & 0xFF, pk.Data[0x15]);
        Assert.Equal(1, pk.Data[0x43]);
        Assert.Equal(PK5.WideAbilityTag, BinaryPrimitives.ReadUInt32LittleEndian(pk.Data[0x44..]));
        Assert.Equal(300, pk.Ability);
        pk.RefreshChecksum();
        Assert.Equal(EntityFormatDetected.FormatPK5, EntityFormat.GetFormat(pk.Data));

        pk.Ability = 50;
        Assert.Equal(50, pk.Ability);
        Assert.False(pk.HasWideAbility);
        Assert.Equal(0u, BinaryPrimitives.ReadUInt32LittleEndian(pk.Data[0x44..]));
    }

    [Fact]
    public void Linear100_continues_the_last_step_to_255()
    {
        var top = 1_000_000 + (155 * MediumFastStep);
        Assert.Equal(top, UnNerfExperience.Linear100(255, MediumFast));
        Assert.Equal(1_000_000u, UnNerfExperience.Linear100(100, MediumFast));

        using (UnNerfRules.Use(new UnNerfRuleSet(true, false, false, 5) { Curve = UnNerfExpCurve.Linear100 }))
        {
            Assert.Equal(top, Experience.GetEXP(255, MediumFast, 5));
            Assert.Equal(255, Experience.GetLevel(top, MediumFast, 5));
            Assert.Equal(255, Experience.GetLevel(uint.MaxValue, MediumFast, 5));
            Assert.Equal(103, Experience.GetLevel(1_000_000 + (3 * MediumFastStep) + 1, MediumFast, 5));
            Assert.Equal(102, Experience.GetLevel(1_000_000 + (3 * MediumFastStep) - 1, MediumFast, 5));
        }
        Assert.Equal(100, Experience.GetLevel(top, MediumFast, 5));
    }

    [Fact]
    public void Level255_picks_linear100_only_for_boundless()
    {
        var on = new UnNerfRuleSet(true, false, false, 5);
        var sav = new BoundlessSave(Blank(), Tables());
        Assert.Equal(UnNerfExpCurve.Linear100, UnNerfHackCurves.For(sav, on).Curve);
        Assert.Equal(UnNerfExpCurve.Formula, UnNerfHackCurves.For(sav, on with { Level255 = false }).Curve);
        Assert.Equal(UnNerfExpCurve.Formula, UnNerfHackCurves.For(new SAV5B2W2(), on).Curve);
    }
    [Fact]
    public void Abilities_past_pkhex_names_are_shown_and_accepted()
    {
        var past = GameInfo.Strings.Ability.Count + 20;
        var item = FilteredGameDataSource.GetAbilityItem(GameInfo.Strings.abilitylist, past, '1');
        Assert.Equal(past, item.Value);
        Assert.Contains(past.ToString(), item.Text);

        var sav = new BoundlessSave(Blank(), Tables());
        var pk = Mon(Species.Corviknight);
        pk.Ability = past;
        Assert.DoesNotContain(sav.EvaluateCompatibility(pk), e => e.Contains(past.ToString()));
    }

    [Fact]
    public void Moves_the_hack_renamed_take_the_hack_name()
    {
        var map = new ushort[BoundlessTables.RawSpeciesCount];
        var moves = new string[920];
        Array.Copy(GameInfo.GetStrings("en").movelist, moves, moves.Length);
        moves[622] = "Aqua Fang";
        moves[563] = "-----";
        var t = BoundlessTables.Create(map, new byte[PersonalInfo5B2W2.SIZE], ["x"], ["x"], [0], new byte[920], new byte[920], moves);
        var patch = BoundlessScope.Strings(t, out _);
        Assert.Equal("Aqua Fang", patch.Moves[622]);
        Assert.False(patch.Moves.ContainsKey(563));
        Assert.Single(patch.Moves);
    }

    [Fact]
    public void A_save_picks_the_imported_rom_whose_moves_fit_it()
    {
        var fits = new byte[920];
        var other = new byte[920];
        fits[33] = 35;
        other[33] = 5;
        var sav = new BoundlessSave(Blank(), Tables(fits));
        var pk = Mon(Species.Corviknight);
        pk.Move1_PP = 35;
        pk.RefreshChecksum();
        sav.SetBoxSlotAtIndex(pk, 0, 0);
        var file = sav.Write().ToArray();

        Assert.Equal(0, PKHaX.Hacks.Intake.BoundlessOpen.Misfit(file, Tables(fits)));
        Assert.True(PKHaX.Hacks.Intake.BoundlessOpen.Misfit(file, Tables(other)) > 0);
    }
}
