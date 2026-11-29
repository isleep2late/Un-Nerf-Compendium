using System;
using FluentAssertions;
using Xunit;

namespace PKHeX.Core.Tests.Saves;

/// <summary>
/// PKHaX: language of a Space World '97 file, and what a name store may touch.
///
/// The Japanese ROMs keep the Pokedex owned flags 0x170 bytes after the party count; the English translation
/// reserves 30 more bytes for nicknames, so its flags start at 0x18E. Both still step 6 bytes per name. Every
/// image here is built in code with the layout a real battery file has (party at 0x2000, player name at 0x0608,
/// rival name at 0x09F9, checksums at 0x7FFD-0x7FFF).
/// </summary>
public static class SpaceWorldLanguageTests // PKHaX
{
    private const int Party = 0x2000;
    private const int OTNames = Party + 0x128;
    private const int Nicknames = Party + 0x14C;
    private const int DexJapanese = Party + 0x170;
    private const int DexEnglish = Party + 0x18E;
    private const int PlayerName = 0x0608;
    private const int RivalName = 0x09F9;

    private static readonly byte[] Satoshi = [0x8A, 0x93, 0x8B, 0x50, 0x00, 0x00];
    private static readonly byte[] Shigeru = [0x8B, 0x08, 0xA6, 0x50, 0x00, 0x00];
    private static readonly byte[] Kurusu = [0x87, 0xA6, 0x8C, 0x50, 0x50, 0x50];
    private static readonly byte[] Ash = [0x80, 0x92, 0x87, 0x50, 0x00, 0x00];
    private static readonly byte[] Ken = [0x8A, 0x84, 0x8D, 0x50, 0x00, 0x00];
    private static readonly byte[] Oke = [0x8E, 0x8A, 0x84, 0x50, 0x50, 0x92];
    private static readonly byte[] Koji = [0x8A, 0x8E, 0x89, 0x88, 0x50, 0x91];
    private static readonly byte[] Rapida = [0x91, 0x80, 0x8F, 0x88, 0x83, 0x80];
    private static readonly byte[] KanaInLatinRange = [0x80, 0x81, 0x82, 0x50, 0x00, 0x00];

    private static void SetFlag(byte[] data, int offset, int species) => data[offset + ((species - 1) >> 3)] |= (byte)(1 << ((species - 1) & 7));
    private static void ClearFlag(byte[] data, int offset, int species) => data[offset + ((species - 1) >> 3)] &= (byte)~(1 << ((species - 1) & 7));

    private static byte Checksum(ReadOnlySpan<byte> data)
    {
        byte sum = 0;
        foreach (var b in data)
            sum += b;
        return (byte)~sum;
    }

    private static void Seal(byte[] data)
    {
        data[0x7FFD] = Checksum(data.AsSpan(Party, 0x3D9));
        data[0x7FFE] = Checksum(data.AsSpan(0x0DDA, 0x71));
        data[0x7FFF] = Checksum(data.AsSpan(0x0608, 0x7D2));
    }

    private static byte[] Battery(bool english, byte[] player, byte[] rival, params (int Species, byte[] Nickname)[] party)
    {
        var data = new byte[0x8000];
        player.CopyTo(data, PlayerName);
        rival.CopyTo(data, RivalName);
        data[Party] = (byte)party.Length;
        data[Party + 1 + party.Length] = 0xFF;
        int dex = english ? DexEnglish : DexJapanese;
        for (int i = 0; i < party.Length; i++)
        {
            int mon = Party + 8 + (i * SW97Save.MonSize);
            data[Party + 1 + i] = (byte)party[i].Species;
            data[mon] = (byte)party[i].Species;
            data[mon + SW97Mon.OffsetLevel] = 8;
            player.CopyTo(data, OTNames + (i * SW97Save.NameLength));
            party[i].Nickname.CopyTo(data, Nicknames + (i * SW97Save.NameLength));
            SetFlag(data, dex, party[i].Species);
            SetFlag(data, dex + 32, party[i].Species);
        }
        Seal(data);
        return data;
    }

    private static SW97Save Load(byte[] data)
    {
        Seal(data);
        SW97Save.TryLoad(data, "test.sav", out var save).Should().BeTrue();
        save.Should().NotBeNull();
        return save!;
    }

    private static byte[] JapaneseGold() => Battery(false, Satoshi, Shigeru, (158, Kurusu));
    private static byte[] JapaneseSilver() => Battery(false, Shigeru, Satoshi, (158, Kurusu));
    private static byte[] EnglishGold() => Battery(true, Ash, Ken, (158, Oke));

