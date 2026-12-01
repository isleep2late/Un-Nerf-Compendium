using System;
using System.IO;

namespace PKHeX.Core;

/// PKHaX: which charset and Pokedex position a Space World '97 file uses; Auto follows the detection made at load.
public enum SW97Language
{
    Auto,
    Japanese,
    English,
}

/// PKHaX: Space World '97 demo party editing, for emulator save states and the 32 KB battery file.
public sealed partial class SW97Save // PKHaX: partial, the box, bag, Pokedex, money and badges are in SW97Save.Extras.cs
{
    public const int MonSize = 48;
    public const int PartyLength = 6;
    public const int NameLength = 6;

    private const int WramStart = 0xC000;
    private const int AddressPartyCount = 0xD6AA;
    private const int AddressPlayerName = 0xCE67;
    private const int AddressRivalName = 0xD258; // PKHaX
    private const int AddressBattleMon = 0xCA02;
    private const int AddressEnemyMon = 0xCDD9;

    private const int BatterySize = 0x8000;
    private const int BatteryParty = 0x2000;
    private const int BatteryPartyLength = 0x3D9;
    private const int BatteryGameData = 0x0608;
    private const int BatteryGameDataLength = 0x7D2;
    private const int BatteryGameData2 = BatteryGameData + BatteryGameDataLength;
    private const int BatteryGameData2Length = 0x71;
    private const int BatteryChecksum = 0x7FFD;
    private const int BatteryRivalName = BatteryGameData + (AddressRivalName - AddressPlayerName); // PKHaX

    /// PKHaX: the cartridge is MBC3 with a timer, so emulators append clock data to the 32 KB of RAM (mGBA writes 48 bytes; 16 and 44 are the other common sizes).
    private static ReadOnlySpan<int> ClockFooterLengths => [16, 44, 48];

    public static bool IsBatteryLength(int length) => length == BatterySize || ClockFooterLengths.Contains(length - BatterySize); // PKHaX

    /// PKHaX: bytes after the 32 KB of a battery file; they are kept as they were on every write.
    public int ClockFooterLength => IsBattery ? Data.Length - BatterySize : 0;

    private const int OffsetOTNames = 8 + (PartyLength * MonSize); // PKHaX
    private const int OffsetNicknames = OffsetOTNames + (PartyLength * NameLength);
    private const int OffsetDexJapanese = OffsetNicknames + (PartyLength * NameLength);
    private const int OffsetDexEnglish = OffsetNicknames + (PartyLength * 11);
    private const int DexLength = 32;
    private const int UnownLength = 26;
    private const int LanguageSpan = OffsetDexEnglish + (DexLength * 2) + UnownLength;

    public const int BattleSpecies = 0x00;
    public const int BattleLevel = 0x0D;
    public const int BattleType1 = 0x1E;
    public const int BattleType2 = 0x1F;

    public byte[] Data { get; }
    public int PartyOffset { get; }
    public bool IsBattery { get; }
    public string FilePath { get; set; } = string.Empty;
    public SaveStateFile? Container { get; }

    /// The language worked out once when the file was loaded; never Auto and never changed by an edit.
    public SW97Language DetectedLanguage { get; } // PKHaX
    public int LanguageScoreJapanese { get; }
    public int LanguageScoreEnglish { get; }

    /// Auto follows <see cref="DetectedLanguage"/>; Japanese or English overrides it for every name read and write.
    public SW97Language Language { get; set; } = SW97Language.Auto; // PKHaX

    public SW97Language EffectiveLanguage => Language == SW97Language.Auto ? DetectedLanguage : Language; // PKHaX

    private SW97Save(byte[] data, int partyOffset, bool battery, SaveStateFile? container = null)
    {
        Data = data;
        PartyOffset = partyOffset;
        IsBattery = battery;
        Container = container;
        int player = battery ? BatteryGameData : GetWramOffset(AddressPlayerName); // PKHaX
        int rival = battery ? BatteryRivalName : GetWramOffset(AddressRivalName);
        DetectedLanguage = DetectLanguage(data, partyOffset, player, rival, out int japanese, out int english);
        LanguageScoreJapanese = japanese;
        LanguageScoreEnglish = english;
        HasBatteryBox = battery && IsBatteryBoxValid(data); // PKHaX: the Save patch's box copy in bank 2
    }

