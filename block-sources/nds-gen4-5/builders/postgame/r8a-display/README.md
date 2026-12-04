UNTESTED DRAFT (2026-12-02, lane R8a): built and applied to copies only; nobody has played it. Nothing went to the Compendium.

# Lane R8a: Gen 4-5 level display past 127, number widths, PWT FACILITY255

Built on lane E2 (`../e2-gen45`, unchanged): each source here imports lane E2's block builder and hooks it, so the
BLOCKS list stays where it was (one line per block in `../e2-gen45/gen4/blocks_gen4.py` / `../e2-gen45/gen5/blocks_gen5.py`;
comment LEVEL255 out and none of the display fixes are applied). Outputs go to this folder only.

- `gen4/display_gen4.py`: LEVEL255 display sites for Diamond, Pearl, Platinum, HeartGold, SoulSilver; gate `gen4/gate_r8a_gen4.py`,
  outputs `gen4/out-r8a/<Game>/` (all-blocks ROM, add-ons, addons.json, caps-signatures.json, README, SHA1SUMS).
- `gen5/display_gen5.py`: LEVEL255 display sites and FACILITY255 PWT for Black, White, Black 2, White 2; gate `gen5/gate_r8a_gen5.py`,
  outputs `gen5/out-r8a/<Game>/`.
- Gen 3 part (number widths, Emerald Dome preview): `../gen3-r8a/`.
- `tools/`: dump and scan helpers (no ROM data kept in `dump/` beyond decompressed code used for reading).

## Gen 4 (inside LEVEL255)
- Summary screen: level byte widened to 8 bits (write mask 0x7F -> 0xFF, five reads lsl/lsr #25 -> #24). The hide-gender bit is
  gone: when the game would hide the sign (Nidoran whose name already has it, eggs) the gender field is written as 2 (no sign),
  and the hide-gender read returns 0. The exp bar and next-level numbers now use the true level too.
- Battle party screen: level byte widened (six reads). The hide-gender flag moves to bit 2 of the 3-bit gender field (genders are
  0-2); the gender write keeps it (mask 7 -> 3); the two hide-gender reads return 0; the screen draws a sign only for 0 or 1.
- Every StringTemplate/String_FormatInt number grows when it has more digits than its field (retail printed `?` first): summary HP,
  stats and experience (8-digit Fluctuating experience), battle party stats, level-up stat windows. Helper `h_r8a_sfi` in lane E2's
  ITCM cave (present in every non-empty mix; only LEVEL255 calls it).
- Checked and left: battle HUD level (u8, 3 digits), party menu (u16 level), PC box (u8/u16), Hall of Fame (u8, 4 digits), Day Care,
  trade, met level (wild/met levels stay retail), link/union room structures (retail).

## Gen 5
- LEVEL255: battle party list (B2W2 overlay 287, BW overlay 198) same fix as Gen 4's battle party screen; PC box (B2W2 overlay 255,
  BW overlay 170) level byte widened, egg flag moved to bit 3 of the next byte (gender writes mask 15 -> 7, all 11 egg reads follow);
  traded-Pokemon save record (arm9) clamps the stored level to 127 (save layout kept; the later battle level is capped at 100 anyway);
  GFL_WordSetFormatNumber grows fields like Gen 4 (ARM helper R8NUM in the round 6 ITCM cave, cave +0x40).
- FACILITY255 (B2W2): PWT levels both parties to 255 in its own tournaments; downloaded (link/Wi-Fi) and the first Driftveil
  tournament keep the retail rule (helper E2PWT; lane E2's extra cave 0x100 -> 0x140).
- FACILITYHACKMONS (B2W2 PWT): unchanged from lane E2. PWT pools a/2/5/0, a/2/5/3, a/2/5/6 are the tournament Pokemon files
  (trainer arcs 248/251/254 + 2, confirmed in the pokebw2 decomp); downloaded tournaments build their parties from the downloaded data,
  so link play stays retail. a/2/6/1 (also replaced by round 7) is a 1000-set table whose user the decomp does not name.
