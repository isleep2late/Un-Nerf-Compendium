using System;
using System.Collections.Generic;

namespace PKHeX.Core;

/// PKHaX: Space World '97 box, Pokedex, bag, money, badges and the Un-Nerf "Demo cleared" marker.
/// Addresses from the pret pokegold-spaceworld .sym files (identical in all eight builds).
public sealed partial class SW97Save
{
    public const int BoxCapacity = 30;
    public const int BoxMonSize = 32;
    public const int BoxLength = 0x548;
    public const int BoxSpeciesOffset = 1;
    public const int BoxMonsOffset = 0x20;
    public const int BoxOTOffset = BoxMonsOffset + (BoxCapacity * BoxMonSize);
    public const int BoxNicknameOffset = BoxOTOffset + (BoxCapacity * NameLength);

    public const int PokedexLength = 0x20;
    public const int BagCapacity = 20;
    public const int KeyItemCapacity = 20;
    public const int MaxItemCount = 99;
    public const int MaxMoney = 999_999;

    private const int AddressGameData = 0xCE67;
    private const int AddressMoney = 0xD15D;
    private const int AddressJohtoBadges = 0xD163;
    private const int AddressKantoBadges = 0xD164;
    private const int AddressBag = 0xD19E;
    private const int AddressKeyItems = 0xD1C8;
    // PKHaX: the Pokedex follows the party block ($D81A in the Japanese layout); the English patch's longer names move it, see Caught/Seen.
    private const int AddressBox = 0xDA83;

    private const int BatteryBox = 0x4000;
    private const int BatteryBoxChecksum = 0x7FFC;

    /// PKHaX: SRAM bank 1 $BFF0-$BFF3 (plan section 2.2, candidate). Must match the Un-Nerf ROM patch.
    public const int DemoClearedOffset = 0x3FF0;
    public static ReadOnlySpan<byte> DemoClearedSignature => "UNRF"u8;

    public bool HasBatteryBox { get; }

    private static bool IsBatteryBoxValid(ReadOnlySpan<byte> data)
    {
        if (data.Length < BatterySize)
            return false;
        var box = data.Slice(BatteryBox, BoxLength);
        if (box[0] > BoxCapacity || box[BoxSpeciesOffset + box[0]] != 0xFF)
            return false;
        return data[BatteryBoxChecksum] == Checksum(box);
    }

    private int GetAddressOffset(int address, int length)
    {
        if (IsBattery)
        {
            if (address >= AddressGameData && address + length <= AddressGameData + BatteryGameDataLength)
                return BatteryGameData + (address - AddressGameData);
            if (address >= AddressPartyCount && address + length <= AddressPartyCount + BatteryPartyLength)
                return BatteryParty + (address - AddressPartyCount);
            if (address == AddressBox && length <= BoxLength)
                return BatteryBox;
            return -1;
        }
        int offset = WramBase + (address - WramStart);
        if (offset < 0 || offset + length > Data.Length)
            return -1;
        return offset;
    }

    private Span<byte> GetRegion(int address, int length)
    {
        int offset = GetAddressOffset(address, length);
        return offset < 0 ? [] : Data.AsSpan(offset, length);
    }

    /// PKHaX: box names are 6 bytes in the Japanese layout; the English patch's box layout is not known, so its box stays closed.
    public bool IsBoxReadable => !IsEnglish && GetRegion(AddressBox, BoxLength).Length != 0 && (!IsBattery || HasBatteryBox || Data[BatteryBox] <= BoxCapacity);

    public bool IsBoxEditable => !IsEnglish && (IsBattery ? HasBatteryBox : GetRegion(AddressBox, BoxLength).Length != 0); // PKHaX

    public string BoxNote => IsEnglish ? "English-patch file: the box layout with English names is not known, so the box is not shown." // PKHaX
        : IsBattery
        ? HasBatteryBox
            ? "Box from the Save patch's copy (bank 2); its checksum at 0x7FFC is rewritten on save."
            : "This battery file has no Save-patch box checksum, so the box is shown read-only."
        : "Box from WRAM wBox ($DA83). The demo's PC only opens in debug field mode.";

    private Span<byte> Box => GetRegion(AddressBox, BoxLength);

