# Gen 5 UNC take-all choices and trading with yourself (UNTESTED, 2026-12-08)

`takeall5.py` adds two things to the Un-Nerf Black, White, Black 2 and White 2 ROM:

1. **Take every one-of-N choice.** The q5 choices code (`gen5_postgame.py`, the retail q5 tool, vendored unchanged; only its `--choices-only` part is used). After you pick, go back and the choice offers what you have not taken yet. Each extra is given by the game's own give step, so a full party or bag refuses the way the game does (no PC-box path).
   - Black/White: the gift-box starters (Snivy/Tepig/Oshawott), the Dreamyard monkeys (Pansage/Pansear/Panpour), the Relic Castle Cover/Plume Fossil, the Nacrene warehouse Miracle Seed/Mystic Water/Charcoal, the Striaton Leaf/Fire/Water Stone.
   - Black 2/White 2: Bianca's case starters (Aspertia lookout), Lenora's Cover/Plume Fossil, the Battle Company Miracle Seed/Mystic Water/Charcoal.
2. **Trade with yourself.** After you have done an in-game trade NPC's trade, talking to them again asks "Want to trade with yourself? Your Pokemon comes right back!" (a new line in that NPC's message bank). Yes: you pick a party Pokemon, the game's own trade demo runs, the same Pokemon comes back, and the game's own trade-evolution step runs (held items like Everstone are respected; Karrablast/Shelmet need a partner and do not evolve). No: the NPC's usual post-trade talk.
   - Black/White: the Nacrene City trader (offer 2/3 by version). Black 2/White 2: the Route 4 trader (offers 24 and 25, both script files).
   - Native part: in the field-trade event callback (overlay 21 in Black/White, 33 in Black 2/White 2) an offer index with bit 0x80 means "self": the offer data for the low 7 bits is loaded for the trainer name, the trade Pokemon is a copy of the chosen party Pokemon instead of the NPC's, and after the party update the callback goes to its own (normally unused) CHECK_EVOLUTION state instead of FINISH. The code lives in the body of `EventFieldTrade_DebugLogPkm`, a debug-only logger whose result is never used; its entry becomes `bx lr`. Callers and targets are found by a byte signature of the callback and asserted. Normal NPC trades (offer < 0x80) and link trades do not touch the changed paths.
   - Nothing is written to the arm9 or its secure area.

```
python3 -I takeall5.py <Un-Nerf ROM> <out.nds> <report.json> [--no-choices] [--no-self-trade]
```

Record of the default build (2026-12-08): the base is the current default Un-Nerf output (`gen5_bw/bps/*_UnNerf.bps`, `gen5_bw2/bps/*_UnNerf_Pokestar.bps` applied to the No-Intro dump); the output is the new default. Re-run over a new base the same way; every hooked script byte and code byte is checked first and the tool refuses a ROM that does not match.

To leave a part out: `--no-choices` or `--no-self-trade`, or remove an entry from `CHOICES` in `gen5_postgame.py` / `GAMES[...]["npcs"]` in `takeall5.py`.
Test: `python3 tests/ut_trade.py <built ROM> <report.json>` (needs unicorn) runs the patched trade callback states 0, 2 and 3 with stubs and prints PASS.
