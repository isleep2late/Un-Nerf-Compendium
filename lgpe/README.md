# Let's Go Pikachu / Let's Go Eevee (Switch) - Un-Nerf take-all

Game version **1.0.2**. UNTESTED in game: built and checked on the host only.

Boot smoke test (2026-12-09, Pikachu only, Eden emulator, retail 1.0.2 update, `UNC/exefs` as a LayeredFS mod): Eden applied the 1.0.2 update, loaded the UNC `subsdk9` module, applied both `unc.pchtxt` and the `.ips` to `main` (build `C208DB6A...`), and the game ran past save-data open into rendering with no crash or abort for the whole run. Not played: no Pokemon Center heal, battle or Box was reached, so the features themselves are still UNTESTED in game. Eevee was not booted (no Eevee dump on this machine).

| Game | Title ID | Build ID |
|---|---|---|
| Let's Go Pikachu | `010003F003A34000` | `C208DB6A4EF4361F28B8402BE0F7CD9A` |
| Let's Go Eevee | `0100187003A36000` | `5831EC64D6B696FD69E69505821B97B1` |

## Catch every Pokemon

Every Pokemon of both versions can be caught in either game, and the other version's exclusives keep
the other version as origin, so PKHeX calls them legal. Both parts are needed.

1. **RomFS**: `lgpe_catch_every.py` edits your own clean `romfs/bin/field/param/encount/encount_data_p.bin`
   (Pikachu's table) and `encount_data_e.bin` (Eevee's table); both games carry both files. Each table
   gets the other version's wild exclusives on the same zone and table (ground, water, rods, sky) as the other version, in a slot whose
   species is a duplicate there or still found elsewhere (74 slots, same-size in-place edits). Writes
   `.bak` copies, checks the clean SHA-1, and leaves a patched file alone.
   ```
   python3 lgpe_catch_every.py <romfs>/bin/field/param/encount/encount_data_p.bin <romfs>/bin/field/param/encount/encount_data_e.bin
   ```
   Put both files in the LayeredFS `romfs/bin/field/param/encount/` of each game.
