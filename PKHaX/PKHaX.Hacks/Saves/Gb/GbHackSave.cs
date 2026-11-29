using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using PKHaX.Hacks.Records;
using PKHaX.Hacks.Saves.Gen3;

namespace PKHaX.Hacks.Saves.Gb;

public sealed record GbChecksumRule(string Name, int SumStart, int SumEnd, int ChecksumAt, int Width, int? MirrorDelta);

public sealed record GbPartyPlace(int Offset, int Count, bool Stock);

public sealed class GbHackSave : HackSave
{
    public const string Gen1VariantId = "gb1-hack/1";
    public const string Gen2VariantId = "gb2-hack/1";
    public const string Gen1Family = "gb1-hack";
    public const string Gen2Family = "gb2-hack";
    public const string StockRule = "Stock";
    public const string TailRule = "TailFill";
    public const string MarkRule = "CheckValue";
    public const string NoStride = "none";

    public const int PartySlots = 6;
    public const int NameWidth = 11;
    public const int HeaderSize = 8;
    public const int MinFile = 0x8000;
    public const int BankStart = 0x2000;
    public const int BankEnd = 0x4000;
    public const int MinTail = 16;
    public const byte ListEnd = 0xFF;
    public const byte EggInList = 0xFD;

    public const int Gen1SumStart = 0x2598;
    public const int Gen1StockChecksum = 0x3523;
    public const int Gen1StockParty = 0x2F2C;
    public const int Gen1StockMoney = 0x25F3;
    public const int Gen1StockTid = 0x2605;

    public const int Gen2CheckValue1At = 0x2008;
    public const byte Gen2CheckValue1 = 99;
    public const byte Gen2CheckValue2 = 127;
    public const int Gen2SumStart = 0x2009;
    public const int Gen2StockSumEnd = 0x2B83;
    public const int Gen2StockChecksum = 0x2D0D;
    public const int Gen2StockParty = 0x2865;
    public const int Gen2StockMoney = 0x23DC;
    public const int Gen2NameAt = 0x200B;
    public const int Gen2MirrorDelta = -0xE00;

    public const string Source = "pokered ram/sram.asm (Save Data: sPlayerName, sMainData, sSpriteData, sPartyData, sCurBoxData, sTileAnimations, then sMainDataCheckSum) and engine/menus/save.asm (CalcCheckSum over sGameData to sGameDataEnd, complemented); pokecrystal ram/sram.asm (Save: sOptions, sCheckValue1, sGameData to sGameDataEnd, padding, sChecksum, sCheckValue2; Backup Save in bank 0 with the same shape) and constants/misc_constants.asm (SAVE_CHECK_VALUE_1 = 99, SAVE_CHECK_VALUE_2 = 127); the party is count, six species bytes, 0xFF, six party records, six OT names, six nicknames (macros/ram.asm)";

    private readonly byte[] file;
    private readonly HackMon?[] party = new HackMon?[PartySlots];
    private readonly Dictionary<int, string> partyRefused = [];
    private readonly Dictionary<int, byte[]> edits = [];
    private readonly IHackRecordCodec codec;
    private readonly HackTrainer trainer;

    private GbHackSave(int generation, byte[] file, GbPartyPlace place, GbChecksumRule? rule, string? ruleWhy, WriteEvidence evidence)
        : base(generation == 1 ? Gen1VariantId : Gen2VariantId, file, evidence == WriteEvidence.GameAccepted ? WriteEvidence.Confined : evidence)
    {
        Generation = generation;
        Place = place;
        Rule = rule;
        RuleWhy = ruleWhy;
        this.file = file;
        codec = RecordCodecs.For(generation == 1 ? RecordCodecId.Pk1 : RecordCodecId.Pk2);
        ReadParty();
        trainer = ReadTrainer();
    }

