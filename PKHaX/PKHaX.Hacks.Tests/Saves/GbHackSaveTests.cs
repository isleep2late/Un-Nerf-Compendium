using System;
using System.Linq;
using PKHaX.Hacks.Editing;
using PKHaX.Hacks.Records;
using PKHaX.Hacks.Saves;
using PKHaX.Hacks.Saves.Gb;
using PKHeX.Core;
using Xunit;

namespace PKHaX.Hacks.Tests.Saves;

public sealed class GbHackSaveTests
{
    private const ushort Pikachu = 25;
    private const ushort ThunderShock = 84;
    private const ushort Growl = 45;
    private const int StockBox = 0x30C0;

    private static byte[] RedWithPikachu()
    {
        var bytes = BlankSaveFile.Get(GameVersion.RD, "PKHAX").Write().ToArray();
        foreach (var at in new[] { GbHackSave.Gen1StockParty, StockBox })
        {
            if (bytes[at] == 0 && bytes[at + 1] == 0)
                bytes[at + 1] = 0xFF;
        }
        var sav = SaveUtil.GetSaveFile(bytes) ?? throw new InvalidOperationException("PKHeX did not read the blank Red save");
        var pk = sav.BlankPKM;
        pk.Species = Pikachu;
        pk.CurrentLevel = 5;
        pk.ClearNickname();
        pk.Move1 = ThunderShock;
        pk.HealPP();
        pk.ResetPartyStats();
        sav.SetPartySlotAtIndex(pk, 0, EntityImportSettings.SlotTransition);
        return sav.Write().ToArray();
    }

    [Fact]
    public void AStockRedSaveOpensAtThePartyAndPlansItsOwnBytes()
    {
        var file = RedWithPikachu();
        var gb = GbHackSave.TryOpen(file, GbHackSave.Gen1VariantId, WriteEvidence.Unproven, out var why);
        Assert.True(gb is not null, why);
        Assert.Equal(GbHackSave.Gen1StockParty, gb.Place.Offset);
        Assert.Equal(1, gb.Place.Count);
        Assert.Equal(GbHackSave.StockRule, gb.Rule?.Name);
        Assert.Equal(Pikachu, gb.Party[0].National);
        Assert.Equal(file, gb.Plan().Bytes);
        Assert.Equal(PartyStats.GbNotComputed, PartyStats.Check(gb, null).Sentence);
    }

    [Fact]
    public void AnAdmittedPartyEditPassesTheSelfCheckAndChangesOnlyThePartyAndItsChecksum()
    {
        var file = RedWithPikachu();
        var gb = GbHackSave.TryOpen(file, GbHackSave.Gen1VariantId, WriteEvidence.Unproven, out var why);
        Assert.True(gb is not null, why);
        var image = new string('a', 40);
        var verdict = PartyStats.Check(gb, null);
        var row = new AcceptanceRow(WriteGate.KeyOf(gb, null), "synthetic-acceptance.md", [image], ["Moves"]);
        var gate = WriteGate.Admit(gb, new WriteGateInput { MatchAllowsWrite = true, FromFile = true, ImageSha1 = image, PartyStatsAgree = verdict.Agree, PartyStatsSentence = verdict.Sentence }, [row]);
        Assert.True(gate.Passed, gate.Reason);
        var model = new HackSaveModel(gb, null, new HackEditContext(null, verdict));
        var edit = model.Edit(HackSlotRef.InParty(0));
        Assert.NotNull(edit);
        Assert.Equal(PartyStats.GbNotComputed, edit.LockedReason("Species"));
        edit.SetMove(1, Growl);
        Assert.Null(model.Apply(edit));
        var check = model.CheckedWrite(null, file, out var written);
        Assert.True(check.Passed, check.ToString());
        Assert.Equal(file.Length, written.Length);
        var end = gb.Place.Offset + gb.PartyBytes;
        var moved = Enumerable.Range(0, file.Length).Where(i => written[i] != file[i]).ToList();
        Assert.NotEmpty(moved);
        Assert.All(moved, i => Assert.True((i >= gb.Place.Offset && i < end) || i == GbHackSave.Gen1StockChecksum, $"0x{i:X4} changed outside the party and its checksum"));
        var back = Assert.IsType<SAV1>(SaveUtil.GetSaveFile(written.ToArray()));
        Assert.True(back.ChecksumsValid);
        Assert.Equal(Growl, back.GetPartySlotAtIndex(0).Move2);
        var reopened = Assert.IsType<GbHackSave>(WriteSelfCheck.Reopen(gb, null, written, out _));
        Assert.Equal(Growl, reopened.Party[0].Moves[1]);
        var changed = file.ToArray();
        changed[GbHackSave.Gen1SumStart + 0x40] ^= 1;
        Assert.Contains("1: the file changed since it was opened", model.CheckedWrite(null, changed, out _).Failures);
    }

    [Fact]
    public void WithNoGameBoyRowTheSaveStaysReadOnly()
    {
        var gb = GbHackSave.TryOpen(RedWithPikachu(), GbHackSave.Gen1VariantId, WriteEvidence.Unproven, out var why);
        Assert.True(gb is not null, why);
        var gate = WriteGate.Admit(gb, new WriteGateInput { MatchAllowsWrite = true, FromFile = true, ImageSha1 = new string('a', 40) });
        Assert.False(gate.Passed);
        Assert.Contains(gate.Items, i => i.Number == "1a" && !i.Passed);
        Assert.Equal(HackSaveModel.NotAdmitted, Assert.Single(new HackSaveModel(gb).CheckedWrite(null, gb.Original, out _).Failures));
    }
}