    public int BoxCount
    {
        get => Box.Length == 0 ? 0 : Math.Min((int)Box[0], BoxCapacity);
        set
        {
            var box = Box;
            if (box.Length == 0)
                return;
            int count = Math.Clamp(value, 0, BoxCapacity);
            box[0] = (byte)count;
            for (int i = count; i < BoxCapacity; i++)
                box[BoxSpeciesOffset + i] = 0;
            box[BoxSpeciesOffset + count] = 0xFF;
        }
    }

    public SW97BoxMon GetBoxMon(int slot)
    {
        ArgumentOutOfRangeException.ThrowIfGreaterThanOrEqual((uint)slot, (uint)BoxCapacity);
        int start = GetAddressOffset(AddressBox, BoxLength);
        if (start < 0)
            throw new InvalidOperationException("This file holds no box.");
        return new SW97BoxMon(Data, start + BoxMonsOffset + (slot * BoxMonSize), start + BoxOTOffset + (slot * NameLength), start + BoxNicknameOffset + (slot * NameLength)) { English = IsEnglish };
    }

    public void SyncBoxSpeciesList()
    {
        var box = Box;
        if (box.Length == 0)
            return;
        int count = BoxCount;
        for (int i = 0; i < count; i++)
            box[BoxSpeciesOffset + i] = (byte)GetBoxMon(i).Species;
        box[BoxSpeciesOffset + count] = 0xFF;
    }

    public bool TryAddBoxMon(int species, int level, out string why)
    {
        why = string.Empty;
        if (!IsBoxEditable)
        {
            why = "The box in this file cannot be written; nothing was changed.";
            return false;
        }
        if (BoxCount >= BoxCapacity)
        {
            why = "The box is full (30); nothing was changed.";
            return false;
        }
        int slot = BoxCount;
        BoxCount = slot + 1;
        var mon = GetBoxMon(slot);
        mon.Clear();
        mon.Species = species;
        mon.Level = Math.Clamp(level, 1, 100);
        mon.Happiness = 70;
        if (PartyCount > 0)
        {
            var donor = GetMon(0);
            donor.OTNameRaw.CopyTo(mon.OTNameRaw);
            mon.OTID = donor.OTID;
        }
        else
        {
            mon.OTNameRaw.Fill(0x50);
        }
        mon.NicknameRaw.Fill(0x50);
        var name = IsEnglish ? SW97Data.SpeciesNames[species] : SW97Data.SpeciesNamesJapanese[species];
        if (name.Length != 0)
            SW97Data.TryEncodeName(name, mon.NicknameRaw, IsEnglish);
        SyncBoxSpeciesList();
        return true;
    }

    public void FixBoxChecksum()
    {
        if (!IsBattery || !HasBatteryBox)
            return;
        SyncBoxSpeciesList();
        Data[BatteryBoxChecksum] = Checksum(Data.AsSpan(BatteryBox, BoxLength));
    }

    private int DexOffset => PartyOffset + (IsEnglish ? OffsetDexEnglish : OffsetDexJapanese); // PKHaX: same offsets the language detection reads
    private Span<byte> Caught => DexOffset + (PokedexLength * 2) <= Data.Length ? Data.AsSpan(DexOffset, PokedexLength) : []; // PKHaX
    private Span<byte> Seen => DexOffset + (PokedexLength * 2) <= Data.Length ? Data.AsSpan(DexOffset + PokedexLength, PokedexLength) : []; // PKHaX

    public bool HasPokedex => Caught.Length != 0 && Seen.Length != 0;

    private static bool GetDexFlag(ReadOnlySpan<byte> flags, int species) // PKHaX: species-numbered; SW97Save.GetFlag is bit-numbered
    {
        int bit = species - 1;
        return flags.Length != 0 && (uint)bit < SW97Data.MaxSpeciesID && (flags[bit >> 3] & (1 << (bit & 7))) != 0;
    }

    private static void SetDexFlag(Span<byte> flags, int species, bool value) // PKHaX
    {
        int bit = species - 1;
        if (flags.Length == 0 || (uint)bit >= SW97Data.MaxSpeciesID)
            return;
        if (value)
            flags[bit >> 3] |= (byte)(1 << (bit & 7));
        else
            flags[bit >> 3] &= (byte)~(1 << (bit & 7));
    }

    public bool GetCaught(int species) => GetDexFlag(Caught, species);
    public bool GetSeen(int species) => GetDexFlag(Seen, species);