    public static bool TryLoad(ReadOnlySpan<byte> input, string path, out SW97Save? result)
    {
        result = null;
        if (input.Length < BatteryParty + BatteryPartyLength)
            return false;

        if (IsBatteryLength(input.Length) && IsBatteryValid(input[..BatterySize])) // PKHaX: a clock footer stays in Data, untouched
        {
            result = new SW97Save(input.ToArray(), BatteryParty, true) { FilePath = path };
            return true;
        }

        if (SaveStateFile.TryParse(input, path, out var container) && container is not null && container.Kind != SaveStateKind.RawMemory)
        {
            if (container.WramOffset < 0)
                return false;
            int partyBase = container.GetGBOffset(AddressPartyCount);
            if (partyBase < 0 || !IsPartyShaped(container.State, partyBase))
                return false;
            var save = new SW97Save(container.State, partyBase, false, container) { FilePath = path };
            if (!save.IsWramAnchorValid)
                return false;
            result = save;
            return true;
        }

        if (SaveStateFile.IsCompressedContainer(input))
            return false;

        var data = input.ToArray();
        int offset = FindParty(data);
        if (offset < 0)
            return false;
        result = new SW97Save(data, offset, false) { FilePath = path };
        return result.IsWramAnchorValid;
    }

    private static bool IsBatteryValid(ReadOnlySpan<byte> data)
    {
        if (!IsPartyShaped(data, BatteryParty))
            return false;
        return data[BatteryChecksum] == Checksum(data.Slice(BatteryParty, BatteryPartyLength))
            && data[BatteryChecksum + 1] == Checksum(data.Slice(BatteryGameData2, BatteryGameData2Length))
            && data[BatteryChecksum + 2] == Checksum(data.Slice(BatteryGameData, BatteryGameDataLength));
    }

    private static int FindParty(ReadOnlySpan<byte> data)
    {
        int limit = data.Length - (8 + (PartyLength * MonSize));
        int found = -1;
        for (int i = 0; i < limit; i++)
        {
            if (!IsPartyShaped(data, i))
                continue;
            if (found >= 0)
                return found;
            found = i;
        }
        return found;
    }

    private static bool IsPartyShaped(ReadOnlySpan<byte> data, int offset)
    {
        if (offset < 0 || offset + 8 + (PartyLength * MonSize) > data.Length)
            return false;
        int count = data[offset];
        if (count is < 1 or > PartyLength)
            return false;
        if (data[offset + 1 + count] != 0xFF)
            return false;
        for (int i = 0; i < count; i++)
        {
            int species = data[offset + 1 + i];
            if (species is 0 or 0xFF)
                return false;
            int mon = offset + 8 + (i * MonSize);
            if (data[mon] != species)
                return false;
            if (data[mon + SW97Mon.OffsetLevel] == 0)
                return false;
        }
        return true;
    }

    private static byte Checksum(ReadOnlySpan<byte> data)
    {
        byte sum = 0;
        foreach (var b in data)
            sum += b;
        return (byte)~sum;
    }

    public int PartyCount
    {
        get => Data[PartyOffset];
        set
        {
            int count = Math.Clamp(value, 0, PartyLength);
            Data[PartyOffset] = (byte)count;
            for (int i = count; i < PartyLength; i++)
                Data[PartyOffset + 1 + i] = 0;
            Data[PartyOffset + 1 + count] = 0xFF;
        }
    }

    /// True when the loaded game is an English translation patch (retail Latin charset instead of the demo's Japanese one).
    public bool IsEnglish => EffectiveLanguage == SW97Language.English; // PKHaX

