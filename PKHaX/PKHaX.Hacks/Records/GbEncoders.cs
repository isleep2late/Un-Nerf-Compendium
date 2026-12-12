using System;
using System.Buffers.Binary;
using System.Collections.Generic;
using System.Linq;
using PKHaX.Hacks.Editing;

namespace PKHaX.Hacks.Records;

internal static class GbEncode
{
    public const int MaxDv = 15;
    public const int MaxStatExp = 0xFFFF;
    public const uint MaxExp = 0xFFFFFF;

    public static void Exp(Span<byte> at, uint exp)
    {
        at[0] = (byte)(exp >> 16);
        at[1] = (byte)(exp >> 8);
        at[2] = (byte)exp;
    }

    public static void StatExp(Span<byte> at, StatSet evs)
    {
        BinaryPrimitives.WriteUInt16BigEndian(at, (ushort)evs.Hp);
        BinaryPrimitives.WriteUInt16BigEndian(at[2..], (ushort)evs.Atk);
        BinaryPrimitives.WriteUInt16BigEndian(at[4..], (ushort)evs.Def);
        BinaryPrimitives.WriteUInt16BigEndian(at[6..], (ushort)evs.Spe);
        BinaryPrimitives.WriteUInt16BigEndian(at[8..], (ushort)evs.SpA);
    }

    public static void Dvs(Span<byte> at, StatSet ivs) =>
        BinaryPrimitives.WriteUInt16BigEndian(at, (ushort)(((ivs.Atk & 0xF) << 12) | ((ivs.Def & 0xF) << 8) | ((ivs.Spe & 0xF) << 4) | (ivs.SpA & 0xF)));

    public static void Pp(Span<byte> at, IReadOnlyList<byte>? pp, IReadOnlyList<byte>? ups)
    {
        for (var i = 0; i < 4; i++)
        {
            var count = pp is null ? at[i] & 0x3F : pp[i] & 0x3F;
            var up = ups is null ? at[i] >> 6 : ups[i] & 3;
            at[i] = (byte)((up << 6) | count);
        }
    }

    public static IEnumerable<string> Unsupported(HackMon before, HackMon after, bool heldItem, bool friendship)
    {
        if (before.Shape != after.Shape || before.Codec != after.Codec)
            yield return "record shape or codec";
        if (before.Tid16 != after.Tid16 || before.Sid16 != after.Sid16 || before.Pid != after.Pid)
            yield return "trainer id";
        if (before.Form != after.Form || before.Ability != after.Ability || before.AbilitySlot != after.AbilitySlot || before.HiddenAbility != after.HiddenAbility
            || before.Nature != after.Nature || before.PidNature != after.PidNature || before.Ball != after.Ball || before.IsEgg != after.IsEgg || before.Language != after.Language
            || before.ShinyXor != after.ShinyXor || before.ShinyModifier != after.ShinyModifier || before.TeraType != after.TeraType
            || before.HiddenNatureModifier != after.HiddenNatureModifier || before.HeaderFlags != after.HeaderFlags)
            yield return "fields a Game Boy record does not hold";
        if (!heldItem && before.HeldItem != after.HeldItem)
            yield return "HeldItem (a first-generation record has none)";
        if (!heldItem && before.Species != after.Species)
            yield return "Species (a first-generation record also holds the species' two types, which are not written)";
        if (heldItem && after.HeldItem > 0xFF)
            yield return "HeldItem above 255";
        if (!friendship && before.Friendship != after.Friendship)
            yield return "Friendship (a first-generation record has none)";
        if (after.Species is 0 or > 0xFF)
            yield return "Species outside 1-255";
        if (after.Moves.Count != 4 || after.Moves.Any(m => m > 0xFF) || after.Pp is { Count: not 4 } || after.PpUps is { Count: not 4 } || after.PpUps?.Any(u => u > 3) == true || after.Pp?.Any(p => p > 0x3F) == true)
            yield return "Moves/Pp/PpUps need 4 entries (moves 0-255, PP 0-63, PP Ups 0-3)";
        if (after.Exp > MaxExp)
            yield return $"Exp above {MaxExp}";
        if (Enumerable.Range(0, 6).Any(i => after.Evs[i] is < 0 or > MaxStatExp))
            yield return $"stat experience outside 0-{MaxStatExp}";
        if (after.Ivs is { } ivs && (ivs.Atk is < 0 or > MaxDv || ivs.Def is < 0 or > MaxDv || ivs.Spe is < 0 or > MaxDv || ivs.SpA is < 0 or > MaxDv))
            yield return $"DVs outside 0-{MaxDv}";
        if ((before.Party is null) != (after.Party is null) || (before.Ivs is null) != (after.Ivs is null))
            yield return "a field the record has became empty, or the reverse";
        if (before.Party is { } bp && after.Party is { } ap && bp.Status != ap.Status)
            yield return "Party status";
        if (after.Party is { } party && (party.Level is < 1 or > RecordPlausibility.MaxLevel || party.CurrentHp < 0 || party.CurrentHp > party.Stats.Hp))
            yield return $"Party level (1-{RecordPlausibility.MaxLevel}) or current HP (0 to max HP)";
        if (after.Party is { } edited && edited.Stats != before.Party?.Stats && (edited.Stats.Hp < 1 || Enumerable.Range(0, 6).Any(i => edited.Stats[i] < 0 || edited.Stats[i] > RecordPlausibility.MaxStatAt(edited.Level))))
            yield return $"Party stats {edited.Stats} (max HP at least 1, each stat 0 to {RecordPlausibility.MaxStatAt(edited.Level)})";
        if (after.Party is null && after.Level is { } level && level is < 1 or > RecordPlausibility.MaxLevel)
            yield return $"Level outside 1-{RecordPlausibility.MaxLevel}";
    }
}

