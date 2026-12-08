# Black 2 (US) PCEVENTS: the deliveryman brings the event Pokemon (untested beta)

`Black2_PCEVENTS.clean.bps` applies to the owner's untouched `Black 2.nds` (SHA-1 5da09a39..., 512 MiB).
The builder is `block-sources/nds-gen4-5/builders/pcevents-gen5` and takes any Black 2 US base whose
overlay 33 still matches the decomp (it refuses otherwise), so the Un-Nerf build can be patched the same way.

What it does: the game's own deliveryman (the man in the blue cap left of the entrance in every Pokemon
Center) appears whenever the album has no undelivered card. A card is then picked at random from the
English B2W2 event Pokemon cards in `is2l/pcevents.bin` (12 cards, from PKHeX's pgf database, rows marked
legal in events-black2-white2.tsv), skipping card IDs the save already received. It is added to the
Mystery Gift album and handed over by the game's own receive code, so a full party leaves the card waiting
and the Pokemon is the card's own (PKHeX LegalityAnalysis valid on the proof run). When every card has been
received, the deliveryman stays away, as in the stock game. A full album (12 cards) also gives nothing; no
card of the player's is ever removed.