    public void SetCaught(int species, bool value)
    {
        SetDexFlag(Caught, species, value);
        if (value)
            SetDexFlag(Seen, species, true);
    }

    public void SetSeen(int species, bool value) => SetDexFlag(Seen, species, value);

    public void RegisterOwned()
    {
        for (int i = 0; i < PartyCount; i++)
            SetCaught(GetMon(i).Species, true);
        if (!IsBoxReadable)
            return;
        for (int i = 0; i < BoxCount; i++)
            SetCaught(GetBoxMon(i).Species, true);
    }

    public void FillPokedex(bool caught, bool includeUnsafe)
    {
        for (int s = 1; s <= SW97Data.MaxSpeciesID; s++)
        {
            if (!includeUnsafe && SW97Legality.IsBlockedSpecies(s))
                continue;
            SetSeen(s, true);
            if (caught)
                SetCaught(s, true);
        }
    }

    public int Money
    {
        get
        {
            var m = GetRegion(AddressMoney, 3);
            return m.Length == 0 ? 0 : (m[0] << 16) | (m[1] << 8) | m[2];
        }
        set
        {
            var m = GetRegion(AddressMoney, 3);
            if (m.Length == 0)
                return;
            int v = Math.Clamp(value, 0, MaxMoney);
            m[0] = (byte)(v >> 16);
            m[1] = (byte)(v >> 8);
            m[2] = (byte)v;
        }
    }

    public int JohtoBadges
    {
        get { var b = GetRegion(AddressJohtoBadges, 1); return b.Length == 0 ? 0 : b[0]; }
        set { var b = GetRegion(AddressJohtoBadges, 1); if (b.Length != 0) b[0] = (byte)value; }
    }

    public int KantoBadges
    {
        get { var b = GetRegion(AddressKantoBadges, 1); return b.Length == 0 ? 0 : b[0]; }
        set { var b = GetRegion(AddressKantoBadges, 1); if (b.Length != 0) b[0] = (byte)value; }
    }

    public bool HasBag => GetRegion(AddressBag, 1 + (BagCapacity * 2) + 1).Length != 0;

    public List<(int Item, int Count)> GetBagItems()
    {
        var list = new List<(int, int)>();
        var bag = GetRegion(AddressBag, 1 + (BagCapacity * 2) + 1);
        if (bag.Length == 0)
            return list;
        int count = Math.Min((int)bag[0], BagCapacity);
        for (int i = 0; i < count; i++)
        {
            int item = bag[1 + (i * 2)];
            if (item is 0 or 0xFF)
                break;
            list.Add((item, bag[2 + (i * 2)]));
        }
        return list;
    }

    public void SetBagItems(IReadOnlyList<(int Item, int Count)> items)
    {
        var bag = GetRegion(AddressBag, 1 + (BagCapacity * 2) + 1);
        if (bag.Length == 0)
            return;
        int n = 0;
        foreach (var (item, count) in items)
        {
            if (n >= BagCapacity)
                break;
            if (item is 0 or 0xFF || count <= 0)
                continue;
            bag[1 + (n * 2)] = (byte)item;
            bag[2 + (n * 2)] = (byte)Math.Min(count, MaxItemCount);
            n++;
        }
        bag[0] = (byte)n;
        bag[1 + (n * 2)] = 0xFF;
    }

    public bool TryAddBagItem(int item, int count, out string why)
    {
        why = string.Empty;
        if (!HasBag)
        {
            why = "This file has no bag that PKHaX can find; nothing was changed.";
            return false;
        }
        var items = GetBagItems();
        int at = items.FindIndex(x => x.Item == item);
        if (at >= 0)
        {
            if (items[at].Count >= MaxItemCount)
            {
                why = "You already hold " + MaxItemCount + " of that item, the most the bag keeps; nothing was changed.";
                return false;
            }
            items[at] = (item, Math.Min(MaxItemCount, items[at].Count + count));
        }
        else
        {
            if (items.Count >= BagCapacity)
            {
                why = "The bag is full (20 kinds of item); nothing was changed.";
                return false;
            }
            items.Add((item, Math.Min(MaxItemCount, count)));
        }
        SetBagItems(items);
        return true;
    }