public static class Pk1Encoder
{
    public const int PartySize = 44;
    public const int StoredSize = 33;

    public const string Source = "pokered macros/ram.asm box_struct (Species 0, HP 1, BoxLevel 3, Status 4, Type1 5, Type2 6, CatchRate 7, Moves 8, OTID 0xC, Exp 0xE, HPExp 0x11 to SpecialExp 0x19, DVs 0x1B, PP 0x1D) and party_struct (Level 0x21, MaxHP 0x22, Attack 0x24, Defense 0x26, Speed 0x28, Special 0x2A)";

    public static IReadOnlyList<EncodedField> Fields { get; } =
    [
        EncodedField.Of("Species", EditFieldKind.SpeciesId, 1, 0xFF, new FieldBits(0, 0, 8)),
        EncodedField.Of("Moves", EditFieldKind.MoveId, 0, 0xFF, new FieldBits(8, 0, 32)),
        EncodedField.Of("Exp", EditFieldKind.Number, 0, (int)GbEncode.MaxExp, new FieldBits(0xE, 0, 24)),
        EncodedField.Of("Evs", EditFieldKind.Number, 0, GbEncode.MaxStatExp, new FieldBits(0x11, 0, 80)),
        EncodedField.Of("Ivs", EditFieldKind.Number, 0, GbEncode.MaxDv, new FieldBits(0x1B, 0, 16)),
        EncodedField.Of(EditableFields.Level, EditFieldKind.Number, 1, RecordPlausibility.MaxLevel, new FieldBits(0x21, 0, 8)),
    ];

    public static byte[] Encode(HackMon edited)
    {
        ArgumentNullException.ThrowIfNull(edited);
        if (edited.Codec.Id != RecordCodecId.Pk1 || edited.Raw.Length is not (PartySize or StoredSize))
            throw new RecordEncodeException($"the first-generation encoder takes a pk1 record of {StoredSize} or {PartySize} bytes, got {edited.Codec} of {edited.Raw.Length}");
        var codec = RecordCodecs.For(RecordCodecId.Pk1);
        var before = codec.Decode(edited.Raw.Span, out var why) ?? throw new RecordEncodeException($"the original record does not decode: {why}");
        var refused = GbEncode.Unsupported(before, edited, false, false).ToList();
        if (refused.Count > 0)
            throw new RecordEncodeException($"these fields cannot be written into a pk1 record: {string.Join(", ", refused)}");
        var bytes = edited.Raw.ToArray();
        var span = bytes.AsSpan();
        span[0] = (byte)edited.Species;
        if (edited.CatchRate is { } rate)
            span[7] = rate;
        for (var i = 0; i < 4; i++)
            span[8 + i] = (byte)edited.Moves[i];
        GbEncode.Exp(span[0xE..], edited.Exp);
        GbEncode.StatExp(span[0x11..], edited.Evs);
        if (edited.Ivs is { } ivs)
            GbEncode.Dvs(span[0x1B..], ivs);
        GbEncode.Pp(span[0x1D..], edited.Pp, edited.PpUps);
        if (edited.Party is { } party && span.Length == PartySize)
        {
            BinaryPrimitives.WriteUInt16BigEndian(span[1..], (ushort)party.CurrentHp);
            span[4] = (byte)party.Status;
            span[0x21] = party.Level;
            BinaryPrimitives.WriteUInt16BigEndian(span[0x22..], (ushort)party.Stats.Hp);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x24..], (ushort)party.Stats.Atk);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x26..], (ushort)party.Stats.Def);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x28..], (ushort)party.Stats.Spe);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x2A..], (ushort)party.Stats.SpA);
        }
        else if (edited.Level is { } level)
        {
            span[3] = level;
        }
        var after = codec.Decode(bytes, out why) ?? throw new RecordEncodeException($"the edited record would not decode as a pk1 record: {why}");
        if (after.Species != edited.Species || after.Tid16 != before.Tid16 || !after.Moves.SequenceEqual(edited.Moves) || after.Exp != edited.Exp)
            throw new RecordEncodeException("the edited record does not read back as the edit");
        return bytes;
    }
}

