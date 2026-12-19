using System;
using System.Buffers.Binary;
using System.IO;
using System.Linq;
using PKHaX.Hacks.Profiles;
using Xunit;

namespace PKHaX.Hacks.Tests;

public sealed class EReaderUncProfileTests
{
    public static TheoryData<string, string, string> Rows => new()
    {
        { "emerald-usa-europe-ereader+unc-default", "a35a914a74e55a9eaf7097cbf65892248a51f776", "vanilla:SAV3E" },
        { "firered-usa-r0-ereader+unc-default", "18d532964e67e1aad2f7522c17eebf933d930e15", "vanilla:SAV3FRLG" },
        { "leafgreen-usa-r0-ereader+unc-default", "060389cfc2bd5aca714d49a576013161541010c2", "vanilla:SAV3FRLG" },
    };

    [Theory]
    [MemberData(nameof(Rows))]
    public void TheEReaderUncBuildIsABuiltInProfileMatchedByItsSha1(string id, string sha1, string variant)
    {
        var store = ProfileStore.Create(ProfileStore.BuiltIns());
        Assert.Empty(store.Problems);
        var p = store.ById(id);
        Assert.NotNull(p);
        Assert.Equal("unnerf", p.Kind);
        Assert.Equal("gba", p.Platform);
        Assert.Equal(variant, p.SaveVariant);
        Assert.True(p.IsVanillaContainer);
        Assert.Contains(p.Match, m => string.Equals(m.Sha1, sha1, StringComparison.OrdinalIgnoreCase));
        Assert.Contains(store.ForImage(p.Match[0].Key), q => q.Id == id);
    }

    [Theory]
    [MemberData(nameof(Rows))]
    public void ASaveBesideTheEReaderUncRomResolvesToItsProfile(string id, string sha1, string variant)
    {
        _ = variant;
        var dir = Environment.GetEnvironmentVariable("PKHAX_EREADER_ROMS");
        if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir))
            return;
        var rom = Directory.EnumerateFiles(dir, "*.gba").FirstOrDefault(f => Convert.ToHexStringLower(System.Security.Cryptography.SHA1.HashData(File.ReadAllBytes(f))) == sha1);
        Assert.NotNull(rom);
        var save = new byte[0x20000];
        for (var at = 0; at < save.Length; at += 0x1000)
            BinaryPrimitives.WriteUInt32LittleEndian(save.AsSpan(at + 0xFF8), SaveProfileResolver.VanillaGen3Signature);
        var store = ProfileStore.Create(ProfileStore.BuiltIns());
        var r = new SaveProfileResolver(store).Resolve(save, null, new ProfileHint(RomPath: rom));
        Assert.Equal(id, r.Profile?.Id);
    }
}