    /// PKHaX: scores independent signs of the Japanese and the English layout and charset; the higher score wins.
    public static SW97Language DetectLanguage(ReadOnlySpan<byte> data, int party, int playerName, int rivalName, out int japanese, out int english)
    {
        japanese = 0;
        english = 0;
        if (party < 0 || party + OffsetDexJapanese > data.Length)
            return SW97Language.Japanese;
        int count = Math.Min((int)data[party], PartyLength);

        if (party + LanguageSpan <= data.Length)
        {
            var ownedJ = data.Slice(party + OffsetDexJapanese, DexLength);
            var seenJ = data.Slice(party + OffsetDexJapanese + DexLength, DexLength);
            var ownedE = data.Slice(party + OffsetDexEnglish, DexLength);
            var seenE = data.Slice(party + OffsetDexEnglish + DexLength, DexLength);

            int partyJ = 0, partyE = 0;
            for (int i = 0; i < count; i++)
            {
                int species = data[party + 1 + i];
                if (species is 0 or > SW97Data.MaxSpeciesID)
                    continue;
                bool j = GetFlag(ownedJ, species - 1);
                bool e = GetFlag(ownedE, species - 1);
                if (j && !e)
                    partyJ++;
                if (e && !j)
                    partyE++;
            }
            japanese += Math.Min(partyJ, 3) * 2;
            english += Math.Min(partyE, 3) * 2;

            bool subsetJ = IsSubset(ownedJ, seenJ);
            bool subsetE = IsSubset(ownedE, seenE);
            if (subsetJ != subsetE)
            {
                if (subsetJ)
                    japanese += 4;
                else
                    english += 4;
            }

            bool tailJ = ((ownedJ[DexLength - 1] | seenJ[DexLength - 1]) & 0xF8) == 0;
            bool tailE = ((ownedE[DexLength - 1] | seenE[DexLength - 1]) & 0xF8) == 0;
            if (tailJ != tailE)
            {
                if (tailJ)
                    japanese += 4;
                else
                    english += 4;
            }

            if (data.Slice(party + OffsetDexJapanese, OffsetDexEnglish - OffsetDexJapanese).ContainsAnyExcept((byte)0))
                japanese += 3;
            else
                english += 1;

            bool listJ = IsUnownList(data.Slice(party + OffsetDexJapanese + (DexLength * 2), UnownLength));
            bool listE = IsUnownList(data.Slice(party + OffsetDexEnglish + (DexLength * 2), UnownLength));
            if (listJ != listE)
            {
                if (listJ)
                    japanese += 2;
                else
                    english += 2;
            }
        }

        Span<int> offsets = stackalloc int[2 + (PartyLength * 2)];
        Span<int> owners = stackalloc int[2 + (PartyLength * 2)];
        owners.Clear();
        int names = 0;
        if (playerName >= 0 && playerName + NameLength <= data.Length)
            offsets[names++] = playerName;
        if (rivalName >= 0 && rivalName + NameLength <= data.Length)
            offsets[names++] = rivalName;
        for (int i = 0; i < count; i++)
        {
            offsets[names++] = party + OffsetOTNames + (i * NameLength);
            owners[names] = data[party + 1 + i];
            offsets[names++] = party + OffsetNicknames + (i * NameLength);
        }

        int nameJ = 0, nameE = 0, read = 0;
        Span<byte> stored = stackalloc byte[NameLength];
        bool allLatin = true;
        for (int n = 0; n < names; n++)
        {
            var raw = data.Slice(offsets[n], NameLength);
            int length = raw.IndexOf((byte)0x50);
            if (length < 0)
                length = NameLength;
            if (length == 0 || raw[0] == 0)
                continue;
            bool repeat = false;
            for (int k = 0; k < n && !repeat; k++)
                repeat = owners[k] == owners[n] && raw.SequenceEqual(data.Slice(offsets[k], NameLength));
            if (repeat)
                continue;
            read++;
            bool latin = SW97Data.IsLatinText(raw[..length]);
            if (!latin)
            {
                allLatin = false;
                nameJ += 3;
            }
            else
            {
                if (Array.IndexOf(DefaultNamesJapanese, SW97Data.DecodeName(raw, false)) >= 0)
                    nameJ += 2;
                else if (Array.IndexOf(DefaultNamesEnglish, SW97Data.DecodeName(raw, true)) >= 0)
                    nameE += 2;
                if (length == NameLength)
                    nameE += 1;
            }
            int species = owners[n];
            if (species is 0 or > SW97Data.MaxSpeciesID)
                continue;
            if (SW97Data.TryEncodeName(SW97Data.SpeciesNamesJapanese[species], stored, false) && stored[..length].SequenceEqual(raw[..length]) && (length == NameLength || stored[length] == 0x50))
            {
                nameJ += 3;
            }
            else if (latin)
            {
                var text = SW97Data.DecodeName(raw, true);
                if (text.Length >= 3 && SW97Data.SpeciesNames[species].StartsWith(text, StringComparison.Ordinal))
                    nameE += 3;
            }
        }
        japanese += Math.Min(nameJ, 8);
        english += Math.Min(nameE, 8);

        if (english != japanese)
            return english > japanese ? SW97Language.English : SW97Language.Japanese;
        return read != 0 && allLatin ? SW97Language.English : SW97Language.Japanese;
    }

    private static readonly string[] DefaultNamesJapanese = ["サトシ", "シゲル"]; // PKHaX
    private static readonly string[] DefaultNamesEnglish = ["ASH", "KEN", "KOJI", "RED", "GOLD", "JACK"];