public static class Pk2Encoder
{
    public const int PartySize = 48;
    public const int StoredSize = 32;

    public const string Source = "pokecrystal macros/ram.asm box_struct (Species 0, Item 1, Moves 2, ID 6, Exp 8, StatExp 0xB to 0x14, DVs 0x15, PP 0x17, Happiness 0x1B, PokerusStatus 0x1C, CaughtData 0x1D, Level 0x1F) and party_struct (Status 0x20, HP 0x22, MaxHP 0x24, Attack 0x26, Defense 0x28, Speed 0x2A, SpclAtk 0x2C, SpclDef 0x2E)";

    public static IReadOnlyList<EncodedField> Fields { get; } =
    [
        EncodedField.Of("Species", EditFieldKind.SpeciesId, 1, 0xFF, new FieldBits(0, 0, 8)),
        EncodedField.Of("HeldItem", EditFieldKind.ItemId, 0, 0xFF, new FieldBits(1, 0, 8)),
        EncodedField.Of("Moves", EditFieldKind.MoveId, 0, 0xFF, new FieldBits(2, 0, 32)),
        EncodedField.Of("Exp", EditFieldKind.Number, 0, (int)GbEncode.MaxExp, new FieldBits(8, 0, 24)),
        EncodedField.Of("Evs", EditFieldKind.Number, 0, GbEncode.MaxStatExp, new FieldBits(0xB, 0, 80)),
        EncodedField.Of("Ivs", EditFieldKind.Number, 0, GbEncode.MaxDv, new FieldBits(0x15, 0, 16)),
        EncodedField.Of("Friendship", EditFieldKind.Number, 0, 255, new FieldBits(0x1B, 0, 8)),
        EncodedField.Of(EditableFields.Level, EditFieldKind.Number, 1, RecordPlausibility.MaxLevel, new FieldBits(0x1F, 0, 8)),
    ];

    public static byte[] Encode(HackMon edited)
    {
        ArgumentNullException.ThrowIfNull(edited);
        if (edited.Codec.Id != RecordCodecId.Pk2 || edited.Raw.Length is not (PartySize or StoredSize))
            throw new RecordEncodeException($"the second-generation encoder takes a pk2 record of {StoredSize} or {PartySize} bytes, got {edited.Codec} of {edited.Raw.Length}");
        var codec = RecordCodecs.For(RecordCodecId.Pk2);
        var before = codec.Decode(edited.Raw.Span, out var why) ?? throw new RecordEncodeException($"the original record does not decode: {why}");
        var refused = GbEncode.Unsupported(before, edited, true, true).ToList();
        if (refused.Count > 0)
            throw new RecordEncodeException($"these fields cannot be written into a pk2 record: {string.Join(", ", refused)}");
        var bytes = edited.Raw.ToArray();
        var span = bytes.AsSpan();
        span[0] = (byte)edited.Species;
        span[1] = (byte)edited.HeldItem;
        for (var i = 0; i < 4; i++)
            span[2 + i] = (byte)edited.Moves[i];
        GbEncode.Exp(span[8..], edited.Exp);
        GbEncode.StatExp(span[0xB..], edited.Evs);
        if (edited.Ivs is { } ivs)
            GbEncode.Dvs(span[0x15..], ivs);
        GbEncode.Pp(span[0x17..], edited.Pp, edited.PpUps);
        if (edited.Friendship is { } friendship)
            span[0x1B] = friendship;
        if (edited.Party is { } party && span.Length == PartySize)
        {
            span[0x1F] = party.Level;
            span[0x20] = (byte)party.Status;
            BinaryPrimitives.WriteUInt16BigEndian(span[0x22..], (ushort)party.CurrentHp);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x24..], (ushort)party.Stats.Hp);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x26..], (ushort)party.Stats.Atk);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x28..], (ushort)party.Stats.Def);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x2A..], (ushort)party.Stats.Spe);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x2C..], (ushort)party.Stats.SpA);
            BinaryPrimitives.WriteUInt16BigEndian(span[0x2E..], (ushort)party.Stats.SpD);
        }
        else if (edited.Level is { } level)
        {
            span[0x1F] = level;
        }
        var after = codec.Decode(bytes, out why) ?? throw new RecordEncodeException($"the edited record would not decode as a pk2 record: {why}");
        if (after.Species != edited.Species || after.Tid16 != before.Tid16 || after.HeldItem != edited.HeldItem || !after.Moves.SequenceEqual(edited.Moves) || after.Exp != edited.Exp)
            throw new RecordEncodeException("the edited record does not read back as the edit");
        return bytes;
    }
}