    [Fact]
    public static void JapaneseGoldWithLatinLookingTrainerNameIsJapanese()
    {
        SW97Data.IsLatinName(Satoshi).Should().BeTrue("the Gold default name is made of bytes the Latin table also has; this is the collision");
        var save = Load(JapaneseGold());
        save.DetectedLanguage.Should().Be(SW97Language.Japanese);
        save.IsEnglish.Should().BeFalse();
        var mon = save.GetMon(0);
        mon.Nickname.Should().Be("クルス");
        mon.OTName.Should().Be("サトシ");
    }

    [Fact]
    public static void JapaneseSilverIsJapanese() => Load(JapaneseSilver()).DetectedLanguage.Should().Be(SW97Language.Japanese);

    [Fact]
    public static void EnglishGoldIsEnglish()
    {
        var save = Load(EnglishGold());
        save.DetectedLanguage.Should().Be(SW97Language.English);
        save.GetMon(0).Nickname.Should().Be("OKE");
        save.GetMon(0).OTName.Should().Be("ASH");
    }

    [Fact]
    public static void SeenFlagThatLooksLikeAnEnglishOwnedFlagStaysJapanese()
    {
        var data = JapaneseGold();
        SetFlag(data, DexJapanese + 32, 158 - 16);
        ((data[DexEnglish + ((158 - 1) >> 3)] >> ((158 - 1) & 7)) & 1).Should().Be(1, "the planted seen flag sits where English keeps the owned flag of the party species");
        Load(data).DetectedLanguage.Should().Be(SW97Language.Japanese);
    }

    [Fact]
    public static void ClearedOwnedFlagStaysJapanese()
    {
        var data = JapaneseGold();
        ClearFlag(data, DexJapanese, 158);
        Load(data).DetectedLanguage.Should().Be(SW97Language.Japanese);
    }

