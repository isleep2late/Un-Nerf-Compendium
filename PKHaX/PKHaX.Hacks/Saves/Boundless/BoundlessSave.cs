using System;
using System.Collections.Generic;
using System.Security.Cryptography;
using PKHeX.Core;
using static System.Buffers.Binary.BinaryPrimitives;

namespace PKHaX.Hacks.Saves.Boundless;

public sealed class BoundlessSave : SAV5B2W2, IBoxDetailName, IBoxDetailWallpaper
{
    public const string VariantId = "boundless-b2";
    public const int FileSize = 0x100000;
    public const int BackupOffset = 0xC5000;
    public const int CopyLength = 0x362C4;
    public const int ChecksumTableOffset = 0x36200;
    public const int ChecksumTableLength = 90 * 2;
    public const int ModuleOffsetA = 0x80000;
    public const int ModuleOffsetB = 0xA0000;
    public const ushort UnknownRaw = 0x8000;

    private const int ChecksumFooter = ChecksumTableOffset + ChecksumTableLength + 0xE;
    private const int VanillaBlocks = 73;
    private const int StoredSize = 0x88;
    private const ushort LastBlack2Species = 649;
    private const int VanillaBoxes = 24;
    private const int ExtraBoxes = 16;
    private const int ExtraBoxOffset = 0x25F00;
    private const int ExtraBoxStride = 0x1000;
    private const int ExtraBoxLength = 0xFF0;
    private const int ExtraInfoOffset = 0x35F00;
    private const int ExtraInfoLength = 0x290;
    private const int ExtraNameStride = 0x28;
    private const int ExtraWallpaperOffset = 0x280;
    private const int BoundBlocks = 90;
    private const int ModuleHeaderSize = 0x80;
    private const int ModuleLengthOffset = 0xC;
    private const int ModuleSequenceOffset = 0x14;
    private const int ModuleBindingOffset = 0x34;
    private const int ModuleHashOffset = 0x54;
    private const int ModuleMaxLength = 0x20000 - 0x10 - ModuleHeaderSize;
    private const int DigestLength = 32;

    private static ReadOnlySpan<byte> ModuleMagic => "B2DEXEXT"u8;
    private static ReadOnlySpan<byte> BindingPrefix => "B2DEX-native-v2\0"u8;

    private readonly BlockInfoNDS[] blocks;
    private int activeModule;

    public BoundlessTables Tables { get; }

    public BoundlessSave(Memory<byte> data, BoundlessTables tables) : base(data)
    {
        ArgumentNullException.ThrowIfNull(tables);
        if (data.Length != FileSize)
            throw new ArgumentException($"a Boundless save is 0x{FileSize:X} bytes, not 0x{data.Length:X}.", nameof(data));
        Tables = tables;
        blocks = BuildBlocks(Blocks.BlockInfo);
        activeModule = FindActiveModule();
    }

    private BoundlessSave(Memory<byte> data, BoundlessTables tables, int module) : this(data, tables) => activeModule = module;

    public static bool IsBoundless(ReadOnlySpan<byte> data) =>
        data.Length == FileSize && IsValidCopy(data, 0) && (IsModule(data, ModuleOffsetA) || IsModule(data, ModuleOffsetB));

    public static bool HasModule(ReadOnlySpan<byte> data) => data.Length == FileSize && (IsModule(data, ModuleOffsetA) || IsModule(data, ModuleOffsetB));

    public static string? Problem(ReadOnlySpan<byte> data)
    {
        if (data.Length != FileSize)
            return $"the file is 0x{data.Length:X} bytes, and a Boundless save is 0x{FileSize:X}";
        if (!IsModule(data, ModuleOffsetA) && !IsModule(data, ModuleOffsetB))
            return "the file has no Boundless extension module at 0x80000 or 0xA0000";
        if (!IsValidCopy(data, 0))
            return IsValidCopy(data, BackupOffset)
                ? "the main copy of the save is damaged and only the backup copy checks out; load it in the game once so the game restores it, then open it here"
                : "neither copy of the save checks out";
        return null;
    }

    public static bool IsValidCopy(ReadOnlySpan<byte> data, int offset)
    {
        if (data.Length < offset + CopyLength)
            return false;
        var table = data.Slice(offset + ChecksumTableOffset, ChecksumTableLength);
        if (Checksums.CRC16_CCITT(table) != ReadUInt16LittleEndian(data[(offset + ChecksumFooter)..]))
            return false;
        var first = Checksums.CRC16_CCITT(data.Slice(offset, 0x3E0));
        if (first != ReadUInt16LittleEndian(data[(offset + 0x3E2)..]) || first != ReadUInt16LittleEndian(table))
            return false;
        return (GameVersion)data[offset + 0x19400 + 0x1F] is GameVersion.B2 or GameVersion.W2;
    }

