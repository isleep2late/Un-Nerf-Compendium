using PKHeX.Core;
using Xunit;

namespace PKHaX.Hacks.Tests;

public sealed class SpaceWorldHpTests
{
    [Theory]
    [InlineData(0xF059, 28)]
    [InlineData(0x97C8, 29)]
    [InlineData(0xE669, 25)]
    public void StarterHpMatchesWhatTheDemoShowed(int dvs, int hp)
    {
        var data = new byte[256];
        var mon = new SW97Mon(data, 0, 64, 128) { Species = 158, Level = 8, DVs = dvs };
        Assert.Equal(hp, mon.CalculateStats()[0]);
    }

    [Fact]
    public void TheHpDvWeighsAttackAndDefenseDouble()
    {
        var mon = new SW97Mon(new byte[256], 0, 64, 128) { DVs = 0xFFFF };
        Assert.Equal(26, mon.DVHP);
        mon.DVs = 0x0F0F;
        Assert.Equal(9, mon.DVHP);
    }
}