    public int Generation { get; }
    public GbPartyPlace Place { get; }
    public GbChecksumRule? Rule { get; }
    public string? RuleWhy { get; }
    public string Family => Generation == 1 ? Gen1Family : Gen2Family;
    public int RecordSize => Generation == 1 ? Pk1Encoder.PartySize : Pk2Encoder.PartySize;
    public int PartyBytes => HeaderSize + (PartySlots * RecordSize) + (2 * PartySlots * NameWidth);
    public RecordCodecId CodecId => codec.Key.Id;
    public bool Mirrored { get; private set; }

    public string? StructureProblem => Rule is null
        ? $"this save's checksum was not found where a {(Generation == 1 ? "first" : "second")}-generation game keeps it ({RuleWhy}), so the file is shown but never written"
        : null;

    public override IReadOnlyList<HackMon?> Party => party;
    public override IReadOnlyDictionary<int, string> PartyRefused => partyRefused;
    public override HackTrainer Trainer => trainer;

    public override uint? Money
    {
        get
        {
            if (!Place.Stock || Rule?.Name != StockRule)
                return null;
            if (Generation == 1)
            {
                uint value = 0;
                for (var i = 0; i < 3; i++)
                {
                    var b = file[Gen1StockMoney + i];
                    if ((b >> 4) > 9 || (b & 0xF) > 9)
                        return null;
                    value = (value * 100) + (uint)(((b >> 4) * 10) + (b & 0xF));
                }
                return value;
            }
            return (uint)((file[Gen2StockMoney] << 16) | (file[Gen2StockMoney + 1] << 8) | file[Gen2StockMoney + 2]);
        }
    }

    public override string? BoxesReason => "the boxes of a Game Boy hack are not read: only the party block is found from the file itself";

    public static bool Handles(string? variant) => variant is Gen1VariantId or Gen2VariantId;

    public static GbHackSave? TryOpen(ReadOnlyMemory<byte> data, string variant, WriteEvidence evidence, out string? why)
    {
        if (!Handles(variant))
        {
            why = $"'{variant}' is not a Game Boy hack save variant";
            return null;
        }
        if (data.Length < MinFile)
        {
            why = $"a Game Boy save holds at least {MinFile} bytes and this file holds {data.Length}";
            return null;
        }
        var generation = variant == Gen1VariantId ? 1 : 2;
        var bytes = data.ToArray();
        var places = FindParty(bytes, generation);
        if (places.Count == 0)
        {
            why = $"no party block with {(generation == 1 ? "first" : "second")}-generation records was found in this file; the hack may keep its own record shape";
            return null;
        }
        var stock = generation == 1 ? Gen1StockParty : Gen2StockParty;
        var pick = places.FirstOrDefault(p => p.Offset == stock) ?? (places.Count == 1 ? places[0] : null);
        if (pick is null)
        {
            why = $"{places.Count} places in this file read as a party ({string.Join(", ", places.Select(p => $"0x{p.Offset:X4}"))}), so it is not known which one the game loads";
            return null;
        }
        var rule = FindRule(bytes, generation, pick, out var ruleWhy);
        why = null;
        var save = new GbHackSave(generation, bytes, pick, rule, ruleWhy, evidence);
        save.Mirrored = rule?.MirrorDelta is { } delta && save.MirrorMatches(delta);
        return save;
    }

    public static IReadOnlyList<GbPartyPlace> FindParty(ReadOnlySpan<byte> file, int generation)
    {
        var codec = RecordCodecs.For(generation == 1 ? RecordCodecId.Pk1 : RecordCodecId.Pk2);
        var size = generation == 1 ? Pk1Encoder.PartySize : Pk2Encoder.PartySize;
        var total = HeaderSize + (PartySlots * size) + (2 * PartySlots * NameWidth);
        var stock = generation == 1 ? Gen1StockParty : Gen2StockParty;
        var found = new List<GbPartyPlace>();
        var end = Math.Min(file.Length, BankEnd) - total;
        for (var at = BankStart; at <= end; at++)
        {
            var count = file[at];
            if (count is < 1 or > PartySlots || file[at + 1 + count] != ListEnd)
                continue;
            var ok = true;
            for (var i = 0; i < count && ok; i++)
            {
                var listed = file[at + 1 + i];
                var record = file.Slice(at + HeaderSize + (i * size), size);
                if (listed is 0 or ListEnd || (listed != record[0] && !(generation == 2 && listed == EggInList)))
                    ok = false;
                else if (codec.Decode(record, out _) is null)
                    ok = false;
            }
            if (ok)
                found.Add(new GbPartyPlace(at, count, at == stock));
        }
        return found;
    }