    private static bool IsModule(ReadOnlySpan<byte> data, int offset)
    {
        if (offset + ModuleHeaderSize > data.Length)
            return false;
        var header = data.Slice(offset, ModuleHeaderSize);
        return header[..ModuleMagic.Length].SequenceEqual(ModuleMagic)
            && ReadUInt16LittleEndian(header[8..]) == 1
            && ReadUInt16LittleEndian(header[0xA..]) == ModuleHeaderSize
            && ReadUInt32LittleEndian(header[ModuleLengthOffset..]) <= ModuleMaxLength;
    }

    private static BlockInfoNDS[] BuildBlocks(IReadOnlyList<BlockInfoNDS> vanilla)
    {
        var list = new List<BlockInfoNDS>(BoundBlocks + 1);
        for (var i = 0; i < VanillaBlocks; i++)
        {
            var b = vanilla[i];
            list.Add(new BlockInfoNDS(b.Offset, b.Length, b.Offset + b.Length + 2, ChecksumTableOffset + (i * 2)));
        }
        for (var i = 0; i < ExtraBoxes; i++)
        {
            var ofs = ExtraBoxOffset + (i * ExtraBoxStride);
            list.Add(new BlockInfoNDS(ofs, ExtraBoxLength, ofs + ExtraBoxLength + 2, ChecksumTableOffset + ((VanillaBlocks + i) * 2)));
        }
        list.Add(new BlockInfoNDS(ExtraInfoOffset, ExtraInfoLength, ExtraInfoOffset + ExtraInfoLength + 2, ChecksumTableOffset + ((BoundBlocks - 1) * 2)));
        list.Add(new BlockInfoNDS(ChecksumTableOffset, ChecksumTableLength, ChecksumFooter, ChecksumFooter));
        return [.. list];
    }

    public override IReadOnlyList<BlockInfo> AllBlocks => blocks;
    protected override SAV5B2W2 CloneInternal() => new BoundlessSave(Data.ToArray(), Tables, activeModule);

    public override ushort MaxSpeciesID => BoundlessTables.MaxSpecies;
    public override ushort MaxMoveID => Tables.MaxMove;
    public override int MaxAbilityID => Tables.MaxAbility;
    public override int MaxItemID => Tables.MaxItem;
    public override int BoxCount => VanillaBoxes + ExtraBoxes;

    public override int GetBoxOffset(int box) =>
        box < VanillaBoxes ? base.GetBoxOffset(box) : ExtraBoxOffset + ((box - VanillaBoxes) * ExtraBoxStride);

    private Span<byte> ExtraName(int box) => Data.Slice(ExtraInfoOffset + ((box - VanillaBoxes) * ExtraNameStride), ExtraNameStride);
    private int ExtraWallpaper(int box) => ExtraInfoOffset + ExtraWallpaperOffset + (box - VanillaBoxes);

    public new string GetBoxName(int box) => box < VanillaBoxes ? base.GetBoxName(box) : box < BoxCount ? GetString(ExtraName(box)) : string.Empty;

    public new void SetBoxName(int box, ReadOnlySpan<char> value)
    {
        if (box < VanillaBoxes)
            base.SetBoxName(box, value);
        else if (box < BoxCount)
            SetString(ExtraName(box), value, 13, StringConverterOption.ClearZero);
    }

    public new int GetBoxWallpaper(int box) => box < VanillaBoxes ? base.GetBoxWallpaper(box) : box < BoxCount ? Data[ExtraWallpaper(box)] : 0;

    public new void SetBoxWallpaper(int box, int value)
    {
        if (box < VanillaBoxes)
            base.SetBoxWallpaper(box, value);
        else if (box < BoxCount)
            Data[ExtraWallpaper(box)] = (byte)value;
    }

    protected override void DecryptPKM(Span<byte> data)
    {
        base.DecryptPKM(data);
        var raw = ReadUInt16LittleEndian(data[8..]);
        var nat = Tables.ToNational(raw);
        if (nat == raw)
            return;
        WriteUInt16LittleEndian(data[8..], nat);
        WriteUInt16LittleEndian(data[6..], Checksums.Add16(data[8..StoredSize]));
    }

    protected override void WriteSlotStored(PKM pk, Span<byte> data, bool raw = false) => base.WriteSlotStored(ForGame(pk), data, raw);

    protected override void WriteSlotParty(PKM pk, Span<byte> data, bool raw = false) => base.WriteSlotParty(ForGame(pk), data, raw);