2. **ExeFS** `<Game>/<TitleID>/CatchEvery/exefs/` (`catchevery.pchtxt` for emulators, the `.ips` for
   Atmosphere): `CoreParam::SetCassetteVersion` (Pikachu 0x724B80, Eevee 0x724BE0, the setter used by
   the capture and egg routines) now goes through a 224-byte routine at 0xD32D00 (after the LEVEL255
   add-on's growth routine, so they stack) that reads the species and, when the incoming version is
   this game and the species is one only the other game has, passes the other version (42 <-> 43).
   The flip lists are Pikachu: 15 23 37 38 52 69 70 71 109 110 127; Eevee: 12 27 43 44 45 53 56 58 88 89
   123 (dex numbers, from PKHeX: species with no encounter of any kind in the host
   game). Arcanine is not moved: Eevee has its own Arcanine encounter.

Proof (host only): the patched setter run in Unicorn for species 0-1099 and 65535 with three incoming
versions (own, other, GO): only the 11 listed species flip, only from the game's own version; the retail
code never flips. PKHeX: 45 of 45 placed species/level ranges are legal with the other version as origin,
and all 45 are illegal with the host version (negative control). Both patches re-applied to the clean
1.0.2 dump: clean and result SHA-1 in `../SHA1SUMS-unc-default.txt`.

## Polished Pikachu / Enhanced Eevee Un-Nerf

`PolishedPikachu-EnhancedEevee/`: `lgpe_hack_unnerf.py` restores the 11 partner moves the hack weakens (it sets aside the hack's move table, so the game's own is used), and how the UNC ExeFS set is used with the hack.

## Unified UNC default (UNTESTED in game, 2026-12-09)

`<Game>/<TitleID>/UNC/` holds every UNC feature for 1.0.2 in one set. Built and checked on the host only.

| Part | |
|---|---|
| `exefs/<BuildID>.ips` | Atmosphere: every ExeFS row in one IPS32 (CatchEvery included) |
| `exefs/unc.pchtxt` | emulators: the same rows, one `//` section per feature: CatchEvery, LEVEL255, EVTOTAL, LIVE core, REMATCH (trainer id range), REMATCH LIVE, PCEVENTS. It replaces `CatchEvery/exefs/catchevery.pchtxt` (same bytes) |
| `exefs/subsdk9` | the LIVE module: REMATCH team generator and the PCEVENTS delivery |
| `romfs.is2lpack` | 2276 romfs entries (197 BPS over clean files, 2079 new trainer files) for isleep2late Files; read with `deltalib.pack_read` |
| `../../lgpe_catch_every.py` | still run for the encounter tables (different files, no overlap) |

Features: LEVEL255, EVTOTAL, FACILITY255, PCEVENTS, REMATCH (LIVE), GIFTSBOTH, GYMTEAMS and catch every. GIFTSBOTH and REMATCH are built in one pass over `script_amx.gfpak` (13 rematch scripts and the 2 gift scripts changed in the same archive).

EVTOTAL (UNTESTED in game): Let's Go has Awakening Values (AVs) instead of EVs, with no total limit and 200 per stat. The block lifts the per-stat limit from 200 to 255 (the field is one byte). Seven ExeFS rows, found by address in Pikachu and carried to Eevee by code match: the `CoreParam` AV setter clamp (2 rows), the candy screen's running-total clamp (2 rows), its "already at the limit" test (1 row) and the two places that read the limit from the AV table header (2 rows). PKHeX flags an AV above 200, the same way it flags EVs above 510 in the other games' EVTOTAL. Source `lgpe-u/src/lgpe_evtotal.py`, builder `lgpe-u/tools/evbuild.py`.

FACILITY255 (UNTESTED in game): Let's Go has no Battle Tower; its post-game solo challenge is the Master Trainers. All 146 `TRID_MASTER_*` trainers (the 145 species Master Trainers and Red) fight at level 255 with IVs 31 and AVs 200 in every stat (level 100 when LEVEL255 is left out); species, moves and rules are retail. There is no FACILITYHACKMONS here: a Master Trainer battle is fixed to one species on both sides, so there is no team to generate.

PCEVENTS (UNTESTED in game; host checks only): every legal Let's Go event Pokemon (Wonder Card WB7) from PKHeX's event database, 15 per game: Chansey (Happy Birthday), Mewtwo (4 cards: はかせ, Giovanni x2, 박사), Krabby, shiny Pikachu and shiny Eevee (Bullseye and 베스트프렌드 cards), Meltan (Lv 25 and HOME's Lv 50), Melmetal, shiny Arbok, Mew (Poke Ball Plus). The one item card (Purchase Bonus) is not a Pokemon. Each time the party is healed by a script (a Pokemon Center nurse, or any other script that heals with `PokePartyRecoverAll`), one random event Pokemon not received yet is put into the Box, until all 15 are received. There is no question and no message: open the Box to see it. Full Box storage (1000 Pokemon): nothing is given and nothing is replaced. The party is never touched.

How: an ExeFS row on the `bl` inside the `PokePartyRecoverAll` script native (Pikachu 0x197FC4, Eevee 0x197FF4) sends it through the LIVE module (hook 1). After the heal, the module reads the save container `[[[main+0x15FAD08]]+0x98]+0x58`, its event works (+0x80) and Pokemon storage (+0xB0): header `+0x3F7F8` (party slots, partner slot, stored count), slot objects `+0x3F800`. It serialises the partner Pokemon with the game's own `CoreParam` serialiser (Pikachu 0x7294C0, Eevee 0x729520) to read the player's name, ID and gender, builds the event Pokemon (the card's own OT keeps it and the player becomes the handler; cards with the player as OT get the player's name, ID and gender, and the PID's shiny state is kept), loads it into the next free storage slot with the game's own deserialiser (0x7294D0 / 0x729530) and raises the stored count, the same steps as the game's own add-to-storage routine. Received cards are bits in the event work `WK_EV_SUB_070` (no script uses it). The Pokedex entry is registered too (seen, caught, form/gender/shiny and language bits): each card carries the bits PKHeX's `Zukan7b.SetDex` sets for that Pokemon, OR-ed into the game's Pokedex block (`[container+0x88]+0x54`, the save's Zukan block); size records are left alone.

Proof (host only): the 15 cards per game are legal in PKHeX for four different trainers each; the C builder matches PKHeX byte for byte (30/30 vectors); Unicorn runs the real module against a stand-in save container: every card once, none twice, its Pokedex bits set, nothing at 1000 stored, and the 30 delivered Pokemon are 30/30 legal in PKHeX. Needs a device run: that the Box shows the new slot without a reload and that the count survives a save. Source and builder: `block-sources/switch/builders/postgame/switch-gen89/lgpe-pcevents/` (`build.sh`, event table `data/`, PKHeX generator `gen/`), packed into `UNC/` by `lgpe-u/tools/pkg_lgpe.py` with `LGPE_PCEV_LIVE` set (`pkg-pcev.sh`).

REMATCH picks the trainer by the leader's won-rematch counter, not by `GetPublicRand`: round = min(won, 5), levels 100/100/150/200/250/255, then 255, teams from `block-sources/shared/gymteams/data/letsgo*/ladder.json`. GYMTEAMS: the first fight of every Gym Leader, Elite Four member and the Champion rival uses the `gym.json` team at level 255.

Builder: `block-sources/switch/builders/postgame/switch-gen89/unify-bdsp-lgpe/lgpe-u` (`build_q8.sh`, one `BLOCKS+=` line per feature), then `lgpe-u/tools/pkg_lgpe.py <Compendium> <build output> <re-apply output>` (it runs `unify/pkg_unify.py` and `unify/reapply.py` for the two Let's Go games). SHA-1 of every file in this folder: `SHA1SUMS.txt`.