    public static GbChecksumRule? FindRule(ReadOnlySpan<byte> file, int generation, GbPartyPlace place, out string? why)
    {
        why = null;
        var size = generation == 1 ? Pk1Encoder.PartySize : Pk2Encoder.PartySize;
        var partyEnd = place.Offset + HeaderSize + (PartySlots * size) + (2 * PartySlots * NameWidth);
        if (generation == 1)
        {
            if (place.Offset < Gen1SumStart)
            {
                why = $"the party at 0x{place.Offset:X4} sits before the summed range, which starts at 0x{Gen1SumStart:X4}";
                return null;
            }
            if (partyEnd <= Gen1StockChecksum && file[Gen1StockChecksum] == Sum8(file, Gen1SumStart, Gen1StockChecksum))
                return new GbChecksumRule(StockRule, Gen1SumStart, Gen1StockChecksum, Gen1StockChecksum, 1, null);
            var candidates = new List<int>();
            var running = 0;
            for (var i = Gen1SumStart; i < partyEnd; i++)
                running = (running + file[i]) & 0xFF;
            for (var at = partyEnd; at < BankEnd - MinTail; at++)
            {
                if (file[at] == (~running & 0xFF) && UniformTail(file, at + 1))
                    candidates.Add(at);
                running = (running + file[at]) & 0xFF;
            }
            if (candidates.Count == 1)
                return new GbChecksumRule(TailRule, Gen1SumStart, candidates[0], candidates[0], 1, null);
            why = candidates.Count == 0
                ? $"no byte after the party complements the sum from 0x{Gen1SumStart:X4} and is followed by unused space"
                : $"{candidates.Count} bytes after the party could be the checksum";
            return null;
        }
        if (file[Gen2CheckValue1At] != Gen2CheckValue1)
        {
            why = $"the check value at 0x{Gen2CheckValue1At:X4} is {file[Gen2CheckValue1At]}, not {Gen2CheckValue1}";
            return null;
        }
        if (place.Offset < Gen2SumStart)
        {
            why = $"the party at 0x{place.Offset:X4} sits before the summed range, which starts at 0x{Gen2SumStart:X4}";
            return null;
        }
        if (partyEnd <= Gen2StockSumEnd && file[Gen2StockChecksum + 2] == Gen2CheckValue2
            && BinaryPrimitives.ReadUInt16LittleEndian(file[Gen2StockChecksum..]) == Sum16(file, Gen2SumStart, Gen2StockSumEnd))
            return new GbChecksumRule(StockRule, Gen2SumStart, Gen2StockSumEnd, Gen2StockChecksum, 2, Gen2MirrorDelta);
        var marks = new List<(int At, int SumEnd)>();
        var sums = new Dictionary<int, int>();
        int sum = Sum16(file, Gen2SumStart, partyEnd);
        for (var at = partyEnd; at < BankEnd - 3; at++)
        {
            sums.TryAdd(sum, at);
            if (file[at + 2] == Gen2CheckValue2 && sums.TryGetValue(BinaryPrimitives.ReadUInt16LittleEndian(file[at..]), out var sumEnd))
                marks.Add((at, sumEnd));
            sum = (sum + file[at]) & 0xFFFF;
        }
        if (marks.Count > 1)
        {
            var mirrored = new List<(int At, int SumEnd)>();
            foreach (var mark in marks)
            {
                var check = mark.At + Gen2MirrorDelta;
                if (file[Gen2CheckValue1At + Gen2MirrorDelta] == Gen2CheckValue1 && file[check + 2] == Gen2CheckValue2
                    && BinaryPrimitives.ReadUInt16LittleEndian(file[check..]) == Sum16(file, Gen2SumStart + Gen2MirrorDelta, mark.SumEnd + Gen2MirrorDelta))
                    mirrored.Add(mark);
            }
            if (mirrored.Count == 1)
                marks = mirrored;
        }
        if (marks.Count == 1)
            return new GbChecksumRule(MarkRule, Gen2SumStart, marks[0].SumEnd, marks[0].At, 2, Gen2MirrorDelta);
        why = marks.Count == 0
            ? $"no 16-bit sum from 0x{Gen2SumStart:X4} is stored before a check value of {Gen2CheckValue2}"
            : $"{marks.Count} places could hold the checksum";
        return null;
    }