    public List<int> GetKeyItems()
    {
        var list = new List<int>();
        var keys = GetRegion(AddressKeyItems, 1 + KeyItemCapacity + 1);
        if (keys.Length == 0)
            return list;
        int count = Math.Min((int)keys[0], KeyItemCapacity);
        for (int i = 0; i < count; i++)
        {
            int item = keys[1 + i];
            if (item is 0 or 0xFF)
                break;
            list.Add(item);
        }
        return list;
    }

    public bool TryAddKeyItem(int item, out string why)
    {
        why = string.Empty;
        var keys = GetRegion(AddressKeyItems, 1 + KeyItemCapacity + 1);
        if (keys.Length == 0)
        {
            why = "This file has no key item pocket that PKHaX can find; nothing was changed.";
            return false;
        }
        var list = GetKeyItems();
        if (list.Contains(item))
        {
            why = "You already have that key item; nothing was changed.";
            return false;
        }
        if (list.Count >= KeyItemCapacity)
        {
            why = "The key item pocket is full; nothing was changed.";
            return false;
        }
        list.Add(item);
        keys[0] = (byte)list.Count;
        for (int i = 0; i < list.Count; i++)
            keys[1 + i] = (byte)list[i];
        keys[1 + list.Count] = 0xFF;
        return true;
    }

    public bool CanMarkDemoCleared => IsBattery;

    public bool IsDemoCleared
    {
        get => IsBattery && Data.AsSpan(DemoClearedOffset, DemoClearedSignature.Length).SequenceEqual(DemoClearedSignature);
        set
        {
            if (!IsBattery)
                return;
            var dest = Data.AsSpan(DemoClearedOffset, DemoClearedSignature.Length);
            if (value)
                DemoClearedSignature.CopyTo(dest);
            else
                dest.Clear();
        }
    }
}

/// PKHaX: one 32 byte Space World '97 box entry (the party struct without the battle stats).
public sealed class SW97BoxMon(byte[] data, int offset, int otOffset, int nicknameOffset)
{
    public bool English { get; init; }

    private Span<byte> Raw => data.AsSpan(offset, SW97Save.BoxMonSize);
    public Span<byte> OTNameRaw => data.AsSpan(otOffset, SW97Save.NameLength);
    public Span<byte> NicknameRaw => data.AsSpan(nicknameOffset, SW97Save.NameLength);

    public int Species { get => Raw[SW97Mon.OffsetSpecies]; set => Raw[SW97Mon.OffsetSpecies] = (byte)value; }
    public int HeldItem { get => Raw[SW97Mon.OffsetItem]; set => Raw[SW97Mon.OffsetItem] = (byte)value; }
    public int Level { get => Raw[SW97Mon.OffsetLevel]; set => Raw[SW97Mon.OffsetLevel] = (byte)value; }
    public int Happiness { get => Raw[SW97Mon.OffsetHappiness]; set => Raw[SW97Mon.OffsetHappiness] = (byte)value; }
    public int OTID { get => (Raw[SW97Mon.OffsetOTID] << 8) | Raw[SW97Mon.OffsetOTID + 1]; set { Raw[SW97Mon.OffsetOTID] = (byte)(value >> 8); Raw[SW97Mon.OffsetOTID + 1] = (byte)value; } }

    public int DVs
    {
        get => (Raw[SW97Mon.OffsetDVs] << 8) | Raw[SW97Mon.OffsetDVs + 1];
        set { Raw[SW97Mon.OffsetDVs] = (byte)(value >> 8); Raw[SW97Mon.OffsetDVs + 1] = (byte)value; }
    }

    public bool IsShiny => SW97Legality.IsShinyDVs(DVs);

    public int GetMove(int index) => Raw[SW97Mon.OffsetMoves + index];

    public void SetMove(int index, int move, int ppUps = 0)
    {
        Raw[SW97Mon.OffsetMoves + index] = (byte)move;
        int ups = Math.Clamp(ppUps, 0, 3);
        Raw[SW97Mon.OffsetPP + index] = move == 0 ? (byte)0 : (byte)(SW97Data.GetMaxPP(move, ups) | (ups << 6));
    }

    public string Nickname => SW97Data.DecodeName(NicknameRaw, English);
    public string OTName => SW97Data.DecodeName(OTNameRaw, English);

    public void Clear() => Raw.Clear();
}