    private PKM ForGame(PKM pk)
    {
        if (!Tables.TryToRaw(pk.Species, out var raw))
            throw new ArgumentException($"species {pk.Species} is not in Boundless Black 2.", nameof(pk));
        for (var i = 0; i < 4; i++)
        {
            var move = pk.GetMove(i);
            if (move > Tables.MaxMove)
                throw new ArgumentException($"move {move} is past Boundless Black 2's last move ({Tables.MaxMove}).", nameof(pk));
        }
        if (raw == pk.Species)
            return pk;
        var clone = pk.Clone();
        var valid = clone.ChecksumValid;
        clone.Species = raw;
        if (valid)
            clone.RefreshChecksum();
        return clone;
    }

    protected override void SetDex(PKM pk)
    {
        if (pk.Species <= LastBlack2Species)
            base.SetDex(pk);
    }

    public override bool GetCaught(ushort species) => species <= LastBlack2Species && base.GetCaught(species);
    public override bool GetSeen(ushort species) => species <= LastBlack2Species && base.GetSeen(species);

    protected override void SetChecksums()
    {
        base.SetChecksums();
        Rebind();
        Data[..CopyLength].CopyTo(Data.Slice(BackupOffset, CopyLength));
    }

    public override bool ChecksumsValid => base.ChecksumsValid && IsBindingValid;

    public override string ChecksumInfo => base.ChecksumInfo + Environment.NewLine +
        (activeModule < 0 ? "Boundless module: not found." : $"Boundless module @ 0x{activeModule:X5}: {(IsBindingValid ? "bound" : "not bound")}");

    public void ComputeBinding(Span<byte> result)
    {
        using var sha = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        sha.AppendData(BindingPrefix);
        Span<byte> index = stackalloc byte[8];
        for (var i = 0; i < BoundBlocks; i++)
        {
            var block = blocks[i];
            WriteUInt32LittleEndian(index, (uint)i);
            WriteUInt32LittleEndian(index[4..], (uint)block.Length);
            sha.AppendData(index);
            sha.AppendData(Data.Slice(block.Offset, block.Length));
        }
        sha.AppendData(Data.Slice(ChecksumTableOffset, ChecksumTableLength + 0x10));
        sha.GetHashAndReset(result);
    }

    private void ComputeModuleHash(int offset, Span<byte> result)
    {
        using var sha = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
        Span<byte> header = stackalloc byte[ModuleHeaderSize];
        Data.Slice(offset, ModuleHeaderSize).CopyTo(header);
        header.Slice(ModuleHashOffset, DigestLength).Clear();
        sha.AppendData(header);
        var length = (int)ReadUInt32LittleEndian(Data[(offset + ModuleLengthOffset)..]);
        sha.AppendData(Data.Slice(offset + ModuleHeaderSize, length));
        sha.GetHashAndReset(result);
    }

    private int FindActiveModule()
    {
        Span<byte> expected = stackalloc byte[DigestLength];
        ComputeBinding(expected);
        var best = -1;
        uint bestSequence = 0;
        foreach (var offset in (ReadOnlySpan<int>)[ModuleOffsetA, ModuleOffsetB])
        {
            if (!IsModule(Data, offset))
                continue;
            if (Data.Slice(offset + ModuleBindingOffset, DigestLength).SequenceEqual(expected))
                return offset;
            var sequence = ReadUInt32LittleEndian(Data[(offset + ModuleSequenceOffset)..]);
            if (best < 0 || sequence > bestSequence)
            {
                best = offset;
                bestSequence = sequence;
            }
        }
        return best;
    }

    public int ActiveModule => activeModule;

    public bool IsBindingValid
    {
        get
        {
            if (activeModule < 0)
                return false;
            Span<byte> digest = stackalloc byte[DigestLength];
            ComputeBinding(digest);
            if (!Data.Slice(activeModule + ModuleBindingOffset, DigestLength).SequenceEqual(digest))
                return false;
            ComputeModuleHash(activeModule, digest);
            return Data.Slice(activeModule + ModuleHashOffset, DigestLength).SequenceEqual(digest);
        }
    }

    private void Rebind()
    {
        if (activeModule < 0)
            return;
        Span<byte> digest = stackalloc byte[DigestLength];
        ComputeBinding(digest);
        digest.CopyTo(Data.Slice(activeModule + ModuleBindingOffset, DigestLength));
        ComputeModuleHash(activeModule, digest);
        digest.CopyTo(Data.Slice(activeModule + ModuleHashOffset, DigestLength));
    }
}