    private static bool UniformTail(ReadOnlySpan<byte> file, int from)
    {
        var fill = file[from];
        for (var i = from + 1; i < BankEnd; i++)
        {
            if (file[i] != fill)
                return false;
        }
        return true;
    }

    public static byte Sum8(ReadOnlySpan<byte> file, int start, int end)
    {
        var sum = 0;
        for (var i = start; i < end; i++)
            sum = (sum + file[i]) & 0xFF;
        return (byte)(~sum & 0xFF);
    }

    public static ushort Sum16(ReadOnlySpan<byte> file, int start, int end)
    {
        var sum = 0;
        for (var i = start; i < end; i++)
            sum = (sum + file[i]) & 0xFFFF;
        return (ushort)sum;
    }

    private bool MirrorMatches(int delta)
    {
        if (Rule is not { } rule)
            return false;
        var at = Place.Offset + delta;
        var check = rule.ChecksumAt + delta;
        if (at < 0 || check < 0 || file[Gen2CheckValue1At + delta] != Gen2CheckValue1 || file[check + 2] != Gen2CheckValue2)
            return false;
        if (!file.AsSpan(at, PartyBytes).SequenceEqual(file.AsSpan(Place.Offset, PartyBytes)))
            return false;
        return BinaryPrimitives.ReadUInt16LittleEndian(file.AsSpan(check)) == Sum16(file, rule.SumStart + delta, rule.SumEnd + delta);
    }

    private void ReadParty()
    {
        for (var i = 0; i < Place.Count; i++)
        {
            var record = file.AsSpan(RecordAt(i), RecordSize);
            if (codec.Decode(record, out var why) is { } mon)
            {
                party[i] = mon with
                {
                    OtName = Text(file.AsSpan(OtNameAt(i), NameWidth)),
                    Nickname = Text(file.AsSpan(NicknameAt(i), NameWidth)),
                };
            }
            else
            {
                partyRefused[i] = why ?? "the record does not decode";
            }
        }
    }

    private HackTrainer ReadTrainer()
    {
        var nameAt = Generation == 1 ? Gen1SumStart : Gen2NameAt;
        var name = Text(file.AsSpan(nameAt, NameWidth)) ?? string.Empty;
        ushort tid;
        if (Generation == 2)
            tid = BinaryPrimitives.ReadUInt16BigEndian(file.AsSpan(Gen2SumStart));
        else if (Place.Stock && Rule?.Name == StockRule)
            tid = BinaryPrimitives.ReadUInt16BigEndian(file.AsSpan(Gen1StockTid));
        else
            tid = party.FirstOrDefault(p => p is not null && p.OtName == name)?.Tid16 ?? 0;
        return new HackTrainer(name, tid, 0, 0);
    }

    private int RecordAt(int slot) => Place.Offset + HeaderSize + (slot * RecordSize);

    private int OtNameAt(int slot) => Place.Offset + HeaderSize + (PartySlots * RecordSize) + (slot * NameWidth);

    private int NicknameAt(int slot) => OtNameAt(PartySlots) + (slot * NameWidth);

    public static string? Text(ReadOnlySpan<byte> raw)
    {
        var sb = new StringBuilder();
        foreach (var b in raw)
        {
            if (b == 0x50)
                break;
            sb.Append(b switch
            {
                >= 0x80 and <= 0x99 => (char)('A' + (b - 0x80)),
                >= 0xA0 and <= 0xB9 => (char)('a' + (b - 0xA0)),
                >= 0xF6 => (char)('0' + (b - 0xF6)),
                0x7F => ' ',
                0xE3 => '-',
                0xE8 => '.',
                0xE0 => '\'',
                0xE6 => '?',
                0xE7 => '!',
                0xEF => '♂',
                0xF5 => '♀',
                _ => '?',
            });
        }
        return sb.Length == 0 ? null : sb.ToString();
    }

