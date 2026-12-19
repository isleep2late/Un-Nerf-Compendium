using System;
using System.Buffers.Binary;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using PKHaX.Hacks.Saves.Boundless;
using PKHeX.Core;
using Xunit;

namespace PKHaX.Hacks.Tests.Saves;

public sealed class BoundlessRomVersionTests
{
    private static readonly string[] Expected =
    [
        "ecb33cf8eeb72585a87d67ebda0244f7b143c901",
        "0060f9cebd6d69153461a2810c717bd230a4fc5e",
        "a3ee4b463b7aa1a150f84b8ae778257c1a08988b",
        "f744633e838a9a36ccc6bfecb22f929007437b94",
    ];

    [Fact]
    public void Boundless_110_and_definitive_1105_roms_give_tables_a_save_opens_with()
    {
        var dir = Environment.GetEnvironmentVariable("PKHAX_BOUNDLESS_ROMS");
        if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir))
            return;
        var seen = 0;
        foreach (var path in Directory.EnumerateFiles(dir, "*.nds").Order(StringComparer.Ordinal))
        {
            var rom = File.ReadAllBytes(path);
            var sha1 = Convert.ToHexStringLower(SHA1.HashData(rom));
            if (!Expected.Contains(sha1))
                continue;
            seen++;
            Assert.True(BoundlessTables.IsBoundlessRom(rom));
            var tables = BoundlessTables.Read(rom, sha1);
            Assert.Equal(sha1, tables.RomSha1);
            Assert.True(tables.MaxMove >= 559);
            Assert.True(tables.MaxAbility >= 164);
            Assert.True(tables.MaxItem >= 638);
            var file = new byte[BoundlessSave.FileSize];
            file[0x19400 + 0x1F] = (byte)GameVersion.B2;
            var header = file.AsSpan(BoundlessSave.ModuleOffsetA, 0x80);
            "B2DEXEXT"u8.CopyTo(header);
            BinaryPrimitives.WriteUInt16LittleEndian(header[8..], 1);
            BinaryPrimitives.WriteUInt16LittleEndian(header[0xA..], 0x80);
            BinaryPrimitives.WriteUInt32LittleEndian(header[0x14..], 1);
            var sealedFile = new BoundlessSave(file, tables).Write().ToArray();
            var sav = new BoundlessSave(sealedFile, tables);
            Assert.True(sav.ChecksumsValid);
            var pk = new PK5 { Species = (ushort)Species.Corviknight, Version = GameVersion.B2, CurrentLevel = 50, OriginalTrainerName = "PKHAX" };
            pk.SetMove(0, 33);
            pk.RefreshChecksum();
            sav.SetBoxSlotAtIndex(pk, 30, 1);
            var back = new BoundlessSave(sav.Write().ToArray(), tables);
            Assert.True(back.ChecksumsValid);
            Assert.Equal((ushort)Species.Corviknight, back.GetBoxSlotAtIndex(30, 1).Species);
        }
        Assert.Equal(Expected.Length, seen);
    }
}