    private static bool GetFlag(ReadOnlySpan<byte> flags, int index) => (flags[index >> 3] & (1 << (index & 7))) != 0; // PKHaX

    private static bool IsSubset(ReadOnlySpan<byte> owned, ReadOnlySpan<byte> seen)
    {
        for (int i = 0; i < owned.Length; i++)
        {
            if ((owned[i] & ~seen[i]) != 0)
                return false;
        }
        return true;
    }

    private static bool IsUnownList(ReadOnlySpan<byte> list)
    {
        bool ended = false;
        foreach (var b in list)
        {
            if (b == 0)
                ended = true;
            else if (ended || b > UnownLength)
                return false;
        }
        return true;
    }

    public SW97Mon GetMon(int slot)
    {
        ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual((uint)slot, (uint)PartyLength);
        int mon = PartyOffset + 8 + (slot * MonSize);
        int ot = PartyOffset + OffsetOTNames + (slot * NameLength); // PKHaX
        int nick = PartyOffset + OffsetNicknames + (slot * NameLength);
        return new SW97Mon(Data, mon, ot, nick) { Owner = this }; // PKHaX: follows a later language switch
    }

    public void SyncSpeciesList()
    {
        int count = PartyCount;
        for (int i = 0; i < count; i++)
            Data[PartyOffset + 1 + i] = (byte)GetMon(i).Species;
        Data[PartyOffset + 1 + count] = 0xFF;
    }

    public void InitializeSlot(int slot)
    {
        var mon = GetMon(slot);
        mon.Clear();
        mon.NicknameRaw.Fill(0x50); // PKHaX: the species name is written in the save's language
        mon.ApplyDisguise(1, true);
        mon.Level = 5;
        mon.Happiness = 70;
        if (slot != 0)
        {
            var donor = GetMon(0);
            donor.OTNameRaw.CopyTo(mon.OTNameRaw);
        }
        else
        {
            mon.OTNameRaw.Fill(0x50);
        }
    }

    public int WramBase => PartyOffset - (AddressPartyCount - WramStart);

    private int GetWramOffset(int address)
    {
        int offset = WramBase + (address - WramStart);
        if (offset < 0 || offset + 0x20 > Data.Length)
            return -1;
        return offset;
    }

    public bool IsWramAnchorValid
    {
        get
        {
            if (IsBattery)
                return false;
            int offset = GetWramOffset(AddressPlayerName);
            if (offset < 0)
                return false;
            return SW97Data.IsCleanName(Data.AsSpan(offset, NameLength));
        }
    }

    public string PlayerName
    {
        get
        {
            int offset = GetWramOffset(AddressPlayerName);
            return offset < 0 ? string.Empty : SW97Data.DecodeName(Data.AsSpan(offset, NameLength), IsEnglish);
        }
    }

    public Span<byte> GetBattleMon(bool enemy)
    {
        int offset = GetWramOffset(enemy ? AddressEnemyMon : AddressBattleMon);
        return offset < 0 ? [] : Data.AsSpan(offset, 0x20);
    }

    public bool IsBattleActive
    {
        get
        {
            if (IsBattery)
                return false;
            var battler = GetBattleMon(false);
            if (battler.Length == 0)
                return false;
            int species = battler[BattleSpecies];
            int level = battler[BattleLevel];
            if (species == 0 || level == 0)
                return false;
            for (int i = 0; i < PartyCount; i++)
            {
                var mon = GetMon(i);
                if (mon.Species == species && mon.Level == level)
                    return true;
            }
            return false;
        }
    }

    public void FixChecksums()
    {
        if (!IsBattery)
            return;
        FixBoxChecksum(); // PKHaX
        Data[BatteryChecksum] = Checksum(Data.AsSpan(BatteryParty, BatteryPartyLength));
        Data[BatteryChecksum + 1] = Checksum(Data.AsSpan(BatteryGameData2, BatteryGameData2Length));
        Data[BatteryChecksum + 2] = Checksum(Data.AsSpan(BatteryGameData, BatteryGameDataLength));
    }

    public byte[] PrepareForWrite()
    {
        SyncSpeciesList();
        FixChecksums();
        return Container?.Serialize() ?? Data;
    }

    public void Export(string path)
    {
        var output = PrepareForWrite();
        if (path == FilePath && !File.Exists(path + ".bak"))
            File.Copy(path, path + ".bak");
        File.WriteAllBytes(path, output);
    }
}
