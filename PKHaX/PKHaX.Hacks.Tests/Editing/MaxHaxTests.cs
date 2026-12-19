using PKHeX.Core;
using Xunit;

namespace PKHaX.Hacks.Tests.Editing;

public sealed class MaxHaxTests
{
    public static TheoryData<string> GameBoyFormats => new() { "pk1", "pk1jp", "pk2", "pk2jp", "sk2" };

    private static GBPKM Make(string kind) => kind switch
    {
        "pk1" => new PK1 { Species = 25, CurrentLevel = 50 },
        "pk1jp" => new PK1(true) { Species = 25, CurrentLevel = 50 },
        "pk2" => new PK2 { Species = 25, CurrentLevel = 50 },
        "pk2jp" => new PK2(true) { Species = 25, CurrentLevel = 50 },
        _ => new SK2 { Species = 25, CurrentLevel = 50 },
    };

    [Theory]
    [MemberData(nameof(GameBoyFormats))]
    public void GameBoyStatExperienceIsMaxedTo65535(string kind)
    {
        var pk = Make(kind);
        MaxHax.Apply(pk);
        Assert.Equal(65535, pk.EV_HP);
        Assert.Equal(65535, pk.EV_ATK);
        Assert.Equal(65535, pk.EV_DEF);
        Assert.Equal(65535, pk.EV_SPC);
        Assert.Equal(65535, pk.EV_SPE);
        Assert.Equal(pk.MaxEV, pk.EV_HP);
    }

    [Theory]
    [MemberData(nameof(GameBoyFormats))]
    public void GameBoyStatExperienceSurvivesARoundTrip(string kind)
    {
        var pk = Make(kind);
        MaxHax.Apply(pk);
        var copy = (GBPKM)pk.Clone();
        Assert.Equal(65535, copy.EV_HP);
        Assert.Equal(65535, copy.EV_SPC);
    }

    [Fact]
    public void LaterGenerationsStillGet252()
    {
        PKM[] all = [new PK3 { Species = 25 }, new PK4 { Species = 25 }, new PK5 { Species = 25 }, new PK7 { Species = 25 }, new PK8 { Species = 25 }];
        foreach (var pk in all)
        {
            MaxHax.Apply(pk);
            Assert.Equal(252, pk.EV_HP);
            Assert.Equal(252, pk.EV_SPE);
            Assert.Equal(pk.MaxIV, pk.IV_HP);
        }
    }
}