    [Fact]
    public static void ClearedOwnedFlagStaysEnglish()
    {
        var data = EnglishGold();
        ClearFlag(data, DexEnglish, 158);
        Load(data).DetectedLanguage.Should().Be(SW97Language.English);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public static void FullPokedexIsReadInItsOwnLayout(bool english)
    {
        var data = english ? Battery(true, Koji, Ash, (155, Rapida)) : Battery(false, Satoshi, Shigeru, (155, Kurusu));
        int dex = english ? DexEnglish : DexJapanese;
        for (int species = 1; species <= SW97Data.MaxSpeciesID; species++)
        {
            SetFlag(data, dex, species);
            SetFlag(data, dex + 32, species);
        }
        Load(data).DetectedLanguage.Should().Be(english ? SW97Language.English : SW97Language.Japanese);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public static void LayoutAloneDecidesWhenEveryNameFitsBothTables(bool english)
    {
        var data = Battery(english, KanaInLatinRange, KanaInLatinRange, (158, KanaInLatinRange), (25, KanaInLatinRange));
        var save = Load(data);
        save.DetectedLanguage.Should().Be(english ? SW97Language.English : SW97Language.Japanese);
        Math.Abs(save.LanguageScoreEnglish - save.LanguageScoreJapanese).Should().BeGreaterThan(3);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public static void NamesAloneDecideWhenThePokedexIsEmpty(bool english)
    {
        var data = english ? EnglishGold() : JapaneseGold();
        data.AsSpan(DexJapanese, 0x1E8 - 0x170).Clear();
        Load(data).DetectedLanguage.Should().Be(english ? SW97Language.English : SW97Language.Japanese);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public static void PartyOfSixIsDetected(bool english)
    {
        var nick = english ? Rapida : Kurusu;
        var data = Battery(english, english ? Ash : Satoshi, english ? Ken : Shigeru, (152, nick), (155, nick), (158, nick), (1, nick), (94, nick), (251, nick));
        var save = Load(data);
        save.PartyCount.Should().Be(6);
        save.DetectedLanguage.Should().Be(english ? SW97Language.English : SW97Language.Japanese);
    }

    [Fact]
    public static void SaveStateImageIsDetectedFromItsWorkRam()
    {
        foreach (var english in new[] { false, true })
        {
            var battery = english ? EnglishGold() : JapaneseGold();
            var state = new byte[0x4000];
            battery.AsSpan(Party, 0x3D9).CopyTo(state.AsSpan(0x16AA));
            battery.AsSpan(PlayerName, 6).CopyTo(state.AsSpan(0x0E67));
            battery.AsSpan(RivalName, 6).CopyTo(state.AsSpan(0x1258));
            SW97Save.TryLoad(state, "test.state", out var save).Should().BeTrue();
            save!.IsBattery.Should().BeFalse();
            save.DetectedLanguage.Should().Be(english ? SW97Language.English : SW97Language.Japanese);
            save.PlayerName.Should().Be(english ? "ASH" : "サトシ");
        }
    }

    [Fact]
    public static void DetectionIsDecidedOnceAndAnEditCannotFlipIt()
    {
        var save = Load(JapaneseGold());
        var mon = save.GetMon(0);
        KanaInLatinRange.CopyTo(mon.NicknameRaw);
        KanaInLatinRange.CopyTo(mon.OTNameRaw);
        KanaInLatinRange.CopyTo(save.Data, PlayerName);
        KanaInLatinRange.CopyTo(save.Data, RivalName);
        save.Data.AsSpan(DexJapanese, 0x1E8 - 0x170).Clear();
        SetFlag(save.Data, DexEnglish, 158);
        SetFlag(save.Data, DexEnglish + 32, 158);
        save.DetectedLanguage.Should().Be(SW97Language.Japanese);
        save.IsEnglish.Should().BeFalse();
        save.GetMon(0).English.Should().BeFalse();

        var reloaded = Load((byte[])save.Data.Clone());
        reloaded.DetectedLanguage.Should().Be(SW97Language.English, "the same bytes read from scratch do look English, so the stable answer above is not a coincidence");
    }

    [Fact]
    public static void OverrideIsHonouredByEveryNameReadAndWrite()
    {
        var save = Load(JapaneseGold());
        save.Language.Should().Be(SW97Language.Auto);
        save.Language = SW97Language.English;
        save.DetectedLanguage.Should().Be(SW97Language.Japanese);
        save.EffectiveLanguage.Should().Be(SW97Language.English);
        save.IsEnglish.Should().BeTrue();
        var mon = save.GetMon(0);
        mon.English.Should().BeTrue();
        mon.Nickname.Should().Be("HgM");
        mon.OTName.Should().Be("KTL");
        mon.SetNickname("ZED").Should().Be(SW97NameWrite.Written);
        mon.NicknameRaw.ToArray().Should().Equal(0x99, 0x84, 0x83, 0x50, 0x50, 0x50);

        save.Language = SW97Language.Japanese;
        save.GetMon(0).SetNickname("ピカ").Should().Be(SW97NameWrite.Written);
        save.Language = SW97Language.Auto;
        save.IsEnglish.Should().BeFalse();
        save.GetMon(0).Nickname.Should().Be("ピカ");
    }

    [Fact]
    public static void OverrideRecoversAFileThatCannotBeToldApart()
    {
        var data = Battery(false, KanaInLatinRange, KanaInLatinRange, (158, KanaInLatinRange));
        data.AsSpan(DexJapanese, 0x1E8 - 0x170).Clear();
        var save = Load(data);
        save.DetectedLanguage.Should().Be(SW97Language.English, "no flag is set and every name fits both tables; this is the documented limit of the detection");
        save.GetMon(0).Nickname.Should().Be("ABC");
        save.Language = SW97Language.Japanese;
        save.GetMon(0).Nickname.Should().Be("アイウ");
    }

    [Fact]
    public static void UnchangedNameKeepsItsBytes()
    {
        var save = Load(Battery(true, Koji, Ash, (155, Rapida)));
        var mon = save.GetMon(0);
        mon.Nickname.Should().Be("RAPIDA");
        mon.OTName.Should().Be("KOJI");
        mon.SetNickname(mon.Nickname).Should().Be(SW97NameWrite.Unchanged);
        mon.SetOTName(mon.OTName).Should().Be(SW97NameWrite.Unchanged);
        mon.NicknameRaw.ToArray().Should().Equal(Rapida, "the English game stores six letters with no terminator and an unrelated edit must not shorten them");
        mon.OTNameRaw.ToArray().Should().Equal(Koji, "the byte after the terminator belongs to the game");
    }

    [Fact]
    public static void ChangedNameIsWrittenInTheSaveLanguage()
    {
        var english = Load(Battery(true, Koji, Ash, (155, Rapida))).GetMon(0);
        english.SetNickname("RAPID").Should().Be(SW97NameWrite.Written);
        english.NicknameRaw.ToArray().Should().Equal(0x91, 0x80, 0x8F, 0x88, 0x83, 0x50);

        var japanese = Load(JapaneseGold()).GetMon(0);
        japanese.SetNickname("ピカ").Should().Be(SW97NameWrite.Written);
        japanese.NicknameRaw.ToArray().Should().Equal(0x41, 0x85, 0x50, 0x50, 0x50, 0x50);
        japanese.SetOTName("サトシ").Should().Be(SW97NameWrite.Unchanged);
        japanese.OTNameRaw.ToArray().Should().Equal(Satoshi);
    }

    [Fact]
    public static void FailedEncodeKeepsTheOldBytes()
    {
        var english = Load(Battery(true, Koji, Ash, (155, Rapida))).GetMon(0);
        english.SetNickname("ピカ").Should().Be(SW97NameWrite.Failed);
        english.NicknameRaw.ToArray().Should().Equal(Rapida);
        english.SetNickname("RAPIDS").Should().Be(SW97NameWrite.TooLong);
        english.NicknameRaw.ToArray().Should().Equal(Rapida);
        english.Nickname = "ピカ";
        english.NicknameRaw.ToArray().Should().Equal(Rapida);

        var japanese = Load(JapaneseGold()).GetMon(0);
        japanese.SetNickname("ABC").Should().Be(SW97NameWrite.Failed);
        japanese.SetOTName("ASH").Should().Be(SW97NameWrite.Failed);
        japanese.NicknameRaw.ToArray().Should().Equal(Kurusu);
        japanese.OTNameRaw.ToArray().Should().Equal(Satoshi);

        Span<byte> raw = [0x87, 0xA6, 0x8C, 0x50, 0x50, 0x50];
        SW97Data.TryEncodeName("ABC", raw, false).Should().BeFalse();
        raw.ToArray().Should().Equal(Kurusu);
    }

    [Theory]
    [InlineData(false, "フシギダネ", "リザード")]
    [InlineData(true, "BULBA", "CHARM")]
    public static void AddedSlotIsNamedInTheSaveLanguage(bool english, string first, string disguised)
    {
        var save = Load(english ? EnglishGold() : JapaneseGold());
        save.PartyCount = 2;
        save.InitializeSlot(1);
        var mon = save.GetMon(1);
        mon.Species.Should().Be(1);
        mon.Nickname.Should().Be(first);
        mon.OTNameRaw.ToArray().Should().Equal(save.GetMon(0).OTNameRaw.ToArray());
        mon.ApplyDisguise(5, true);
        mon.Nickname.Should().Be(disguised);
    }

    [Fact]
    public static void AddedSlotFollowsTheOverride()
    {
        var save = Load(JapaneseGold());
        save.Language = SW97Language.English;
        save.PartyCount = 2;
        save.InitializeSlot(1);
        save.GetMon(1).NicknameRaw.ToArray().Should().Equal(0x81, 0x94, 0x8B, 0x81, 0x80, 0x50);
    }

    [Fact]
    public static void MonTakenBeforeASwitchFollowsTheSave()
    {
        var save = Load(JapaneseGold());
        var mon = save.GetMon(0);
        mon.English.Should().BeFalse();
        save.Language = SW97Language.English;
        mon.English.Should().BeTrue();
        mon.Nickname.Should().Be("HgM");
        save.Language = SW97Language.Auto;
        mon.Nickname.Should().Be("クルス");
        new SW97Mon(save.Data, Party + 8, OTNames, Nicknames) { English = true }.English.Should().BeTrue("an entry without a save keeps the value it was given");
    }

    [Fact]
    public static void KanaWithOneGlyphReadsAsKatakanaInAKatakanaName()
    {
        var save = Load(JapaneseGold());
        var mon = save.GetMon(0);
        mon.ApplyDisguise(6, true);
        var stored = mon.NicknameRaw.ToArray();
        mon.Nickname.Should().Be("リザードン");
        mon.SetNickname("リザードン").Should().Be(SW97NameWrite.Unchanged);
        mon.SetNickname("りザードン").Should().Be(SW97NameWrite.Unchanged, "both spellings are the same bytes");
        mon.NicknameRaw.ToArray().Should().Equal(stored);
        mon.SetNickname("ひかり").Should().Be(SW97NameWrite.Written);
        mon.Nickname.Should().Be("ひかり", "a hiragana name is not turned into katakana");
    }

    [Fact]
    public static void ManualLanguageIsRememberedPerFile()
    {
        var store = System.IO.Path.Combine(System.IO.Path.GetTempPath(), $"sw97-languages-{Guid.NewGuid():N}.txt");
        try
        {
            var memory = new SW97LanguageMemory(store);
            var save = Load(JapaneseGold());
            memory.Apply(save).Should().BeFalse();
            save.Language = SW97Language.English;
            memory.Remember(save);

            var again = Load(JapaneseGold());
            new SW97LanguageMemory(store).Apply(again).Should().BeTrue();
            again.Language.Should().Be(SW97Language.English);
            again.GetMon(0).Nickname.Should().Be("HgM");

            var other = Load(JapaneseGold());
            other.FilePath = "other.sav";
            memory.Apply(other).Should().BeFalse();
            other.Language.Should().Be(SW97Language.Auto);

            var replaced = Load(EnglishGold());
            memory.Apply(replaced).Should().BeFalse("the file under that name now detects differently, so the old choice does not apply");
            replaced.Language.Should().Be(SW97Language.Auto);

            again.Language = SW97Language.Auto;
            memory.Remember(again);
            memory.Apply(Load(JapaneseGold())).Should().BeFalse();
        }
        finally
        {
            System.IO.File.Delete(store);
        }
    }
}
