using System;
using PKHeX.Core;

namespace PKHaX.Hacks.UnNerf;

public static class UnNerfFlagAccess
{
    public static string? Unavailable(SaveFile sav, UnNerfFlagRow row)
    {
        ArgumentNullException.ThrowIfNull(sav);
        ArgumentNullException.ThrowIfNull(row);
        try
        {
            return Read(sav, row, out _);
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException or InvalidCastException)
        {
            return ex.Message;
        }
    }

    public static long? Value(SaveFile sav, UnNerfFlagRow row)
    {
        try
        {
            return Read(sav, row, out var value) is null ? value : null;
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException or InvalidCastException)
        {
            return null;
        }
    }

    public static long MaxOf(UnNerfFlagRow row) => row.IsFlag ? 1 : row.Max ?? row.Kind switch
    {
        UnNerfFlagKinds.Work8 => byte.MaxValue,
        UnNerfFlagKinds.Work16 => ushort.MaxValue,
        UnNerfFlagKinds.Work16Bits => (1L << (row.Width ?? 1)) - 1,
        _ => int.MaxValue,
    };

    private static string? Read(SaveFile sav, UnNerfFlagRow row, out long value)
    {
        value = 0;
        var index = row.Index ?? -1;
        switch (row.Kind)
        {
            case UnNerfFlagKinds.Work8:
                if (sav is not IEventWorkArray<byte> b)
                    return "this save has no Game Boy work bytes";
                if ((uint)index >= (uint)b.EventWorkCount)
                    return $"byte {index} is past this save's {b.EventWorkCount} work bytes";
                value = b.GetWork(index);
                return null;
            case UnNerfFlagKinds.Work16:
            case UnNerfFlagKinds.Work16Bits:
                if (Works16(sav) is not { } w)
                    return "this save has no event works";
                if ((uint)index >= (uint)w.EventWorkCount)
                    return $"work {index + 0x4000} is past this save's {w.EventWorkCount} works";
                value = w.GetWork(index);
                if (row.Kind == UnNerfFlagKinds.Work16Bits)
                    value = (value >> (row.Shift ?? 0)) & ((1L << (row.Width ?? 1)) - 1);
                return null;
            case UnNerfFlagKinds.Work32:
                if (sav is not SAV8BS bs)
                    return "only a Brilliant Diamond / Shining Pearl save has these works";
                if ((uint)index >= FlagWork8b.COUNT_WORK)
                    return $"work {index} is past the saved {FlagWork8b.COUNT_WORK} works";
                value = bs.FlagWork.GetWork(index);
                return null;
            case UnNerfFlagKinds.Flag:
                if (sav is SAV8BS bd)
                {
                    if ((uint)index >= FlagWork8b.COUNT_FLAG)
                        return $"flag {index} is past the saved {FlagWork8b.COUNT_FLAG} flags";
                    value = bd.FlagWork.GetFlag(index) ? 1 : 0;
                    return null;
                }
                if (Flags(sav) is not { } f)
                    return "this save has no event flags";
                if ((uint)index >= (uint)f.EventFlagCount)
                    return $"flag {index} is past this save's {f.EventFlagCount} flags";
                value = f.GetEventFlag(index) ? 1 : 0;
                return null;
            case UnNerfFlagKinds.BlockInt:
            case UnNerfFlagKinds.BlockFlag:
                if (sav is not ISCBlockArray a)
                    return "this save has no keyed blocks";
                if (row.Key is not { } key || !SCBlockAccessor.TryGetBlock(a.AllBlocks, key, out var block))
                    return "the save holds no block with this key (the game has not written it)";
                if (row.Kind == UnNerfFlagKinds.BlockFlag)
                {
                    if (block.Type is not (SCTypeCode.Bool1 or SCTypeCode.Bool2))
                        return $"the block is {block.Type}, not a flag";
                    value = block.Type == SCTypeCode.Bool2 ? 1 : 0;
                    return null;
                }
                value = Convert.ToInt64(block.GetValue());
                return null;
            default:
                return row.Label is { } label ? $"{label}: its number in the save is not known" : "not readable";
        }
    }

    public static bool Write(SaveFile sav, UnNerfFlagRow row, long value, out string? why)
    {
        ArgumentNullException.ThrowIfNull(sav);
        ArgumentNullException.ThrowIfNull(row);
        why = Unavailable(sav, row);
        if (why is not null)
            return false;
        var max = MaxOf(row);
        if (value < 0 || value > max)
        {
            why = $"{value} is outside 0-{max}";
            return false;
        }
        var index = row.Index ?? -1;
        try
        {
            switch (row.Kind)
            {
                case UnNerfFlagKinds.Work8:
                    ((IEventWorkArray<byte>)sav).SetWork(index, (byte)value);
                    break;
                case UnNerfFlagKinds.Work16:
                    Works16(sav)!.SetWork(index, (ushort)value);
                    break;
                case UnNerfFlagKinds.Work16Bits:
                {
                    var w = Works16(sav)!;
                    var shift = row.Shift ?? 0;
                    var mask = ((1 << (row.Width ?? 1)) - 1) << shift;
                    var old = w.GetWork(index);
                    w.SetWork(index, (ushort)((old & ~mask) | (((int)value << shift) & mask)));
                    break;
                }
                case UnNerfFlagKinds.Work32:
                    ((SAV8BS)sav).FlagWork.SetWork(index, (int)value);
                    break;
                case UnNerfFlagKinds.Flag when sav is SAV8BS bd:
                    bd.FlagWork.SetFlag(index, value != 0);
                    break;
                case UnNerfFlagKinds.Flag:
                    Flags(sav)!.SetEventFlag(index, value != 0);
                    break;
                case UnNerfFlagKinds.BlockFlag:
                    SCBlockAccessor.GetBlock(((ISCBlockArray)sav).AllBlocks, row.Key!.Value).ChangeBooleanType(value != 0 ? SCTypeCode.Bool2 : SCTypeCode.Bool1);
                    break;
                case UnNerfFlagKinds.BlockInt:
                {
                    var block = SCBlockAccessor.GetBlock(((ISCBlockArray)sav).AllBlocks, row.Key!.Value);
                    block.SetValue(Convert.ChangeType(value, block.GetValue().GetType(), System.Globalization.CultureInfo.InvariantCulture));
                    break;
                }
                default:
                    why = "not writable";
                    return false;
            }
        }
        catch (Exception ex) when (ex is ArgumentException or IndexOutOfRangeException or InvalidOperationException or InvalidCastException or OverflowException)
        {
            why = ex.Message;
            return false;
        }
        sav.State.Edited = true;
        return true;
    }

    private static IEventWorkArray<ushort>? Works16(SaveFile sav) => sav switch
    {
        IEventWorkArray<ushort> direct => direct,
        IEventFlagProvider37 p => p.EventWork,
        _ => null,
    };

    private static IEventFlagArray? Flags(SaveFile sav) => sav switch
    {
        IEventFlagProvider37 p => p.EventWork,
        IEventFlagArray direct => direct,
        _ => null,
    };
}