    public override void SetPartySlot(int slot, HackMon mon)
    {
        ArgumentNullException.ThrowIfNull(mon);
        if (slot < 0 || slot >= Place.Count)
            throw new FaithfulWriteException($"{Variant}: party slot {slot + 1} is empty; a Pokemon is edited in place, and no slot is added because its names live in the party's own lists");
        if (partyRefused.TryGetValue(slot, out var refused))
            throw new FaithfulWriteException($"{Variant}: party slot {slot + 1} does not read ({refused}), so it is not written");
        if (mon.Codec.Id != CodecId || mon.Shape != RecordShape.Party)
            throw new FaithfulWriteException($"{Variant}: party slots take {codec.Key} party records, got {mon.Codec} ({mon.Shape})");
        byte[] bytes;
        try
        {
            bytes = Generation == 1 ? Pk1Encoder.Encode(mon) : Pk2Encoder.Encode(mon);
        }
        catch (RecordEncodeException e)
        {
            throw new FaithfulWriteException($"{Variant}: party slot {slot + 1} is not written: {e.Message}");
        }
        edits[slot] = bytes;
        party[slot] = mon with { Raw = bytes };
    }

    public override void SetMoney(uint money) => throw new FaithfulWriteException($"{Variant}: {WriteGate.NoMoney}");

    public override WriteResult Plan()
    {
        if (Rule is not { } rule)
            throw new FaithfulWriteException(StructureProblem!);
        var bytes = file.ToArray();
        var allowed = new List<ByteRange> { new(Place.Offset, PartyBytes), new(rule.ChecksumAt, rule.Width) };
        var mirror = Mirrored && rule.MirrorDelta is { } delta ? delta : (int?)null;
        if (mirror is { } m)
        {
            allowed.Add(new ByteRange(Place.Offset + m, PartyBytes));
            allowed.Add(new ByteRange(rule.ChecksumAt + m, rule.Width));
        }
        foreach (var (slot, record) in edits.OrderBy(e => e.Key))
        {
            record.CopyTo(bytes.AsSpan(RecordAt(slot)));
            var listAt = Place.Offset + 1 + slot;
            if (bytes[listAt] != EggInList || Generation == 1)
                bytes[listAt] = record[0];
            if (mirror is { } d)
            {
                record.CopyTo(bytes.AsSpan(RecordAt(slot) + d));
                bytes[listAt + d] = bytes[listAt];
            }
        }
        Stamp(bytes, rule, 0);
        if (mirror is { } md)
            Stamp(bytes, rule, md);
        return new WriteResult(bytes, [], Diff(file, bytes), allowed);
    }

    private static void Stamp(byte[] bytes, GbChecksumRule rule, int delta)
    {
        if (rule.Width == 1)
            bytes[rule.ChecksumAt + delta] = Sum8(bytes, rule.SumStart + delta, rule.SumEnd + delta);
        else
            BinaryPrimitives.WriteUInt16LittleEndian(bytes.AsSpan(rule.ChecksumAt + delta), Sum16(bytes, rule.SumStart + delta, rule.SumEnd + delta));
    }

    private static List<ByteRange> Diff(ReadOnlySpan<byte> before, ReadOnlySpan<byte> after)
    {
        var ranges = new List<ByteRange>();
        var start = -1;
        for (var i = 0; i < before.Length; i++)
        {
            var differs = before[i] != after[i];
            if (differs && start < 0)
                start = i;
            else if (!differs && start >= 0)
            {
                ranges.Add(new ByteRange(start, i - start));
                start = -1;
            }
        }
        if (start >= 0)
            ranges.Add(new ByteRange(start, before.Length - start));
        return ranges;
    }
}
