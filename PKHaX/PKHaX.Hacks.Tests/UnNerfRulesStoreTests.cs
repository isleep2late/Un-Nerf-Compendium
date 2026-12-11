using System;
using System.IO;
using PKHaX.Hacks.UnNerf;
using Xunit;

namespace PKHaX.Hacks.Tests;

public sealed class UnNerfRulesStoreTests
{
    [Fact]
    public void TwoStoresOnOneFileKeepEachOthersAnswers()
    {
        var dir = Path.Combine(Path.GetTempPath(), "unnerf-store-" + Guid.NewGuid().ToString("N"));
        try
        {
            var path = Path.Combine(dir, UnNerfRulesStore.FileName);
            var first = new UnNerfRulesStore(path);
            var second = new UnNerfRulesStore(path);
            first.Set("YW|1|1|0|A", new UnNerfManualRules(true, false, false, false, true, false, false));
            second.Set("YW|1|2|0|B", new UnNerfManualRules(true, false, false, false, true, false, false));
            var reread = new UnNerfRulesStore(path);
            Assert.Equal(2, reread.Count);
            Assert.True(reread.Get("YW|1|1|0|A")?.Level255);
            Assert.True(reread.Get("YW|1|2|0|B")?.Level255);
            first.Set("YW|1|2|0|B", null);
            Assert.Null(new UnNerfRulesStore(path).Get("YW|1|2|0|B"));
            Assert.NotNull(new UnNerfRulesStore(path).Get("YW|1|1|0|A"));
        }
        finally
        {
            if (Directory.Exists(dir))
                Directory.Delete(dir, true);
        }
    }
}
